"""Live driver view, spectator broadcast and synchronised timing controls."""

BROADCAST_STYLE = r"""
  main:not([data-view=broadcast],.bc-mini) #broadcast { display: none; }
  main[data-view=broadcast] { grid-template-columns: minmax(0,1.9fr) minmax(366px,1fr);
    grid-template-rows: minmax(210px,42fr) minmax(235px,58fr); }
  main[data-view=broadcast] #timing { display:contents; }
  main[data-view=broadcast] #board, main[data-view=broadcast] #camera-panel { grid-area: 2 / 2;
    align-self: stretch; }
  main[data-view=broadcast] #board .scroll :is(.hide-narrow,.sec),
  main[data-view=broadcast] #board:has(.int) .scroll .best { display:none; }
  main[data-view=broadcast] #board .scroll :is(th,td) { padding-block:6px; }
  main[data-view=broadcast] #board h2 { padding:9px 12px; }
  main[data-view=broadcast] #board .scroll .name { padding-right:4px; }
  @container board (width < 400px) {
    main[data-view=broadcast] #board-hint { display:none; }
  }
  main[data-view=broadcast] #board, main[data-view=broadcast].bc-controls #camera-panel,
  main[data-view=broadcast] #map { display:flex; }
  main[data-view=broadcast].bc-controls #board { display:none; }
  /* Beside the picture, or over it in full screen, the camera controls wait
     for their button, even if they were floating over the page before. */
  main:is([data-view=broadcast][data-director=open],[data-fullscreen]):not(.bc-controls) #camera-panel {
    display:none; }
  main[data-view=broadcast] #map { grid-area:1 / 2; }
  main[data-view=broadcast] #map h2 { padding:7px 10px; }
  main[data-view=broadcast] .legend { padding:5px 9px; font-size:11px; }
  /* The marked drivers go below the enlarged picture. The list of events gives
     them its height, so that the picture keeps its own. */
  @media (min-width:1001px) {
    main[data-view=broadcast] #detail { grid-area:3 / 1; }
    main[data-view=broadcast]:has(#detail:not([hidden])) {
      grid-template-rows:minmax(210px,42fr) minmax(235px,58fr) auto; }
    main[data-view=broadcast]:has(#detail:not([hidden])) #broadcast { grid-row:1 / 3; }
    main[data-view=broadcast]:has(#detail:not([hidden])) :is(#board,#camera-panel) { grid-row:2 / 4; }
    main[data-view=broadcast]:has(#detail:not([hidden])) #broadcast #history { height:92px; }
  }
  #broadcast { grid-area:1 / 1 / -1 / 2; container:player / inline-size;
    border-radius:var(--radius,12px); --bc-size:var(--control,34px); }
  #broadcast h2 { position:relative; gap:6px; flex-wrap:wrap; padding:8px 10px; }
  .bc-heading { display:inline-flex; align-items:center; gap:7px; color:var(--me); min-width:0;
    margin-right:auto; font:650 13px var(--title-font); text-transform:none; letter-spacing:0; }
  .bc-heading svg { flex:none; }
  #bc-mode { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  #bc-quality { color:var(--dim); font:550 12px var(--figures); letter-spacing:0; white-space:nowrap; }
  main.bc-mini:not([data-view=driver]) #bc-quality, main[data-fullscreen] #bc-quality { display:none; }
  #view-broadcast, #view-lfs, #map-expand, #broadcast button, #bc-transport button {
    display:inline-flex; align-items:center; justify-content:center; gap:6px; flex:none;
    border:1px solid var(--line); background:var(--panel); color:var(--text);
    font:600 13px/1.2 var(--font); padding:5px 10px; border-radius:8px;
    min-height:var(--bc-size,var(--control,34px)); cursor:pointer; }
  #view-broadcast { color:var(--me); }
  #view-broadcast.active svg { color:var(--good); }
  #view-lfs svg, #map-expand svg, #broadcast button svg { color:inherit; width:17px; height:17px; flex:none;
    stroke-width:1.9; stroke-linecap:round; stroke-linejoin:round; }
  #broadcast :is(button,input,select):focus-visible, #bc-transport :is(button,input):focus-visible,
  :is(#view-broadcast,#view-lfs,#map-expand):focus-visible { outline:2px solid var(--me); outline-offset:2px; }
  #view-broadcast:hover, #view-lfs:enabled:hover, #map-expand:hover,
  #broadcast button:enabled:hover, #bc-transport button:enabled:hover { border-color:var(--accent); background:var(--tile); }
  #broadcast button[aria-pressed=true] {
    color:var(--accent); background:var(--active); border-color:var(--accent); }
  #broadcast button:disabled, #bc-transport button:disabled { opacity:.55; cursor:default; }
  #broadcast #bc-sound { padding:5px 8px; }
  #bc-sound[aria-pressed=true] .bc-cross, #bc-sound[aria-pressed=false] .bc-waves { display:none; }
  #bc-sound[aria-pressed=false] svg { color:var(--dim); }
  #bc-sound-label { font-size:12px; }
  #broadcast #bc-sound:disabled { opacity:1; color:var(--dim); border-color:var(--line); }
  main.bc-mini #bc-sound:enabled span { display:none; }
  @container player (width < 490px) {
    #broadcast h2:has(#bc-sound:not([hidden])) #bc-mode { display:none; }
    #broadcast #bc-stop { padding-inline:7px; }
    /* In Monitor, a phone keeps the received quality and every button in one row. */
    main:not(.bc-mini,[data-fullscreen]) #broadcast h2:has(#bc-sound:not([hidden])) { gap:4px; }
    main:not(.bc-mini,[data-fullscreen]) #broadcast h2:has(#bc-sound:not([hidden])) .bc-heading { display:none; }
    main:not(.bc-mini,[data-fullscreen]) #bc-quality { margin-right:auto; font-size:11px; }
  }
  #bc-stage { flex:1; position:relative; min-height:145px; background:#090e13; overflow:hidden; }
  #bc-fit { position:absolute; inset:0; pointer-events:none; }
  #bc-frame, #bc-case { position:absolute; inset:0; margin:auto; }
  #bc-frame { overflow:hidden; box-shadow:0 0 0 1px #000; }
  #bc-case:has(+ #bc-frame[hidden]) { display:none; }
  #bc-frame video { width:100%; height:100%; position:absolute; left:0; top:0; object-fit:fill; }
  /* Captions of a sports broadcast over the picture: the standings, the driver on
     camera and its battle. 1em is a hundredth of the width of the picture, set by
     the script, so they keep their share of it at any size. Nothing here takes a
     click from the picture. */
  #bc-captions { position:absolute; inset:0; pointer-events:none; color:#f4f7fb; font-size:16px;
    font-family:Oxanium,"Bahnschrift","Segoe UI",sans-serif; font-variant-numeric:tabular-nums;
    --cap:rgba(10,16,24,.82); --cap-dim:#b9c4d2; --cap-accent:#58c7f3; }
  #bc-ranks, #bc-third, #bc-duel { position:absolute; box-shadow:0 .4em 1.4em rgba(0,0,0,.45); }
  #bc-ranks { left:1.75em; top:1.6em; width:14.5em; background:var(--cap); border-radius:.4em;
    overflow:hidden; }
  #bc-ranks-head { display:flex; justify-content:space-between; gap:.6em; padding:.5em .75em;
    background:linear-gradient(90deg,#0e5d86,#12384f); font-size:.94em; font-weight:700;
    letter-spacing:.06em; white-space:nowrap; }
  #bc-ranks-head span:last-child { color:#d9f2ff; font-weight:600; overflow:hidden;
    text-overflow:ellipsis; }
  .bc-row { display:grid; grid-template-columns:1.9em minmax(0,1fr) auto; gap:.5em; align-items:center;
    padding:.3em .75em .3em 0; font-size:1.06em; border-top:1px solid rgba(255,255,255,.07); }
  .bc-row b { text-align:right; font-weight:700; }
  .bc-row span { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; letter-spacing:.03em; }
  .bc-row em { font-style:normal; color:var(--cap-dim); font-size:.9em; }
  .bc-row.on { background:rgba(88,199,243,.28); }
  .bc-row.on em { color:#fff; }
  .bc-row.gap { border-top:.2em solid rgba(255,255,255,.22); }
  #bc-third { left:1.75em; bottom:2.1em; display:flex; align-items:stretch; max-width:52em; }
  #bc-third-pos { min-width:1.6em; padding:0 .25em; background:var(--cap-accent); color:#06202e;
    font-size:2.9em; font-weight:700; display:grid; place-items:center; border-radius:.14em 0 0 .14em; }
  #bc-third-who { background:var(--cap); padding:.55em 1.25em .55em 1em; min-width:14em;
    display:grid; align-content:center; }
  #bc-third-who:last-child, #bc-third-tag { border-radius:0 .4em .4em 0; }
  #bc-third-name { font-size:1.75em; font-weight:700; letter-spacing:.03em; overflow:hidden;
    text-overflow:ellipsis; white-space:nowrap; max-width:20em; }
  #bc-third-note { color:var(--cap-dim); font-size:1em; letter-spacing:.05em; }
  #bc-third-note:empty { display:none; }
  #bc-third-tag { background:#12384f; padding:0 1.1em; display:grid; align-content:center; }
  #bc-third-tag small { color:#9fdcff; font-size:.8em; letter-spacing:.12em; text-transform:uppercase; }
  #bc-third-tag b { font-size:1.55em; }
  #bc-duel { right:1.75em; bottom:2.1em; background:var(--cap); border-radius:.4em; padding:.6em 1em;
    display:grid; grid-template-columns:auto auto auto; gap:.9em; align-items:center; font-size:1.2em; }
  #bc-duel div { max-width:9em; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  #bc-duel small { display:block; color:var(--cap-dim); font-size:.62em; letter-spacing:.12em; }
  #bc-duel b { font-size:1.55em; font-weight:700; color:#ffd166; }
  #bc-captions-toggle[aria-pressed=true] { color:var(--accent); border-color:var(--accent); }
  /* Which of them are shown: a menu like the one of the layers of a map, beside their button. */
  #bc-caption-menu summary { display:inline-flex; align-items:center; justify-content:center; flex:none;
    border:1px solid var(--line); background:var(--panel); color:var(--text); border-radius:8px;
    width:var(--bc-size,var(--control,34px)); min-height:var(--bc-size,var(--control,34px)); cursor:pointer; }
  #bc-caption-menu summary svg { width:17px; height:17px; flex:none; stroke-width:1.9;
    stroke-linecap:round; stroke-linejoin:round; }
  #bc-caption-menu summary:hover { border-color:var(--accent); background:var(--tile); }
  #bc-caption-menu summary:focus-visible { outline:2px solid var(--me); outline-offset:2px; }
  #bc-audio { width:16px; height:16px; margin:0; flex:none; accent-color:var(--accent); }
  /* The monitor takes its space outside the picture, never over it, so that the
     game keeps its proportions. --rim is the case around the picture and --chin
     its deeper lower edge, with the power light. */
  #bc-fit { --rim:7px; --chin:14px;
    inset:calc(var(--rim) + 3px) calc(var(--rim) + 3px) calc(var(--chin) + 6px); }
  main.bc-mini:not([data-fullscreen]) #bc-fit { --rim:4px; --chin:8px; }
  /* In full screen the monitor is the one on the desk. */
  main[data-fullscreen] #bc-fit { --rim:0px; --chin:0px; inset:0; }
  main[data-fullscreen] #bc-case { display:none; }
  #bc-case::before, #bc-case::after { content:""; position:absolute; }
  #bc-case::before { inset:calc(-1 * var(--rim)) calc(-1 * var(--rim)) calc(-1 * var(--chin));
    border-radius:8px; background:linear-gradient(#2a3039,#171b21 55%,#0e1115);
    box-shadow:inset 0 1px 0 #55606e,0 0 0 1px #323a46,0 7px 18px #000a; }
  #bc-case::after { left:50%; bottom:calc(-.5 * var(--chin) - 2px);
    width:4px; height:4px; margin-left:-2px; border-radius:50%; background:#5fe891;
    box-shadow:0 0 5px 1px #5fe89188; }
  #bc-intro { height:100%; display:flex; align-items:center; flex-direction:column;
    justify-content:safe center; overflow:auto; gap:12px; color:var(--dim); text-align:center;
    padding:var(--pad,14px); background:linear-gradient(160deg,var(--panel),var(--bg)); }
  #bc-intro > svg { width:42px; height:42px; color:var(--accent); flex:none; }
  #bc-tips { display:grid; gap:6px; max-width:48ch; font:400 var(--type,14px)/1.45 var(--font); }
  #bc-code-help { color:var(--dim); font-size:12px; }
  #bc-intro label { display:flex; gap:7px; align-items:center; min-height:var(--bc-size);
    font:600 13px var(--font); color:var(--text); cursor:pointer; }
  #bc-audio-hint { max-width:52ch; font-size:13px; color:var(--warn); white-space:pre-line; }
  #bc-intro:not(:has(#bc-audio:checked)) #bc-audio-hint { display:none; }
  #bc-stage:has(#bc-intro:not([hidden])) { min-height:235px; }
  #bc-intro:has(#bc-audio:checked, #bc-join:not([hidden])) > svg { display:none; }
  #broadcast :is(#bc-start,#bc-connect) { color:var(--ink-on-accent); border-color:var(--solid,var(--accent));
    background:var(--solid,var(--accent)); font-weight:700; padding-inline:12px; }
  #broadcast :is(#bc-start,#bc-connect):enabled:hover { box-shadow:0 0 0 2px var(--solid,var(--accent)); }
  #bc-join { display:flex; align-items:center; gap:6px; min-width:0; }
  #bc-code { width:126px; min-width:0; min-height:var(--bc-size); font:650 17px var(--figures);
    letter-spacing:.12em; background:var(--field); color:var(--text); text-align:center;
    border:1px solid var(--outline); padding:4px 6px; border-radius:8px; }
  #bc-code::placeholder { font:550 13px var(--font); letter-spacing:0; color:var(--dim); opacity:1; }
  #broadcast #bc-help { display:none; padding:5px; width:var(--bc-size); color:var(--me); }
  #broadcast #bc-help svg { width:19px; height:19px; }
  #bc-pair { font:650 15px var(--figures); color:var(--good); letter-spacing:.05em; }
  #broadcast #bc-share[aria-pressed=true] { border-color:currentColor; color:var(--good); background:var(--panel); }
  #broadcast #bc-stop { border-color:currentColor; color:var(--bad); }
  #broadcast #bc-stop:enabled:hover { color:var(--panel); background:var(--bad); border-color:var(--bad); }
  #bc-transport { flex:none; display:grid; grid-template-columns:auto minmax(60px,1fr) auto;
    align-items:center; gap:6px 12px; padding:8px 10px; background:var(--tile); border-top:1px solid var(--line); }
  #bc-transport .bc-keys { display:flex; gap:4px; }
  #bc-transport button { min-width:39px; font:650 14px var(--figures); }
  #bc-transport #bc-rate[aria-pressed=true] { color:var(--ink-on-accent);
    background:var(--solid,var(--accent)); border-color:var(--solid,var(--accent)); }
  #bc-range { width:100%; accent-color:var(--accent); cursor:pointer; margin:0; min-height:26px; }
  #bc-range:disabled { cursor:default; }
  #bc-times { display:flex; gap:10px; align-items:center; white-space:nowrap; }
  #bc-clock { font:600 14px var(--clock-font); color:var(--me); }
  #bc-transport #bc-now { color:var(--good); border-color:currentColor; font:700 12px var(--font);
    text-transform:uppercase; }
  #bc-transport #bc-now:disabled { opacity:1; background:var(--panel); border-color:transparent; }
  #bc-transport #bc-now:enabled { color:var(--panel); background:var(--bad); border-color:var(--bad); }
  #bc-note { flex:none; color:var(--text); font:400 13px/1.4 var(--font); padding:7px 12px;
    background:var(--tile); border-top:1px solid var(--line); }
  #bc-note:empty { display:none; }
  #broadcast #history { min-height:78px; height:clamp(115px,21vh,235px); display:flex; flex-direction:column; }
  #broadcast #session-log { flex:1; min-height:0; max-height:none; height:auto; }
  #broadcast #session-log li:has(.bc-cue) { grid-template-columns:64px minmax(0,1fr) auto;
    align-items:center; }
  #broadcast #session-log .bc-cue { color:var(--me); padding:2px 8px; min-height:26px;
    font:600 12px var(--figures); }
  /* The same stage stays mounted. Only its grid cell changes across workspaces. */
  :is(#bc-enlarge,#map-expand)[aria-expanded=true] .bc-expand,
  :is(#bc-enlarge,#map-expand)[aria-expanded=false] .bc-shrink,
  main.bc-mini #broadcast :is(#bc-board,#bc-cam,#bc-transport),
  main.bc-mini:not(.bc-engineer) #broadcast :is(#bc-share,#bc-pair),
  main.bc-mini:not(.bc-ready,.bc-engineer) #bc-note { display:none; }
  main.bc-mini #broadcast h2 { gap:5px; padding:5px 8px; }
  main.bc-mini #broadcast button { padding:4px 8px; font-size:12px; }
  main.bc-mini .bc-heading { font-size:12px; }
  main.bc-mini #bc-stage { min-height:0; }
  main.bc-engineer #bc-pair { font-variant-numeric:tabular-nums; }
  #broadcast #bc-enlarge, #map-expand { color:var(--me); }
  #map-expand { --bc-size:28px; margin-block:-5px; }
  @container map-tools (width < 640px) {
    #map-expand { width:var(--control); padding:4px; }
    #map-expand-label { position:absolute; width:1px; height:1px; overflow:hidden;
      clip-path:inset(50%); white-space:nowrap; }
  }
  #broadcast #bc-fullscreen { width:var(--bc-size); padding:4px; }
  @container player (width < 400px) {
    #broadcast #bc-enlarge span, #broadcast #bc-stop span { position:absolute; width:1px;
      height:1px; overflow:hidden; clip-path:inset(50%); white-space:nowrap; }
    #broadcast :is(#bc-enlarge,#bc-stop) { width:var(--bc-size); padding:4px; }
  }
  #bc-fullscreen[aria-pressed=false] .bc-shrink, #bc-fullscreen[aria-pressed=true] .bc-expand { display:none; }
  @media (min-width:1001px) {
    main.bc-mini:is([data-view=overview],[data-view=driver]) {
      grid-template-rows:minmax(178px,46fr) minmax(295px,54fr); }
    main.bc-mini[data-view=overview] #timing, main.bc-mini[data-view=driver] #driver { grid-row:1 / -1; }
    main.bc-engineer.bc-mini[data-view=driver]:not(.bc-ready,.remote-hold) {
      grid-template-columns:minmax(470px,46fr) minmax(0,54fr);
      grid-template-rows:minmax(225px,58fr) minmax(226px,42fr); }
    main.bc-mini:is([data-view=overview],[data-view=driver]) #broadcast { grid-area:1 / 2; }
    main.bc-mini:is([data-view=overview],[data-view=driver]) #map { grid-area:2 / 2; }
    main.bc-mini:is([data-view=overview],[data-view=driver]) #map h2 { padding:6px 10px; }
    main.bc-mini:is([data-view=overview],[data-view=driver]) .legend { padding:5px 9px; font-size:11px; }
    main.bc-mini[data-view=map] {
      grid-template-rows:min(35vh,clamp(210px,calc(14.6vw + 36px),298px)) minmax(246px,1fr); }
    main.bc-ready[data-view=map] { grid-template-rows:auto minmax(246px,1fr); }
    main.bc-mini[data-view=map] #broadcast { grid-area:1 / 1; }
    main.bc-mini[data-view=map] #timing { grid-area:2 / 1; }
    main.bc-mini[data-view=map] #map { grid-row:1 / -1; }
  }
  @media (max-width: 1000px) {
    main.bc-mini #broadcast { order:-3; flex:none; height:clamp(150px,31vh,300px); }
    main.bc-mini #bc-stage { aspect-ratio:auto; flex:1; }
    main.bc-mini:not(.bc-ready,.remote-hold,[data-fullscreen]) #broadcast {
      position:sticky; top:0; z-index:3; height:clamp(135px,min(36vh,calc(56vw + 27px)),355px); }
    main.bc-mini[data-view=driver]:not(.bc-ready,.remote-hold,[data-fullscreen]) #broadcast {
      height:clamp(155px,min(45vh,calc(56vw + 27px)),460px); }
    main[data-view=broadcast] #broadcast { order:-3; flex:none; }
    main[data-view=broadcast] #map { order:-1; min-height:285px; }
    main[data-view=broadcast] #board, main[data-view=broadcast] #camera-panel {
      order:-2; flex:none; height:min(440px,65vh); }
    main[data-view=broadcast] #detail { order:-2; }
    #bc-stage { flex:none; aspect-ratio:16/9; min-height:190px; }
    #broadcast #history { height:120px; }
  }
  /* Landscape phones have room beside the video, but little below it. */
  @media (min-width:520px) and (max-width:1000px) and (max-height:480px) {
    /* Put the tools beside a connected picture. Leave the pairing form,
       the full-screen drawer and the timing tabs in their own layouts. */
    main[data-view=broadcast]:not([data-fullscreen]):has(#bc-intro[hidden]) { container-type:size; }
    main[data-view=broadcast]:not([data-fullscreen]) #broadcast:has(#bc-intro[hidden]) {
      --tools:clamp(236px,32vw,290px); position:relative; display:grid;
      grid-template-columns:minmax(0,1fr) var(--tools); }
    main[data-view=broadcast]:not([data-fullscreen]) #bc-stage:has(#bc-intro[hidden]) {
      grid-area:1 / 1; aspect-ratio:auto;
      min-height:min(100cqh - 2px,(100cqw - var(--tools)) * .5625 + 19px); }
    main[data-view=broadcast]:not([data-fullscreen]) #broadcast h2:has(#bc-sound:not([hidden])) {
      grid-area:1 / 2; position:static; align-content:center; justify-content:space-between;
      gap:4px; padding:5px 7px; }
    main[data-view=broadcast] #broadcast:has(#bc-intro[hidden]) :is(#bc-enlarge,#bc-stop) { width:var(--bc-size); padding:4px; }
    main[data-view=broadcast] #broadcast:has(#bc-intro[hidden]) :is(#bc-enlarge,#bc-stop) span {
      position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); white-space:nowrap; }
    main[data-view=broadcast] #broadcast > :is(#bc-transport,#bc-note,#history) { grid-column:1 / -1; }
    main.bc-mini:not(.bc-ready,.remote-hold,[data-fullscreen]) {
      display:grid; grid-template-columns:minmax(0,52fr) minmax(0,48fr); grid-template-rows:minmax(0,1fr); }
    main.bc-mini[data-view]:not(.bc-ready,.remote-hold,[data-fullscreen]) #broadcast {
      grid-area:1 / 2; position:relative; height:auto; }
    main.bc-mini[data-view=map]:not(.bc-ready) #map {
      grid-area:1 / 1; display:grid; grid-template-columns:minmax(0,1fr);
      grid-template-rows:auto minmax(145px,1fr) 94px;
      min-height:0; overflow:auto; }
    main.bc-mini[data-view=map]:not(.bc-ready) #history {
      grid-area:3 / 1; display:flex; flex-direction:column; min-height:0; }
    main.bc-mini[data-view=map]:not(.bc-ready) #session-log { flex:1; min-height:0; }
    main.bc-mini[data-view=map]:not(.bc-ready) #legend span { white-space:normal; }
    main.bc-mini[data-view=overview]:not(.bc-ready,.remote-hold) #timing {
      grid-area:1 / 1 / -1; display:flex; flex-direction:column;
      gap:var(--gap); min-height:0; min-width:0; overflow:auto; }
    main.bc-mini[data-view=overview]:not(.bc-ready) #board { min-height:160px; }
    main.bc-mini #bc-mode { white-space:nowrap; }
    main.bc-mini #bc-sound-label { display:none; }
  }
  @media (min-width:520px) and (max-width:599px) and (max-height:480px) {
    main.bc-mini[data-view=map]:not(.bc-ready) .map-body { flex-direction:row; }
    main.bc-mini[data-view=map]:not(.bc-ready) #legend { flex:0 0 113px; justify-content:start;
      align-content:start; padding:6px; border:0; border-left:1px solid var(--line); }
  }
  @media (max-width:519px) and (max-height:480px) {
    main.bc-mini[data-view]:not(.bc-ready,.remote-hold,[data-fullscreen]) #broadcast {
      position:relative; }
  }
  @media (max-height:680px) and (min-width:1001px) {
    #broadcast #history { height:92px; }
    main[data-view=broadcast] { grid-template-rows:minmax(170px,38fr) minmax(230px,62fr); }
  }
  /* MPR transport moves between the player and the camera panel. */
  @container (width < 540px) {
    #bc-transport { grid-template-columns:auto minmax(0,1fr); gap:4px; padding:5px 7px; }
    #bc-range { grid-area:1 / 1 / 2 / -1; }
    #bc-times { justify-content:flex-end; gap:4px; }
    #bc-clock { font-size:12px; }
    #bc-transport button { min-width:30px; padding-inline:6px; }
  }
  @container player (width < 540px) {
    #broadcast h2 { padding:6px 8px; }
    #broadcast #session-log li:has(.bc-cue) { grid-template-columns:45px minmax(0,1fr) auto; }
    #bc-intro { gap:8px; }
    #bc-intro > svg { width:26px; height:26px; }
    #bc-stage:has(#bc-audio:checked):has(#bc-intro:not([hidden])) { min-height:280px; }
  }
  /* The driver feed lives in the timing views. Only reserve video space after
     the viewer opts in, keeping the start and pairing controls available. */
  main.bc-mini.bc-ready:is([data-view=overview],[data-view=driver]) { grid-template-rows:auto minmax(295px,1fr); }
  /* Idle miniatures form a single toolbar. The LAN instructions expand in
     place. Internet privacy and capture audio notices always stay visible. */
  main.bc-mini.bc-ready #broadcast { height:auto; display:flex; flex-flow:row wrap;
    align-items:center; gap:6px; padding:7px 9px; }
  main.bc-ready #broadcast :is(h2,#bc-stage,#bc-intro) { display:contents; }
  main.bc-ready #broadcast :is(#bc-fit,#bc-intro > svg) { display:none; }
  main.bc-ready #bc-join { flex:0 1 auto; }
  main.bc-ready #broadcast #bc-help { display:inline-flex; }
  main.bc-ready #bc-tips { order:4; flex:1 0 100%; max-width:none; gap:4px;
    font:400 13px/1.35 var(--font); text-align:left; color:var(--dim); }
  main.bc-ready #bc-intro:has(#bc-help[aria-expanded=false]:not([hidden])) #bc-tips { display:none; }
  main.bc-ready #bc-audio-hint { order:5; max-width:none; flex-basis:100%; text-align:left; }
  main.bc-ready #bc-enlarge { order:3; }
  main.bc-ready #bc-stop { order:2; }
  main.bc-ready #bc-note:not(:empty) { order:6; flex-basis:100%; padding:6px 8px; border:0;
    border-radius:6px; overflow-wrap:anywhere; }
  @container player (width < 470px) {
    main.bc-ready #bc-mode { display:none; }
    main.bc-ready #bc-code { width:114px; font-size:16px; }
    main.bc-ready #broadcast #bc-connect { padding-inline:8px; }
  }
  @container player (width < 316px) {
    main.bc-ready:not(.bc-engineer) .bc-heading,
    main.bc-ready #broadcast:has(#bc-audio-option:not([hidden])) .bc-heading { display:none; }
    main.bc-ready #bc-intro label { font-size:12px; }
    main.bc-ready #broadcast #bc-start { padding-inline:8px; }
    main.bc-ready #bc-join { flex:1; }
    main.bc-ready #bc-code { width:100%; min-width:105px; }
  }
  @media (pointer:coarse) {
    #broadcast { --bc-size:38px; }
  }
  /* The entire player and its authorised controls stay together, even on
     phones where only a bare video element can enter native full screen. */
  body:has(main[data-fullscreen]) > :not(main),
  main[data-fullscreen] > :not(#broadcast,#camera-panel),
  main[data-fullscreen] #broadcast > :not(h2,#bc-stage),
  main[data-fullscreen] #broadcast h2 > :not(#bc-cam,#bc-sound,#bc-fullscreen),
  main[data-fullscreen] :is(#bc-sound-label,#bc-sound:disabled,#camera-hint) { display:none !important; }
  main[data-fullscreen] { position:fixed; inset:0; z-index:12; display:block; padding:0;
    background:black; overflow:hidden; overscroll-behavior:none;
    --bar-edge:max(12px,env(safe-area-inset-bottom)); }
  main[data-fullscreen] #broadcast, main[data-fullscreen] #bc-stage {
    position:absolute; inset:0; min-height:0; border:0; border-radius:0; aspect-ratio:auto; background:black; }
  main.bc-engineer.bc-mini[data-fullscreen] #broadcast { height:auto; grid-area:auto; }
  main[data-fullscreen] #broadcast h2 { position:absolute; left:50%; bottom:var(--bar-edge);
    transform:translateX(-50%); z-index:1; padding:4px; gap:4px; border:1px solid var(--outline);
    border-radius:10px; background:var(--panel); box-shadow:0 2px 9px #0006; flex-wrap:nowrap; }
  main[data-fullscreen] #broadcast h2 button { min-width:42px; min-height:40px; margin:0; }
  main[data-fullscreen] #broadcast #bc-fullscreen { background:transparent; border-color:transparent; }
  main[data-fullscreen] #broadcast #bc-fullscreen:hover { border-color:var(--accent); }
  main[data-fullscreen].bc-idle #bc-stage { cursor:none; }
  main[data-fullscreen].bc-idle #broadcast h2:not(:has(:focus-visible)) { opacity:0; pointer-events:none; }
  main[data-fullscreen].bc-controls #camera-panel { position:absolute; z-index:2;
    right:max(8px,env(safe-area-inset-right)); bottom:calc(var(--bar-edge) + 60px);
    width:min(418px,calc(100% - 16px - env(safe-area-inset-left) - env(safe-area-inset-right)));
    max-height:calc(100% - var(--bar-edge) - 70px - env(safe-area-inset-top)); height:auto;
    overflow-y:auto; box-shadow:0 4px 24px #0008; }
"""

