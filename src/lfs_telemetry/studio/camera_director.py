"""Manual and automatic camera choices for the local spectator overlay."""

from __future__ import annotations

import math
from typing import Any

from ..telemetry.finite import signed
from ..telemetry.protocol.packets import (
    CAMERA_KEEP,
    CAMERA_VIEWS,
    SHOT_FRONT,
    SHOT_LOW,
    SHOT_TRACK,
    SPECTATOR_HUD_MODES,
    SPECTATOR_VIEWS,
    TRACK_CAMERA_CHANGES,
    VIEW_CAM,
    VIEW_DRIVER,
)
from .camera_auto import ShotPlanner
from .i18n import tr
from .observer_spectator import SpectatorFeed

_Row = dict[str, Any]
_CONFIRM_S = 1.5
# The second view of a battle stays this long on its car, whatever becomes of the battle.
_VIEW_MIN_S = 4.0
# Give LFS time to move on by itself when the car on camera leaves the track.
_VACANT_S = 1.0
# A driver joining or leaving reaches InSim as two packets some 15 ms apart.
# A snapshot taken in between offers no cars at all.
_GAP_S = 0.5
# A race that is started again is another session of the same track, and LFS
# has no car on camera for longer while it puts the grid back: measured in LFS
# 0.8D, 0.8 s. Coming back from the setup screen takes much longer than this.
_RESTART_GAP_S = 3.0


def _goes_on(before: tuple[Any, ...] | None, session: tuple[Any, ...], waited_s: float) -> bool:
    """Whether Auto, which was directing ``before``, goes on with ``session`` after ``waited_s`` without a camera.

    A session is its track, its number and whether it is a replay. The same
    one, within the gap of a roster change; or the next one on the same
    track, which is the race started again, within the longer gap that LFS
    takes to put the grid back. A replay is not the race it shows.
    """
    if before is None:
        return False
    if before == session:
        return waited_s < _GAP_S
    return (before[0], before[2]) == (session[0], session[2]) and waited_s < _RESTART_GAP_S


def visible_driver(row: _Row) -> bool:
    return (
        (row.get("plid") or 0) > 0
        and not row.get("events", {}).get("retired")
        and all(isinstance(row.get(k), (int, float)) and math.isfinite(row[k]) for k in ("x", "y"))
    )


def _gain(row: _Row, reference: _Row, count: int) -> int | None:
    """Compare the complete timed prefix with the same sectors of one real lap."""
    best = reference.get("best_lap_sectors_ms") or []
    current = row.get("current_sectors") or []
    if not (0 < len(current) < count == len(best)):
        return None
    if not all(ms and ms > 0 for ms in best) or sum(best) != reference.get("best_ms"):
        return None
    if not all(s and (s.get("ms") or 0) > 0 for s in current):
        return None
    return sum(s["ms"] - best[i] for i, s in enumerate(current))


def _improving(state: _Row, rows: dict[int, _Row]) -> list[tuple[str, _Row, int, int]]:
    """Use the same cumulative splits and tie breaks as the Observer cards."""
    session = state["session"]
    mode, count = session["mode"], session.get("sectors")
    if not count or mode not in ("practice", "qualifying"):
        return []
    leader: _Row = next((r for r in state["rows"] if r.get("pos") == 1), {})
    options = []
    for r in rows.values():
        if r.get("pit") or r.get("finished") or r.get("events", {}).get("off_path"):
            continue
        pole = _gain(r, leader, count) if mode == "qualifying" else None
        is_pole = pole is not None and pole < 0
        gain = pole if is_pole else _gain(r, r, count)
        if gain is not None and gain < 0:
            options.append(("pole" if is_pole else "improving", r, len(r["current_sectors"]), gain))
    return sorted(options, key=lambda x: (x[0] != "pole", -x[2], x[3], x[1].get("pos") or 0))


def _impact_label(events: _Row) -> tuple[str, str]:
    """Reuse the severity reported by Observer. A wall report has no closing speed."""
    kind = events["incident"]
    if kind == "wall":
        return tr("Wall contact"), ""
    title = tr("Car contact") if kind == "contact" else tr("Object hit")
    level = {"light": tr("Light"), "medium": tr("Moderate"), "strong": tr("Strong")}.get(
        events.get("impact") or ""
    )
    if not level:
        return title, ""
    label = tr("Cars") if kind == "contact" else tr("Object")
    detail = ""
    if (speed := events.get("closing_kmh")) is not None:
        detail = tr("Closing speed {speed} km/h").format(speed=f"{speed:.1f}")
    return f"{label} · {level}", detail


