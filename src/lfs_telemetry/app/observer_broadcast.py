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
  #broadcast { grid-area:1 / 1 / -1 / 2; container:player / inline-size;
    border-radius:var(--radius,12px); --bc-size:var(--control,34px); }
  #broadcast h2 { position:relative; gap:6px; flex-wrap:wrap; padding:8px 10px; }
  .bc-heading { display:inline-flex; align-items:center; gap:7px; color:var(--me); min-width:0;
    margin-right:auto; font:650 13px var(--title-font); text-transform:none; letter-spacing:0; }
  .bc-heading svg { flex:none; }
  #bc-mode { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  #bc-quality { color:var(--dim); font:550 12px var(--figures); letter-spacing:0; white-space:nowrap; }
  main.bc-mini:not([data-view=driver]) #bc-quality, main[data-fullscreen] #bc-quality { display:none; }
  #view-broadcast, #broadcast button, #bc-transport button, #bc-layers summary {
    display:inline-flex; align-items:center; justify-content:center; gap:6px; flex:none;
    border:1px solid var(--line); background:var(--panel); color:var(--text);
    font:600 13px/1.2 var(--font); padding:5px 10px; border-radius:8px;
    min-height:var(--bc-size,var(--control,34px)); cursor:pointer; }
  #view-broadcast { color:var(--me); }
  #view-broadcast.active svg { color:var(--good); }
  #broadcast button svg, #bc-layers summary svg { color:inherit; width:17px; height:17px; flex:none;
    stroke-width:1.9; stroke-linecap:round; stroke-linejoin:round; }
  #broadcast :is(button,input,summary,select):focus-visible, #bc-transport :is(button,input):focus-visible,
  #view-broadcast:focus-visible { outline:2px solid var(--me); outline-offset:2px; }
  #view-broadcast:hover, #broadcast button:enabled:hover, #bc-transport button:enabled:hover,
  #bc-layers summary:hover { border-color:var(--accent); background:var(--tile); }
  #broadcast button[aria-pressed=true], #bc-layers[open] summary {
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
  }
  #bc-stage { flex:1; position:relative; min-height:145px; background:#090e13; overflow:hidden;
    --caption-height:clamp(24px,3.55vh,40px); }
  /* The caption and event graphics are on dark video in every Studio skin. */
  #bc-on-air, #bc-graphics { --me:#6dceff; --purple:#d3a6ff; }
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
  #bc-frame, #bc-case { position:absolute; inset:0; margin:auto; }
  #bc-frame { overflow:hidden; container:picture / size; }
  #bc-case:has(+ #bc-frame[hidden]) { display:none; }
  #bc-frame video { width:100%; height:100%; position:absolute; left:0; top:0; object-fit:fill; }
  #bc-layers { font:600 13px var(--font); text-transform:none; letter-spacing:0; }
  #bc-layers summary { list-style:none; }
  #bc-layers summary::-webkit-details-marker { display:none; }
  #bc-layers div { z-index:4; position:absolute; right:6px; top:calc(100% + 4px);
    width:min(298px,calc(100% - 12px)); max-height:min(56vh,440px); overflow:auto;
    padding:6px; background:var(--panel); border:1px solid var(--line);
    border-radius:var(--radius,12px); box-shadow:0 12px 30px #0008; }
  #bc-layers label { display:flex; gap:8px; min-height:var(--bc-size); padding:6px 9px;
    align-items:center; cursor:pointer; color:var(--text); border-radius:6px; }
  #bc-layers input, #bc-mini-toggle, #bc-audio { width:16px; height:16px; margin:0;
    flex:none; accent-color:var(--accent); }
  #bc-mini-option { display:flex; align-items:center; gap:7px; padding:5px; cursor:pointer;
    font:600 12px var(--font); text-transform:none; letter-spacing:0; color:var(--text); }
  #bc-layers .bc-group { display:block; font-size:11px; text-transform:uppercase;
    letter-spacing:.06em; padding:8px; color:var(--me); }
  #bc-layers label:has(:disabled) { color:var(--dim); cursor:default; }
  #bc-layers label:is(:hover,:focus-within) { background:var(--tile); }
  #bc-layers label:has(select), #bc-auto-label { border-top:1px solid var(--line); margin-top:4px; }
  #bc-layers select { min-width:0; font:600 13px var(--font); border:1px solid var(--line);
    background:var(--field); color:var(--text); padding:5px 7px; border-radius:6px; cursor:pointer; margin-left:auto; }
  /* Keep the native mirror and timing above the graphics. F9/F10 sit in
     both lower corners or beside the rev counter in chase view. */
  #bc-graphics { position:absolute; inset:13% 2% 33%; pointer-events:none; display:flex;
    flex-direction:column; align-items:flex-start; }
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
  /* The monitor takes its space outside the picture. Never stretch a wide
     feed to 4:3, distort the glass or run a second per-frame render loop.
     --rim is the case around the picture and --chin its deeper lower edge. */
  #bc-fit { --rim:7px; --chin:14px;
    inset:calc(var(--rim) + 3px) calc(var(--rim) + 3px) calc(var(--chin) + 6px); }
  #bc-fit[data-screen=nineties] { --rim:16px; --chin:34px; }
  #bc-fit[data-screen=vintage] { --rim:20px; --chin:40px; }
  main.bc-mini:not([data-fullscreen]) #bc-fit { --rim:4px; --chin:8px; }
  main.bc-mini:not([data-fullscreen]) #bc-fit:is([data-screen=nineties],[data-screen=vintage]) {
    --rim:8px; --chin:10px; }
  /* In full screen the modern monitor is the one on the desk. */
  main[data-fullscreen] #bc-fit[data-screen=flat] { --rim:0px; --chin:0px; inset:0; }
  main[data-fullscreen] [data-screen=flat] #bc-case { display:none; }
  #bc-case::before, #bc-case::after { content:""; position:absolute; }
  #bc-case::before { inset:calc(-1 * var(--rim)) calc(-1 * var(--rim)) calc(-1 * var(--chin)); }
  /* Modern: a thin dark bezel, a deeper lower edge and the power light. */
  [data-screen=flat] #bc-case::before { border-radius:8px;
    background:linear-gradient(#2a3039,#171b21 55%,#0e1115);
    box-shadow:inset 0 1px 0 #55606e,0 0 0 1px #323a46,0 7px 18px #000a; }
  [data-screen=flat] #bc-case::after { left:50%; bottom:calc(-.5 * var(--chin) - 2px);
    width:4px; height:4px; margin-left:-2px; border-radius:50%; background:#5fe891;
    box-shadow:0 0 5px 1px #5fe89188; }
  [data-screen=flat] #bc-frame { box-shadow:0 0 0 1px #000; }
  /* Round the glass at the top only. LFS draws the throttle right up
     to the final pixel in the lower right corner. */
  /* 1990s: the moulded case of a studio monitor, its controls and tally light. */
  [data-screen=nineties] #bc-case::before { border-radius:15px 15px 9px 9px;
    background:linear-gradient(165deg,#565b65,#33363e 34%,#202227 72%,#17181c);
    box-shadow:inset 0 2px 1px #7b818d,inset 2px 0 1px #4d525b,inset 0 -3px 5px #08090b,
      inset 0 0 0 1px #08090b,0 10px 24px #000b; }
  [data-screen=nineties] #bc-frame { border-radius:2% 2% 0 0 / 3.2% 3.2% 0 0;
    box-shadow:0 0 0 3px #040506,0 0 0 6px #121317,0 0 0 7px #4a4e57; }
  [data-screen=nineties] #bc-case::after { left:0; right:0; top:calc(100% + 11px);
    height:calc(var(--chin) - 18px);
    background:
      radial-gradient(circle at calc(100% - 9px) 50%,#ff5a4d 0 2px,#ff5a4d66 2.4px 4.6px,#0000 5px),
      radial-gradient(circle at calc(100% - 30px) 50%,#0b0c0f 0 4.6px,#6a6f7a 5px 5.8px,#0000 6.2px),
      radial-gradient(circle at calc(100% - 48px) 50%,#0b0c0f 0 4.6px,#6a6f7a 5px 5.8px,#0000 6.2px),
      radial-gradient(circle at calc(100% - 66px) 50%,#0b0c0f 0 4.6px,#6a6f7a 5px 5.8px,#0000 6.2px),
      linear-gradient(#b4b9c3,#7d828c) 4px 50% / 44px 5px no-repeat,
      repeating-linear-gradient(90deg,#0c0d10 0 2px,#0000 2px 5px) 62px 50% / min(34%,150px) 9px no-repeat; }
  /* Vintage: a walnut cabinet, a brass trim, the speaker cloth and two dials. */
  [data-screen=vintage] #bc-case::before { border-radius:18px 18px 11px 11px;
    background:
      repeating-linear-gradient(93deg,#0000 0 6px,#2a170a26 6px 8px,#0000 8px 17px,#a26d3d14 17px 18px),
      linear-gradient(172deg,#96633a,#74482a 40%,#4f2f19 82%,#402514);
    box-shadow:inset 0 2px 1px #c99a67,inset 2px 0 1px #a8743f,inset 0 -3px 6px #20110799,
      inset 0 0 0 1px #2a180b,0 10px 24px #000b; }
  [data-screen=vintage] #bc-frame { border-radius:3.2% 3.2% 0 0 / 5% 5% 0 0;
    box-shadow:0 0 0 4px #14100c,0 0 0 6px #c2aa78,0 0 0 7px #7d6a41,0 0 0 9px #2f2015; }
  [data-screen=vintage] #bc-case::after { left:0; right:0; top:calc(100% + 13px);
    height:calc(var(--chin) - 21px);
    background:
      radial-gradient(circle at calc(100% - 12px) 50%,#f3e6c0 0 1.6px,#33271b 2px 7.4px,#cdb680 7.8px 9px,#0000 9.4px),
      radial-gradient(circle at calc(100% - 40px) 50%,#f3e6c0 0 1.6px,#33271b 2px 7.4px,#cdb680 7.8px 9px,#0000 9.4px),
      repeating-linear-gradient(90deg,#d8c79a 0 1px,#5a4631 1px 3px) 2px 50% / min(58%,330px) 13px no-repeat; }
  main.bc-mini:not([data-fullscreen]) :is([data-screen=nineties],[data-screen=vintage]) #bc-case::after {
    display:none; }
  /* The glass: a soft reflection and a darker edge. Scan lines only at full size. */
  [data-screen=vintage] #bc-frame::after, [data-screen=nineties] #bc-frame::after {
    content:""; position:absolute; inset:0; pointer-events:none; border-radius:inherit; }
  [data-screen=vintage] #bc-frame::after {
    background:radial-gradient(ellipse at 30% -24%,#fff5dc38,transparent 58%);
    box-shadow:inset 0 0 3.4cqw #1f120d70,inset 0 .4cqw 1cqw #160f0b4d; }
  [data-screen=nineties] #bc-frame::after {
    box-shadow:inset 0 0 1.6cqw #06101d8c;
    background:radial-gradient(ellipse at 24% -30%,#ffffff1c,transparent 55%),
      repeating-linear-gradient(transparent 0 2px,#0b122412 2px 3px); }
  main.bc-mini [data-screen=nineties] #bc-frame::after {
    background:radial-gradient(ellipse at 24% -30%,#ffffff1c,transparent 55%); }
  @container picture (width < 850px) {
    #bc-event-strap { max-width:88%; }
  }
  @container picture (width < 520px) {
    #bc-event-strap { max-width:100%; }
    #bc-event-strap > * { padding:.24em .36em; }
    #bc-event-strap:not([data-kind=battle],[data-kind=fastest]) > span { white-space:normal; }
  }
  @container picture (height < 212px) {
    #bc-event-strap { font-size:9px; }
  }
  @container picture (width < 280px) {
    #bc-event-strap::before, #bc-event-strap::after { display:none; }
  }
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
  #bc-range { width:100%; accent-color:var(--accent); cursor:pointer; margin:0; min-height:26px; }
  #bc-range:disabled { cursor:default; }
  #bc-times { display:flex; gap:10px; align-items:center; white-space:nowrap; }
  #bc-clock { font:600 14px var(--figures); color:var(--me); }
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
  #bc-enlarge[aria-expanded=true] .bc-expand, #bc-enlarge[aria-expanded=false] .bc-shrink,
  main.bc-mini #broadcast :is(#bc-layers,#bc-mini-option,#bc-board,#bc-cam,#bc-transport),
  main.bc-mini:not(.bc-engineer) #broadcast :is(#bc-share,#bc-pair),
  main.bc-mini:not(.bc-ready,.bc-engineer) #bc-note { display:none; }
  main.bc-mini #broadcast h2 { gap:5px; padding:5px 8px; }
  main.bc-mini #broadcast button { padding:4px 8px; font-size:12px; }
  main.bc-mini .bc-heading { font-size:12px; }
  main.bc-mini #bc-stage { min-height:0; }
  main.bc-engineer #bc-pair { font-variant-numeric:tabular-nums; }
  #broadcast #bc-enlarge { color:var(--me); }
  #broadcast #bc-fullscreen { width:var(--bc-size); padding:4px; }
  @container player (width < 400px) {
    #broadcast #bc-enlarge span, #broadcast #bc-stop span { position:absolute; width:1px;
      height:1px; overflow:hidden; clip-path:inset(50%); white-space:nowrap; }
    #broadcast :is(#bc-enlarge,#bc-stop) { width:var(--bc-size); padding:4px; }
  }
  @container player (width < 350px) {
    #bc-layers #bc-layer-label { position:absolute; width:1px; height:1px; overflow:hidden;
      clip-path:inset(50%); white-space:nowrap; }
    #bc-layers summary { width:var(--bc-size); padding:4px; }
  }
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
    #bc-layers div { max-height:min(56vh,calc(max(190px,56cqw) + 108px)); }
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
  @media (min-width:520px) and (max-width:1000px) and (max-height:480px) {
    /* Put the tools beside a connected picture. Leave the pairing form,
       the full-screen drawer and the timing tabs in their own layouts. */
    main[data-view=broadcast]:not([data-fullscreen]):has(#bc-intro[hidden]) { container-type:size; }
    main[data-view=broadcast]:not([data-fullscreen]) #broadcast:has(#bc-intro[hidden]) {
      --tools:clamp(236px,32vw,290px); position:relative; display:grid;
      grid-template-columns:minmax(0,1fr) var(--tools); }
    main[data-view=broadcast]:not([data-fullscreen]) #bc-stage:has(#bc-intro[hidden]) {
      grid-area:1 / 1; aspect-ratio:auto;
      min-height:min(100cqh - 2px,(100cqw - var(--tools)) * .5625 + var(--caption-height) + 1px); }
    main[data-view=broadcast]:not([data-fullscreen]) #broadcast h2:has(#bc-sound:not([hidden])) {
      grid-area:1 / 2; position:static; align-content:center; justify-content:space-between;
      gap:4px; padding:5px 7px; }
    main[data-view=broadcast] #broadcast:has(#bc-intro[hidden]) :is(#bc-enlarge,#bc-stop),
    main[data-view=broadcast] #bc-layers summary { width:var(--bc-size); padding:4px; }
    main[data-view=broadcast] #broadcast:has(#bc-intro[hidden]) :is(#bc-enlarge,#bc-stop) span,
    main[data-view=broadcast] #bc-layer-label {
      position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); white-space:nowrap; }
    main[data-view=broadcast] #bc-layers div { top:6px; right:calc(var(--tools) + 6px);
      width:min(298px,calc(100% - var(--tools) - 12px)); max-height:calc(100cqh - 14px); }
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
    main.bc-mini[data-view=overview]:not(.no-driver,.bc-ready,.remote-hold) {
      grid-template-rows:minmax(150px,1fr) max-content; }
    main.bc-mini[data-view=overview]:not(.bc-ready,.remote-hold) #timing {
      grid-area:1 / 1 / -1; display:flex; flex-direction:column;
      gap:var(--gap); min-height:0; min-width:0; overflow:auto; }
    main.bc-mini[data-view=overview]:not(.bc-ready) #board { min-height:160px; }
    main.bc-mini[data-view=overview] #driver { grid-area:2 / 2; }
    main.bc-mini[data-view=overview] #driver h2 { padding-block:4px; }
    main.bc-mini[data-view=cards] #detail, main.bc-mini[data-view=camera] #camera-panel {
      grid-area:1 / 1; min-height:0; }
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
  main.bc-mini.bc-ready:is([data-view=overview],[data-view=driver],[data-view=camera]) { grid-template-rows:auto minmax(295px,1fr); }
  main.bc-mini.bc-ready[data-view=overview]:not(.no-driver) {
    grid-template-rows:auto minmax(240px,1fr) auto; }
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
    #bc-layers label { min-height:42px; }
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
      <label id="bc-mini-option" hidden><input id="bc-mini-toggle" type="checkbox" checked><span id="bc-mini-label"></span></label>
      <details id="bc-layers" hidden>
        <summary>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m2 8 10-5 10 5-10 5zM2 12l10 5 10-5M2 16l10 5 10-5"/></svg>
          <span id="bc-layer-label"></span>
        </summary>
        <div>
          <label><input id="bc-on-air-toggle" type="checkbox" checked><span id="bc-on-air-label"></span></label>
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
      <div id="bc-on-air" hidden>
        <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="5" width="14" height="14" rx="3"/><path d="M18 10l5-4v12l-5-4z"/></svg>
        <span id="bc-on-air-name" dir="auto"></span>
      </div>
      <div id="bc-fit">
        <div id="bc-case" aria-hidden="true"></div>
        <div id="bc-frame" hidden>
          <video id="bc-live" muted playsinline disablepictureinpicture hidden></video>
          <video id="bc-delay" muted playsinline disablepictureinpicture hidden></video>
          <div id="bc-graphics" hidden>
            <div class="bc-graphic" id="bc-event-strap"></div>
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
    const rows = state.rows.map(({prior_clocks,trace,...row}) => row);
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
  let firstSample = true, away = false, rejoin = false, viewerEndedAt = -Infinity;
  const reopen = $("view-broadcast"), enlarge = $("bc-enlarge");
  const panel = $("broadcast"), intro = $("bc-intro");
  const bar = $("bc-transport"), slider = $("bc-range"), note = $("bc-note");
  const clock = $("bc-clock"), play = $("bc-play"), startVideo = $("bc-start");
  const board = $("bc-board"), cameras = $("bc-cam"), history = $("history");
  const screen = $("bc-fullscreen"), stage = $("bc-stage");
  const layers = $("bc-layers");
  const mini = $("bc-mini-toggle");
  const withAudio = $("bc-audio"), sound = $("bc-sound"), help = $("bc-help");
  const quality = receivedQuality($("bc-live"), $("bc-quality"));
  const active = () => workspace.dataset.view === "broadcast";
  const canStartHere = () => !away && driver !== null && !active() && (driver || mini.checked)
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
    // The host can retire the media before our next timing response arrives.
    if (remote?.engineer && paired && !p.connected) viewerEndedAt = performance.now();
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
  $("bc-layer-label").textContent = say("bc_layers");
  layers.querySelector?.("summary")?.setAttribute("title",say("bc_layers"));
  $("bc-auto-label").textContent = say("bc_auto");
  $("bc-battle-label").textContent = say("battles");
  $("bc-pits-label").textContent = say("bc_pits");
  $("bc-on-air-label").textContent = say("cam_on_air");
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
  // graphics and the existing permission-checked LFS camera controls.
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
  function screenChanged() {
    const element = nativeElement();
    if (full && (!element || (element !== workspace && element !== document.documentElement))) {
      fullscreen(false); refresh();
    }
  }
  window.addEventListener("fullscreenchange",screenChanged);
  window.addEventListener("webkitfullscreenchange",screenChanged);
  window.addEventListener("keydown",event => {
    if (!full && layers.open && event.key === "Escape" && event.target?.tagName !== "SELECT") {
      layers.open = false;
      layers.querySelector?.("summary")?.focus({preventScroll:true});
      return;
    }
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
    showSubject(null);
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
      $("bc-mini-option").hidden = driver;
      if (driver) {
        cameras.hidden = board.hidden = bar.hidden = true;
        controls = drawer = false;
        operator = post = null;
      }
      layers.open = false;
      help.setAttribute("aria-expanded","false");
      showSubject(null);
      $("bc-graphics").hidden = layers.hidden = true;
      applyStyle();
      describeView();
    }
    if (away) return;
    if (rejoin) {
      rejoin = false;
      void peer.join();
    } else if (firstSample && (frame.live || (remote && s.waiting_driver))) {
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
    return {missingTiming:true,live:false,me:null,rows:[],battles:[],fastest:null,flags:{finish:false,yellow:[]},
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
  function change(time, pause, event = null) {
    const t = timing();
    if (!t.ready) return;
    stopMapMotion();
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
    // when rewound. Tracked drivers, map focus and pending cuts never supply a name.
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
    if (!away && (active() || canStartHere()) && !v.active && !choosing && !receiving) void checkHost();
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
  return {sample, pick, viewChanged, access, refresh, cue, lost, stop, needsLog, attachLog,
    entries:() => {
      if (!active()) return logEntries;
      const v = video.state();
      return v.delayed ? (pick(last,v)?.pastLog || []) : logEntries;
    },
    delayed:() => active() && video.state().delayed};
}
"""