BROADCAST_LAUNCHER = r"""
    <button type="button" aria-controls="broadcast"
            id="view-broadcast" hidden>
      <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="4" width="20" height="14" rx="2"/><path d="M8 21h8M10 8l5 3-5 3z"/></svg>
      <span id="bc-label"></span>
    </button>
"""

BROADCAST_PANEL = r"""
  <section id="broadcast" aria-labelledby="bc-label">
    <h2>
      <span class="bc-heading">
        <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="4" width="20" height="16" rx="3"/><path d="m10 9 5 3-5 3z"/></svg>
        <span id="bc-mode"></span>
      </span>
      <span id="bc-quality" hidden></span>
      <button type="button" id="bc-board" aria-pressed="true" hidden></button>
      <button type="button" id="bc-captions-toggle" aria-pressed="false" aria-controls="bc-captions" hidden></button>
      <details class="map-layers" id="bc-caption-menu" hidden>
        <summary id="bc-caption-menu-button">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3 9 5-9 5-9-5zM3 12l9 5 9-5M3 16l9 5 9-5"/></svg>
        </summary>
        <div class="map-layer-list" id="bc-caption-list">
          <label><input type="checkbox" id="bc-caption-ranks" aria-controls="bc-ranks"><span id="bc-caption-ranks-text"></span></label>
          <label><input type="checkbox" id="bc-caption-third" aria-controls="bc-third"><span id="bc-caption-third-text"></span></label>
          <label><input type="checkbox" id="bc-caption-duel" aria-controls="bc-duel"><span id="bc-caption-duel-text"></span></label>
        </div>
      </details>
      <button type="button" id="bc-cam" aria-pressed="false" aria-controls="camera-panel" hidden></button>
      <output id="bc-pair" hidden></output>
      <button type="button" id="bc-share" aria-pressed="false" hidden></button>
      <button type="button" id="bc-sound" aria-pressed="false" hidden>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 9h4l5-4v14l-5-4H3Z"/>
          <path class="bc-waves" d="M16 8q4 4 0 8m3-11q7 7 0 14"/>
          <path class="bc-cross" d="m16 9 6 6m0-6-6 6"/></svg>
        <span id="bc-sound-label"></span>
      </button>
      <button type="button" id="bc-enlarge" aria-controls="broadcast">
        <svg viewBox="0 0 16 16" aria-hidden="true"><path class="bc-expand" d="M2 6V2h4m4 0h4v4m0 4v4h-4m-4 0H2v-4"/><path class="bc-shrink" d="M7 3 2 8l5 5M2 8h12"/></svg>
        <span id="bc-enlarge-label"></span>
      </button>
      <button type="button" id="bc-stop" hidden>
        <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="5" width="14" height="14" rx="2" fill="currentColor"/></svg>
        <span id="bc-stop-label"></span>
      </button>
      <button type="button" id="bc-fullscreen" aria-pressed="false" aria-controls="bc-stage" hidden>
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path class="bc-expand" d="M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6"/>
          <path class="bc-shrink" d="M9 3v6H3m12-6v6h6M3 15h6v6m6 0v-6h6"/>
        </svg>
      </button>
    </h2>
    <div id="bc-stage">
      <div id="bc-fit">
        <div id="bc-case" aria-hidden="true"></div>
        <div id="bc-frame" hidden>
          <video id="bc-live" muted playsinline disablepictureinpicture hidden></video>
          <video id="bc-delay" muted playsinline disablepictureinpicture hidden></video>
          <div id="bc-captions" aria-hidden="true" hidden>
            <div id="bc-ranks"><div id="bc-ranks-head"><span id="bc-ranks-track"></span><span id="bc-ranks-lap"></span></div>
              <div id="bc-ranks-rows"></div></div>
            <div id="bc-third" hidden><b id="bc-third-pos"></b>
              <div id="bc-third-who"><span id="bc-third-name" dir="auto"></span><span id="bc-third-note"></span></div>
              <div id="bc-third-tag" hidden><small id="bc-third-why"></small><b id="bc-third-gap"></b></div></div>
            <div id="bc-duel" hidden></div>
          </div>
        </div>
      </div>
      <div id="bc-intro">
        <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="3" width="20" height="15" rx="2"/><path d="M8 21h8M12 18v3M10 7l5 3.5-5 3.5z"/></svg>
        <div id="bc-tips">
          <span id="bc-summary"></span>
          <small id="bc-code-help" hidden></small>
        </div>
        <label id="bc-audio-option"><input id="bc-audio" type="checkbox" autocomplete="off"
          aria-describedby="bc-audio-hint"><span id="bc-audio-label"></span></label>
        <span id="bc-audio-hint"></span>
        <button type="button" id="bc-start" aria-describedby="bc-summary"></button>
        <form id="bc-join" hidden>
          <input id="bc-code" type="text" inputmode="numeric" pattern="[0-9]{6}" maxlength="6"
                 autocomplete="off" required aria-describedby="bc-summary bc-code-help">
          <button type="submit" id="bc-connect"></button>
        </form>
        <button type="button" id="bc-help" aria-controls="bc-tips" aria-expanded="false">
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/>
            <path d="M9 9a3 3 0 1 1 4.5 2.6C12.5 12.2 12 13 12 14m0 2.5v.1"/></svg>
        </button>
      </div>
    </div>
    <div id="bc-transport" hidden>
      <div class="bc-keys">
        <button type="button" id="bc-back">−10</button>
        <button type="button" id="bc-play">Ⅱ</button>
        <button type="button" id="bc-forward">+10</button>
        <button type="button" id="bc-rate" aria-pressed="false">1×</button>
      </div>
      <input id="bc-range" type="range" min="0" max="0" value="0" step="0.1">
      <div id="bc-times"><output id="bc-clock"></output><button type="button" id="bc-now"></button></div>
    </div>
    <div id="bc-note" role="status"></div>
  </section>
"""

