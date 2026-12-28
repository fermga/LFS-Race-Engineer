"""One optional, receive-only viewer for LAN or remote sharing."""

from .observer_signal import DISCONNECT_GRACE_S, RELOAD_TTL_S, STUN_SERVER, VIEWER_TTL_S

_PEER_JS = r"""
function createBroadcastPeer(onChange, getInsets) {
  const remote = globalThis.LFS_REMOTE;
  const reloadKey = remote ? "observer.watch" : "observer.lan";
  // Both signalling servers expire a silent viewer after a while. Count from
  // the start of the last successful request, never from a delayed reply.
  const heartbeatMs = 2500, budgetMs = __VIEWER_TTL_MS__ - 500;
  const clock = () => performance.now?.() ?? Date.now();
  // Why the viewer failed, in a word of the few the page has a text for: "guest" is this
  // browser or its network, "route", "window" and "nat" are the host's, "path" is the way
  // between the two networks and "lost" is a picture that was playing.
  let current = null, error = false, joinStatus = 0, reason = "";
  function state() {
    const stream = remote && !current?.connected ? null : current?.received;
    return {role:current?.role || "", code:current?.code || "", connected:!!current?.connected,
      stream:stream?.getVideoTracks().length ? stream : null, insets:current?.insets, error, joinStatus,
      reason};
  }
  async function send(body, timeoutMs = remote ? 7500 : 4000, polling = null) {
    const controller = new AbortController();
    const cancel = () => controller.abort();
    const timeout = setTimeout(cancel,timeoutMs);
    if (polling) polling.cancelPoll = cancel;
    try {
      const response = await fetch(remote ? "video" : "/video",{
        method:"POST", mode:"same-origin", credentials:remote ? "same-origin" : "omit", redirect:"error",
        referrerPolicy:remote ? "origin" : "",
        headers:{"Content-Type":"application/json"}, body:JSON.stringify(body),
        keepalive:body.action === "stop" || body.action === "detach", signal:controller.signal
      });
      if (!response.ok) {
        // A refusal may say why.
        let why = "";
        try { why = (await response.json())?.reason; } catch { /* It has nothing to say. */ }
        throw Object.assign(Error(), {status:response.status, reason:typeof why === "string" ? why : ""});
      }
      return await response.json();
    } finally {
      clearTimeout(timeout);
      if (polling) polling.cancelPoll = null;
    }
  }
  function release(token, action = "stop") {
    if (token) void send({action,token}).catch(() => {});
  }
  function finish(job, failed, status = 0, action = "stop", why = "") {
    if (job !== current || (!job && error === failed)) return;
    current = null;
    error = failed;
    joinStatus = status;
    reason = failed ? why : "";
    globalThis.removeEventListener?.("pagehide",depart);
    if (job) {
      clearTimeout(job.poll);
      clearTimeout(job.deadline);
      clearTimeout(job.disconnect);
      job.cancelPoll?.();
      job.cancelRetry?.();
      job.cancelGather?.();
      job.source?.removeEventListener("ended",job.ended);
      // A conflicting reload does not own the viewer still waiting to detach.
      if (job.token) release(job.token,action);
      else if (job.handoff && status !== 409 && Date.now() < job.handoff.until)
        release(job.handoff.token,action);
      job.pc?.close();
      // The local player owns the capture. Only stop tracks received here.
      for (const track of job.received?.getTracks() || []) track.stop();
    }
    onChange();
  }
  function stop() { finish(current,false); }

  // Only a departing viewer leaves a single-use handoff. A new tab opened
  // while watching cannot inherit it. Never save a code, a publisher key,
  // or an Internet viewer's credentials. A normal stop always revokes.
  function depart(event) {
    const job = current;
    if (event?.persisted || job?.role !== "viewer" || !job.connected ||
        (!remote && !job.resumable)) return stop();
    try {
      sessionStorage.setItem(reloadKey,JSON.stringify({until:Date.now()+__RELOAD_TTL_MS__,
        token:remote ? "" : job.token}));
    } catch { return stop(); }
    finish(job,false,0,remote ? "stop" : "detach");
  }
  function resume() {
    try {
      const saved = sessionStorage.getItem(reloadKey);
      if (!saved) return;
      sessionStorage.removeItem(reloadKey);
      if (current || performance.getEntriesByType("navigation")[0]?.type !== "reload") return;
      const {token,until} = JSON.parse(saved);
      if (!(Date.now() < until) || (!remote && !token)) return;
      return open("viewer",null,null,{token,until});
    } catch { /* Storage is optional, normal pairing still works. */ }
  }
  async function connect(job, request, saved) {
    // Gathering ICE candidates may have consumed the remaining reload window.
    if (saved && Date.now() >= saved.until) throw Error();
    for (let delay = 200; ; delay = Math.min(1500,delay*2)) {
      try { return await send(request); }
      catch (err) {
        // The previous document's keepalive may still be in flight.
        if (job !== current || !saved || err.status !== 409 || Date.now()+delay >= saved.until) throw err;
        await new Promise(resolve => {
          const timer = setTimeout(resolve,delay);
          job.cancelRetry = () => { clearTimeout(timer); resolve(); };
        });
        if (job !== current || Date.now() >= saved.until) throw err;
      }
    }
  }
  function connection(job) {
    const iceServers = remote ? [{urls:"__STUN_SERVER__"}] : [];
    const pc = job.pc = new RTCPeerConnection({iceServers,bundlePolicy:"max-bundle"});
    // Without ever arriving, the two networks did not meet. After that, it was lost.
    const fail = () => finish(job,true,0,"stop",job.connected ? "lost" : "path");
    job.deadline = setTimeout(fail,remote ? 30000 : 15000);
    pc.onconnectionstatechange = pc.oniceconnectionstatechange = () => {
      if (job !== current) return;
      const state = pc.connectionState, ice = pc.iceConnectionState;
      if ([state,ice].some(s => s === "failed" || s === "closed")) return fail();
      if (state === "disconnected" || ice === "disconnected") {
        job.disconnect ??= setTimeout(fail,__DISCONNECT_GRACE_MS__);
        return;
      }
      clearTimeout(job.disconnect);
      job.disconnect = null;
      if (!job.connected && ["connected","completed"].includes(state || ice)) {
        clearTimeout(job.deadline);
        job.connected = true;
        onChange();
      }
    };
    pc.ondatachannel = event => event.channel.close();
    pc.ontrack = ({track}) => {
      if (job !== current || job.role !== "viewer") {
        track.stop();
        return finish(job,true);
      }
      if (remote && !remote.audio && track.kind === "audio") return track.stop();
      const stream = job.received;
      stream.addTrack(track);
      track.onended = () => {
        if (job !== current) return;
        if (track.kind === "video") return finish(job,false);
        stream.removeTrack(track);
        onChange();
      };
      if (stream.getVideoTracks().length) onChange();
    };
    return pc;
  }
  // Avoid sending local interfaces and related addresses through the tunnel.
  // Studio independently verifies the public endpoint against the HTTP peer.
  function directOffer(sdp) {
    const lines = [];
    for (let line of sdp.split(/\r?\n/)) {
      if (/^a=candidate:/i.test(line)) {
        const m = line.match(/^a=candidate:\S+ 1 udp (\d+) ([\d.]+) (\d+) typ (host|srflx)\b/i);
        if (!m) continue;
        const [,priority,ip,port,kind] = m;
        const [a,b] = ip.split(".").map(Number);
        if (!a || a === 10 || a === 127 || a >= 224 || (a === 169 && b === 254)
            || (a === 192 && b === 168) || (a === 172 && b >= 16 && b <= 31)
            || (a === 100 && b >= 64 && b <= 127)) continue;
        line = "a=candidate:1 1 udp "+priority+" "+ip+" "+port+" typ "
          + (kind.toLowerCase() === "host" ? "host" : "srflx raddr 0.0.0.0 rport 0");
      } else if (line.startsWith("c=")) line = "c=IN IP4 0.0.0.0";
      else if (line.startsWith("a=rtcp:")) line = "a=rtcp:9 IN IP4 0.0.0.0";
      else if (line.startsWith("o=")) line = line.replace(/ IN IP[46] .*/," IN IP4 0.0.0.0");
      else if (line.startsWith("m=")) line = line.replace(/^(m=\S+) [1-9]\d* /,"$1 9 ");
      lines.push(line);
    }
    return lines.join("\r\n");
  }
  async function describe(job,description) {
    const pc = job.pc;
    await pc.setLocalDescription(description);
    // Single exchange without trickle ICE. Stop also releases this wait.
    if (current === job && pc.iceGatheringState !== "complete") {
      // A browser that cannot learn its own public address in this time has none to give.
      const deadline = remote && setTimeout(() => finish(job,true,0,"stop","guest"),12000);
      await new Promise(resolve => {
        job.cancelGather = resolve;
        pc.onicegatheringstatechange = () => {
          if (pc.iceGatheringState === "complete") resolve();
        };
      });
      if (deadline) clearTimeout(deadline);
    }
    if (current !== job) throw Error();
    return pc.localDescription.sdp;
  }
  async function answer(job,sdp) {
    // Defer all encoding until a viewer has redeemed the pairing code.
    const pc = connection(job);
    job.code = "";
    onChange();
    await pc.setRemoteDescription({type:"offer",sdp});
    if (job !== current) return;
    for (const track of job.input.getTracks()) {
      if (track.readyState === "live") pc.addTrack(track,job.input);
    }
    for (const t of pc.getTransceivers()) t.direction = t.sender.track ? "sendonly" : "inactive";
    const reply = await describe(job,await pc.createAnswer());
    const video = pc.getSenders().find(sender => sender.track === job.source);
    const params = video.getParameters();
    for (const encoding of params.encodings) {
      encoding.maxBitrate = 6000000;
      encoding.maxFramerate = 30;
    }
    await video.setParameters(params);
    if (job === current) await send({action:"answer",token:job.token,sdp:reply});
  }
  async function poll(job) {
    if (job !== current) return;
    try {
      const request = {action:"poll",token:job.token};
      if (job.role === "host" && getInsets) request.insets = getInsets();
      const started = clock(), heartbeat = job.connected && job.pollBy != null;
      // Leave room for two lost heartbeats and a final response. A suspended
      // tab cannot extend a grant by waking up and sending a late retry.
      const timeout = heartbeat ? Math.min(job.misses === 1 ? 2500 : 3500,job.pollBy-started) : undefined;
      if (timeout <= 0) return finish(job,true,0,"stop","lost");
      let reply;
      try { reply = await send(request,timeout,job); }
      catch (err) {
        if (job !== current) return;
        // Never retry a rejected grant or a single-use SDP offer or answer.
        const transient = err instanceof TypeError || err.name === "AbortError"
          || err.status === 408 || err.status >= 500;
        const delay = job.misses ? 700 : 350;
        if (!heartbeat || !transient || job.misses >= 2 || clock()+delay >= job.pollBy) throw err;
        job.misses++;
        job.poll = setTimeout(() => poll(job),delay);
        return;
      }
      if (job !== current) return;
      job.misses = 0;
      job.pollBy = started+budgetMs;
      const {sdp,insets} = reply;
      if (job.role === "viewer") job.insets = insets;
      if (sdp) {
        if (job.role === "viewer") await job.pc.setRemoteDescription({type:"answer",sdp});
        else await answer(job,sdp);
      }
      if (job === current) {
        const delay = job.connected ? Math.max(0,started+heartbeatMs-clock()) : 650;
        job.poll = setTimeout(() => poll(job),delay);
      }
    } catch (err) {
      // The host says why it gave up. Without a word from it, a picture that played was lost.
      finish(job,true,0,"stop",err?.reason || (job.connected ? "lost" : ""));
    }
  }
  async function open(role,input,code,saved = null) {
    if (current || (remote && (!remote.video || role !== "viewer"))) return false;
    error = false; joinStatus = 0; reason = "";
    const job = current = {role,input,handoff:saved};
    globalThis.addEventListener?.("pagehide",depart,{once:true});
    onChange();
    try {
      if (!globalThis.RTCPeerConnection) throw Error();
      let request;
      if (role === "host") {
        job.source = input.getVideoTracks()[0];
        if (job.source?.readyState !== "live") throw Error();
        job.ended = () => finish(job,false);
        job.source.addEventListener("ended",job.ended);
        request = {action:"start"};
      } else {
        if (!remote && !saved && !/^[0-9]{6}$/.test(code)) throw Error();
        job.received = new MediaStream();
        const pc = connection(job);
        pc.addTransceiver("video",{direction:"recvonly"});
        if (!remote || remote.audio) pc.addTransceiver("audio",{direction:"recvonly"});
        const sdp = await describe(job,await pc.createOffer());
        request = remote ? {action:"join",sdp:directOffer(sdp)}
          : saved ? {action:"resume",token:saved.token,sdp} : {action:"join",code,sdp};
      }
      const data = await connect(job,request,saved);
      if (job !== current) { release(data.token); return false; }
      job.token = data.token;
      job.resumable = data.resumable === true;
      job.code = remote ? "" : data.code || "";
      onChange();
      void poll(job);
      return true;
    } catch (err) {
      finish(job,true,role === "viewer" ? err.status : 0,"stop",err?.reason || "");
      return false;
    }
  }
  return {state, stop, resume, publish:stream => open("host",stream), join:code => open("viewer",null,code)};
}
"""

PEER_JS = (
    _PEER_JS.replace("__VIEWER_TTL_MS__", str(round(VIEWER_TTL_S * 1000)))
    .replace("__RELOAD_TTL_MS__", str(round(RELOAD_TTL_S * 1000)))
    .replace("__DISCONNECT_GRACE_MS__", str(round(DISCONNECT_GRACE_S * 1000)))
    .replace("__STUN_SERVER__", STUN_SERVER)
)
