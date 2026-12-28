"""In-memory race timing for spectators without a running Studio capture."""

from __future__ import annotations

import asyncio
import contextlib
import logging
import threading
import time
from collections import deque
from collections.abc import Iterable, Mapping
from dataclasses import asdict
from typing import Any

from ..telemetry.live_gaps import PassageBook
from ..telemetry.live_publisher import FinishLineSeam, SectorBook, build_snapshot
from ..telemetry.protocol.insim import InSimClient, InSimError, SpectatorCamera, SpectatorReplay
from ..telemetry.protocol.packets import (
    CAMERA_KEEP,
    ISS_PAUSED,
    OWN_SHOTS,
    REPLAY_SPEEDS,
    SPECTATOR_HUD_MODES,
    TRACK_CAMERA_CHANGES,
    build_scc_packet,
)
from ..telemetry.track.loader import load_node_distances

LOG = logging.getLogger(__name__)
_CAMERA_EXPIRY_S = 0.5
_BROADCAST_EXPIRY_S = 1.5
# LFS does not obey what a connection sends in its last moment. Measured in
# LFS 0.8D: a packet followed at once by the end of the connection is ignored,
# and one sent 50 ms before it is obeyed.
_LAST_WORDS_S = 0.1
# How long LFS is given to say that it has left the free view of a shot, before
# its panels are given back anyway. Measured in LFS 0.8D: it says so in 40 ms.
_SHOT_EXIT_S = 0.2