BROADCAST_JS = r"""
// Windows exposes both the visible frame and the wider resize border.
// Match the browser's actual source before scaling any of the four insets.
function gameViewport(width, height, frames) {
  const full = {x:0, y:0, width, height};
  if (!width || !height || !Array.isArray(frames)) return full;
  let best = full, error = 2.5;
  for (const f of frames) {
    if (!f || ![f.width,f.height,f.left,f.top,f.right,f.bottom].every(n => Number.isInteger(n) && n >= 0)
        || !f.width || !f.height || f.left+f.right >= f.width || f.top+f.bottom >= f.height) continue;
    const sx = width / f.width, sy = height / f.height;
    const difference = Math.abs(sx-sy) * Math.min(f.width,f.height);
    if (difference >= error) continue;
    const x = Math.ceil(f.left*sx), y = Math.ceil(f.top*sy);
    const w = width - x - Math.ceil(f.right*sx), h = height - y - Math.ceil(f.bottom*sy);
    if (w <= 0 || h <= 0) continue;
    best = {x,y,width:w,height:h}; error = difference;
  }
  return best;
}

function sharedViewport(width,height,insets) {
  const parts = (insets || "").split(",").map(Number);
  if (parts.length !== 4 || parts.some(n => !Number.isInteger(n) || n < 0 || n > 2500))
    return {x:0,y:0,width,height};
  const [x,y,right,bottom] = parts.map((n,i) => Math.round(n * (i%2 ? height : width) / 10000));
  return {x,y,width:width-x-right,height:height-y-bottom};
}

function fitBroadcastWindow(local = true) {
  const stage = $("bc-fit"), frame = $("bc-frame"), live = $("bc-live"), delay = $("bc-delay");
  let frames = [], requestAt = 0, pending = false, previous = "", size = "", insets = "";
  let picker = false;
  function fit() {
    const vid = live.hidden ? delay : live;
    const w = vid.videoWidth, h = vid.videoHeight;
    if (vid.hidden || !w || !h || !stage.clientWidth || !stage.clientHeight) return;
    const v = picker ? gameViewport(w,h,frames) : sharedViewport(w,h,insets);
    const height = stage.clientHeight;
    const scale = Math.min(stage.clientWidth/v.width, height/v.height);
    const key = [vid.id,w,h,scale,v.x,v.y,v.width,v.height,height].join("/");
    if (previous === key) return;
    previous = key;
    frame.style.width = v.width * scale + "px";
    frame.style.height = v.height * scale + "px";
    // The case of the monitor is drawn around a box of the same size.
    Object.assign($("bc-case").style,{width:frame.style.width,height:frame.style.height});
    vid.style.width = w * scale + "px"; vid.style.height = h * scale + "px";
    vid.style.left = -v.x * scale + "px"; vid.style.top = -v.y * scale + "px";
  }
  function refreshFrame(active,remoteInsets,receiving) {
    frame.hidden = !active;
    if (!active) { previous = size = ""; requestAt = 0; frames = []; return; }
    picker = local && !receiving;
    insets = remoteInsets;
    const currentSize = live.videoWidth + "/" + live.videoHeight;
    if (picker && !pending && (size !== currentSize || performance.now() >= requestAt)) {
      pending = true; size = currentSize;
      // Only a browser-picked window needs metrics. Studio already crops its stream.
      void json("window.json").then(data => {
        if (data?.frames?.length) frames = data.frames;
      }).catch(() => {}).finally(() => {
        pending = false; requestAt = performance.now() + 2500; fit();
      });
    }
    fit();
  }
  refreshFrame.insets = () => {
    const w = live.videoWidth, h = live.videoHeight;
    if (!w || !h) return "0,0,0,0";
    const v = gameViewport(w,h,frames);
    const margins = [v.x/w,v.y/h,(w-v.x-v.width)/w,(h-v.y-v.height)/h];
    return margins.some(x => x > .25) ? "0,0,0,0" : margins.map(n => Math.round(n*10000)).join(",");
  };
  return refreshFrame;
}

function broadcastTime(seconds) {
  const n = Math.floor(Math.max(0, seconds || 0)), pad = x => String(x).padStart(2,"0");
  return (n >= 3600 ? Math.floor(n / 3600) + ":" : "") + pad(Math.floor(n / 60) % 60) + ":" + pad(n % 60);
}

// Only the tab which chose a window keeps a short history. The clock comes
// from the video recorder, never from the laptop's adjustable wall clock.
function timingArchive() {
  let frames = [], head = 0;
  function clear() { frames = []; head = 0; }
  function push(state, time, entries = logEntries) {
    if (time < frames.at(-1)?.time) clear();
    // Public standings contain no private wheel data. Keep the best-lap
    // splits in every session so replaying a slower sector uses exactly
    // the comparison available at the time.
    frames.push({time, state:{...state,pastLog:entries}});
    while (head < frames.length && (frames[head].time < time - 182 || frames.length-head > 1900)) head++;
    if (head > 80) { frames = frames.slice(head); head = 0; }
  }
  // The timing packet normally precedes its event list by one round trip.
  // Attach that list only to matching samples, including ones already recorded.
  function attachLog(revision, entries) {
    for (let i=frames.length-1;i>=head;i--) {
      const state = frames[i].state;
      if (state.event_revision < revision) break;
      if (state.event_revision === revision) state.pastLog = entries;
    }
  }
  function at(time) {
    let lo = head, hi = frames.length;
    while (lo < hi) {
      const mid = (lo + hi) >>> 1;
      if (frames[mid].time <= time) lo = mid + 1;
      else hi = mid;
    }
    // The video can start before its first timing packet. Never look ahead.
    if (lo === head) return null;
    const match = frames[lo-1];
    return time - match.time < .6 ? match.state : null;
  }
  return {push, at, clear, attachLog};
}

let broadcast = null;
// Measure the remote picture actually presented by this browser. Decoded
// dimensions and frame counters are independent of the player's CSS size.
// Under a second between two cars on the same lap is a battle, as in the list of alerts.
const CAPTION_BATTLE_MS = 1000, CAPTION_ROWS = 10, CAPTION_MIN_PX = 560;
// The captions, each of which a browser can do without: the standings, the
// driver on camera and the two of its battle.
const CAPTION_LAYERS = ["ranks","third","duel"];
// What the captions over the picture say for one frame of timing, the one that
// goes with the picture also when it is delayed: the standings, the driver on
// camera and its battle. Nothing without timing, and no driver without a car
// that LFS confirms on camera.
function broadcastCaptions(frame) {
  const s = frame?.session;
  if (!frame?.live || frame.missingTiming || !s || !Array.isArray(frame.rows)) return null;
  // The names go from here as plain text: whoever draws them escapes them or sets them as text.
  const rows = frame.rows.filter(row => Number.isInteger(row.pos) && row.pos > 0).sort((a,b) => a.pos-b.pos);
  if (!rows.length) return null;
  const race = s.mode === "race", at = rows.findIndex(row => row.plid === s.on_air);
  // The gaps of the standings beside the picture, written the same way.
  const behind = row => !race ? lapTime(row.best_ms)
    : row.pos === rows[0].pos ? say("me_leader")
    : gap(row.gap_s,row.gap_ms,row.laps_down) || "—";
  const interval = row => Number.isFinite(row.int_s) ? row.int_s*1000
    : Number.isFinite(row.int_ms) ? row.int_ms : null;
  // Ten lines at most: the first ones, and the car on camera between its
  // neighbours when it runs further back.
  let shown = rows.slice(0,CAPTION_ROWS), split = -1;
  if (at >= CAPTION_ROWS) {
    const from = Math.min(at-1,rows.length-3);
    shown = [...rows.slice(0,CAPTION_ROWS-3),...rows.slice(from,from+3)];
    split = CAPTION_ROWS-3;  // some cars are left out between that line and the one before
  }
  const tower = shown.map((row,i) =>
    ({pos:row.pos,name:row.name,gap:behind(row),on:row.plid === s.on_air,gap_before:i === split}));
  const lap = race && s.laps_total
    ? say("lap_of",{lap:Math.min(s.leader_lap || 1,s.laps_total),total:s.laps_total})
    : say("mode_" + s.mode);
  let third = null, duel = null;
  if (at >= 0) {
    const shown_car = rows[at];
    third = {pos:shown_car.pos,name:shown_car.name,
      note:shown_car.best_ms > 0 ? say("laps_best") + " " + lapTime(shown_car.best_ms) : ""};
    // The car ahead first: who chases is the story. Then who chases the car on camera.
    const chases = (rear,front) => race && rear && front && !rear.pit && !front.pit && !rear.finished
      && !front.finished && rear.laps_down === front.laps_down
      && interval(rear) !== null && interval(rear) >= 0 && interval(rear) < CAPTION_BATTLE_MS;
    const pair = chases(shown_car,rows[at-1]) ? [rows[at-1],shown_car]
      : chases(rows[at+1],shown_car) ? [shown_car,rows[at+1]] : null;
    if (pair) {
      const [front,rear] = pair;
      duel = {why:say("bc_battle",{pos:front.pos}),gap:(interval(rear)/1000).toFixed(1),
        front:{pos:front.pos,name:front.name},rear:{pos:rear.pos,name:rear.name}};
    }
  }
  return {track:s.track || "",lap,tower,third,duel};
}
// Of what the captions say, what this browser chose to show. The driver on
// camera keeps the battle it is in, with or without the caption of the two.
function chosenCaptions(said, layers) {
  if (!said) return null;
  const battle = said.duel && {why:said.duel.why,gap:said.duel.gap};
  return {track:said.track, lap:said.lap,
    tower:layers.ranks ? said.tower : null,
    third:layers.third && said.third ? {...said.third,battle} : null,
    duel:layers.duel ? said.duel : null};
}
function receivedQuality(player, output) {
  let source = null, previous = null, sampled = 0, size = "";
  return function update(enabled, now) {
    const stream = enabled && player.srcObject;
    if (!stream || !player.videoWidth || !player.videoHeight || document.hidden) {
      if (!output.hidden) output.hidden = true;
      source = previous = null;
      return;
    }
    const resolution = player.videoWidth + "×" + player.videoHeight;
    const changed = stream !== source || resolution !== size;
    if (!changed && now - sampled < 2000) return;
    let text = resolution;
    const quality = player.getVideoPlaybackQuality?.();
    const frames = quality ? quality.totalVideoFrames - quality.droppedVideoFrames : NaN;
    if (!changed && now - sampled < 4000 && previous !== null && frames >= previous)
      text += " · " + Math.round(1000 * (frames - previous) / (now - sampled)) + " FPS";
    source = stream;
    size = resolution;
    previous = Number.isFinite(frames) ? frames : null;
    sampled = now;
    if (output.textContent !== text) output.textContent = text;
    if (output.hidden) output.hidden = false;
  };
}

function setupBroadcast() {
  const remote = globalThis.LFS_REMOTE;
  if (remote && !remote.video) {
    $("view-broadcast").hidden = $("broadcast").hidden = true;
    return null;
  }
  const local = !remote && globalThis.isSecureContext && onThisPC();
  const supported = local && !!navigator.mediaDevices?.getDisplayMedia;
  const canPair = !!globalThis.RTCPeerConnection;
  let firstSample = true, away = false, rejoin = false, viewerEndedAt = -Infinity;
  const reopen = $("view-broadcast"), enlarge = $("bc-enlarge");
  const panel = $("broadcast"), intro = $("bc-intro");
  const bar = $("bc-transport"), slider = $("bc-range"), note = $("bc-note");
  const clock = $("bc-clock"), play = $("bc-play"), startVideo = $("bc-start");
  const board = $("bc-board"), cameras = $("bc-cam"), history = $("history");
  const screen = $("bc-fullscreen"), stage = $("bc-stage");
  const withAudio = $("bc-audio"), sound = $("bc-sound"), help = $("bc-help");
  const quality = receivedQuality($("bc-live"), $("bc-quality"));
  const active = () => workspace.dataset.view === "broadcast";
  const canStartHere = () => !away && driver !== null && !active()
    && (!!last?.live || !!(remote?.engineer && last?.session?.waiting_driver));
  const archive = timingArchive();
  const refreshFrame = fitBroadcastWindow(local);
  const share = $("bc-share"), pair = $("bc-pair"), code = $("bc-code"), join = $("bc-join");
  let lan = false, driver = null, lostTimer = 0, paired = false;
  let game = false, checkAt = 0, checking = false, receiving = false;
  let operator = null, post = null, session = null, preview = null, busyUntil = 0;
  let message = "", choosing = false, logStamp = "", controls = false;
  let full = false, drawer = false, idleTimer = 0;
  let returnView = "overview";
  const video = createBroadcastVideo($("bc-live"),$("bc-delay"),code => {
    message = ({
      unsupported:say("bc_unsupported"), cancelled:say("bc_cancelled"), window:say("bc_window"),
      failed:remote ? say("bc_remote_error") : say("bc_failed"), ended:say("bc_ended"), unbuffered:say("bc_unbuffered"),
      expired:say("bc_expired"), silent:say("bc_silent")
    })[code] || "";
    if (!video.state().active) {
      // A local window can close without a peer or a new timing packet.
      archive.clear(); preview = null; logStamp = "";
      peer.stop();
      refresh();
    }
  });
  // What the viewer of the Internet is told for each cause that is known. The way between
  // the two networks, and any other cause, keep the text there was for all of them.
  const REMOTE_FAILURES = {__proto__:null, guest:() => say("bc_remote_guest"),
    route:() => say("bc_remote_host_route"), window:() => say("bc_remote_host_window"),
    nat:() => say("bc_remote_host_nat"), lost:() => say("bc_remote_lost")};
  const remoteFailure = why => (REMOTE_FAILURES[why] ?? (() => say("bc_remote_error")))();
  const peer = createBroadcastPeer(() => {
    const p = peer.state();
    // The host can retire the media before our next timing response arrives.
    if (remote?.engineer && paired && !p.connected) viewerEndedAt = performance.now();
    if (p.role === "viewer" || receiving) {
      receiving = p.role === "viewer";
      if (p.stream) video.receive(p.stream);
      else if (video.state().active) video.stop();
    }
    if (p.error) message = remote ? remoteFailure(p.reason) : paired ? say("bc_pair_ended")
      : p.joinStatus === 403 ? say("bc_code_wrong") : p.joinStatus === 409 ? say("bc_code_busy")
      : p.joinStatus === 429 ? say("bc_code_wait") : say("bc_pair_error");
    paired = p.connected;
    refresh();
  },refreshFrame.insets);
  const replay = () => !driver && !remote && !!last?.session?.replay;
  const remoteTime = () => operator?.replay;
  const canEdit = () => replay() && !!remoteTime() && !!post && Date.now()-lastSeen < LOST_MS;
  const windowed = () => !away && !!last && (remote || local || canPair);
  function describeView() {
    help.hidden = !!remote || away;
    if (away) {
      startVideo.hidden = join.hidden = true;
      return;
    }
    $("bc-label").textContent = driver || remote?.engineer ? say("bc_driver_view") : say("bc_tab");
    if (remote) {
      join.hidden = $("bc-code-help").hidden = true;
      $("bc-audio-option").hidden = $("bc-audio-hint").hidden = true;
      startVideo.hidden = !canPair;
      startVideo.textContent = say("bc_remote_watch");
      $("bc-summary").textContent = canPair ? say("bc_remote_intro") : say("bc_remote_unsupported");
      return;
    }
    const viewer = !local || game || receiving;
    join.hidden = $("bc-code-help").hidden = !viewer || !canPair;
    startVideo.hidden = $("bc-audio-option").hidden = viewer || !supported;
    $("bc-summary").textContent = viewer ? say("bc_join_hint") : !supported ? say("bc_unsupported")
      : driver ? say("bc_driver_intro") : say("bc_intro");
    startVideo.textContent = say("bc_start");
  }
  async function checkHost() {
    if (!local || !canPair || checking || performance.now() < checkAt) return;
    checking = true;
    try {
      const options = await json("video.json");
      lan = !!options.lan;
      game = !!options.game;
      describeView();
    } catch { lan = false; }
    finally { checking = false; checkAt = performance.now() + 1800; }
  }
  function label(button, text) {
    if (button.title !== text) { button.title = text; button.setAttribute("aria-label",text); }
  }
  describeView();
  $("bc-audio-label").textContent = say("bc_audio");
  $("bc-audio-hint").textContent = say("bc_audio_hint") + "\n" + say("bc_audio_background");
  $("bc-connect").textContent = say("bc_connect");
  $("bc-code-help").textContent = say("bc_code_help");
  $("bc-stop-label").textContent = say("bc_stop");
  label($("bc-stop"),say("bc_stop"));
  code.placeholder = say("bc_code");
  label(code,say("bc_code"));
  label(help,say("bc_help"));
  help.onclick = () => {
    if (remote || away || active() || video.state().active) return;
    help.setAttribute("aria-expanded",String(help.getAttribute("aria-expanded") !== "true"));
  };
  help.addEventListener("keydown",event => {
    if (event.key === "Escape") help.setAttribute("aria-expanded","false");
  });
  board.textContent = say("h_board");
  cameras.textContent = say("cam_title");
  $("bc-now").textContent = say("bc_live");
  label($("bc-back"),say("bc_back"));
  label($("bc-forward"),say("bc_forward"));
  label(slider,say("bc_timeline"));
  label($("bc-now"),say("bc_return"));
  label(screen,say("bc_fullscreen"));

  // Keep the video mounted. Fullscreen on a bare <video> would drop the
  // existing permission-checked LFS camera controls.
  function wake() {
    clearTimeout(idleTimer);
    workspace.classList.remove("bc-idle");
    if (full && !drawer) idleTimer = setTimeout(() => workspace.classList.toggle("bc-idle",true),2600);
  }
  const nativeElement = () => document.fullscreenElement || document.webkitFullscreenElement;
  async function nativeScreen(on) {
    try {
      // When the whole Observer already fills the screen, enlarge only the
      // player layout. Going back must leave the page's native grant intact.
      if (on && !nativeElement() && document.fullscreenEnabled !== false) await workspace.requestFullscreen?.();
      // Leaving or losing the stream can race a pending browser request.
      if (!full && nativeElement() === workspace)
        await (document.exitFullscreen || document.webkitExitFullscreen)?.call(document);
    } catch { /* The same layout fills the browser viewport if native mode is unavailable. */ }
  }
  function fullscreen(on) {
    if (full === on) return;
    full = on;
    drawer = false;
    if (full) {
      stopMotion();
      workspace.dataset.fullscreen = "true";
    } else delete workspace.dataset.fullscreen;
    label(screen,full ? say("bc_exit_fullscreen") : say("bc_fullscreen"));
    pressed(screen,full);
    wake();
    void nativeScreen(full);
  }
  function toggleScreen() {
    if ((!active() && !driver) || !video.state().active) return;
    fullscreen(!full);
    refresh();
    screen.focus({preventScroll:true});
  }
  screen.onclick = toggleScreen;
  stage.addEventListener("dblclick",toggleScreen);
  stage.addEventListener("click",() => {
    if (drawer) { drawer = false; wake(); refresh(); }
  });
  function screenChanged() {
    const element = nativeElement();
    if (full && (!element || (element !== workspace && element !== document.documentElement))) {
      fullscreen(false); refresh();
    }
  }
  window.addEventListener("fullscreenchange",screenChanged);
  window.addEventListener("webkitfullscreenchange",screenChanged);
  window.addEventListener("keydown",event => {
    if (!full) return;
    wake();
    if (event.key === "Escape" && event.target?.tagName !== "SELECT") {
      event.preventDefault?.();
      event.stopPropagation();
      toggleScreen();
    }
  },true);
  panel.addEventListener("pointermove",() => { if (full) wake(); });
  panel.addEventListener("pointerdown",() => { if (full) wake(); });

  function clearVideo() {
    fullscreen(false);
    clearTimeout(lostTimer); lostTimer = 0;
    video.stop(); archive.clear(); preview = null; logStamp = "";
    code.value = ""; peer.stop();
    rejoin = false;
    viewerEndedAt = -Infinity;
  }
  function stop() {
    firstSample = false;  // Also cancel a same-tab reload deferred during a handover.
    clearVideo();
  }
  function lost() {
    // Timing and video have independent heartbeats. A delayed timing response
    // must not revoke a working peer or force another one-use code.
    if (lostTimer || peer.state().connected) return;
    if (!video.state().active && !choosing && !peer.state().role) return;
    lostTimer = setTimeout(() => {
      lostTimer = 0;
      if (!peer.state().connected) { clearVideo(); refresh(); }
    },LOST_MS);
  }
  function sample(frame) {
    if (lostTimer) { clearTimeout(lostTimer); lostTimer = 0; }
    const s = frame.session;
    // Public timing during a handover is neither a spectator grant nor a
    // grid wait. A transient waiting/retry frame cannot end the suspension.
    const suspended = s.driver_away === true || (away && (!frame.live || (!!remote?.engineer && !frame.me)));
    const engineer = suspended || !!frame.me || !!remote?.engineer;
    if (driver !== engineer || away !== suspended) {
      away = suspended;
      panel.hidden = away;
      if (away || (driver !== null && driver !== engineer)) {
        const watching = away && !!remote?.engineer && (paired || performance.now()-viewerEndedAt < LOST_MS);
        clearVideo(); message = ""; controls = false;
        rejoin = watching;
        operator = post = null;
        withAudio.checked = false;
        if (away) {
          if (!remote?.engineer) firstSample = false;
          reopen.hidden = sound.hidden = share.hidden = pair.hidden = $("bc-stop").hidden = true;
          pair.textContent = "";
        }
      }
      driver = engineer;
      workspace.classList.toggle("bc-engineer",driver);
      enlarge.hidden = driver;
      if (driver) {
        cameras.hidden = board.hidden = bar.hidden = true;
        controls = drawer = false;
        operator = post = null;
      }
      help.setAttribute("aria-expanded","false");
      describeView();
    }
    if (away) return;
    if (rejoin) {
      rejoin = false;
      void peer.join();
    } else if (firstSample && (frame.live || (remote && s.waiting_driver))) {
      firstSample = false;
      // Studio already gave its one-use code when it opened this page.
      const invited = handover.video;
      handover.video = "";
      if (canPair) void (invited ? peer.join(invited) : peer.resume?.());
    }
    const id = JSON.stringify([s.track,s.epoch,s.mode,!!s.replay]);
    // An MPR can be identified before its first grid. Retire the live
    // recording immediately, but never start one from an empty frame.
    if ((!s.track || !frame.live) && !s.replay) return;
    if (session !== id) {
      archive.clear(); preview = null; logStamp = ""; busyUntil = 0;
      if (local && !driver && !receiving && !choosing && (session !== null || s.replay)
          && video.state().active) video.setBuffer(!s.replay);
      session = id;
    }
    const v = video.state();
    if (!driver && v.buffering && !s.replay)
      archive.push(frame,v.clock,frame.event_revision === logRevision ? logEntries : []);
  }
  // Only a recording pairs each picture with the events known at that moment.
  function needsLog() {
    const v = video.state();
    return !driver && v.active && v.buffering;
  }
  function attachLog(revision, entries) {
    if (!video.state().buffering) return;
    archive.attachLog(revision,entries);
    logStamp = "";
  }
  function pick(frame, state) {
    if (!active()) return frame;
    const v = state ?? video.state();
    if (!v.delayed || replay()) return frame;
    const past = archive.at(v.position);
    if (past) return past;
    // Keep only the circuit and session identity until recorded timing is available.
    const {track,mode,epoch,sectors,split_lines} = frame.session;
    return {missingTiming:true,live:false,me:null,rows:[],fastest:null,flags:{finish:false,yellow:[]},
      session:{track,mode,epoch,sectors,split_lines,cars:0,leader_lap:0,laps_total:null,clock_ms:null}};
  }
  function timing(v=video.state()) {
    const s = last?.session;
    if (replay()) {
      const ms = s.replay_ms ?? remoteTime()?.position_ms;
      const length = s.replay_length_ms ?? remoteTime()?.length_ms;
      return {min:0,max:(length || 0)/1000,now:(ms || 0)/1000, paused:!!s.paused,
        rate:Number(remoteTime()?.speed) || 1,
        ready:canEdit() && !remoteTime().busy && !!length && Number.isFinite(ms) && performance.now() >= busyUntil};
    }
    return {min:v.earliest,max:v.latest,now:v.delayed ? v.position : v.latest,paused:v.paused,
      rate:v.rate,ready:v.buffering && v.latest > v.earliest};
  }
  // LFS slows a multiplayer replay down for everybody watching. During a
  // live session only this browser's recording does, and it falls behind.
  function slower() {
    const t = timing();
    if (!t.ready) return;
    const speed = t.rate > .75 ? .5 : t.rate > .375 ? .25 : 1;
    if (replay()) {
      const token = remoteTime().token;
      busyUntil = performance.now() + 550;
      void post(JSON.stringify({token,speed}), () => canEdit() && token === remoteTime().token);
    } else {
      if (!video.state().delayed) stopMotion();
      video.setRate(speed);
    }
    refresh();
  }
  function change(time, pause, event = null) {
    const t = timing();
    if (!t.ready) return;
    stopMotion();
    if (replay()) {
      const token = remoteTime().token;
      const position_ms = time == null ? null : Math.round(Math.max(0,Math.min(time,t.max))*1000);
      busyUntil = performance.now() + 550;
      const cancel = event && rememberReplaySelection(last);
      const command = event ? {token,...event} : {token,position_ms,paused:pause};
      const sent = post(JSON.stringify(command), () => canEdit() && token === remoteTime().token);
      if (cancel) void Promise.resolve(sent).then(ok => { if (!ok) cancel(); });
    } else {
      const pos = time ?? t.now;
      if (!pause && pos >= t.max && !t.paused) video.goLive();
      else void video.seek(Math.max(t.min,Math.min(t.max,pos)),pause);
    }
    refresh();
  }
  function viewChanged() {
    checkAt = 0;
    preview = null;
    if (!active() && video.state().delayed) video.goLive();
    const parent = active() ? panel : $("map");
    if (history.parentElement !== parent) parent.append(history);
    logStamp = "";
    if (!active()) renderLog();
    refresh();
  }
  function access(data, send) {
    if (data && (driver || (remote && (remote.engineer !== false || !remoteCameraGrant)))) return;
    operator = data; post = remote ? null : send;
    if (!data) { controls = false; preview = null; }
    refresh();
  }
  // The operator roster refreshes less often than timing. Never put the new
  // car's speed next to the previous name during a cut.
  // Captions are a choice of this browser, off until asked for: the picture of
  // LFS is shown as it is. The engineer's picture never carries them.
  const captionsBox = $("bc-captions"), captionsButton = $("bc-captions-toggle");
  const captionMenu = $("bc-caption-menu"), captionMenuButton = $("bc-caption-menu-button");
  let captionsOn = false, captionsDrawn = "";
  try { captionsOn = localStorage.getItem("observer-captions") === "1"; } catch {}
  captionsButton.textContent = say("bc_captions");
  captionsButton.title = say("bc_captions_hint");
  captionsButton.onclick = () => {
    captionsOn = !captionsOn;
    try { localStorage.setItem("observer-captions",captionsOn ? "1" : "0"); } catch {}
    refresh();
  };
  // The button shows or hides them all. The menu beside it says which ones: all
  // of them until this browser unticks one, and ticking changes nothing on the
  // picture while the button is off.
  const captionLayers = {}, keptLayers = recall("observer-caption-layers");
  captionMenuButton.title = say("bc_caption_menu");
  captionMenuButton.setAttribute("aria-label",say("bc_caption_menu"));
  for (const name of CAPTION_LAYERS) {
    const box = $("bc-caption-" + name);
    captionLayers[name] = box.checked = typeof keptLayers?.[name] === "boolean" ? keptLayers[name] : true;
    $("bc-caption-" + name + "-text").textContent = say("bc_caption_" + name);
    box.onchange = () => {
      captionLayers[name] = !!box.checked;
      remember("observer-caption-layers",captionLayers);
      refresh();
    };
  }
  window.addEventListener("pointerdown",event => {
    if (captionMenu.open && !captionMenu.contains(event.target)) captionMenu.open = false;
  });
  captionMenu.onkeydown = event => {
    if (event.key !== "Escape" || !captionMenu.open) return;
    captionMenu.open = false;
    captionMenuButton.focus();
  };
  function showCaptions(v,picture) {
    const offered = !driver && v.active;
    updateHidden(captionsButton,!offered);
    updateHidden(captionMenu,!offered);
    pressed(captionsButton,captionsOn);
    const width = $("bc-frame").clientWidth;
    const say_ = offered && captionsOn && width >= CAPTION_MIN_PX
      ? chosenCaptions(broadcastCaptions(picture),captionLayers) : null;
    updateHidden(captionsBox,!say_);
    if (!say_) { captionsDrawn = ""; return; }
    const size = (width/100).toFixed(2) + "px";
    if (captionsBox.style.fontSize !== size) captionsBox.style.fontSize = size;
    const drawn = JSON.stringify(say_);
    if (drawn === captionsDrawn) return;
    captionsDrawn = drawn;
    const tower = say_.tower, third = say_.third, duel = say_.duel;
    updateHidden($("bc-ranks"),!tower);
    if (tower) {
      updateText($("bc-ranks-track"),say_.track);
      updateText($("bc-ranks-lap"),say_.lap);
      $("bc-ranks-rows").innerHTML = tower.map(line =>
        `<div class="bc-row${line.on ? " on" : ""}${line.gap_before ? " gap" : ""}"><b>${Number(line.pos)}</b>`
        + `<span dir="auto">${esc(line.name)}</span><em>${esc(line.gap)}</em></div>`).join("");
    }
    updateHidden($("bc-third"),!third);
    if (third) {
      updateText($("bc-third-pos"),String(third.pos));
      updateText($("bc-third-name"),third.name);
      updateText($("bc-third-note"),third.note);
      updateHidden($("bc-third-tag"),!third.battle);
      if (third.battle) {
        updateText($("bc-third-why"),third.battle.why);
        updateText($("bc-third-gap"),third.battle.gap + " s");
      }
    }
    updateHidden($("bc-duel"),!duel);
    if (duel) $("bc-duel").innerHTML =
      `<div><small>P${Number(duel.front.pos)}</small><span dir="auto">${esc(duel.front.name)}</span></div>`
      + `<b>${esc(duel.gap)}</b>`
      + `<div><small>P${Number(duel.rear.pos)}</small><span dir="auto">${esc(duel.rear.name)}</span></div>`;
  }
  function showSpeed(v,picture) {
    if (!(full ? drawer : controls) || v.delayed || !operator) return;
    const d = operator.director, target = picture.session.on_air;
    const car = picture.live && Date.now()-lastSeen < LOST_MS && Number.isInteger(target)
      ? picture.rows.find(row => row.plid === target) : null;
    const changing = d?.pending || (car && d?.target !== car.plid);
    updateText($("camera-kmh"),changing ? "…" :
      Number.isFinite(car?.speed_kmh) ? String(Math.round(car.speed_kmh)) : "—");
  }
  function refresh() {
    const v = video.state();
    quality((active() || (driver && workspace.dataset.view === "driver")) && v.active && !full,
      performance.now());
    screen.hidden = !(active() || driver) || !v.active;
    if (screen.hidden) fullscreen(false);
    if (!away && (active() || canStartHere()) && !v.active && !choosing && !receiving) void checkHost();
    const available = !!windowed();
    if ((driver || !available) && active()) { setView(driver && last?.me ? "driver" : "overview"); return; }
    // General already holds the picture where the browser can show one.
    reopen.hidden = !!driver || !available || active() || canPair || supported;
    reopen.classList.toggle("active",v.active);
    if (!driver) {
      const caption = active() ? say("bc_collapse") : say("bc_enlarge");
      if ($("bc-enlarge-label").textContent !== caption) {
        $("bc-enlarge-label").textContent = caption;
        enlarge.setAttribute("aria-expanded",String(active()));
      }
    }
    // A replay brings its transport into the floating camera panel.
    const onCamera = !driver && !active() && !!workspace.dataset.director && replay() && operator;
    const ready = canStartHere() && available && !v.active && (!startVideo.hidden || !join.hidden);
    const compact = ready || (!active() && available && v.active);
    workspace.classList.toggle("bc-mini",compact);
    workspace.classList.toggle("bc-ready",ready);
    const mount = onCamera ? $("camera-panel") : panel;
    if (bar.parentElement !== mount) mount.insertBefore(bar, onCamera ? mount.querySelector(".camera-body") : note);
    const picture = pick(last,v);
    if (active() || compact) {
      const p = peer.state(), hosting = p.role === "host";
      intro.hidden = v.active;
      $("bc-stop").hidden = !v.active && !p.role;
      share.hidden = !v.active || !local || !canPair || !lan || receiving;
      pair.hidden = !hosting;
      const status = hosting ? p.code || (p.connected ? say("bc_connected") : say("bc_connecting")) : "";
      if (pair.textContent !== status) pair.textContent = status;
      const action = hosting ? say("bc_unshare") : v.audio ? say("bc_share_audio") : say("bc_share");
      if (share.textContent !== action) share.textContent = action;
      pressed(share,hosting);
      code.disabled = $("bc-connect").disabled = !!p.role;
      if (remote) startVideo.disabled = !!p.role;
      updateHidden(sound,!v.active);
      updateDisabled(sound,!v.audio);
      pressed(sound,v.audio && !v.muted);
      label(sound,v.audioInterrupted ? say("bc_audio_retry")
        : !v.audio ? (remote ? say("bc_remote_audio_off") : say("bc_audio_off"))
        : v.muted ? say("bc_unmute") : say("bc_mute"));
      updateText($("bc-sound-label"),v.audioInterrupted ? say("bc_audio_interrupted")
        : !v.audio ? say("bc_no_audio") : v.muted ? say("bc_muted") : say("bc_audible"));
      showSpeed(v,picture);
      refreshFrame(v.active,p.insets,receiving);
      showCaptions(v,picture);
      // The picture can be an MPR even for a guest without replay transport.
      updateText($("bc-mode"),driver || ready ? $("bc-label").textContent
        : last?.session?.replay ? say("replay") : v.delayed ? say("bc_delay")
        : compact ? say("bc_live") : $("bc-label").textContent);
      const msg = message || (p.role === "viewer" && !p.connected ? say("bc_connecting")
        : p.code ? say("bc_pair_hint") : v.delayed ? say("bc_delay_hint")
        : active() && local && replay() && !operator ? say("cam_locked_here") : "");
      if (note.textContent !== msg) note.textContent = msg;
    }
    if (!active() && !onCamera) { workspace.classList.remove("bc-controls"); return; }
    const t = timing(v), selected = preview?.time ?? t.now;
    const show = !driver && !!operator && !v.delayed && (!full || operator.director?.allowed === true);
    if (!show && drawer) { drawer = false; wake(); }
    const showControls = full ? drawer : controls;
    workspace.classList.toggle("bc-controls",active() && showControls && show);
    board.hidden = cameras.hidden = !show;
    pressed(board,!showControls); pressed(cameras,showControls);
    bar.hidden = driver || !(replay() ? !!operator : v.buffering);
    if (!preview) {
      slider.min = String(t.min); slider.max = String(t.max); slider.value = String(t.now);
    }
    const text = replay() ? broadcastTime(selected) + " / " + broadcastTime(t.max)
      : !v.delayed && !preview ? "" : "−" + broadcastTime(Math.max(0,v.clock-selected));
    if (clock.textContent !== text) {
      clock.textContent = text;
      slider.setAttribute("aria-valuetext",text);
    }
    updateDisabled(slider,!t.ready);
    updateDisabled(play,!t.ready);
    updateDisabled($("bc-forward"),!t.ready || selected >= t.max);
    updateDisabled($("bc-back"),!t.ready || selected <= t.min);
    updateText(play,t.paused ? "▶" : "Ⅱ");
    label(play,t.paused ? say("bc_resume") : say("bc_pause"));
    // LFS can also run a replay at a speed that this button does not offer.
    const pace = $("bc-rate"), speed = ({.5:"½",.25:"¼"}[t.rate] ?? String(+t.rate.toFixed(2))) + "×";
    updateText(pace,speed);
    label(pace,say("bc_slow") + " · " + speed);
    pressed(pace,t.rate < 1);
    updateDisabled(pace,!t.ready);
    updateHidden($("bc-now"),replay());
    updateDisabled($("bc-now"),!v.delayed);
    if (active()) {
      const key = [logRevision, !!t.ready, v.buffering, Math.floor(t.min), v.delayed, picture?.event_revision].join("/");
      if (key !== logStamp) { logStamp = key; renderLog(); }
    }
  }

  function cue(entry) {
    if (!active() || !Number.isFinite(entry.at_ms)) return "";
    const v = video.state(), s = last?.session;
    if (!replay() && (!v.buffering || !Number.isFinite(s?.clock_ms))) return "";
    const eventTime = replay() ? entry.at_ms / 1000 : v.clock - (s.clock_ms-entry.at_ms)/1000;
    const t = timing(v);
    if (!t.ready || eventTime < t.min || eventTime > t.max + 1) return "";
    // A buffered live stream has only one recorded angle. An MPR can
    // reconstruct the scene and identify the car after a fresh roster.
    const target = replay() && Number.isSafeInteger(entry.at_ms) &&
      Number.isInteger(entry.plid) && entry.plid > 0 && entry.plid < 255
      ? 'data-event-ms="' + entry.at_ms + '" data-event-plid="' + entry.plid + '"'
      : 'data-time="' + Math.max(t.min,eventTime-5).toFixed(3) + '"';
    const name = say("bc_jump",{driver:entry.name});
    return '<button class="bc-cue" type="button" ' + target +
      ' title="' + esc(name) + '" aria-label="' + esc(name) + '">↶ ' + broadcastTime(eventTime) + '</button>';
  }
  history.addEventListener("click", e => {
    const button = e.target.closest("button.bc-cue");
    if (!button || !active()) return;
    const {eventMs,eventPlid,time} = button.dataset;
    if (eventMs != null) {
      if (replay()) change(null,false,{event_ms:Number(eventMs),event_plid:Number(eventPlid)});
    } else if (time != null) change(Number(time),false);
  });
  startVideo.addEventListener("click", async () => {
    if ((!active() && !canStartHere()) || video.state().active) return;
    if (remote) {
      if (!windowed() || !canPair || peer.state().role) return;
      message = "";
      await peer.join();
      return;
    }
    if (choosing || game || receiving || !windowed() || !supported) return;
    choosing = startVideo.disabled = true; message = "";
    try {
      const mpr = replay(), engineer = !!last.me;
      if (await video.start(!mpr && !engineer,withAudio.checked,engineer)) {
        withAudio.checked = false;
        if (!windowed() || engineer !== !!last.me) clearVideo();
        else {
          if (!engineer && mpr !== replay()) video.setBuffer(!replay());
          checkAt = 0; void checkHost();
        }
      }
    } finally { choosing = startVideo.disabled = false; refresh(); }
  });
  $("bc-stop").onclick = () => { stop(); message = ""; refresh(); draw(); };
  share.onclick = () => {
    if (!local || receiving || !lan || !video.state().active) return;
    message = "";
    if (peer.state().role) peer.stop();
    else void peer.publish($("bc-live").srcObject);
  };
  join.onsubmit = e => {
    e.preventDefault();
    if (away || remote || (local && !game) || !canPair || peer.state().role || !/^[0-9]{6}$/.test(code.value)) return;
    message = "";
    void peer.join(code.value);
    code.value = "";
  };
  sound.onclick = () => { video.setMuted(!video.state().muted); refresh(); };
  // Keep the player mounted and restore the originating timing view.
  enlarge.onclick = reopen.onclick = () => {
    if (driver || !windowed()) return;
    if (active()) {
      setView(returnView);
    } else {
      returnView = workspace.dataset.view;
      // The camera controls in use move beside the picture and stay on show.
      if (workspace.dataset.director === "open") controls = true;
      setView("broadcast");
    }
    (reopen.hidden ? enlarge : reopen).focus?.({preventScroll:true});
  };
  function revealPanel(id) {
    if (!full && window.matchMedia?.("(max-width: 1000px)").matches)
      $(id).scrollIntoView({block:"nearest"});
  }
  board.onclick = () => { controls = false; refresh(); draw(); revealPanel("board"); };
  cameras.onclick = () => {
    if (driver) return;
    if (full) { drawer = !drawer; wake(); }
    else controls = true;
    refresh();
    revealPanel("camera-panel");
  };
  $("bc-back").onclick = () => { const t=timing(); change(t.now-10,t.paused); };
  $("bc-forward").onclick = () => { const t=timing(); change(t.now+10,t.paused); };
  play.onclick = () => change(null,!timing().paused);
  $("bc-rate").onclick = slower;
  $("bc-now").onclick = () => { video.goLive(); stopMotion(); refresh(); draw(); };
  slider.addEventListener("input", () => {
    preview = {time:Number(slider.value),token:remoteTime()?.token,session}; refresh();
  });
  slider.addEventListener("change", () => {
    const p = preview; preview = null;
    if (p && p.token === remoteTime()?.token && p.session === session) change(p.time,timing().paused);
    else refresh();
  });
  slider.addEventListener("pointercancel", () => { preview=null; refresh(); });
  // The receiving peer owns its departure and stops playback via onChange.
  // Window listeners can run in registration order even with capture:true.
  window.addEventListener("pagehide",() => { if (!receiving) clearVideo(); });
  return {sample, pick, viewChanged, access, refresh, cue, lost, stop, needsLog, attachLog,
    entries:() => {
      if (!active()) return logEntries;
      const v = video.state();
      return v.delayed ? (pick(last,v)?.pastLog || []) : logEntries;
    },
    delayed:() => active() && video.state().delayed,
    // The cars on the map keep the pace of the recorded picture.
    pace:() => active() ? video.state().rate : 1};
}
"""
