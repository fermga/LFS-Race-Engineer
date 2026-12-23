"""Live driver view, spectator broadcast and synchronised timing controls."""

BROADCAST_STYLE = r"""
  main:not([data-view=broadcast],.bc-mini) #broadcast { display: none; }
  main[data-view=broadcast] { grid-template-columns: minmax(0,1.9fr) minmax(366px,1fr);
    grid-template-rows: minmax(210px,42fr) minmax(235px,58fr); }
  main[data-view=broadcast] :is(#driver,#detail) { display:none; }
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
  main[data-view=broadcast] #map { grid-area:1 / 2; }
  main[data-view=broadcast] #map h2 { padding:7px 10px; }
  main[data-view=broadcast] .legend { padding:5px 9px; font-size:11px; }
  #broadcast { grid-area:1 / 1 / -1 / 2; }
  #broadcast h2 { padding:7px 11px; gap:6px; flex-wrap:wrap; }
  #bc-mode { margin-right:auto; display:flex; align-items:center; gap:7px; color:var(--me); }
  #bc-quality { color:var(--dim); font:500 12px var(--figures); white-space:nowrap; }
  main.bc-mini:not([data-view=driver]) #bc-quality, main[data-fullscreen] #bc-quality { display:none; }
  #view-broadcast { display:inline-flex; align-items:center; gap:5px; cursor:pointer;
    color:var(--me); font:600 13px var(--font); padding:5px 8px; border:1px solid #425367;
    border-radius:5px; background:#202b39; }
  #view-broadcast:enabled:hover { border-color:var(--accent); }
  #view-broadcast.active svg { color:var(--good); }
  #broadcast button, #bc-transport button { border:1px solid #425367; background:#202b39;
    color:var(--text); font:600 13px var(--font); padding:6px 10px; border-radius:5px;
    min-height:32px; cursor:pointer; }
  #broadcast button:enabled:hover, #bc-transport button:enabled:hover { border-color:var(--accent); }
  #broadcast button[aria-pressed=true], #broadcast #bc-start { color:#b8ebff; background:#193b55;
    border-color:#4ca6d4; }
  #broadcast button:disabled, #bc-transport button:disabled { opacity:.45; cursor:default; }
  #broadcast #bc-sound { padding:4px 7px; display:inline-flex; align-items:center; justify-content:center; }
  #bc-sound svg { height:17px; width:17px; }
  #bc-sound[aria-pressed=true] .bc-cross, #bc-sound[aria-pressed=false] .bc-waves { display:none; }
  #bc-sound[aria-pressed=false] svg { color:var(--dim); }
  #bc-sound-label { margin-left:5px; font-size:12px; }
  #broadcast #bc-sound:disabled { opacity:1; color:var(--dim); border-color:var(--line); }
  main.bc-mini #bc-sound:enabled span { display:none; }
  @media (max-width:510px) {
    #broadcast h2:has(#bc-sound:not([hidden])) #bc-mode { display:none; }
    #broadcast #bc-sound { margin-left:auto; }
    #broadcast #bc-stop { padding-inline:6px; }
  }
  #bc-stage { flex:1; position:relative; min-height:145px; background:#090e13; overflow:hidden;
    --caption-height:clamp(24px,3.55vh,40px); }
  main.bc-mini:not([data-fullscreen]) #bc-stage { --caption-height:23px; }
  /* Use a separate line inside the player, never a layer over LFS pixels.
     The video fitter uses the remaining box, including in full screen. */
  #bc-on-air { position:absolute; inset:0 0 auto; height:var(--caption-height); margin-inline:auto; max-width:100%;
    box-sizing:border-box; display:flex; align-items:center; justify-content:center;
    gap:.55em; padding:0 .6em; background:#111c28; color:#f3f7fa;
    font:700 clamp(12px,calc(var(--caption-height)*.56),22px)/1.15 var(--font); }
  #bc-on-air[data-look=vintage] { background:#211a16; color:#fff5da; font-family:Georgia,serif; font-style:italic; }
  #bc-on-air[data-look=nineties] { background:#101315; color:#fff; font-style:italic; }
  #bc-on-air svg { flex:none; width:1.12em; height:1.12em; fill:var(--me); }
  #bc-on-air[data-look=nineties] svg { fill:#ffcf24; }
  #bc-on-air[data-look=vintage] svg { fill:#e8c588; }
  #bc-on-air-name { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  #bc-on-air:has(#bc-on-air-name:empty) { visibility:hidden; }
  #bc-on-air:not([hidden]) + #bc-fit { margin-top:calc(var(--caption-height) + 1px); }
  #bc-fit { position:absolute; inset:0; pointer-events:none; }
  #bc-frame { position:absolute; inset:0; margin:auto; overflow:hidden; container:picture / size; }
  #bc-frame video { width:100%; height:100%; position:absolute; left:0; top:0; object-fit:fill; }
  #bc-layers { position:relative; font:600 13px var(--font); text-transform:none; letter-spacing:0; }
  #bc-layers summary { border:1px solid #425367; background:#202b39; padding:6px 10px;
    border-radius:5px; cursor:pointer; min-height:32px; }
  #bc-layers[open] summary { border-color:var(--me); color:var(--me); }
  #bc-layers div { z-index:2; position:absolute; right:0; top:calc(100% + 5px); min-width:234px;
    max-height:min(56vh,420px); overflow:auto;
    padding:5px; background:#18232e; border:1px solid #425367; border-radius:6px; box-shadow:0 6px 18px #0007; }
  #bc-layers label { display:flex; gap:7px; padding:6px; align-items:center; cursor:pointer; white-space:nowrap; }
  #bc-layers input, #bc-mini-toggle { accent-color:var(--accent); }
  #bc-mini-option { display:flex; align-items:center; gap:4px; padding:4px 6px; cursor:pointer;
    font:600 12px var(--font); text-transform:none; letter-spacing:0; color:var(--text); }
  #bc-layers .bc-group { display:block; font-size:11px; text-transform:uppercase;
    letter-spacing:.06em; padding:6px; color:var(--me); }
  #bc-layers label:has(:disabled) { color:var(--dim); cursor:default; }
  #bc-layers label:hover { background:#233647; }
  #bc-layers small { display:block; font-size:11px; }
  #bc-layers label:has(select), #bc-auto-label { border-top:1px solid #394858; margin-top:3px; }
  #bc-layers select { font:600 13px var(--font); background:#10161e; color:var(--text); border:1px solid #526781;
    padding:4px 7px; border-radius:4px; cursor:pointer; margin-left:auto; }
  /* Keep the native mirror and timing above the graphics. F9/F10 sit in
     both lower corners or beside the rev counter in chase view. */
  #bc-graphics { position:absolute; inset:13% 2% 33%; pointer-events:none; display:flex;
    flex-direction:column; align-items:flex-start; justify-content:space-between; }
  #bc-session-strap { --bc-surface:#0c141eea; --bc-accent:var(--me); --bc-ink:#111923;
    background:var(--bc-surface); color:#f0f3f9; border-radius:.3em; overflow:hidden;
    width:min(33em,39cqw); font:620 clamp(10px,1.16cqw,20px)/1.32 var(--figures);
    font-variant-numeric:tabular-nums; box-shadow:0 2px 6px #0005; }
  #bc-session-strap:empty, .bc-graphic:empty { display:none; }
  #bc-session-strap .bc-title { display:flex; align-items:center; background:#fff1;
    gap:.55em; font-weight:700; padding-right:.5em; white-space:nowrap; }
  #bc-session-strap .bc-title strong { padding:.28em .55em; background:var(--bc-accent); color:var(--bc-ink); }
  #bc-session-strap .bc-title span { margin-left:auto; }
  .bc-mode-name { font-style:inherit; }
  .bc-line { display:grid; grid-template-columns:1.75em minmax(0,1fr) 2.6em 5.2em 4.1em 4.1em 3.1em;
    gap:.36em; align-items:center; padding:.13em .38em; white-space:nowrap; text-align:right;
    border-top:1px solid #879db22b; }
  .bc-line.timed { grid-template-columns:1.75em minmax(0,1fr) 5.2em 4.1em 4.1em 3.1em; }
  .bc-line .bc-name { display:flex; align-items:center; gap:.3em; min-width:0; text-align:left; }
  .bc-name b { font:600 1em var(--font); overflow:hidden; text-overflow:ellipsis; }
  .bc-name .penalty, .bc-name .notice { padding:0 .15em; font-size:.88em; margin:0; }
  .bc-name .notice svg { width:.95em; height:.95em; }
  .bc-line .bc-rank { text-align:center; font-weight:750; }
  .bc-line .timing-place { min-width:1.4em; }
  .bc-line .bc-pit { color:#b5c5d3; }
  .bc-line .bc-pit.inside { color:#ffcb86; }
  .bc-line .fastest { color:var(--purple); }
  .bc-line .pb, .bc-line .good { color:var(--good); }
  .bc-line .bad { color:var(--bad); }
  .bc-line.bc-columns { color:#c0ccda; font-weight:550; }
  .bc-columns span { font-size:.82em; overflow:hidden; text-overflow:ellipsis; }
  .bc-line.on-air { background:#7acaed29; box-shadow:inset .2em 0 var(--bc-accent); }
  [data-look=vintage] #bc-session-strap { --bc-surface:#211a16ef; --bc-accent:#842d25; --bc-ink:#fff5da;
    border-block:1px solid #f9dfa1; border-radius:0; font-family:Georgia,serif; font-style:italic; }
  [data-look=nineties] #bc-session-strap { --bc-surface:#101315ef; --bc-accent:#ffcf24;
    border-left:.25em solid #ffcf24; font-family:Arial,sans-serif; font-weight:750; font-style:italic; border-radius:0; }
  [data-look]:not([data-look=modern]) .bc-name b { font-family:inherit; }
  #bc-event-strap { margin-top:auto; flex:none; display:flex; align-items:center; background:#0b141fee;
    font:600 clamp(10px,1.24cqw,20px)/1.25 var(--font); border-left:.26em solid var(--purple);
    max-width:76%; overflow:hidden; border-radius:.25em; color:white; box-shadow:0 2px 6px #0005; }
  #bc-event-strap:empty { display:none; }
  #bc-event-strap > * { padding:.28em .55em; white-space:nowrap; }
  #bc-event-strap b { overflow:hidden; text-overflow:ellipsis; }
  #bc-event-strap > strong { background:var(--me); color:#101821; }
  #bc-event-strap > span { border-left:1px solid #52616e; }
  #bc-event-strap[data-kind=fastest] strong { background:var(--purple); color:#151120; }
  #bc-event-strap[data-kind=fastest] span { font-family:var(--figures); font-weight:700; }
  #bc-event-strap[data-kind=leader] { border-color:var(--me); }
  #bc-event-strap[data-kind=incident] { border-color:#ff8c9c; }
  #bc-event-strap[data-kind=penalty] { border-color:#ffb75c; }
  #bc-event-strap[data-kind=pit] { border-color:#6ecbff; }
  #bc-event-strap[data-kind=battle] { border-color:#ffd665; }
  #bc-event-strap[data-kind=battle] > strong { background:#ffd665; color:#101821; }
  /* Colour grading belongs to the video alone. Timing, driver colours and
     text stay sharp and the recorder always receives the original stream. */
  #bc-frame[data-look=vintage] { --grade:contrast(.94) sepia(.24) saturate(.88) brightness(.98); }
  #bc-frame[data-look=nineties] { --grade:contrast(1.045) saturate(1.15); }
  #bc-frame[data-tint=on] video { filter:var(--grade,none); }
  [data-look=vintage] .bc-graphic { background:#211a16ed; border-radius:0; color:#fff5da;
    border-block:2px solid #f9dfa1; font-family:Georgia,serif; font-style:italic; letter-spacing:.02em; }
  [data-look=vintage] .bc-graphic > strong { color:#fff6da; background:#842d25; }
  [data-look=vintage] .bc-graphic > span { border-color:#a48c63; }
  [data-look=vintage] .bc-graphic::after { content:""; flex:none; width:1.04em; align-self:stretch;
    background:conic-gradient(#2c211c 25%,#fff0c8 0 50%,#2c211c 0 75%,#fff0c8 0) 0 0 / 1.04em 1.04em; }
  [data-look=nineties] .bc-graphic { background:#101315f5; color:white; border-radius:0;
    font:italic 800 clamp(11px,1.9cqw,26px) Arial,sans-serif; box-shadow:.15em .15em 0 #1119; }
  [data-look=nineties] .bc-graphic > strong { background:#ffcf24; color:#0c1012; }
  [data-look=nineties] .bc-graphic > span { border-left:2px solid #ffcf24; }
  [data-look=nineties] .bc-graphic::before { content:""; flex:none; align-self:stretch; width:.84em;
    background:repeating-linear-gradient(-55deg,#ffcf24 0 .23em,#15191d .23em .48em); }
  /* The bezel takes its space outside the picture. Never stretch a wide
     feed to 4:3, distort the glass or run a second per-frame render loop. */
  #bc-fit[data-screen=vintage] { inset:16px; }
  #bc-fit[data-screen=nineties] { inset:11px; }
  /* Round the bezel at the top only. LFS draws the throttle right up
     to the final pixel in the lower right corner. */
  [data-screen=vintage] #bc-frame { border-radius:2.6% 2.6% 0 0 / 4% 4% 0 0;
    box-shadow:0 0 0 4px #211d18,0 0 0 6px #b6a075,0 0 0 8px #513c28,0 0 0 13px #735336,0 0 0 15px #352a20; }
  [data-screen=nineties] #bc-frame { border-radius:1.6% 1.6% 0 0 / 2.4% 2.4% 0 0;
    box-shadow:0 0 0 3px #090a0d,0 0 0 4px #555963,0 0 0 9px #30333b,0 0 0 10px #111419; }
  [data-screen=vintage] #bc-frame::after, [data-screen=nineties] #bc-frame::after {
    content:""; position:absolute; inset:0; pointer-events:none; border-radius:inherit; }
  [data-screen=vintage] #bc-frame::after {
    background:radial-gradient(ellipse at 34% -22%,#fff5dc33,transparent 58%);
    box-shadow:inset 0 0 3.2cqw #1f120d66,inset 0 .4cqw 1cqw #160f0b44; }
  [data-screen=nineties] #bc-frame::after {
    box-shadow:inset 0 0 1.4cqw #07132280;
    background:repeating-linear-gradient(transparent 0 2px,#0b122411 2px 3px); }
  main.bc-mini [data-screen=nineties] #bc-frame::after { background:none; }
  /* Drop columns from the outside in as the embedded picture shrinks.
     The time and record always remain visible. */
  @container picture (width < 850px) {
    #bc-session-strap { width:min(25em,42cqw); }
    .bc-line .bc-lap, .bc-line .bc-interval, .bc-line .bc-pit { display:none; }
    .bc-line, .bc-line.timed { grid-template-columns:1.65em minmax(0,1fr) 5.1em 4em; }
    #bc-event-strap { max-width:88%; }
  }
  @container picture (width < 520px) {
    #bc-session-strap { width:min(19em,48cqw); font-size:clamp(9px,2.4cqw,11px); }
    .bc-line .bc-gap, .bc-line.bc-columns, #bc-session-strap .bc-mode-name { display:none; }
    .bc-line, .bc-line.timed { grid-template-columns:1.6em minmax(0,1fr) 5em; gap:.18em; }
    #bc-event-strap { max-width:100%; }
    #bc-event-strap > * { padding:.24em .36em; }
    #bc-event-strap:not([data-kind=battle],[data-kind=fastest]) > span { white-space:normal; }
  }
  @container picture (height < 212px) {
    #bc-session-strap { font-size:9px; line-height:1.1; }
    .bc-line.bc-columns { display:none; }
    #bc-event-strap { font-size:9px; }
  }
  @container picture (width < 280px) {
    #bc-session-strap { width:58cqw; }
    #bc-event-strap::before, #bc-event-strap::after { display:none; }
  }
  #bc-intro { height:100%; display:flex; align-items:center; flex-direction:column;
    justify-content:safe center; overflow:auto; gap:10px; color:var(--dim); text-align:center; padding:10px 18px;
    background:radial-gradient(ellipse at center,#182736,#0c131a 72%); }
  #bc-intro svg { width:42px; height:42px; color:#71caf8; }
  #bc-summary { max-width:42ch; font-size:14px; }
  #bc-intro label { display:flex; gap:6px; align-items:center; font-weight:600; color:var(--text); cursor:pointer; }
  #bc-audio { accent-color:var(--accent); }
  #bc-audio-hint { max-width:52ch; font-size:13px; color:#ffe19b; }
  #bc-intro:not(:has(#bc-audio:checked)) #bc-audio-hint { display:none; }
  #bc-stage:has(#bc-intro:not([hidden])) { min-height:235px; }
  #bc-intro:has(#bc-audio:checked) svg { display:none; }
  #broadcast #bc-start { padding:9px 18px; font-size:15px; }
  #bc-join { display:flex; align-items:center; gap:8px; }
  #bc-intro:has(#bc-join:not([hidden])) svg { display:none; }
  #bc-code-help { color:var(--dim); max-width:42ch; font-size:12px; }
  #bc-code { width:9ch; font:600 19px var(--figures); letter-spacing:.12em;
    background:#101923; color:var(--text); border:1px solid #536a83; padding:6px 9px;
    border-radius:5px; text-align:center; }
  #bc-pair { font:600 15px var(--figures); color:var(--good); letter-spacing:.08em; }
  #broadcast #bc-share[aria-pressed=true] { border-color:#4e9473; color:var(--good); background:#183829; }
  #broadcast #bc-stop { border-color:#8c4c58; color:#ffc7c8; }
  #bc-transport { flex:none; display:grid; grid-template-columns:auto minmax(60px,1fr) auto;
    align-items:center; gap:6px 11px; padding:9px 12px; background:#18222c; border-top:1px solid var(--line); }
  #bc-transport .bc-keys { display:flex; gap:5px; }
  #bc-transport button { min-width:39px; font:650 14px var(--figures); }
  #bc-range { width:100%; accent-color:var(--accent); cursor:pointer; margin:0; min-height:24px; }
  #bc-range:disabled { cursor:default; }
  #bc-times { display:flex; gap:10px; align-items:center; white-space:nowrap; }
  #bc-clock { font:600 14px var(--figures); color:var(--me); }
  #bc-transport #bc-now { color:var(--good); border-color:#477a59; font:700 12px var(--font);
    text-transform:uppercase; }
  #bc-transport #bc-now:disabled { opacity:1; background:#19372a; border-color:transparent; }
  #bc-transport #bc-now:enabled { color:white; background:#8d2a3e; border-color:#dd667d; }
  #bc-note { flex:none; color:var(--dim); font-size:13px; padding:6px 12px; }
  #bc-note:empty { display:none; }
  #broadcast #history { min-height:78px; height:clamp(115px,21vh,235px); display:flex; flex-direction:column; }
  #broadcast #session-log { flex:1; min-height:0; max-height:none; height:auto; }
  #broadcast #session-log li:has(.bc-cue) { grid-template-columns:64px minmax(0,1fr) auto;
    align-items:center; }
  #broadcast #session-log .bc-cue { color:var(--me); padding:2px 8px; min-height:26px;
    font:600 12px var(--figures); }
  /* The same stage stays mounted. Only its grid cell changes across workspaces. */
  #bc-enlarge[aria-expanded=true] .bc-expand, #bc-enlarge[aria-expanded=false] .bc-shrink,
  main.bc-mini #broadcast :is(#bc-layers,#bc-mini-option,#bc-board,#bc-cam,#bc-transport),
  main.bc-mini:not(.bc-engineer) #broadcast :is(#bc-share,#bc-pair),
  main.bc-mini:not(.bc-ready,.bc-engineer) #bc-note { display:none; }
  main.bc-mini #broadcast h2 { gap:5px; padding:4px 8px; flex-wrap:nowrap; }
  main.bc-mini #broadcast button { padding:3px 7px; min-height:27px; font-size:12px; }
  main.bc-mini #bc-mode { font-size:11px; overflow:hidden; }
  main.bc-mini #broadcast h2:has(#bc-sound:not([hidden])) { padding-inline:4px; gap:3px; }
  main.bc-mini #bc-stage { min-height:0; }
  main.bc-engineer #broadcast h2:has(#bc-share:not([hidden])) { flex-wrap:wrap; }
  main.bc-engineer #bc-pair { font-variant-numeric:tabular-nums; }
  #bc-enlarge { display:inline-flex; align-items:center; gap:5px; color:var(--me); }
  #bc-enlarge svg { width:13px; height:13px; }
  #broadcast #bc-fullscreen { display:inline-grid; place-items:center; padding:4px 7px; }
  #bc-fullscreen[aria-pressed=false] .bc-shrink, #bc-fullscreen[aria-pressed=true] .bc-expand { display:none; }
  @media (min-width:1001px) {
    main.bc-mini:is([data-view=overview],[data-view=camera],[data-view=driver]) {
      grid-template-rows:minmax(178px,46fr) minmax(295px,54fr); }
    main.bc-mini[data-view=overview]:not(.no-driver) {
      grid-template-rows:minmax(168px,42fr) minmax(240px,58fr) auto; }
    main.bc-mini[data-view=overview] #driver { grid-area:3 / 2; }
    main.bc-mini[data-view=driver] #driver { grid-row:1 / -1; }
    main.bc-engineer.bc-mini[data-view=driver]:not(.bc-ready,.remote-hold) {
      grid-template-columns:minmax(470px,46fr) minmax(0,54fr);
      grid-template-rows:minmax(225px,58fr) minmax(226px,42fr); }
    main.bc-mini[data-view=overview] #timing { grid-area:1 / 1 / -1 / 2; display:grid;
      grid-template-rows:minmax(0,1fr) auto; gap:var(--gap); min-height:0; min-width:0; }
    main.bc-mini[data-view=camera] #camera-panel { grid-row:1 / -1; }
    main.bc-mini:is([data-view=overview],[data-view=camera],[data-view=driver]) #broadcast { grid-area:1 / 2; }
    main.bc-mini:is([data-view=overview],[data-view=camera],[data-view=driver]) #map { grid-area:2 / 2; }
    main.bc-mini:is([data-view=overview],[data-view=camera],[data-view=driver]) #map h2 { padding:6px 10px; }
    main.bc-mini:is([data-view=overview],[data-view=camera],[data-view=driver]) .legend { padding:5px 9px; font-size:11px; }
    main.bc-mini:is([data-view=map],[data-view=cards]) {
      grid-template-rows:min(35vh,clamp(210px,calc(14.6vw + 36px),298px)) minmax(246px,1fr); }
    main.bc-ready:is([data-view=map],[data-view=cards]) {
      grid-template-rows:auto minmax(246px,1fr); }
    main.bc-mini:is([data-view=map],[data-view=cards]) #broadcast { grid-area:1 / 1; }
    main.bc-mini:is([data-view=map],[data-view=cards]) #board { grid-area:2 / 1; }
    main.bc-mini[data-view=map] #map, main.bc-mini[data-view=cards] #detail { grid-row:1 / -1; }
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
    #bc-stage { flex:none; aspect-ratio:16/9; min-height:190px; }
    #broadcast #history { height:120px; }
  }
  /* Landscape phones have room beside the video, but little below it. */
  @media (min-width:720px) and (max-width:1000px) and (max-height:480px) {
    main.bc-mini:not(.bc-ready,.remote-hold,[data-fullscreen]) {
      display:grid; grid-template-columns:minmax(0,52fr) minmax(0,48fr); grid-template-rows:minmax(0,1fr); }
    main.bc-mini[data-view]:not(.bc-ready,.remote-hold,[data-fullscreen]) #broadcast {
      grid-area:1 / 2; height:auto; }
    main.bc-mini[data-view=map]:not(.bc-ready) #map {
      grid-area:1 / 1; grid-template-columns:minmax(0,1fr); grid-template-rows:auto minmax(145px,1fr) auto;
      min-height:0; overflow:auto; }
    main.bc-mini[data-view=map]:not(.bc-ready) #history {
      grid-area:3 / 1; min-height:0; max-height:80px; }
    main.bc-mini[data-view=overview]:not(.no-driver,.bc-ready,.remote-hold) {
      grid-template-rows:minmax(165px,1fr) auto; }
    main.bc-mini[data-view=overview]:not(.bc-ready,.remote-hold) #timing {
      grid-area:1 / 1 / -1; display:flex; flex-direction:column;
      gap:var(--gap); min-height:0; min-width:0; overflow:auto; }
    main.bc-mini[data-view=overview]:not(.bc-ready) #board { min-height:124px; }
    main.bc-mini[data-view=overview] #driver { grid-area:2 / 2; }
    main.bc-mini[data-view=overview] #driver h2 { padding-block:4px; }
    main.bc-mini[data-view=cards] #detail, main.bc-mini[data-view=camera] #camera-panel {
      grid-area:1 / 1; min-height:0; }
    main.bc-mini #bc-mode { white-space:nowrap; }
    main.bc-mini #bc-sound-label { display:none; }
  }
  @media (max-height:680px) and (min-width:1001px) {
    #broadcast #history { height:92px; }
    main[data-view=broadcast] { grid-template-rows:minmax(170px,38fr) minmax(230px,62fr); }
  }
  @media (max-width: 1180px) {
    #bc-layers div { right:auto; left:0; }
    #bc-layers { order:-1; }
  }
  @media (max-width: 760px) {
    #views { flex-wrap:wrap; }
    #bc-transport { grid-template-columns:auto minmax(0,1fr); gap:4px; padding:5px 7px; }
    #bc-range { grid-area:1 / 1 / 2 / -1; }
    #bc-times { justify-content:flex-end; gap:4px; }
    #bc-clock { font-size:12px; }
    #bc-transport button { min-width:30px; padding-inline:6px; }
    #bc-mode { font-size:11px; }
    #broadcast h2 { padding:5px 7px; }
    #broadcast #session-log li:has(.bc-cue) { grid-template-columns:45px minmax(0,1fr) auto; }
    #bc-intro { gap:8px; }
    #bc-intro svg { width:26px; height:26px; }
    #bc-stage:has(#bc-audio:checked):has(#bc-intro:not([hidden])) { min-height:280px; }
  }
  /* The driver feed lives in the timing views. Only reserve video space after
     the viewer opts in, keeping the start and pairing controls available. */
  main.bc-mini.bc-ready:is([data-view=overview],[data-view=driver],[data-view=camera]) { grid-template-rows:auto minmax(295px,1fr); }
  main.bc-mini.bc-ready[data-view=overview]:not(.no-driver) {
    grid-template-rows:auto minmax(240px,1fr) auto; }
  main.bc-mini.bc-ready #broadcast { height:auto; }
  main.bc-ready #broadcast #bc-stage { min-height:0; flex:auto; aspect-ratio:auto; }
  main.bc-ready #bc-intro { height:auto; flex-flow:row wrap; gap:7px 12px;
    justify-content:center; padding:10px 12px; text-align:left; background:#141e28; }
  main.bc-ready #bc-intro svg { display:none; }
  main.bc-ready #bc-summary { flex:1 1 232px; max-width:none; font-size:13px; }
  main.bc-ready #bc-intro label { font-size:13px; }
  main.bc-ready #broadcast #bc-intro button { min-height:36px; font-size:13px; padding:5px 12px; }
  main.bc-ready :is(#bc-audio-hint,#bc-code-help) { max-width:none; flex-basis:100%; }
  main.bc-ready #bc-note:not(:empty) { color:var(--text); padding-block:5px 8px; }
  @media (pointer:coarse) {
    main.bc-ready #broadcast #bc-intro button, main.bc-ready #bc-code { min-height:42px; }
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
    transform:translateX(-50%); z-index:1; padding:4px; gap:4px; border:1px solid #53667e88;
    border-radius:10px; background:#0b141fe6; box-shadow:0 2px 9px #0006; flex-wrap:nowrap; }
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
    <h2><span id="bc-mode"></span><span id="bc-quality" hidden></span>
      <label id="bc-mini-option" hidden><input id="bc-mini-toggle" type="checkbox" checked><span id="bc-mini-label"></span></label>
      <details id="bc-layers" hidden>
        <summary id="bc-layer-label"></summary>
        <div>
          <span class="bc-group" id="bc-fixed-label"></span>
          <label><input id="bc-on-air-toggle" type="checkbox" checked><span id="bc-on-air-label"></span></label>
          <label><input id="bc-session-toggle" type="checkbox"><span id="bc-session-label"></span></label>
          <span class="bc-group" id="bc-auto-label"></span>
          <label><input id="bc-record-toggle" type="checkbox"><span id="bc-record-label"></span></label>
          <label><input id="bc-event-toggle" type="checkbox"><span id="bc-event-label"></span></label>
          <label id="bc-battle-option" hidden><input id="bc-battle-toggle" type="checkbox"><span id="bc-battle-label"></span></label>
          <label id="bc-pits-option" hidden><input id="bc-pits-toggle" type="checkbox"><span id="bc-pits-label"></span></label>
          <label><span id="bc-style-label"></span>
            <select id="bc-style">
              <option value="modern" id="bc-modern"></option>
              <option value="vintage" id="bc-vintage"></option>
              <option value="nineties" id="bc-nineties"></option>
            </select>
          </label>
          <label id="bc-tint-option" hidden><input id="bc-tint" type="checkbox" checked><span id="bc-tint-label"></span></label>
          <label id="bc-monitor-option" hidden><input id="bc-monitor" type="checkbox" checked><span id="bc-monitor-label"></span></label>
        </div>
      </details>
      <button type="button" id="bc-board" aria-pressed="true" hidden></button>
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
      <button type="button" id="bc-stop" hidden></button>
      <button type="button" id="bc-fullscreen" aria-pressed="false" aria-controls="bc-stage" hidden>
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path class="bc-expand" d="M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6"/>
          <path class="bc-shrink" d="M9 3v6H3m12-6v6h6M3 15h6v6m6 0v-6h6"/>
        </svg>
      </button>
    </h2>
    <div id="bc-stage">
      <div id="bc-on-air" hidden>
        <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="5" width="14" height="14" rx="3"/><path d="M18 10l5-4v12l-5-4z"/></svg>
        <span id="bc-on-air-name" dir="auto"></span>
      </div>
      <div id="bc-fit">
        <div id="bc-frame" hidden>
          <video id="bc-live" muted playsinline disablepictureinpicture hidden></video>
          <video id="bc-delay" muted playsinline disablepictureinpicture hidden></video>
          <div id="bc-graphics" hidden>
            <div id="bc-session-strap"></div>
            <div class="bc-graphic" id="bc-event-strap"></div>
          </div>
        </div>
      </div>
      <div id="bc-intro">
        <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="3" width="20" height="15" rx="2"/><path d="M8 21h8M12 18v3M10 7l5 3.5-5 3.5z"/></svg>
        <span id="bc-summary"></span>
        <label id="bc-audio-option"><input id="bc-audio" type="checkbox" autocomplete="off"
          aria-describedby="bc-audio-hint"><span id="bc-audio-label"></span></label>
        <span id="bc-audio-hint"></span>
        <button type="button" id="bc-start"></button>
        <form id="bc-join" hidden>
          <input id="bc-code" type="text" inputmode="numeric" pattern="[0-9]{6}" maxlength="6"
                 autocomplete="off" required placeholder="000000" aria-labelledby="bc-summary">
          <button type="submit" id="bc-connect"></button>
        </form>
        <small id="bc-code-help" hidden></small>
      </div>
    </div>
    <div id="bc-transport" hidden>
      <div class="bc-keys">
        <button type="button" id="bc-back">−10</button>
        <button type="button" id="bc-play">Ⅱ</button>
        <button type="button" id="bc-forward">+10</button>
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
    // Keep the caption attached to the picture even on a portrait phone
    // with letterboxing. No per-frame measurement of the caption or text.
    const band = $("bc-on-air");
    band.style.top = Math.max(0, Math.floor((height-v.height*scale)/2)) + "px";
    band.style.width = frame.style.width;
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
    // Public standings contain no private wheel data. The per-car graph
    // history is expensive and the broadcast never draws comparison cards.
    // Keep the best-lap splits in every session so replaying a slower
    // sector uses exactly the comparison available at the time.
    const rows = state.rows.map(({prior_clocks,...row}) => row);
    frames.push({time, state:{...state,rows,pastLog:entries}});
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
// The playhead, not wall time, determines the page and the alert. A pause,
// rewind or delay must show only information known at that moment.
function broadcastClock(frame) {
  const s = frame.session;
  return s.replay ? s.replay_ms : s.clock_ms;
}
function broadcastHighlight(frame, entries, keyEvents, pits, records) {
  const s = frame.session, now = broadcastClock(frame);
  if (!Number.isFinite(now) || (!keyEvents && !pits && !records)) return null;
  let pit = null, action = null;
  for (const e of entries) {
    if (!Number.isFinite(e.at_ms) || e.at_ms > now || now-e.at_ms >= 6000) continue;
    const name = "<b>" + (paintedName(e) || esc(e.name)) + "</b>";
    const event = (kind,text) => ({kind,html:name+"<span>"+esc(text)+"</span>"});
    if (e.kind === "fastest") {
      // The public event feed confirms a new completed lap. Merely
      // connecting, passing a fast split or reading P1 is not an event.
      if (records && Number.isFinite(e.value) && e.value > 0) {
        return {kind:"fastest",html:"<strong>"+esc(recordLabel(s.mode))+"</strong>"
          +name+"<span>"+esc(lapTime(e.value))+"</span>"};
      }
      continue;
    }
    if (pits && !pit && s.mode === "race" && ["pit","pit_exit","stop"].includes(e.kind)) {
      pit = event("pit",e.kind === "stop" ? say("log_stop",{number:e.value})
        : e.kind === "pit" ? say("log_pit") : say("log_pit_exit"));
    }
    if (!keyEvents || action) continue;
    if (e.kind === "leader" && s.mode === "race") action = event("leader",say("log_leader"));
    else if (e.kind === "penalty") action = event("penalty",say("log_penalty",{penalty:e.value}));
    else if (e.kind === "wall" || (["contact","object"].includes(e.kind) && e.impact === "strong"))
      action = event("incident",e.kind === "wall" ? say("log_wall")
        : e.kind === "contact" ? say("log_contact") : say("log_object"));
  }
  return action || pit;
}

function broadcastBattle(frame, onAir) {
  let pick = null;
  for (const pair of battlePairs(frame)) {
    if (!pick) pick = pair;
    if (!onAir || pair.front.plid === onAir.plid || pair.rear.plid === onAir.plid) {
      pick = pair;
      break;
    }
  }
  if (!pick) return null;
  const {front,rear,gap} = pick;
  const name = r => "<b>"+(paintedName(r) || esc(r.name))+"</b>";
  return {kind:"battle",html:"<strong>"+esc(say("bc_battle",{pos:front.pos}))+"</strong>"
    + name(front)+"<span>"+esc(gap)+" s</span>"+name(rear)};
}

function broadcastSession(frame,onAir,height) {
  const s = frame.session, race = s.mode === "race", rows = frame.rows;
  const perPage = height < 125 ? 1 : height < 170 ? 2 : height < 260 ? 3 : height < 440 ? 5 : height < 640 ? 8 : 10;
  const pages = Math.ceil(rows.length / perPage);
  const clock = broadcastClock(frame);
  const page = pages > 1 && Number.isFinite(clock) ? Math.floor(Math.max(0,clock)/8000) % pages : 0;
  const from = page * perPage, end = Math.min(rows.length,from+perPage);
  const lap = race && s.laps_total && s.leader_lap
    ? " " + Math.min(s.leader_lap,s.laps_total) + "/" + s.laps_total : "";
  let html = '<div class="bc-title"><strong>'+esc(s.track)+'</strong><b>'
    + '<i class="bc-mode-name">'+esc(say("mode_"+s.mode))+'</i>'+esc(lap)+'</b>'
    + (pages>1 ? '<span>P'+(from+1)+(end>from+1 ? '–'+end : '')+'</span>' : "")+'</div>';
  if (!rows.length) return html;
  const line = race ? "bc-line" : "bc-line timed";
  const cell = (cls,value) => '<span class="'+cls+'">'+esc(value)+'</span>';
  html += '<div class="'+line+' bc-columns">' + cell("bc-rank","P") + cell("bc-name",say("h_driver"))
    + (race ? cell("bc-lap",say("h_lap")) : "") + cell("bc-time",race ? say("h_last") : say("h_best"))
    + cell("bc-gap",say("h_gap")) + cell("bc-interval",say("bc_int")) + cell("bc-pit",say("h_pit")) + '</div>';
  for (let i=from;i<end;i++) {
    const r = rows[i], e = r.events || {}, active = onAir && onAir.plid === r.plid;
    const value = race ? r.last_ms : r.best_ms;
    const time = cell("bc-time "+(race ? lapClass(r) : bestClass(r)),lapTime(value) || "—");
    const flags = penaltyBadge(r) + (e.retired ? notice("retired",say("event_retired"))
      : e.repair === "repairing" || e.repair === "repaired" ? notice(e.repair,say("event_"+e.repair)) : "");
    const name = '<span class="bc-name"><b>'+(paintedName(r) || esc(r.name))+'</b>'+flags+'</span>';
    const diff = (leader) => {
      if (r.pos===1) return "—";
      if (leader && race && r.laps_down>0) return "+"+r.laps_down+"L";
      const ms = leader ? r.gap_ms : r.int_ms, seconds = leader ? r.gap_s : r.int_s;
      if (Number.isFinite(ms)) return (ms/1000).toFixed(ms<10000 ? 3 : ms<100000 ? 2 : 1);
      return Number.isFinite(seconds) ? "≈"+seconds.toFixed(1) : "—";
    };
    html += '<div class="'+line+(active ? " on-air" : "")+'">'
      + '<span class="bc-rank">'+timingPlace(frame,r)+'</span>'+name+(race ? cell("bc-lap",r.lap || "—") : "")
      + time + cell("bc-gap "+gapClass(frame,r,true),diff(true)) + cell("bc-interval "+gapClass(frame,r,false),diff(false))
      + cell("bc-pit"+(r.pit?" inside":""),r.pit ? say("h_pit") : r.stops || "") + '</div>';
  }
  return html;
}

// Measure the remote picture actually presented by this browser. Decoded
// dimensions and frame counters are independent of the player's CSS size.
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
  const local = !remote && globalThis.isSecureContext && ["127.0.0.1","localhost","[::1]"].includes(location.hostname);
  const supported = local && !!navigator.mediaDevices?.getDisplayMedia;
  const canPair = !!globalThis.RTCPeerConnection;
  let firstSample = true;
  const reopen = $("view-broadcast"), enlarge = $("bc-enlarge");
  const panel = $("broadcast"), intro = $("bc-intro");
  const bar = $("bc-transport"), slider = $("bc-range"), note = $("bc-note");
  const clock = $("bc-clock"), play = $("bc-play"), startVideo = $("bc-start");
  const board = $("bc-board"), cameras = $("bc-cam"), history = $("history");
  const screen = $("bc-fullscreen"), stage = $("bc-stage");
  const layers = $("bc-layers");
  const mini = $("bc-mini-toggle");
  const withAudio = $("bc-audio"), sound = $("bc-sound");
  const quality = receivedQuality($("bc-live"), $("bc-quality"));
  const active = () => workspace.dataset.view === "broadcast";
  const canStartHere = () => driver !== null && !active() && (driver || mini.checked)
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
  const peer = createBroadcastPeer(() => {
    const p = peer.state();
    if (p.role === "viewer" || receiving) {
      receiving = p.role === "viewer";
      if (p.stream) video.receive(p.stream);
      else if (video.state().active) video.stop();
    }
    if (p.error) message = remote ? say("bc_remote_error") : paired ? say("bc_pair_ended")
      : p.joinStatus === 403 ? say("bc_code_wrong") : p.joinStatus === 409 ? say("bc_code_busy")
      : p.joinStatus === 429 ? say("bc_code_wait") : say("bc_pair_error");
    paired = p.connected;
    refresh();
  },refreshFrame.insets);
  const replay = () => !driver && !remote && !!last?.session?.replay;
  const remoteTime = () => operator?.replay;
  const canEdit = () => replay() && !!remoteTime() && !!post && Date.now()-lastSeen < LOST_MS;
  const windowed = () => !!last && (remote || local || canPair);
  function describeView() {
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
  $("bc-layer-label").textContent = say("bc_layers");
  $("bc-fixed-label").textContent = say("bc_fixed");
  $("bc-auto-label").textContent = say("bc_auto");
  $("bc-battle-label").textContent = say("battles");
  $("bc-pits-label").textContent = say("bc_pits");
  $("bc-on-air-label").textContent = say("cam_on_air");
  $("bc-session-label").textContent = say("bc_session");
  $("bc-record-label").textContent = say("bc_fastest");
  $("bc-event-label").textContent = say("bc_highlights");
  $("bc-mini-label").textContent = say("bc_mini");
  $("bc-style-label").textContent = say("bc_style");
  $("bc-tint-label").textContent = say("bc_tint");
  $("bc-monitor-label").textContent = say("bc_monitor");
  $("bc-modern").textContent = say("bc_modern");
  $("bc-vintage").textContent = say("bc_vintage");
  $("bc-nineties").textContent = say("bc_nineties");
  const style = $("bc-style"), tint = $("bc-tint"), monitor = $("bc-monitor");
  function applyStyle() {
    const frame = $("bc-frame");
    const look = driver ? "modern" : style.value || "modern", retro = look !== "modern";
    frame.dataset.look = look;
    $("bc-on-air").dataset.look = look;
    $("bc-tint-option").hidden = $("bc-monitor-option").hidden = !retro;
    frame.dataset.tint = retro && tint.checked ? "on" : "off";
    $("bc-fit").dataset.screen = retro && monitor.checked ? look : "flat";
    if (active() && video.state().active) refreshFrame(true,peer.state().insets,receiving);
  }
  style.onchange = tint.onchange = monitor.onchange = applyStyle;
  layers.onchange = refresh;
  mini.onchange = refresh;
  applyStyle();
  $("bc-audio-label").textContent = say("bc_audio");
  $("bc-audio-hint").textContent = say("bc_audio_hint");
  $("bc-connect").textContent = say("bc_connect");
  $("bc-code-help").textContent = say("bc_code_help");
  $("bc-stop").textContent = say("bc_stop");
  board.textContent = say("h_board");
  cameras.textContent = say("cam_title");
  $("bc-now").textContent = say("bc_live");
  label($("bc-back"),say("bc_back"));
  label($("bc-forward"),say("bc_forward"));
  label(slider,say("bc_timeline"));
  label($("bc-now"),say("bc_return"));
  label(screen,say("bc_fullscreen"));

  // Keep the video mounted. Fullscreen on a bare <video> would drop the
  // graphics and the existing permission-checked LFS camera controls.
  function wake() {
    clearTimeout(idleTimer);
    workspace.classList.remove("bc-idle");
    if (full && !drawer) idleTimer = setTimeout(() => workspace.classList.toggle("bc-idle",true),2600);
  }
  async function nativeScreen(on) {
    try {
      if (on && document.fullscreenEnabled !== false) await workspace.requestFullscreen?.();
      // Leaving or losing the stream can race a pending browser request.
      if (!full && document.fullscreenElement === workspace) await document.exitFullscreen();
    } catch { /* The same layout fills the browser viewport if native mode is unavailable. */ }
  }
  function fullscreen(on) {
    if (full === on) return;
    full = on;
    drawer = false;
    if (full) {
      layers.open = false;
      stopMapMotion();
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
  window.addEventListener("fullscreenchange",() => {
    if (full && document.fullscreenElement !== workspace) { fullscreen(false); refresh(); }
  });
  window.addEventListener("keydown",event => {
    if (!full) return;
    wake();
    if (event.key === "Escape" && event.target?.tagName !== "SELECT") {
      event.stopPropagation();
      toggleScreen();
    }
  },true);
  panel.addEventListener("pointermove",() => { if (full) wake(); });
  panel.addEventListener("pointerdown",() => { if (full) wake(); });

  function clearVideo() {
    fullscreen(false);
    showSubject(null);
    clearTimeout(lostTimer); lostTimer = 0;
    video.stop(); archive.clear(); preview = null; logStamp = "";
    code.value = ""; peer.stop();
  }
  function lost() {
    $("bc-graphics").hidden = true;
    showSubject(null);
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
    const engineer = !!frame.me || !!remote?.engineer;
    if (driver !== engineer) {
      if (driver !== null) {
        clearVideo(); message = ""; controls = false;
        operator = post = null;
        withAudio.checked = false;
      }
      driver = engineer;
      workspace.classList.toggle("bc-engineer",driver);
      enlarge.hidden = driver;
      $("bc-mini-option").hidden = driver;
      if (driver) {
        cameras.hidden = board.hidden = bar.hidden = true;
        controls = drawer = false;
        operator = post = null;
      }
      layers.open = false;
      showSubject(null);
      $("bc-graphics").hidden = layers.hidden = true;
      applyStyle();
      describeView();
    }
    const s = frame.session;
    if (firstSample && (frame.live || (remote && s.waiting_driver))) {
      firstSample = false;
      if (canPair) void peer.resume?.();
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
  function needsLog() {
    const v = video.state();
    return !driver && v.active && (v.buffering || ((active() || mini.checked) && ($("bc-event-toggle").checked || $("bc-record-toggle").checked
      || (last?.session?.mode === "race" && $("bc-pits-toggle").checked))));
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
    return {live:false,me:null,rows:[],battles:[],fastest:null,flags:{finish:false,yellow:[]},
      session:{track,mode,epoch,sectors,split_lines,cars:0,leader_lap:0,laps_total:null,clock_ms:null}};
  }
  function timing(v=video.state()) {
    const s = last?.session;
    if (replay()) {
      const ms = s.replay_ms ?? remoteTime()?.position_ms;
      const length = s.replay_length_ms ?? remoteTime()?.length_ms;
      return {min:0,max:(length || 0)/1000,now:(ms || 0)/1000, paused:!!s.paused,
        ready:canEdit() && !remoteTime().busy && !!length && Number.isFinite(ms) && performance.now() >= busyUntil};
    }
    return {min:v.earliest,max:v.latest,now:v.delayed ? v.position : v.latest,paused:v.paused,
      ready:v.buffering && v.latest > v.earliest};
  }
  function change(time, pause) {
    const t = timing();
    if (!t.ready) return;
    stopMapMotion();
    if (replay()) {
      const token = remoteTime().token;
      const position_ms = time == null ? null : Math.round(Math.max(0,Math.min(time,t.max))*1000);
      busyUntil = performance.now() + 550;
      void post(JSON.stringify({token,position_ms,paused:pause}), () => canEdit() && token === remoteTime().token);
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
    layers.open = false;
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
  function showSubject(subject,enabled=false) {
    const band = $("bc-on-air");
    const name = enabled && subject?.name ? paintedName(subject) || esc(subject.name) : "";
    updateMarkup($("bc-on-air-name"),name);
    // Keep the space through a pending cut so the video never jumps
    // between sizes or shows the previous driver's name on the new car.
    if (!enabled || name) updateHidden(band,!name);
  }
  function captions(v,picture) {
    // The engineer sees a clean feed even if the same tab had spectator graphics enabled.
    $("bc-graphics").hidden = layers.hidden = !v.active || !!driver || !!last?.me;
    if (layers.hidden) {
      showSubject(null);
      layers.open = false;
      return;
    }
    const s = picture.session;
    const race = s.mode === "race";
    $("bc-battle-option").hidden = $("bc-pits-option").hidden = !race;
    updateText($("bc-record-label"),recordLabel(s.mode));
    const visible = picture.live && Date.now()-lastSeen < LOST_MS;
    // Both the ID and the name come from the same timing sample, also
    // when rewound. A/B, map focus and pending cuts never supply a name.
    const onAir = visible && Number.isInteger(s.on_air)
      ? picture.rows.find(row => row.plid === s.on_air) : null;
    showSubject(onAir,$("bc-on-air-toggle").checked);
    // The operator roster refreshes less often. Never put the new car's
    // speed next to the previous name during a cut.
    if ((full ? drawer : controls) && !v.delayed && operator) {
      const d = operator.director, changing = d?.pending || (onAir && d?.target !== onAir.plid);
      updateText($("camera-kmh"),changing ? "…" :
        Number.isFinite(onAir?.speed_kmh) ? String(Math.round(onAir.speed_kmh)) : "—");
    }
    const sessionOn = visible && $("bc-session-toggle").checked;
    updateMarkup($("bc-session-strap"),sessionOn
      ? broadcastSession(picture,onAir,parseFloat($("bc-frame").style.height) || 480) : "");
    const entries = v.delayed ? picture.pastLog || [] : picture.event_revision === logRevision ? logEntries : [];
    const highlight = visible && (broadcastHighlight(picture,entries,$("bc-event-toggle").checked,
      race && $("bc-pits-toggle").checked,$("bc-record-toggle").checked)
      || (race && $("bc-battle-toggle").checked && broadcastBattle(picture,onAir)));
    const banner = $("bc-event-strap");
    if (highlight && banner.dataset.kind !== highlight.kind) banner.dataset.kind = highlight.kind;
    updateMarkup(banner,highlight?.html || "");
  }
  function refresh() {
    const v = video.state();
    quality((active() || (driver && workspace.dataset.view === "driver")) && v.active && !full,
      performance.now());
    screen.hidden = !(active() || driver) || !v.active;
    if (screen.hidden) fullscreen(false);
    if ((active() || canStartHere()) && !v.active && !choosing && !receiving) void checkHost();
    const available = !!windowed();
    if ((driver || !available) && active()) { setView(driver && last?.me ? "driver" : "overview"); return; }
    reopen.hidden = !!driver || !available || active() || (mini.checked && (canPair || supported));
    reopen.classList.toggle("active",v.active);
    if (!driver) {
      const caption = active() ? say("bc_collapse") : say("bc_enlarge");
      if ($("bc-enlarge-label").textContent !== caption) {
        $("bc-enlarge-label").textContent = caption;
        enlarge.setAttribute("aria-expanded",String(active()));
      }
    }
    const onCamera = !driver && workspace.dataset.view === "camera" && replay() && operator;
    const ready = canStartHere() && available && !v.active && (!startVideo.hidden || !join.hidden);
    const compact = ready || (!active() && available && v.active && (driver || mini.checked));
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
      captions(v,picture);
      refreshFrame(v.active,p.insets,receiving);
      // The picture can be an MPR even for a guest without replay transport.
      updateText($("bc-mode"),driver || ready ? $("bc-label").textContent
        : last?.session?.replay ? say("replay") : v.delayed ? say("bc_delay")
        : compact ? say("bc_live") : $("bc-label").textContent);
      const msg = message || (p.role === "viewer" && !p.connected ? say("bc_connecting")
        : p.code ? say("bc_pair_hint") : v.delayed ? say("bc_delay_hint")
        : active() && local && replay() && !operator ? say("bc_permission") : "");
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
    const start = Math.max(t.min,eventTime-5);
    const name = say("bc_jump",{driver:entry.name});
    return '<button class="bc-cue" type="button" data-time="' + start.toFixed(3) +
      '" title="' + esc(name) + '" aria-label="' + esc(name) + '">↶ ' + broadcastTime(eventTime) + '</button>';
  }
  history.addEventListener("click", e => {
    const button = e.target.closest("button.bc-cue");
    if (button && active()) change(Number(button.dataset.time),false);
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
  $("bc-stop").onclick = () => { clearVideo(); message = ""; refresh(); draw(); };
  share.onclick = () => {
    if (!local || receiving || !lan || !video.state().active) return;
    message = "";
    if (peer.state().role) peer.stop();
    else void peer.publish($("bc-live").srcObject);
  };
  join.onsubmit = e => {
    e.preventDefault();
    if (remote || (local && !game) || !canPair || peer.state().role || !/^[0-9]{6}$/.test(code.value)) return;
    message = "";
    void peer.join(code.value);
    code.value = "";
  };
  sound.onclick = () => { video.setMuted(!video.state().muted); refresh(); };
  // Keep the player mounted and restore the originating timing view. Camera
  // permission can be withdrawn while the viewer is directing a broadcast.
  enlarge.onclick = reopen.onclick = () => {
    if (driver || !windowed()) return;
    if (active()) {
      if (returnView === "camera" && $("view-lfs").hidden) returnView = "overview";
      setView(returnView);
    } else {
      returnView = workspace.dataset.view;
      setView("broadcast");
    }
    (active() || mini.checked ? enlarge : reopen).focus?.({preventScroll:true});
  };
  board.onclick = () => { controls = false; refresh(); draw(); };
  cameras.onclick = () => {
    if (full) { drawer = !drawer; wake(); }
    else controls = true;
    refresh();
  };
  $("bc-back").onclick = () => { const t=timing(); change(t.now-10,t.paused); };
  $("bc-forward").onclick = () => { const t=timing(); change(t.now+10,t.paused); };
  play.onclick = () => change(null,!timing().paused);
  $("bc-now").onclick = () => { video.goLive(); stopMapMotion(); refresh(); draw(); };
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
  return {sample, pick, viewChanged, access, refresh, cue, lost, stop:clearVideo, needsLog, attachLog,
    entries:() => {
      if (!active()) return logEntries;
      const v = video.state();
      return v.delayed ? (pick(last,v)?.pastLog || []) : logEntries;
    },
    delayed:() => active() && video.state().delayed};
}
"""