class SpectatorFeed:
    """One local InSim connection. Only the newest frame waits for the UI.

    No telemetry UDP listeners, capture subprocess or live file. The worker
    owns its race context. Changing the source discards this whole mailbox,
    so a delayed frame cannot overwrite a newer session.
    """

    def __init__(
        self, host: str, port: int, cameras_off: Mapping[str, Iterable[int]] | None = None
    ) -> None:
        self.target = host, port
        # The cameras beside each track that were switched off before. Only the
        # worker reads and changes it from here on: the rest see it in the frame.
        self._cameras_off = {track: tuple(keys) for track, keys in (cameras_off or {}).items()}
        self._pending_track_cameras: str | None = None
        self._mailbox: deque[dict[str, Any]] = deque(maxlen=1)
        # Only the worker touches the InSim connection. A new choice replaces
        # the previous request, so clicking quickly cannot queue a sequence.
        self._camera_lock = threading.Lock()
        self._hud_until = 0.0
        self._broadcasting = False
        self._hud_mode = ""
        self._hud_request: tuple[int, str] | None = None
        self._camera = SpectatorCamera()
        self._displayed: SpectatorCamera | None = None
        self._camera_at = 0.0
        self._displayed_at = 0.0
        self._pending: tuple[int, int] | None = None
        self._replay: SpectatorReplay | None = None
        self._displayed_replay: SpectatorReplay | None = None
        self._pending_replay: tuple[int, int | None, bool] | None = None
        self._replay_cancelled = threading.Event()
        self._pending_speed: tuple[int, float] | None = None
        self._release_speed = False
        self._skin_token: int | None = None
        self._pending_skins: int | None = None
        self._cancelled = threading.Event()
        self._task: asyncio.Task[None] | None = None
        self._thread = threading.Thread(target=self._run, name="observer-insim", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def set_broadcast(self, active: bool, *, controls: bool = False) -> None:
        """Only a video receiver or an explicit operator request starts the panels."""
        with self._camera_lock:
            if not controls or (self._broadcasting and not active):
                self._hud_request = None
                self._hud_mode = ""
            self._broadcasting = active
            self._hud_until = time.monotonic() + _BROADCAST_EXPIRY_S if active or controls else 0.0

    def _fresh_display(self, now: float) -> bool:
        # The worker may keep publishing the same camera while the UI stalls.
        return (
            self._displayed == self._camera
            and now - min(self._displayed_at, self._camera_at) <= _CAMERA_EXPIRY_S
        )

    def request_hud(self, token: int, mode: str) -> bool:
        """Choose a native panel without changing the car, view or Auto direction."""
        with self._camera_lock:
            if (
                self._cancelled.is_set()
                or type(token) is not int
                or token != self._camera.token
                or not self._fresh_display(time.monotonic())
                or self._camera.target not in self._camera.choices
                or mode not in SPECTATOR_HUD_MODES
                or self._pending_replay
                or (self._replay and self._replay.busy)
            ):
                return False
            self._hud_request = token, mode
            return True

    def request_track_cameras(self, token: int, change: str) -> bool:
        """Queue doing without the camera beside the track that is on air, or using them all again."""
        with self._camera_lock:
            if (
                self._cancelled.is_set()
                or type(token) is not int
                or token != self._camera.token
                or not self._fresh_display(time.monotonic())
                or change not in TRACK_CAMERA_CHANGES
            ):
                return False
            self._pending_track_cameras = change
            return True

    def clear_hud_choice(self) -> None:
        """A revoked operator cannot keep overriding the host's default cycle."""
        with self._camera_lock:
            self._hud_request = None
            self._hud_mode = ""

    def _update_hud(self, client: InSimClient, now: float) -> None:
        with self._camera_lock:
            if self._cancelled.is_set() or now >= self._hud_until:
                self._hud_request = None
                self._hud_mode = ""
                self._broadcasting = False
            request, self._hud_request = self._hud_request, None
            # The roster token may survive a moment without a car on camera.
            camera = client.spectator_camera() if request and self._fresh_display(now) else None
            if (
                request
                and camera is not None
                and request[0] == camera.token
                and camera.target in camera.choices
            ):
                self._hud_mode = request[1]
                if not client.spectator_hud_status:
                    # Resume after the user previously took over inside LFS.
                    client.update_spectator_hud(False, now)
            mode = self._hud_mode
            active = self._broadcasting or bool(mode)
        client.update_spectator_hud(active, now, mode or "cycle")

    def take(self) -> dict[str, Any] | None:
        with self._camera_lock:
            if not self._mailbox:
                return None
            self._displayed = self._camera
            self._displayed_at = self._camera_at
            self._displayed_replay = self._replay
            return self._mailbox.pop()

    def request_camera(self, token: int, plid: int, view: int = CAMERA_KEEP) -> bool:
        """Queue one change. Only a later state packet confirms the new camera.

        ``view`` is a view of LFS, ``CAMERA_KEEP`` for the one on air, or one of the
        shots of ours: those that follow the car and the cameras beside the track.
        """
        try:
            build_scc_packet(plid, CAMERA_KEEP if view in OWN_SHOTS else view)
        except (TypeError, ValueError):
            return False
        with self._camera_lock:
            if (
                self._cancelled.is_set()
                or type(token) is not int
                or token != self._camera.token
                or not self._fresh_display(time.monotonic())
                or self._pending_replay
                or (self._replay and self._replay.busy)
                or plid not in self._camera.choices
            ):
                return False
            self._pending = (plid, view)
            return True

    def request_replay(self, token: int, position_ms: int | None, paused: bool) -> bool:
        """Queue one MPR move, or pause/resume at the clock reported by LFS."""
        with self._camera_lock:
            if (
                self._cancelled.is_set()
                or self._pending_replay
                or self._pending_skins
                or self._replay is None
                or not self._replay.accepts(token, position_ms, paused)
                or self._displayed_replay is None
                or not self._displayed_replay.accepts(token, position_ms, paused)
                or self._displayed_replay.paused != self._replay.paused
                or not self._fresh_display(time.monotonic())
            ):
                return False
            self._pending = None
            self._replay_cancelled = threading.Event()
            self._pending_replay = token, position_ms, paused
            # Discard a pre-click frame produced since take(). Otherwise it
            # could make the UI believe a pending jump has already ended.
            self._mailbox.clear()
            return True

    def request_speed(self, token: int, speed: float) -> bool:
        """Queue slow motion for the MPR on screen. LFS reports the outcome."""
        with self._camera_lock:
            shown = self._displayed_replay
            if (
                self._cancelled.is_set()
                or self._pending_replay
                or self._pending_skins
                or self._replay is None
                or self._replay.busy
                or shown is None
                or not self._replay.token == shown.token == token
                or speed not in REPLAY_SPEEDS
                or not self._fresh_display(time.monotonic())
            ):
                return False
            self._pending_speed = token, speed
            self._release_speed = False
            return True

    def release_speed(self) -> None:
        """A revoked operator cannot leave LFS in slow motion."""
        with self._camera_lock:
            self._pending_speed = None
            self._release_speed = True

    def cancel_replay(self) -> None:
        with self._camera_lock:
            self._pending_replay = None
            self._replay_cancelled.set()

    def cancel_camera(self) -> None:
        with self._camera_lock:
            self._pending = None
            self._pending_skins = None
            self._pending_replay = None
            self._replay_cancelled.set()

    def request_skins(self, token: int) -> None:
        """The local overlay has just confirmed this particular replay position."""
        with self._camera_lock:
            if (
                type(token) is int
                and token == self._skin_token
                and not self._pending_replay
                and not self._cancelled.is_set()
            ):
                self._pending_skins = token

    def _publish(self, client: InSimClient | None, snap: dict[str, Any]) -> None:
        """Consume once and attach camera state only to this in-memory feed."""
        # The cameras beside a track are placed along its road, which is read
        # from disk the first time: not under the lock that the window waits for.
        beside = client.track_cameras() if client else None
        with self._camera_lock:
            now = time.monotonic()
            fresh = not self._cancelled.is_set() and now - self._camera_at <= _CAMERA_EXPIRY_S
            replay, self._pending_replay = self._pending_replay, None
            if client and fresh and replay:
                client.request_replay(*replay, self._camera, self._replay_cancelled.is_set)
            speed, self._pending_speed = self._pending_speed, None
            release, self._release_speed = self._release_speed, False
            if client and release:
                client.release_replay_speed()
            elif client and fresh and speed:
                client.set_replay_speed(*speed)
            skins, self._pending_skins = self._pending_skins, None
            if client and fresh and skins is not None:
                client.request_replay_skins(skins)
            self._replay = client.replay_controls(now) if client else None
            snap["camera_replay"] = asdict(self._replay) if self._replay else None
            snap["spectator_seeking"] = client.replay_seeking if client else False
            if client and client.confirmed_seek_ms is not None:
                snap["spectator_confirmed_seek_ms"] = client.confirmed_seek_ms
            if client and client.context.connected:
                snap["spectator_replay"] = client.replay_ms is not None
                snap["spectator_paused"] = bool((client.context.state_flags or 0) & ISS_PAUSED)
                if client.replay_ms is not None:
                    snap["spectator_replay_ms"] = client.replay_ms
                    snap["spectator_replay_length_ms"] = client.replay_length_ms
            self._skin_token, status = client.skin_controls(now) if client else (None, "")
            snap.update(skin_token=self._skin_token, skin_status=status)
            pending, self._pending = self._pending, None
            camera = client.spectator_camera() if client else SpectatorCamera()
            if client and fresh and pending:
                client.set_spectator_camera(self._camera, *pending)
            change, self._pending_track_cameras = self._pending_track_cameras, None
            if client and fresh and change and client.change_track_cameras(change):
                beside = client.track_cameras()
            if beside is not None:
                track, working, off = beside
                snap["camera_beside"] = {"track": track, "working": working, "off": list(off)}
            self._camera = camera
            self._camera_at = now
            snap.update(
                camera_token=camera.token,
                camera_hud=client.spectator_hud_status if client else "",
                camera_allowed=bool(camera.choices),
                camera_target=camera.target,
                camera_view=camera.view,
            )
            self._mailbox.append(snap)

    def stop(self) -> None:
        self._cancelled.set()
        self.cancel_camera()
        task = self._task
        if task is not None:
            with contextlib.suppress(RuntimeError):
                task.get_loop().call_soon_threadsafe(task.cancel)
        if self._thread.is_alive():
            self._thread.join(timeout=0.25)

    def _run(self) -> None:
        with contextlib.suppress(asyncio.CancelledError):
            asyncio.run(self._watch())

    async def _watch(self) -> None:
        self._task = asyncio.current_task()
        while not self._cancelled.is_set():
            try:
                async with InSimClient(
                    *self.target,
                    request_mci=True,
                    mci_interval_ms=100,
                    client_name="LFSRE-Observer",
                    connect_retry_interval_s=2.0,
                ) as client:
                    client.track_cameras_off = self._cameras_off
                    try:
                        await self._receive(client)
                    finally:
                        self.set_broadcast(False)
                        await self._give_back(client)
                        # What was just given back must reach LFS before the
                        # connection ends: the panels, the speed and the camera.
                        await asyncio.sleep(_LAST_WORDS_S)
            except (InSimError, OSError, ValueError) as exc:
                LOG.warning("Spectator InSim connection failed: %s", exc)
            except Exception:
                LOG.exception("Spectator timing interrupted")
            self._publish(None, {"insim_connected": False})
            await asyncio.sleep(5.0)

    async def _give_back(self, client: InSimClient) -> None:
        """Leave LFS as it was: the pace of its replay, its own camera and its panels, in that order.

        The panels are given back from a view of a car. Seen in LFS: asked for
        with a shot still on air, nothing was done, and the game kept the
        tyres panel that Studio had put up.
        """
        client.release_replay_speed()
        if client.release_shot():
            for _ in range(round(_SHOT_EXIT_S / 0.01)):
                if client.back_in_a_car_view():
                    break
                await asyncio.sleep(0.01)
        client.update_spectator_hud(False, time.monotonic())

    async def _receive(self, client: InSimClient) -> None:
        ctx = client.context
        sectors, seam, passages = SectorBook(), FinishLineSeam(), PassageBook()
        generation = ctx.session_generation
        track = None
        distances: list[float] = []
        length = 0.0
        due = time.monotonic()
        while not self._cancelled.is_set():
            if client.failure:
                raise client.failure
            now = time.monotonic()
            client.poll_spectator(now)
            self._update_hud(client, now)
            if generation != ctx.session_generation:
                generation = ctx.session_generation
                sectors, seam = SectorBook(), FinishLineSeam()
            if ctx.track != track:
                track, seam = ctx.track, FinishLineSeam()
                distances, length = [], 0.0
                if track:
                    try:
                        table = load_node_distances(track)
                        if table is not None:
                            distances, length = list(table.s_m), table.lap_length_m
                    except Exception:
                        LOG.exception("Spectator timing has no distance table for %s", track)
            snap = build_snapshot(
                ctx,
                armed=False,
                samples_count=0,
                monotonic_ts=time.monotonic(),
                node_to_s_m=distances,
                track_length_m=length,
                seam=seam,
                sector_book=sectors,
                passages=passages,
            )
            self._publish(client, snap)
            # Keep the 10 Hz cadence independent of work done per snapshot.
            # Skip missed deadlines instead of sending a burst after a stall.
            due += 0.1
            now = time.monotonic()
            if due <= now:
                due = now + 0.1
            await asyncio.sleep(due - now)
