"""Window preview, local spectator replay and read-only live playback."""

VIDEO_JS = r"""
function createBroadcastVideo(liveVideo, delayVideo, report) {
  const WINDOW_SECONDS = 180;
  const now = () => performance.now() / 1000;
  let capture = null, dvr = null, origin = 0, generation = 0, revision = 0;
  let requested = false, delayed = false, paused = false, rate = 1;
  let audio = null, muted = true, liveOnly = false, receiving = false;
  liveVideo.muted = delayVideo.muted = true;
  liveVideo.playsInline = delayVideo.playsInline = true;
  liveVideo.hidden = delayVideo.hidden = true;
  delayVideo.autoplay = false;
  delayVideo.preload = "auto";

  function setMuted(value) {
    muted = !audio || !!value;
    // Hidden video elements still play sound. Silence the old source first.
    const [silent, current] = delayed ? [liveVideo,delayVideo] : [delayVideo,liveVideo];
    silent.muted = true;
    // An engine note stretched to a quarter of its speed is only a noise.
    current.muted = muted || paused || (delayed && rate !== 1);
  }

  // Only the recording can run slowly. A live picture first falls back to it.
  function setRate(value) {
    if (!dvr || ![1,.5,.25].includes(value)) return false;
    if (!delayed) {
      if (value === 1) return true;
      const latest = limits()[1];
      if (!latest || !seek(latest,false)) return false;
    }
    delayVideo.playbackRate = rate = value;
    setMuted(muted);
    return true;
  }

  function goLive() {
    revision++;
    delayed = paused = false;
    delayVideo.playbackRate = rate = 1;
    delayVideo.pause();
    delayVideo.hidden = true;
    liveVideo.hidden = !capture;
    setMuted(muted);
  }

  function discard() {
    const old = dvr;
    dvr = null;
    goLive();
    if (!old) return;
    old.pending.length = 0;
    old.recorder.ondataavailable = old.recorder.onstop = old.recorder.onerror = null;
    old.source.onsourceopen = old.source.onsourceclose = delayVideo.onerror = null;
    if (old.buffer) old.buffer.onupdateend = old.buffer.onerror = null;
    if (old.recorder.state !== "inactive") old.recorder.stop();
    // Detaching the element cancels any in-flight append or removal.
    // SourceBuffer.abort() cannot be used while a removal is in progress.
    if (old.source.readyState === "open" && !old.buffer?.updating) old.source.endOfStream();
    delayVideo.removeAttribute("src");
    delayVideo.load();
    URL.revokeObjectURL(old.url);
  }

  function fallback(task) {
    if (task !== dvr) return;
    discard();
    report("unbuffered");
  }

  // With a gap in the input only the newest continuous interval is seekable.
  // Leave the last frame for the decoder; the end of a TimeRange is exclusive.
  function limits(ranges=dvr?.source.readyState === "open" ? dvr.buffer?.buffered : null) {
    if (!ranges?.length) return [0,0];
    const i = ranges.length - 1;
    const start = ranges.start(i);
    const latest = Math.max(start,ranges.end(i) - .05);
    const earliest = Math.max(start,latest - WINDOW_SECONDS,now() - origin - WINDOW_SECONDS);
    return earliest < latest ? [earliest,latest] : [0,0];
  }

  function checkPosition(earliest,latest) {
    if (delayed && (!latest || delayVideo.currentTime < earliest - .05)) {
      goLive();
      report("expired");
    }
  }

  function state() {
    const clock = capture ? now() - origin : 0;
    const [earliest,latest] = limits();
    checkPosition(earliest,latest);
    // A receiving WebRTC track can stay live while its source is silent.
    // Report interruptions without changing the listener's mute preference.
    const hasAudio = !!audio && (!receiving || audio.readyState === "live");
    const audioInterrupted = receiving && hasAudio && !!audio.muted;
    return {active:!!capture, audio:hasAudio && !audioInterrupted, audioInterrupted, muted,
      buffering:!!dvr, delayed, paused, rate, earliest, latest,
      position:delayed ? delayVideo.currentTime : clock, clock};
  }

  function seek(seconds, freeze) {
    if (!dvr || !Number.isFinite(seconds)) return false;
    const [earliest,latest] = limits();
    if (latest <= earliest) return false;
    const ticket = ++revision, task = dvr;
    try {
      paused = !!freeze;
      if (paused) delayVideo.pause();
      delayVideo.currentTime = Math.min(latest,Math.max(earliest,seconds));
      delayed = true;
      delayVideo.hidden = false;
      liveVideo.hidden = true;
      setMuted(muted);
      if (!paused) delayVideo.play().catch(() => {
        if (ticket === revision) fallback(task);
      });
      return true;
    } catch {
      fallback(task);
      return false;
    }
  }

  // Serialise reads, MSE appends and trims. The recorder can deliver a new
  // WebM fragment before the previous Blob has finished converting to bytes.
  async function pump(task) {
    const buffer = task.buffer;
    if (task !== dvr || !buffer || buffer.updating || task.reading) return;
    try {
      const spans = buffer.buffered;
      if (delayed) checkPosition(...limits(spans));
      const end = spans.length ? spans.end(spans.length - 1) : 0;
      // Removal runs up to the next keyframe. Preserve two spare seconds
      // before the slider's oldest position and trim in batches.
      if (spans.length && end - spans.start(0) > WINDOW_SECONDS + 5) {
        buffer.remove(0,end - WINDOW_SECONDS - 2);
        return;
      }
      const chunk = task.pending[0];
      if (!chunk) return;
      task.reading = true;
      const bytes = await chunk.arrayBuffer();
      if (task !== dvr) return;
      try {
        buffer.appendBuffer(bytes);
      } catch (error) {
        // Small browser quotas can shorten the available history. Retry
        // this exact fragment after eviction without breaking the stream.
        if (error.name !== "QuotaExceededError" || !spans.length || end - spans.start(0) < 8) throw error;
        buffer.remove(0,spans.start(0) + (end - spans.start(0)) / 3);
        return;
      }
      task.pending.shift();
      task.size -= chunk.size;
    } catch {
      fallback(task);
    } finally {
      task.reading = false;
    }
  }

  function setBuffer(enabled) {
    requested = !liveOnly && !!enabled;
    discard();
    origin = now();
    if (!requested || !capture) return;
    try {
      const mime = audio ? "video/webm;codecs=vp8,opus" : "video/webm;codecs=vp8";
      if (!globalThis.MediaRecorder?.isTypeSupported?.(mime) ||
          !globalThis.MediaSource?.isTypeSupported?.(mime)) {
        report("unbuffered");
        return;
      }
      const recorder = new MediaRecorder(capture, {
        mimeType:mime, videoBitsPerSecond:6000000, videoKeyFrameIntervalDuration:1000
      });
      const source = new MediaSource();
      const task = dvr = {recorder,source,url:URL.createObjectURL(source),
        buffer:null,pending:[],size:0,reading:false};
      const fail = () => fallback(task);
      source.onsourceopen = () => {
        if (dvr !== task || task.buffer) return;
        try {
          const buffer = task.buffer = source.addSourceBuffer(mime);
          buffer.onerror = fail;
          buffer.onupdateend = () => void pump(task);
          void pump(task);
        } catch { fail(); }
      };
      source.onsourceclose = delayVideo.onerror = recorder.onerror = recorder.onstop = fail;
      recorder.ondataavailable = event => {
        if (dvr !== task || !event.data.size) return;
        task.size += event.data.size;
        // A stalled decoder must not turn a bounded window into a growing queue.
        if (task.size > 8 * 1024 * 1024 || task.pending.length >= 32) return fail();
        task.pending.push(event.data);
        void pump(task);
      };
      delayVideo.src = task.url;
      origin = now();
      recorder.start(250);
    } catch { fallback(dvr); }
  }

  function stop() {
    generation++;
    globalThis.removeEventListener?.("pagehide",stop);
    const old = capture;
    capture = null;
    audio = null;
    muted = true;
    receiving = liveOnly = requested = false;
    discard();
    if (old) for (const track of old.getTracks()) {
      track.onended = null;
      track.stop();
    }
    liveVideo.onerror = null;
    liveVideo.pause();
    liveVideo.srcObject = null;
  }

  // The receiving browser never opens a picker or a rolling recorder.
  // A new remote audio track can arrive after the picture has started.
  function receive(stream) {
    if (capture !== stream) {
      stop();
      capture = stream;
      receiving = liveOnly = true;
      origin = now();
      liveVideo.srcObject = stream;
      liveVideo.hidden = false;
      const ticket = generation;
      const failed = () => {
        if (ticket !== generation) return;
        stop();
        report("failed");
      };
      // The media element can fail after play() has already resolved.
      liveVideo.onerror = failed;
      liveVideo.play().catch(failed);
    }
    const sound = stream.getAudioTracks().find(track => track.readyState === "live");
    if (sound !== audio) {
      audio = sound || null;
      setMuted(true);
    }
  }

  async function start(enabled, withAudio = false, engineer = false) {
    stop();
    liveOnly = engineer;
    requested = !engineer && !!enabled;
    const ticket = generation, devices = globalThis.navigator?.mediaDevices;
    if (!devices?.getDisplayMedia) {
      report("unsupported");
      return false;
    }
    globalThis.addEventListener?.("pagehide",stop,{once:true});
    function finish(code) {
      if (ticket !== generation) return;
      stop();
      report(code);
    }
    try {
      // Only a user gesture can open this picker. Browser hints alone do
      // not guarantee the chosen surface, so verify it before any preview.
      const [width,height,fps] = [1920,1080,30];
      const stream = await devices.getDisplayMedia({
        audio:withAudio ? {echoCancellation:false,noiseSuppression:false,autoGainControl:false} : false,
        windowAudio:withAudio ? "window" : "exclude", systemAudio:"exclude",
        selfBrowserSurface:"exclude", monitorTypeSurfaces:"exclude",
        surfaceSwitching:"exclude",
        video:{displaySurface:"window",width:{ideal:width,max:width},
          height:{ideal:height,max:height},frameRate:{ideal:fps,max:fps}}
      });
      if (ticket !== generation) {
        for (const track of stream.getTracks()) track.stop();
        return false;
      }
      capture = stream;
      const [track] = stream.getVideoTracks();
      const sounds = stream.getAudioTracks?.() || [];
      if (track?.getSettings?.()?.displaySurface !== "window" || stream.getTracks().length !== 1+sounds.length) {
        finish("window");
        return false;
      }
      // Chromium can offer system audio when application capture isn't
      // supported. Its windowAudio hint is not a guarantee. Never attach
      // unrecognised audio to a player or to the rolling recorder.
      if (withAudio && sounds.length === 1 && sounds[0].label === "Application Audio"
          && sounds[0].readyState === "live") {
        audio = sounds[0];
        muted = engineer;  // Keep the driver's own game sound undisturbed.
        audio.onended = () => {
          if (ticket !== generation || !audio) return;
          const ended = audio;
          audio = null;
          discard();
          stream.removeTrack(ended);
          setBuffer(requested);
          report("silent");
        };
      } else {
        for (const sound of sounds) {
          sound.stop();
          stream.removeTrack(sound);
        }
        if (withAudio) report("silent");
      }
      track.onended = () => finish("ended");
      liveVideo.onerror = () => finish("failed");
      liveVideo.srcObject = stream;
      liveVideo.hidden = false;
      setBuffer(requested);
      try { await liveVideo.play(); }
      catch (error) {
        if (ticket !== generation || !audio || error.name !== "NotAllowedError") throw error;
        setMuted(true);
        await liveVideo.play();
      }
      if (ticket !== generation) return false;
      return true;
    } catch (error) {
      finish(!capture && ["AbortError","NotAllowedError"].includes(error.name) ? "cancelled" : "failed");
      return false;
    }
  }

  return {start,stop,setBuffer,seek,setRate,goLive,state,setMuted,receive};
}
"""