class CameraDirector:
    """Qt-thread decisions. InSim still checks ownership at the instant of sending."""

    def __init__(self, *, initial_tv: bool = True, initial_auto: bool = False) -> None:
        self._serial = 0
        self._token: int | None = None
        self._rows: dict[int, _Row] = {}
        self._alerts: dict[tuple[Any, ...], tuple[int, float]] = {}
        self._picks: list[_Row] = []
        self._plan = ShotPlanner()
        self._session: tuple[Any, ...] | None = None
        self._replay_ms: int | None = None
        self._leader: int | None = None
        self._ahead: int | None = None
        self._behind: int | None = None
        self._failed_until = -math.inf
        self._auto = False
        self._initial_view = initial_tv
        self._initial_auto = initial_auto
        self._last_update = -math.inf
        self._seen: tuple[int | None, int | None] = (None, None)
        self._vacant_at: float | None = None
        self._resume: tuple[float, tuple[Any, ...] | None] | None = None
        self._hud = ""
        self._track_cameras = 0, 0
        self._pending: tuple[int, int, float] | None = None
        # What each alert says of its car, for Auto to say why it shows it.
        self._labels: dict[tuple[str, int], str] = {}
        # The view to come back to while Auto shows a battle from its other view.
        self._home: int | None = None
        self._other_at = -math.inf
        # The reason last given for a shot, kept while the shot is the same.
        self._told: tuple[tuple[str, int], str] | None = None

    def interrupt(self, feed: SpectatorFeed | None, snap: _Row, now: float) -> None:
        """LFS offers no camera for now. Auto survives the gap of a roster change or of a restart.

        Pausing ends Auto at once, and so does any longer loss of control.
        """
        resume = self._resume
        if snap.get("spectator_paused"):
            resume = None
        elif self._auto:
            resume = now, self._session
        self.stop(feed)
        self._resume = resume

    def stop(self, feed: SpectatorFeed | None) -> None:
        if feed is not None and self._pending:
            feed.cancel_camera()
        self._pending = None
        self._auto = False
        self._resume = None
        self._token = None
        self._seen = (None, None)
        self._vacant_at = None
        self._hud = ""
        self._track_cameras = 0, 0
        self._leader = None
        self._ahead = self._behind = None
        self._failed_until = -math.inf
        self._alerts.clear()
        self._rows.clear()
        self._picks.clear()
        self._labels = {}
        self._home = None
        self._told = None
        self._plan = ShotPlanner()
        self._session = None
        self._replay_ms = None

    def status(self) -> _Row:
        return {
            "allowed": self._token is not None,
            "token": self._token,
            "target": self._seen[0],
            "view": self._seen[1],
            "hud": self._hud,
            # The cameras beside this track: how many work and how many are switched off.
            "track_cameras": list(self._track_cameras),
            "leader": self._leader,
            "ahead": self._ahead if not self._pending else None,
            "behind": self._behind if not self._pending else None,
            "feedback": self._feedback(),
            "auto": self._auto,
            "pending": self._pending[0] if self._pending else None,
            "suggestions": self._picks,
        }

    def _navigation(self, target: int | None, race: bool) -> None:
        """Only offer distinct, visible positions. InSim may briefly repeat a place."""
        ranked: dict[int, int | None] = {}
        for plid, car in self._rows.items():
            pos = car.get("pos")
            if type(pos) is int and pos > 0:
                ranked[pos] = None if pos in ranked else plid
        self._leader = ranked.get(1)
        if self._leader and not race and not self._rows[self._leader].get("best_ms"):
            self._leader = None
        self._ahead = self._behind = None
        if target is None or target not in self._rows:
            return
        pos = self._rows[target].get("pos")
        if type(pos) is not int or ranked.get(pos) != target:
            return
        self._ahead = ranked.get(max((p for p in ranked if p < pos), default=0))
        self._behind = ranked.get(min((p for p in ranked if p > pos), default=0))

    def _feedback(self) -> str:
        """What became of a manual command, or why Auto shows the car on air."""
        if self._token is None:
            return ""
        if self._auto:
            return self._reason()
        if self._pending:
            pos = self._rows.get(self._pending[0], {}).get("pos")
            return tr("Waiting for LFS") + (f" · P{pos}" if pos else "")
        if self._last_update < self._failed_until:
            return tr("LFS did not confirm the change")
        return ""

    def _reason(self) -> str:
        """Why Auto shows the car on air: in the words of its alert, when it has one."""
        shot = self._plan.shot
        # A cut that LFS has yet to confirm already says why: no blank between two shots.
        on_air = self._pending[0] if self._pending else self._seen[0]
        if shot is None or shot[1] != on_air:
            return ""
        kind, target, _front = shot
        if target not in self._rows:
            # It lags: what was said of it still holds.
            known = self._told and self._told[0] == (kind, target)
            return f"{tr('Auto')} · {self._told[1]}" if self._told and known else ""
        alert = {
            "strong": "incident",
            "pole_final": "pole",
            "improving_final": "improving",
        }.get(kind, kind)
        said = self._labels.get((alert, target))
        if said is None and self._told and self._told[0] == (kind, target):
            said = self._told[1]  # the alert has gone and the shot has not
        if said is None:
            pos = self._rows[target].get("pos")
            if kind == "finish":
                said = tr("Finish")
            elif kind == "pass" and pos:
                said = tr("Battle for P{pos}").format(pos=pos)
            elif kind == "first":
                said = tr("First timed lap")
            elif target == self._leader:
                said = tr("Leader")
            else:
                said = tr("Covering the field")
        self._told = (kind, target), said
        return f"{tr('Auto')} · {said}"

    def _suggestions(self, state: _Row, now: float) -> None:
        active: dict[tuple[Any, ...], tuple[int, float]] = {}
        picks: list[_Row] = []
        labels: dict[tuple[str, int], str] = {}
        self._plan.prepare(state, self._rows, self._leader, now)

        def notice(
            key: tuple[Any, ...],
            car: _Row,
            label: str,
            duration: float,
            detail: str = "",
        ) -> None:
            record = self._alerts.get(key)
            if record is None:
                self._serial += 1
                record = self._serial, now
            active[key] = record
            if now - record[1] < duration:
                labels[key[0], car["plid"]] = label
                if key[0] in ("incident", "pit", "track"):
                    self._plan.event(key[0], car, now - record[1])
                picks.append(
                    {
                        "id": record[0],
                        "plid": car["plid"],
                        "pos": car.get("pos"),
                        "name": car["name"],
                        **({"name_runs": car["name_runs"]} if car.get("name_runs") else {}),
                        "label": label,
                        "kind": key[0],
                        "detail": detail,
                    }
                )

        # A battle is told for a moment more when one of its cars lags.
        everyone = {row["plid"]: row for row in state["rows"]}
        for battle in state.get("battles", ()):
            front, rear = everyone.get(battle["front"]), everyone.get(battle["rear"])
            if front and rear:
                caption = tr("Battle for P{pos}").format(pos=front["pos"])
                notice(
                    ("battle", front["plid"], rear["plid"]),
                    rear,
                    f"{caption} · {battle['gap_s']:.1f} s",
                    math.inf,
                )

        for kind, car, split, gain in _improving(state, self._rows):
            self._plan.timed_lap(kind, car, split, gain, state["session"]["sectors"])
            target = tr("vs pole") if kind == "pole" else tr("vs PB")
            label = tr("S{n}").format(n=split) + f" · {target} {signed(gain / 1000, 3)} s"
            notice((kind, car["plid"], car.get("lap")), car, label, math.inf)

        for car in self._rows.values():
            if car.get("finished"):
                continue
            events = car.get("events", {})
            plid, pos = car["plid"], car.get("pos")
            suffix = f" · P{pos}" if pos else ""
            if car.get("pit"):
                notice(("pit", plid), car, tr("Pit lane") + suffix, 6.0)
            if events.get("incident") in ("contact", "object", "wall"):
                label, detail = _impact_label(events)
                light = events.get("impact") == "light"
                notice(
                    ("incident", plid, events["incident"], events.get("impact")),
                    car,
                    label + suffix,
                    3.0 if light else 5.0,
                    detail,
                )
            if car.get("yellow") or events.get("off_path"):
                label = tr("Off course") if events.get("off_path") else tr("Yellow flag")
                notice(("track", plid), car, label + suffix, 5.0)
        self._alerts = active
        self._labels = labels
        self._picks = sorted(picks, key=lambda p: (p["pos"] or math.inf, p["plid"], p["id"]))

    def _cut(self, feed: SpectatorFeed, plid: int, view: int, now: float) -> bool:
        if self._token is None or plid not in self._rows:
            return False
        self._failed_until = -math.inf
        # Apply TV once per panel opening. Roster changes, pause/resume and
        # operator permissions can reset the token but must not change the view.
        if self._initial_view:
            self._initial_view = False
            if view == CAMERA_KEEP:
                view = VIEW_CAM
        if plid == self._seen[0] and view in (CAMERA_KEEP, self._seen[1]):
            return True
        if not feed.request_camera(self._token, plid, view):
            self._auto = False
            self._failed_until = now + 2.5
            return False
        self._pending = (plid, view, now)
        return True

    def _automatic(self, feed: SpectatorFeed, now: float, *, immediate: bool = False) -> None:
        if not self._auto:
            self._home = None
            return
        if self._pending:
            return
        vacant = self._seen[0] is None
        if vacant and (self._vacant_at is None or now - self._vacant_at < _VACANT_S):
            return
        target = self._plan.select(self._seen[0], now, immediate=immediate or vacant)
        if target is None and self._seen[0] not in self._rows:
            return  # nothing can be asked of it now: the view stays for when it is back
        view = self._auto_view(
            self._seen[0] if target is None else target, now, staying=target is None
        )
        if target is not None:
            self._cut(feed, target, view, now)
        elif view != CAMERA_KEEP and self._seen[0] in self._rows:
            self._cut(feed, self._seen[0], view, now)

    def _auto_view(self, plid: int | None, now: float, *, staying: bool) -> int:
        """The view that the shot on ``plid`` asks for, among the views of LFS and our shots.

        The start of a race is seen from ahead of the leader, with the whole field
        behind it. A battle is seen in turns from the view that was on and from
        another that shows it whole: close behind the car that chases, low, with
        its rival ahead; and its cockpit, or the cameras of the track when the
        cockpit was the view that was on. Any other shot goes back to the view that
        was on: at once on another car, and on the same one when the other view
        has had a moment, so that it is never a glimpse.

        A shot of ours chosen by hand is nobody's to change: Auto keeps it.
        """
        wanted = None
        if self._home is not None or self._seen[1] in SPECTATOR_VIEWS:
            home = self._seen[1] if self._home is None else self._home
            turn = self._plan.view_turn(now)
            if turn % 2:
                wanted = SHOT_LOW
            elif turn:
                wanted = VIEW_CAM if home == VIEW_DRIVER else VIEW_DRIVER
            elif plid is not None and plid == self._leader and self._plan.opening(now):
                wanted = SHOT_FRONT
            if wanted is not None:
                if self._home is None:
                    self._home = home
                    self._other_at = now
                return wanted
        if staying and self._home is not None and now - self._other_at < _VIEW_MIN_S:
            return CAMERA_KEEP
        home, self._home = self._home, None
        return CAMERA_KEEP if home is None else home

    def command(self, feed: SpectatorFeed, cmd: _Row, now: float) -> bool:
        if (
            self._token is None
            or type(cmd.get("token")) is not int
            or cmd["token"] != self._token
            or now - self._last_update > _CONFIRM_S
        ):
            return False
        if "hud" in cmd:
            return (
                set(cmd) == {"token", "hud"}
                and cmd["hud"] in SPECTATOR_HUD_MODES
                and feed.request_hud(self._token, cmd["hud"])
            )
        if "track_cameras" in cmd:
            return (
                set(cmd) == {"token", "track_cameras"}
                and cmd["track_cameras"] in TRACK_CAMERA_CHANGES
                and feed.request_track_cameras(self._token, cmd["track_cameras"])
            )
        if set(cmd) == {"token", "auto"} and isinstance(cmd["auto"], bool):
            self._initial_auto = False
            if self._auto and cmd["auto"]:
                return True
            self._failed_until = -math.inf
            self._auto = cmd["auto"]
            if self._auto:
                self._automatic(feed, now, immediate=True)
            else:
                feed.cancel_camera()
                self._pending = None
            return True
        plid, view = cmd.get("plid"), cmd.get("view")
        if (
            type(plid) is not int
            or plid not in self._rows
            or type(view) is not int
            or (view not in CAMERA_VIEWS and view != CAMERA_KEEP)
            or (view == SHOT_TRACK and not self._track_cameras[0])
            or set(cmd) - {"token", "plid", "view", "suggestion"}
        ):
            return False
        if "suggestion" in cmd and (
            type(cmd["suggestion"]) is not int
            or not any(s["id"] == cmd["suggestion"] and s["plid"] == plid for s in self._picks)
        ):
            return False
        self._initial_auto = False
        self._auto = False
        if self._pending:
            feed.cancel_camera()
            self._pending = None
        return self._cut(feed, plid, view, now)

    def update(self, feed: SpectatorFeed, snap: _Row, state: _Row, now: float) -> None:
        token = snap.get("camera_token")
        if not state["live"] or not snap.get("camera_allowed") or type(token) is not int:
            self.interrupt(feed, snap, now)
            return
        session = state["session"]
        identity = (session.get("track"), session.get("epoch"), session.get("replay"))
        stale = now - self._last_update > _CONFIRM_S
        if token != self._token or stale:
            # A driver joining, leaving or returning from the garage renews
            # the token. Auto keeps directing the same session, but no shot
            # or request made for the previous roster carries over.
            directing = self._auto and not stale and _goes_on(self._session, identity, 0.0)
            if self._resume and _goes_on(self._resume[1], identity, now - self._resume[0]):
                directing = True
            home = self._home
            self.stop(feed)
            self._token = token
            self._auto = directing
            if directing:
                # The view that Auto left for another is still the one to go
                # back to. Without it, a shot of its own on air would pass
                # for one chosen by hand and be kept on every car.
                self._home = home
        playhead = session.get("replay_ms")
        rewound = (
            playhead is not None and self._replay_ms is not None and playhead < self._replay_ms
        )
        reset = identity != self._session or rewound
        if reset:
            self._alerts.clear()
            self._session = identity
            self._replay_ms = None
        if reset or session["mode"] != self._plan.mode:
            self._plan = ShotPlanner(session["mode"])
        if playhead is not None:
            self._replay_ms = playhead
        self._last_update = now
        self._hud = snap.get("camera_hud", "")
        beside = snap.get("camera_beside") or {}
        self._track_cameras = beside.get("working", 0), len(beside.get("off", ()))
        self._rows = {r["plid"]: r for r in state["rows"] if visible_driver(r)}
        self._navigation(snap.get("camera_target"), state["session"]["mode"] == "race")
        self._suggestions(state, now)
        seen = snap.get("camera_target"), snap.get("camera_view")
        # TAB/V in the game always wins, even while the shot is held. LFS
        # itself moves the camera when the car on it leaves the track. Only
        # a new view, or another driver while the previous one is still
        # available, is the user's choice.
        manual = (
            seen != self._seen
            and self._seen[1] is not None
            and (seen[1] != self._seen[1] or self._seen[0] in self._rows)
        )
        if self._pending:
            plid, view, sent = self._pending
            if seen[0] == plid and (
                view == seen[1] or (view == CAMERA_KEEP and seen[1] == self._seen[1])
            ):
                self._pending = None
            elif manual or now - sent > _CONFIRM_S:
                feed.cancel_camera()
                self._pending = None
                self._auto = False
                if seen == self._seen:
                    self._failed_until = now + 2.5
            elif seen != self._seen or plid not in self._rows:
                # The car on camera or the requested one has left. InSim
                # discards a request made for the previous shot. Auto
                # chooses again from the cars still on track.
                feed.cancel_camera()
                self._pending = None
                if seen == self._seen:
                    self._failed_until = now + 2.5
        elif manual:
            self._auto = False
        self._seen = seen
        if seen[0] is not None:
            self._vacant_at = None
        elif self._vacant_at is None:
            self._vacant_at = now
        # Wait for the current car. Never select a different driver on startup.
        if self._initial_auto and seen[0] in self._rows and seen[1] is not None:
            self._initial_auto = False
            self._auto = True
        if self._initial_view and seen[0] is not None and seen[0] in self._rows:
            self._cut(feed, seen[0], VIEW_CAM, now)
        self._automatic(feed, now)
