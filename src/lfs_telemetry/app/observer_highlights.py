"""Session highlights, timing comparisons and event history for the Observer page.

Inline assets ship with the application and require no additional web dependencies.
"""

# Cards, standings badges and the spectator canvas share one palette.
PAIR_COLOURS = {"A": "#4d95ff", "B": "#fc47d9", "C": "#28defe", "D": "#c89cff"}
_PAIR_STYLE = "".join(
    f"  .side-{side.lower()} {{ --pair-color: {colour}; }}\n"
    for side, colour in PAIR_COLOURS.items()
)

HIGHLIGHT_STYLE = (
    _PAIR_STYLE
    + r"""
  #history { flex: none; border-top: 1px solid var(--line); }
  .history-head { display: flex; padding: 8px var(--pad); align-items: center; gap: 8px;
    background: var(--tile); font-size: 12px; color: var(--dim); }
  .history-head svg { color: var(--accent); }
  #log-label { color: var(--text); margin: 0; font: 650 12px var(--title-font); text-transform: uppercase;
    letter-spacing: .06em; }
  .history-head label { margin-left: auto; cursor: pointer; display: inline-flex; gap: 6px; align-items: center; }
  #log-key { margin: 0; accent-color: var(--me); }
  #session-log { margin: 0; max-height: clamp(54px,19cqh,188px); overflow: auto; overscroll-behavior: contain;
    padding: 0 12px; list-style: none; font-size: 13px; }
  #session-log li { display: grid; align-items: baseline; gap: 8px; padding: 5px 0;
    grid-template-columns: auto minmax(0,1fr); overflow-wrap: anywhere; }
  @container map (height < 405px) {
    .history-head { padding-block: 4px; }
    #session-log { font-size: 12px; max-height: 54px; }
  }
  #session-log li + li { border-top: 1px solid var(--line); }
  #session-log li:only-child:has(>span:only-child) { display: block; color: var(--dim); }
  #session-log small { display: inline-block; font: 600 12px/1.45 var(--font); color: var(--dim);
    white-space: nowrap; padding: 1px 5px; background: var(--tile); border-radius: 4px; }
  #session-log b { font-weight: 600; }
  #session-log strong { font-weight: 400; color: var(--text); }
  #session-log .leader { color: var(--me); }
  #session-log .handover { color: var(--accent); font-weight: 600; }
  #session-log .repair { color: var(--repair); }
  #session-log .caution { color: var(--yellow); }
  #session-log .fastest { color: var(--purple); }
  #session-log .incident { color: var(--impact); }
  #session-log .object { color: var(--object); }
  #session-log .wall { color: var(--wall); }
  #session-log .off-course { color: var(--off-course); }
  #session-log .retired { color: var(--retired); }
  #session-log .blue { color: var(--blue-flag); }
  #session-log .sanction { color: var(--penalty); }
  #session-log .done { color: var(--good); }
  #highlights { flex: none; border-bottom: 1px solid var(--line); background: var(--panel); }
  #highlight-title { cursor: pointer; color: var(--me); font-size: 12px; font-weight: 600;
    padding: 5px 12px; letter-spacing: .04em; text-transform: uppercase; }
  #picks { display: grid; grid-template-columns: repeat(auto-fit, minmax(0, 1fr)); gap: 6px;
    padding: 0 9px 7px; }
  .pick { min-width: 0; background: var(--tile); border-left: 2px solid var(--accent);
    border-radius: 3px; padding: 4px 8px; font-size: 13px; }
  .pick-top, .pick-data { display: flex; align-items: baseline; min-width: 0; gap: 5px; }
  .pick-top small { color: var(--me); font: 650 14px var(--figures); }
  .pick button { min-width: 0; text-align: left; background: none; border: 0; padding: 0;
    font: 600 13px/1.5 var(--font); color: var(--text); white-space: nowrap;
    overflow: hidden; text-overflow: ellipsis; cursor: pointer; }
  .pick button:hover, .pick button:focus-visible { text-decoration: underline; }
  .pick-top span, .pick-data { color: var(--dim); }
  .pick-data { gap: 8px; white-space: nowrap; font-size: 12px; justify-content: space-between; }
  .pick-data b { color: var(--text); font: 650 15px var(--figures); }
  .pick-data .good { color: var(--good); }
  .pick-data .bad { color: var(--bad); }
  .pick-data .fastest { color: var(--purple); }
  .grid-delta { position: absolute; top: 50%; right: 12px; transform: translateY(-50%);
    font: 600 12px var(--figures); }
  .grid-delta.up { color: var(--good); }
  .grid-delta.down { color: var(--bad); }
  .has-grid .pos { min-width: 64px; padding-left: 10px; padding-right: 35px; }
  /* The four fixed map colours need a dark backdrop or dark lettering in either mode. */
  :root { --pair-ink: #0b1119; }
  .notice.compare { color: var(--pair-color); background: var(--pair-ink); border-color: currentColor;
    justify-content: center; min-width: 18px; font: 700 12px var(--figures); }
  .choice, .follow-choice { display: flex; flex: 1; align-items: center; min-width: 0; gap: 5px; }
  .follow-choice { margin-left: auto; flex: 0 1 300px; margin-block: -5px; }
  #follow-label { text-transform: none; letter-spacing: normal; color: var(--dim); }
  #full-map { margin-left: 0; }
  .choice select, .follow-choice select { flex: 1; width: 0; min-width: 0; color: var(--text);
    background: var(--field); border: 1px solid var(--outline); border-radius: 5px; cursor: pointer;
    font: 600 13px var(--font); padding: 3px 4px; min-height: 28px; text-overflow: ellipsis; }
  select:is(:hover,:focus-visible) { border-color: var(--pair-color,var(--me)); }
  .choice:has([aria-pressed=true]) select { border-color: var(--pair-color); }
  .choice button {
    background: var(--pair-ink); font: 700 13px var(--figures); color: var(--pair-color);
    border: 1px solid var(--outline); border-radius: 5px; cursor: pointer; min-width: 28px; height: 28px; }
  .choice button[aria-pressed=true] { background: var(--pair-color); color: var(--pair-ink); }
  .choice button:hover:enabled { border-color: var(--pair-color); }
  .choice button:disabled { opacity: .7; cursor: default; }
  #detail-body { flex: none; display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: 14px; }
  #detail-body[data-count="1"] { grid-template-columns: minmax(0,1fr); }
  #detail article { min-width: 0; margin-top: 8px; border-top: 2px solid var(--pair-color);
    padding-top: 6px; container: card / inline-size; }
  .card-top, .detail-live { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px; }
  .card-side { color: var(--pair-color); font: 700 15px var(--figures); }
  .tracked-name { min-width: 0; overflow: hidden; white-space: nowrap; text-overflow: ellipsis;
    flex: 1 1 100px; font: 650 15px var(--font); }
  .card-top span:empty { display: none; }
  .detail-live b { font: 700 18px var(--figures); }
  .detail-live small { font: 600 12px var(--font); }
  .detail-live b small, .crossing, .own-best { color: var(--dim); }
  .crossing, .own-best { display: flex; flex-wrap: wrap; justify-content: space-between;
    font-size: 12px; margin-top: 4px; gap: 2px 6px; }
  .own-best b { color: var(--text); font: 700 13px var(--figures); }
  .readings { display: grid; gap: 5px; grid-template-columns: repeat(auto-fit,minmax(min(100%,290px),1fr)); }
  .matchup { table-layout: fixed; font-size: clamp(13px,4cqw,16px); border-top: 1px solid var(--line); }
  .matchup :is(th,td) { position: static; background: none; border: 0; padding: 1px 3px; }
  .matchup thead th { color: var(--dim); font-size: 11px; padding-top: 4px; font-weight: 500; text-transform: uppercase; }
  .matchup th:first-child { width: 48px; text-align: left; padding-left: 0; }
  .matchup tbody th, .card-top small span, .comparison span, .crossing span span {
    color: var(--pair-color); font-size: 12px; font-weight: 600; }
  .matchup tbody tr:first-child th,
  :is(.card-top small,.comparison,.crossing) span:is(.side-a,.side-b,.side-c,.side-d) {
    background: var(--pair-ink); border-radius: 3px; padding-inline: 3px; }
  :root[data-mode="light"] .notice.compare,
  :root[data-mode="light"] .matchup tbody tr:first-child th,
  :root[data-mode="light"] :is(.card-top small,.comparison,.crossing) span:is(.side-a,.side-b,.side-c,.side-d) {
    background: var(--pair-color); color: var(--pair-ink); }
  .matchup td { font: 650 1em var(--figures); }
  .matchup tbody tr:first-child td { font-weight: 700; }
  .matchup .comparison { font-size: .92em; color: var(--dim); }
  .trace:not(:empty) { display: flex; gap: 2px 8px; align-items: center;
    border-top: 1px solid var(--line); margin-top: 5px; padding-top: 4px; flex-wrap: wrap;
    font-size: 12px; color: var(--dim); }
  .trace svg { height: 29px; width: clamp(78px,27%,150px); color: var(--me); }
  .trace polyline { stroke-width: 1.8; }
  .trace circle { fill: currentColor; stroke: var(--panel); stroke-width: 1; }
  .trace .edge { font: 600 13px var(--figures); color: var(--text); }
  .trace .end { margin-left: auto; }
  .offline :is(#highlights,.trace,.crossing) { display:none; }
  @container card (width < 400px) {
    .detail-meta { gap: 2px 8px; font-size: 12px; }
    .trace { justify-content: space-between; }
    .trace > :first-child { width: 100%; }
    .trace .end { display: none; }
  }
  @container card (width < 315px) {
    .card-top, .detail-live { gap: 4px; }
    .matchup :is(th,td) { padding-inline: 1px; }
    .matchup thead th { font-size: 10px; }
    .matchup th:first-child { width: 38px; }
    .matchup .comparison th span { font-size: 11px; }
    .detail-live small, .detail-live small span { font-size: 11px; }
    .detail-live b { font-size: 16px; }
  }
  @container map (width < 428px) {
    #map h2 { gap: 5px; padding-inline: 8px; }
    #h-map { display:none; }
    .follow-choice { flex: 1; }
    #full-map { font-size: 11px; padding-inline: 4px; }
  }
  @container board (width < 490px) {
    .detail-head { gap: 4px; }
    .choice { gap: 2px; }
    .choice select { font-size: 12px; padding-inline: 0; }
  }
  @media (pointer:coarse) {
    .choice select, .choice button, .follow-choice select { min-height: 34px; }
  }
  /* The selector and its live values occupy the same named column, even
     with empty slots. Keep the native selects mounted across view changes. */
  #card-heading, #cards-intro, .brief { display: none; }
  .tracking-grid { display: contents; }
  main[data-view=overview] #detail { padding: 8px; }
  main[data-view=overview] #detail :is(.trace,.card-data,.tracked-name,.card-side) { display:none; }
  main[data-view=overview] .tracking-grid { display: grid; column-gap: 8px;
    grid-template-columns: repeat(4,minmax(0,1fr)); grid-template-areas: "a b c d" "va vb vc vd"; }
  main[data-view=overview] :is(.detail-head,#detail-body) { display: contents; }
  .choice.side-a { grid-area: a; } #card-a { grid-area: va; }
  .choice.side-b { grid-area: b; } #card-b { grid-area: vb; }
  .choice.side-c { grid-area: c; } #card-c { grid-area: vc; }
  .choice.side-d { grid-area: d; } #card-d { grid-area: vd; }
  main[data-view=cards] .choice, main[data-view=cards] #detail article { grid-area: auto; }
  main[data-view=overview] .choice { background: var(--tile); padding: 5px;
    border-radius: 7px 7px 0 0; border-top: 2px solid var(--pair-color); }
  main[data-view=overview] .choice button { border: 0; min-width: 24px; padding: 2px; font-size: 15px; }
  main[data-view=overview] .choice button:enabled:hover { box-shadow: inset 0 0 0 1px var(--pair-color); }
  main[data-view=overview] .choice select { background: var(--panel); border-color: var(--line); }
  main[data-view=overview] .choice select:is(:hover,:focus-visible) { border-color: var(--pair-color); }
  main[data-view=overview] #detail article { display: flex; align-items: flex-end; justify-content: space-between;
    padding: 0 9px 7px; gap: 4px; background: var(--tile); margin: 0; border: 0; border-radius: 0 0 7px 7px; }
  main[data-view=overview] .card-top { gap: 2px 6px; flex-direction: row-reverse; justify-content: flex-end; }
  main[data-view=overview] .brief { display: flex; align-items: end; gap: 16px; text-align: right; }
  main[data-view=overview] .brief .fact { border: 0; padding: 0; }
  main[data-view=overview] .detail-live b { display: flex; flex-direction: column-reverse; }
  main[data-view=overview] #detail :is(.detail-live b,.brief .v) { font: 650 clamp(14px,9cqw,18px)/1.2 var(--figures); }
  main[data-view=overview] #detail :is(.detail-live b small,.brief .k) { font: 600 11px/1.5 var(--font);
    color: var(--dim); text-transform: uppercase; letter-spacing: .04em; }
  @container card (width < 290px) {
    main[data-view=overview] .brief .fact:last-child { display: none; }
  }
  @container board (width < 675px) {
    main[data-view=overview] .tracking-grid { grid-template-columns: repeat(2,minmax(0,1fr));
      grid-template-areas: "a b" "va vb" "c d" "vc vd"; }
    main[data-view=overview] .choice:is(.side-c,.side-d) { margin-top: 6px; }
    main[data-view=overview] .choice { padding: 3px; }
    main[data-view=overview] #detail article { padding: 0 6px 4px; }
  }
  /* Match the number of columns to the usable width beside the standings. */
  main[data-view=cards] #detail { background: var(--field); padding: clamp(12px,1.35vw,22px); }
  main[data-view=cards] #card-heading { display: flex; align-items: center; gap: 14px; margin-bottom: 8px; }
  #cards-title { margin: 0; font: 700 22px var(--title-font); }
  #cards-tip { color: var(--dim); font-size: 13px; }
  #cards-compact { display: inline-flex; align-items: center; flex: none; gap: 7px; margin-left: auto;
    background: var(--panel); border: 1px solid var(--outline); border-radius: 6px; padding: 6px 10px;
    font: 600 13px var(--font); color: var(--dim); cursor: pointer; min-height: 34px; }
  #cards-compact:is(:hover,:focus-visible,[aria-pressed=true]) {
    color: var(--accent); border-color: var(--accent); }
  #cards-compact[aria-pressed=true] { background: var(--active); }
  #cards-compact svg { width: 16px; height: 16px; }
  main[data-view=cards] #cards-intro { display: flex; flex: 1; }
  main[data-view=cards] .detail-head { gap: 10px; grid-template-columns: repeat(4,minmax(0,1fr));
    position: sticky; top: calc(-1 * clamp(12px,1.35vw,22px)); z-index: 1;
    padding-block: 8px; background: var(--field); }
  main[data-view=cards] .choice select { min-height: 38px; font-size: 15px; padding-inline: 8px; }
  main[data-view=cards] .choice button { min-width: 34px; height: 38px; }
  main[data-view=cards] #detail-body { margin-top: 10px; }
  main[data-view=cards] #detail article { margin: 0; padding: clamp(12px,1.25vw,22px);
    background: var(--panel); border-radius: 6px 6px 10px 10px; }
  :is(main[data-view=cards],.tracking) .card-top { gap: 8px; padding-bottom: 12px; }
  main[data-view=cards] .detail-live { order: 2; flex: 1 0 100%; }
  :is(main[data-view=cards],.tracking) .detail-meta { align-content: start; line-height: 1.6;
    margin: 0 0 13px; gap: 4px 5px; font-size: 13px; }
  main[data-view=cards] .detail-live b { font-size: 25px; }
  :is(main[data-view=cards],.tracking) .card-side { display: grid; place-items: center; width: 26px; height: 26px;
    border-radius: 6px; color: var(--pair-ink); background: var(--pair-color); font-size: 17px; }
  main[data-view=cards] .tracked-name { font-size: clamp(15px,1vw,18px); }
  main[data-view=cards] .detail-live { gap: 4px 12px; }
  main[data-view=cards] .detail-live > small { color: var(--dim); border-left: 1px solid var(--line); padding-left: 9px; }
  :is(main[data-view=cards],.tracking) .detail-meta > span:not(.row-signals) {
    color: var(--text); padding: 2px 7px; border-radius: 5px; background: var(--tile); }
  :is(main[data-view=cards],.tracking) .matchup tbody tr:first-child { background: var(--raised); }
  :is(main[data-view=cards],.tracking) .matchup tbody tr:first-child th { padding-left: 6px; border-radius: 5px 0 0 5px; }
  :is(main[data-view=cards],.tracking) .matchup tbody tr:first-child td:last-child { border-radius: 0 5px 5px 0; }
  main[data-view=cards] .matchup tbody tr.comparison { background: none; }
  main[data-view=cards] .matchup .comparison + .comparison > * { border-top: 1px solid var(--line); }
  main[data-view=cards] .readings { gap: 12px; grid-template-columns: minmax(0,1fr); }
  main[data-view=cards] .matchup { font-size: clamp(15px,4cqw,20px); }
  main[data-view=cards] .matchup :is(td,th) { padding-block: clamp(3px,.7vh,8px); }
  main[data-view=cards] .matchup thead th { letter-spacing: .04em; font-size: 12px; }
  main[data-view=cards] .matchup .comparison { font-size: .85em; }
  /* Align times and differences whenever four signed splits fit. The
     switch to two cards at 645px briefly makes each column narrower. */
  @container board (380px <= width < 645px) or (width >= 765px) {
    main[data-view=cards] .matchup .comparison { font-size: 1em; }
    main[data-view=cards] .matchup .comparison td { line-height: 1.04; }
  }
  main[data-view=cards] .crossing, main[data-view=cards] .own-best { font-size: 13px; margin-top: 10px; }
  main[data-view=cards] .trace:not(:empty) { margin-top: 15px; padding-top: 12px; gap: 6px 10px; }
  main[data-view=cards] .trace > :first-child { color: var(--dim); width: 100%; }
  main[data-view=cards] .trace svg { flex: 1; height: clamp(42px,6.5vh,80px); }
  main[data-view=cards] .trace .end { width: 100%; display: block; text-align: right; }
  main[data-view=cards] .trace .edge { font-size: 16px; }
  main[data-view=cards] #detail .fact .v { font-size: clamp(17px,3cqw,24px); }
  main[data-view=cards] .sectors { margin-top: 20px; }
  main[data-view=cards] .sectors th { padding-block: 12px; }
  /* Keep timing rows level across cards with different penalties or references. */
  @supports (grid-template-rows: subgrid) {
    @container board (width >= 645px) {
      main[data-view=cards] #detail-body:not([data-count="1"]) { row-gap: 0; }
      main[data-view=cards] #detail-body:not([data-count="1"]) article {
        container-type: normal; display: grid; grid-template-columns: minmax(0,1fr);
        grid-row: span 7; grid-template-rows: subgrid; row-gap: 0;
        margin-bottom: 14px; align-items: start; }
      main[data-view=cards] #detail-body:not([data-count="1"]) .card-data {
        display: grid; grid-template-columns: minmax(0,1fr); grid-row: 2 / 7;
        grid-template-rows: subgrid; row-gap: 0; }
      main[data-view=cards] #detail-body:not([data-count="1"]) .matchup {
        font-size: clamp(14px,var(--table-size,1.8cqw),20px); }
      main[data-view=cards] #detail-body:not([data-count="1"]) .card-top {
        container: card / inline-size; }
      main[data-view=cards] #detail-body:not([data-count="1"]) .readings {
        grid-row: 2 / 4; grid-template-rows: subgrid; row-gap: 0; align-items: start; }
      main[data-view=cards] #detail-body:not([data-count="1"]) .matchup + .matchup { margin-top: 12px; }
      main[data-view=cards] #detail-body:not([data-count="1"]) .own-best { grid-row: 5; }
      main[data-view=cards] #detail-body:not([data-count="1"]) .trace { grid-row: 7; }
    }
  }
  @container board (width >= 1000px) {
    main[data-view=cards] #detail-body[data-count="3"] {
      --table-size: 1.24cqw; grid-template-columns: repeat(3,minmax(0,1fr)); }
  }
  @container board (width >= 1340px) {
    main[data-view=cards] #detail-body[data-count="4"] {
      --table-size: 1cqw; grid-template-columns: repeat(4,minmax(0,1fr)); }
  }
  @container board (width < 860px) {
    main[data-view=cards] .detail-head { grid-template-columns: repeat(2,minmax(0,1fr)); }
  }
  @container board (width < 645px) {
    main[data-view=cards] #detail-body { grid-template-columns: minmax(0,1fr); }
    main[data-view=cards] .detail-head { gap: 5px; }
    main[data-view=cards] .choice button { min-width: 32px; padding: 2px; }
    main[data-view=cards] .choice select { font-size: 13px; padding-inline: 2px; }
  }
  @media (min-width: 1001px) and (max-height: 800px) {
    main[data-view=cards] #card-heading { margin-bottom: 10px; }
    main[data-view=cards] #detail-body { margin-top: 10px; }
    main[data-view=cards] .card-top { padding-bottom: 6px; }
    main[data-view=cards] .matchup :is(td,th) { padding-block: 4px; }
    main[data-view=cards] .detail-meta { margin-bottom: 7px; }
    main[data-view=cards] .trace:not(:empty) { padding-top: 8px; margin-top: 10px; }
  }
  @media (max-width: 1000px) {
    main[data-view=cards] #card-heading { gap: 6px; margin: 0; }
    #cards-tip { display: none; }
    #cards-title { font-size: 17px; }
    #cards-compact { padding-inline: 7px; }
    main[data-view=cards] .detail-head { top: -12px; }
    main[data-view=cards] #detail-body { margin-top: 6px; }
    main[data-view=cards] .matchup :is(td,th) { padding-block: 3px; }
    main[data-view=cards] .detail-meta { font-size: 13px; margin-bottom: 8px; }
  }
  @media (max-width: 1000px) and (max-height: 500px) {
    main[data-view=cards] .detail-head { position: static; }
    main[data-view=cards] #detail { padding: 6px 8px; }
    @container board (width >= 490px) {
      main[data-view=cards] .detail-head { grid-template-columns: repeat(4,minmax(0,1fr)); padding-block: 4px; }
      main[data-view=cards] .choice { gap: 3px; }
      main[data-view=cards] .choice button { min-width: 28px; }
    }
    main.bc-ready[data-view=cards] #detail { min-height: min(74dvh,360px); }
  }
  @container card (width < 360px) {
    main[data-view=cards] .matchup { font-size: 14px; }
    main[data-view=cards] .detail-live b { font-size: 18px; }
    main[data-view=cards] .card-top { gap: 4px; }
  }
  /* The compact view reuses the driver's own rows and timing colours. */
  main[data-view=cards] #detail-body.compact article { padding: 12px; }
  :is(#detail-body.compact,.tracking) .card-top { align-items: center; padding-bottom: 7px; }
  :is(#detail-body.compact,.tracking) .detail-live { flex: 0 0 auto; margin-left: auto; }
  :is(#detail-body.compact,.tracking) .detail-live b { font-size: 20px; }
  :is(#detail-body.compact,.tracking) .detail-meta { min-height: 0; margin-bottom: 8px; align-items: center; }
  :is(#detail-body.compact,.tracking) .row-signals { flex-wrap: wrap; }
  #detail-body.compact .matchup :is(td,th) { padding-block: 4px; }
  :is(#detail-body.compact,.tracking) .matchup + .matchup { margin-top: 6px; }
  :is(#detail-body.compact,.tracking) .readings { gap: 6px; }
  @container card (width < 320px) {
    :is(#detail-body.compact,.tracking) .detail-live b { font-size: 16px; }
    :is(#detail-body.compact,.tracking) .tracked-name { flex-basis: 60px; }
  }
  /* The engineer reads those cards beside the observed driver, and the map is in
     both of the views left: neither needs a tab. A narrow screen shows one thing
     at a time, so there the map keeps its own. */
  body:has(main.bc-engineer) #views [data-view=cards] { display: none; }
  @media (min-width: 1001px) {
    body:has(main.bc-engineer) #views [data-view=map] { display: none; }
  }
  .tracking { grid-area: tracked; container: tracking / inline-size; }
  .tracking article { min-width: 0; container: card / inline-size; padding: 8px 9px;
    background: var(--panel); border-top: 2px solid var(--pair-color); border-radius: 6px 6px 8px 8px; }
  .tracking .matchup :is(td,th) { padding-block: 2px; }
  .tracking .matchup th:first-child { width: 24px; }
  #tracked-cards { display: grid; gap: 8px; margin-top: 8px; }
  #tracking-hint { margin: 7px 0 0; color: var(--dim); font-size: 13px; }
  @container tracking (width >= 430px) {
    #tracked-cards:not([data-count="1"]) { grid-template-columns: repeat(2,minmax(0,1fr)); }
  }
  @container tracking (width >= 660px) {
    #tracked-cards[data-count="3"] { grid-template-columns: repeat(3,minmax(0,1fr)); }
  }
  @container tracking (width >= 880px) {
    #tracked-cards[data-count="4"] { grid-template-columns: repeat(4,minmax(0,1fr)); }
  }
  #board .scroll { min-height: 100px; }
  @container board (max-width: 485px) {
    #board-hint { display: none; }
  }
  @container board (max-width: 600px) {
    #picks { grid-template-columns: 1fr; gap: 3px; }
    .pick { display: flex; justify-content: space-between; align-items: baseline; gap: 5px; }
    .pick-data { gap: 5px; flex: none; }
  }
  @container board (max-width: 390px) {
    .pick { padding-inline: 5px; }
    .pick-data, .pick-data b { font-size: 11px; }
  }
"""
)

HIGHLIGHT_SCRIPT = r"""
function gridLabel(r) {
  return say("grid", {pos:r.grid_pos}) + (r.grid_pos === r.pos ? "" : " · Δ " + signed(r.grid_pos - r.pos, 0));
}
function gridDelta(r) {
  if (!(r.grid_pos > 0 && r.pos > 0) || r.grid_pos === r.pos) return "";
  const places = r.grid_pos - r.pos;
  const label = esc(gridLabel(r));
  return `<span class="grid-delta ${places > 0 ? "up" : "down"}" title="${label}"`
    + ` aria-label="${label}">${signed(places, 0)}</span>`;
}

// A green sector in isolation does not mean the driver is up on a lap.
// Compare the timed prefix to the same part of one actual, complete lap.
function splitGain(r, baseline, count) {
  const ref = baseline?.best_lap_sectors_ms, current = r.current_sectors;
  if (!current?.length || current.length >= count || ref?.length !== count ||
      ref.some(ms => !(ms > 0)) || ref.reduce((a,b) => a+b, 0) !== baseline.best_ms ||
      current.some(s => !(s?.ms > 0))) return null;
  return current.reduce((sum, s, i) => sum + s.ms - ref[i], 0);
}

function improvingLaps(state) {
  const {mode, sectors} = state.session;
  if (!state.live || !sectors || (mode !== "practice" && mode !== "qualifying")) return [];
  const leader = mode === "qualifying" ? state.rows.find(row => row.pos === 1) : null;
  const picks = [];
  for (const r of state.rows) {
    if (!driverKey(r) || !r.current_sectors?.length || r.pit || r.finished ||
        r.events?.retired || r.events?.off_path) continue;
    const pb = splitGain(r, r, sectors), pole = splitGain(r, leader, sectors);
    if (pb < 0 || pole < 0) picks.push({r, pb, pole, n:r.current_sectors.length});
  }
  picks.sort((a,b) => Number(b.pole < 0) - Number(a.pole < 0)
    || b.n - a.n || (a.pole < 0 ? a.pole - b.pole : a.pb - b.pb) || a.r.pos - b.r.pos);
  return picks.slice(0, 3);
}

function pickDriver(r) {
  const name = esc(r.name);
  return `<button type="button" data-driver="${driverKey(r)}" aria-controls="rows track-map" title="${name}">${paintedName(r) || name}</button>`;
}

// Only report a battle while the two drivers still occupy adjacent places.
function* battlePairs(state) {
  if (!state.live || state.session.mode !== "race") return;
  for (const b of state.battles || []) {
    const index = state.rows.findIndex(row => driverKey(row) === b.rear);
    const front = state.rows[index - 1], rear = state.rows[index];
    if (!front || !b.front || !b.rear || driverKey(front) !== b.front ||
        !(front.pos > 0) || rear.pos !== front.pos + 1 || !Number.isFinite(b.gap_ms)) continue;
    const gap = rear.int_s == null ? "+" + (b.gap_ms / 1000).toFixed(3) : "≈ " + (b.gap_ms / 1000).toFixed(2);
    yield {front,rear,gap,change:b.change_ms};
  }
}

function timedPicks(state) {
  return improvingLaps(state).map(({r,pole,pb,n}) => {
    const title = `<small>P${esc(r.pos)}</small>` + pickDriver(r);
    const split = esc(say("h_sector", {n}));
    const target = pole < 0 ? say("vs_pole") : say("vs_best");
    const delta = signed((pole < 0 ? pole : pb) / 1000, 3);
    const metrics = `<span>${split} · ${esc(target)}</span>`
      + `<b class="${pole < 0 ? "fastest" : "good"}">${delta} s</b>`;
    return {title, metrics};
  });
}

// Only practice and qualifying need a separate strip for improving laps.
function drawHighlights(state) {
  const picks = timedPicks(state);
  updateHidden($("highlights"),!picks.length);
  if (!picks.length) return;
  const label = $("highlight-title"), group = $("picks");
  const heading = say("improving");
  if (label.textContent !== heading) {
    label.textContent = heading;
    label.title = say("split_info");
  }
  if (!$("highlights").open) return;
  if (group.children.length !== picks.length)
    group.innerHTML = '<div class="pick"><div class="pick-top"></div><div class="pick-data"></div></div>'.repeat(picks.length);
  picks.forEach((p, i) => {
    updateMarkup(group.children[i].firstElementChild, p.title);
    updateMarkup(group.children[i].lastElementChild, p.metrics);
  });
}

function timingPoint([lap, sector]) {
  const line = sector ? say("h_sector", {n:sector}) : say("finish");
  return lapLabel(lap) + " · " + line;
}

function intervalTrace(state, r) {
  const data = r.trace;
  if (!state.live || state.session.mode !== "race" || r.pit || r.finished ||
      !(r.pos > 1) || !(data?.length >= 2)) return "";
  const values = data.map(p => p[2]);
  const low = Math.min(...values), high = Math.max(...values);
  // A few milliseconds of jitter must not fill the entire chart.
  const scale = 23 / Math.max(100, high - low);
  const points = data.map((p,i) => [5 + i * 140 / (data.length - 1), 17 - (p[2] - (high+low)/2)*scale]);
  const reading = p => (p[2]/1000).toFixed(3) + " s";
  const captions = data.map(p => timingPoint(p) + " · " + reading(p));
  const circles = points.map(([x,y],i) =>
    `<circle cx="${x}" cy="${y}" r="3"><title>${esc(captions[i])}</title></circle>`).join("");
  const change = (values.at(-1) - values.at(-2)) / 1000;
  const ahead = state.rows.find(row => row.pos === r.pos-1);
  const label = esc(say("trace", {pos:r.pos-1}))
    + (ahead?.name ? " · " + (paintedName(ahead) || esc(ahead.name)) : "");
  return `<span>${label}</span><span class="edge" title="${esc(captions[0])}">${reading(data[0])}</span>`
    + `<svg viewBox="0 0 150 34" role="img" aria-label="${esc(captions.join(", "))}">`
    + `<polyline points="${points.join(" ")}"/>${circles}</svg>`
    + `<span class="edge" title="${esc(captions.at(-1))}">${reading(data.at(-1))}</span>`
    + `<span class="end" title="${esc(say("battle_info"))}">${esc(timingPoint(data.at(-1)))} · `
    + `<b class="${tone(change,true,3)}">Δ ${signed(change,3)} s</b></span>`;
}

// Tracked entries are independent of the white halo, map camera and local telemetry.
const slots = Object.fromEntries(comparisonSides.map(key => [key,null]));
let compactCards = false;
const sideClass = side => "side-" + side.toLowerCase();
const sideOf = id => (id && comparisonSides.find(side => slots[side]?.id === id)) || null;
const cardNode = (kind,side) => $(kind + "-" + side.toLowerCase());

function chooseSide(state, side, car) {
  if (!comparisonSides.includes(side)) return;
  const id = car && driverKey(car), previous = sideOf(id);
  if (car && (!id || (previous && previous !== side))) return;
  slots[side] = car ? driverRef(state,car) : null;
}

// Only an explicit user gesture moves the card pane. Leave the video, page
// and standings at their own positions when the chosen card is off-screen.
function revealTracked(side) {
  if (workspace?.dataset.view !== "cards" || !slots[side]) return;
  const pane = $("detail"), card = cardNode("card",side);
  if (card.hidden || !(pane.scrollHeight > pane.clientHeight)) return;
  const head = $("slot-selectors");
  const inset = getComputedStyle(head).position === "sticky" ? head.offsetHeight : 0;
  const bounds = pane.getBoundingClientRect(), rect = card.getBoundingClientRect();
  const top = bounds.top + inset + 6;
  if (rect.top < top || rect.bottom > bounds.bottom) pane.scrollTop += rect.top - top;
}

function comparisonBadge(id) {
  const side = sideOf(id);
  if (!side) return "";
  return `<span class="notice compare ${sideClass(side)}" title="${esc(say("h_driver"))} ${side}">${side}</span>`;
}

const references = (side, cars) =>
  comparisonSides.filter(key => key !== side && cars[key]).map(key => ({key,car:cars[key]}));

function comparedTime(ms, reference) {
  if (!(ms > 0 && reference > 0)) return "<td>—</td>";
  const dt = (ms - reference) / 1000;
  return `<td class="${tone(dt,true,3)}">${signed(dt,3)}</td>`;
}

function deltaLabel(side,key) {
  return `<span class="${sideClass(key)}" title="${side} − ${key}">Δ ${key}</span>`;
}

function comparedReadings(state,side,car,refs) {
  const fields = ["last_ms","pace_3_ms","best_ms"];
  const headings = [say("h_last"),say("me_pace"),say("h_best")];
  const row = (key,cells) => key === side
    ? `<tr><th scope="row" class="${sideClass(side)}">${side}</th>${cells}</tr>`
    : `<tr class="comparison"><th scope="row">${deltaLabel(side,key)}</th>${cells}</tr>`;
  const table = (title,labels,body) =>
    `<table class="matchup" aria-label="${esc(title)}"><thead><tr><th></th>`
      + labels.map(h => `<th scope="col">${esc(h)}</th>`).join("") + "</tr></thead><tbody>"
      + body + "</tbody></table>";
  const marks = {last_ms:lapClass(car), best_ms:bestClass(car)};
  const timing = table(say("head_to_head"),headings,
    row(side,fields.map(f => `<td${marks[f] ? ' class="'+marks[f]+'"' : ""}>${esc(lapTime(car[f]) || "—")}</td>`).join(""))
    + refs.map(ref => row(ref.key,fields.map(f => comparedTime(car[f],ref.car[f])).join(""))).join(""));
  const cols = Array.from({length:state.session.sectors || 0}, (_,i) => i);
  let splits = "";
  if (cols.length) {
    // Keep the latest split visible. Each delta uses a shared lap and
    // sector, which may be older than the reading in the first row.
    const own = cols.map(i => {
      const s = sectorOf(car,i);
      return `<td class="${markClass(s,car,i)}${sectorAge(car,i)}">${s ? (s.ms/1000).toFixed(3) : "—"}</td>`;
    }).join("");
    const differences = refs.map(ref => {
      const parts = comparisonSectors(state,car,ref.car);
      return row(ref.key,cols.map(i => {
        if (!parts?.[i]) return "<td>—</td>";
        const {value,ref:base,delta} = parts[i];
        const older = value !== sectorOf(car,i) || base !== sectorOf(ref.car,i);
        const dim = older ? " previous-sector" : sectorAge(car,i) || sectorAge(ref.car,i);
        const text = (value.ms/1000).toFixed(3) + " − " + (base.ms/1000).toFixed(3) + " s";
        return `<td title="${text}" class="${tone(delta,true,3)}${dim}">${signed(delta,3)}</td>`;
      }).join(""));
    }).join("");
    splits = table(say("me_sectors"),cols.map(i=>say("h_sector",{n:i+1})),row(side,own)+differences);
  }
  const points = refs.map(ref => {
    const point = commonPoint(state,car,ref.car,refs.length > 1);
    return point ? `<span>${deltaLabel(side,ref.key)} ${esc(point)}</span>` : "";
  }).join("");
  return `<div class="readings">${timing}${splits}</div>`
    + (points ? `<div class="crossing">${points}</div>` : "");
}

function speedReading(state, side, car, refs = []) {
  const kmh = r => state.live && Number.isFinite(r.speed_kmh) && r.speed_kmh >= 0 ? Math.round(r.speed_kmh) : null;
  const speed = kmh(car);
  const changes = refs.map(ref => {
    const other = kmh(ref.car);
    const diff = speed != null && other != null ? signed(speed-other,0) : "—";
    return `<small>${deltaLabel(side,ref.key)} ${diff}</small>`;
  }).join("");
  return `<b>${speed ?? "—"} <small>km/h</small></b>` + changes;
}
const trackedName = (state, car) =>
  (car.pos ? timingPlace(state,car,true) + " " : "") + (paintedName(car) || esc(car.name));

// The same drivers and the same compact cards, on the engineer's own page.
function drawTracking(state) {
  let count = 0;
  for (const side of comparisonSides) {
    const card = cardNode("tracked",side), car = matchDriverRef(state,slots[side]);
    updateHidden(card,!car);
    updateMarkup(card,!car ? "" : `<div class="card-top"><b class="card-side">${side}</b>`
      + `<span class="tracked-name">${trackedName(state,car)}</span>`
      + `<span class="detail-live" title="${esc(say("me_speed"))}">${speedReading(state,side,car)}</span></div>`
      + driverDetails(state,car,side,[],true));
    if (car) count++;
  }
  const cards = $("tracked-cards");
  if (cards.dataset.count !== String(count)) cards.dataset.count = String(count);
  updateHidden($("tracking-hint"),count > 0);
}

function commonPoint(state, r, other, compact = false) {
  const eligible = car => car.checkpoint && !car.pit && !car.events?.retired && !car.events?.off_path;
  if (!state.live || state.session.mode !== "race" || !eligible(r) || !eligible(other)) return "";
  const clocks = c => [c.checkpoint,...(c.prior_clocks || []).slice().reverse()];
  const refs = clocks(other);
  for (const point of clocks(r)) {
    const match = refs.find(p => p[0] === point[0] && p[1] === point[1]);
    if (match) {
      const mark = compact
        ? lapLabel(point[0], true) + " " + (point[1] ? "S" + point[1] : say("finish"))
        : say("common_point", {point:timingPoint(point)});
      return mark + " · " + signed((point[2]-match[2])/1000,3) + " s";
    }
  }
  return "";
}

let workspace = null;
const compactScreen = () => matchMedia("(max-width: 1000px)").matches;
function mapHidden() {
  return workspace && (workspace.dataset.fullscreen === "true" || workspace.dataset.view === "cards" ||
    (compactScreen() && !["map","broadcast"].includes(workspace.dataset.view)));
}
function setView(view) {
  if (!workspace) return;
  workspace.dataset.view = view;
  broadcast?.viewChanged();
  for (const button of $("views").querySelectorAll("button"))
    button.setAttribute("aria-pressed", String(button.dataset.view === view));
  workspace.scrollTop = 0;
  if (view === "cards") $("detail").scrollTop = 0;
  if (last) draw();
}
// Preserve native controls and keyboard focus while speeds and times change.
// Keep the original driver identities while a menu is open.
const selectorRefs = new WeakMap();
const colourOptions = !!globalThis.CSS?.supports?.("appearance: base-select")
  && CSS.supports("selector(::picker(select))") && CSS.supports("selector(select:open)");
function syncSelector(state, select, current, others, empty = "—", cars = state.rows) {
  const value = current ? String(current.id) : "";
  if ((colourOptions || document.activeElement === select) && selectorRefs.has(select)
      && (!CSS.supports("selector(select:open)") || select.matches(":open"))) return;
  const rows = cars.filter(driverKey);
  // A timing tick replaces every row, but rarely changes the selector.
  // Refresh driver references on a handover even if the labels stay identical.
  const {epoch,track,mode} = state.session;
  const excluded = (Array.isArray(others) ? others : [others]).filter(Boolean).map(ref => ref.id);
  const key = JSON.stringify([epoch,track,mode,empty,excluded,
    rows.map(({plid,entry_id,handover,pos,name,name_runs}) =>
      [plid,entry_id,handover?.count,pos,name,colourOptions ? name_runs : null])]);
  const saved = selectorRefs.get(select);
  if (saved?.key !== key
      || rows.some(r => r.lap != null && r.lap < saved.refs.get(driverKey(r))?.lap)) {
    const options = `<option value="">${esc(empty)}</option>` + rows.map(r => {
      const id = driverKey(r), pos = r.pos ? "P" + esc(r.pos) + " " : "";
      const name = (colourOptions && paintedName(r)) || esc(r.name);
      const text = colourOptions ? "<span>" + pos + name + "</span>" : pos + name;
      return `<option value="${id}"${excluded.includes(id) ? " disabled" : ""}>${text}</option>`;
    }).join("");
    updateMarkup(select,options);
    const refs = new Map(rows.map(r => [driverKey(r),driverRef(state,r)]));
    selectorRefs.set(select,{key,refs});
  }
  else for (const r of rows) {
    if (r.lap != null) saved.refs.get(driverKey(r)).lap = r.lap;
  }
  if (select.value !== value) select.value = value;
  const caption = select.nextElementSibling;
  if (caption?.classList.contains("driver-caption")) {
    const driver = current && rows.find(row => driverKey(row) === current.id);
    // Keep timing marks outside the native picker and off the two camera selectors.
    const card = select.id?.startsWith("pair-");
    const name = paintedName(driver) || (card && driver ? esc(driver.name) : "");
    const place = driver?.pos ? (card ? timingPlace(state,driver,true) : "P" + esc(driver.pos)) : "";
    updateMarkup(caption, name && ((place ? place + " " : "") + name));
  }
}
function selectedCar(state,select) {
  const ref = selectorRefs.get(select)?.refs.get(Number(select.value));
  // Never apply a choice made in an open native menu to a different driver.
  return matchDriverRef(state,ref,true);
}
function pressed(button,on) {
  if (button.getAttribute("aria-pressed") !== String(on)) button.setAttribute("aria-pressed",String(on));
}
function syncComparison(state, picked) {
  const cars = Object.fromEntries(comparisonSides.map(side => [side,matchDriverRef(state,slots[side])]));
  const count = comparisonSides.filter(side => cars[side]).length;
  const active = sideOf(picked && driverKey(picked));
  const view = workspace?.dataset.view;
  updateHidden($("detail"),!state.rows.length && view !== "cards");
  const body = $("detail-body");
  if (body.dataset.count !== String(count)) body.dataset.count = String(count);
  const compact = view === "cards" && compactCards;
  if (body.classList.contains("compact") !== compact) body.classList.toggle("compact",compact);
  updateHidden($("cards-compact"),!count);
  updateHidden($("cards-intro"),count > 0);
  const intro = state.rows.length ? say("card_tip") : say("waiting");
  updateText($("cards-intro"),intro);
  const detailed = !workspace || view === "cards";
  for (const side of comparisonSides) {
    const car = cars[side];
    const others = comparisonSides.filter(key => key !== side && cars[key]).map(key => slots[key]);
    const select = cardNode("pair",side);
    syncSelector(state,select,slots[side],others,say("h_driver") + " " + side);
    updateDisabled(select,!state.live);
    const target = cardNode("activate",side);
    updateDisabled(target,!car);
    pressed(target,active === side);
    updateHidden(cardNode("card",side),!car);
    if (!car) {
      for (const id of ["body","speed","trace","status","brief","name"]) updateMarkup(cardNode(id,side),"");
      continue;
    }
    const refs = compact ? [] : references(side,cars);
    updateMarkup(cardNode("name",side),trackedName(state,car));
    updateMarkup(cardNode("speed",side),speedReading(state,side,car,detailed ? refs : []));
    const status = compact ? "" : standingsSignals(state,car);
    updateMarkup(cardNode("status",side),status);
    if (!detailed) {
      const summary = timingFact(say("h_last"), lapTime(car.last_ms), lapClass(car))
        + timingFact(say("me_pace"), lapTime(car.pace_3_ms));
      updateMarkup(cardNode("brief",side),summary);
      continue;
    }
    updateMarkup(cardNode("body",side),driverDetails(state,car,side,refs,compact));
    updateMarkup(cardNode("trace",side),compact ? "" : intervalTrace(state,car));
  }
}
function setupWorkspace() {
  workspace = document.querySelector("main");
  $("brand-label").textContent = say("observer");
  $("views").setAttribute("aria-label",say("observer"));
  $("view-map").textContent = say("map_view");
  $("overview-text").textContent = say("overview");
  $("view-cards").textContent = $("cards-title").textContent = $("h-tracking").textContent = say("cards");
  $("tracking-hint").textContent = say("tracking_hint",{view:say("overview")});
  $("cards-tip").textContent = say("card_help");
  $("cards-compact-label").textContent = say("cards_compact");
  $("cards-compact").addEventListener("click", () => {
    compactCards = !compactCards;
    pressed($("cards-compact"),compactCards);
    $("detail").scrollTop = 0;
    if (last) draw();
  });
  $("view-driver").textContent = $("open-driver").textContent = say("engineer");
  for (const side of comparisonSides) {
    const select = cardNode("pair",side), target = cardNode("activate",side);
    const label = say("h_driver") + " " + side;
    select.setAttribute("aria-label",label);
    cardNode("tracked",side).setAttribute("aria-label",label);
    target.title = say("activate_card",{side});
    target.setAttribute("aria-label",target.title);
    cardNode("speed",side).title = say("me_speed");
    select.addEventListener("change", () => {
      if (!last) return;
      const state = currentState(), car = selectedCar(state,select);
      if (state.live && (!select.value || car)) chooseSide(state,side,car);
      draw();
      if (car) revealTracked(side);
    });
    target.addEventListener("click", () => {
      if (slots[side]) inspectDriver(slots[side].id);
      revealTracked(side);
    });
  }
  $("open-driver").addEventListener("click", () => setView("driver"));
  $("views").addEventListener("click", e => {
    const button = e.target.closest("button[data-view]");
    if (button && !button.disabled) setView(button.dataset.view);
  });
}

function logItem(entry) {
  const time = lapTime(entry.value);
  const penalty = entry.value;
  let text, style = "";
  switch (entry.kind) {
    case "fastest":
      style = "fastest";
      text = last?.session?.mode === "qualifying" ? say("log_pole",{time})
        : last?.session?.mode === "practice" ? say("log_practice",{time}) : say("log_fastest",{time});
      break;
    case "best": text = say("log_best",{time}); style = "done"; break;
    case "lap": text = say("log_lap",{time}); break;
    case "split":
      text = say("log_split",{sector:entry.sector,time:(entry.value / 1000).toFixed(3)});
      break;
    case "leader": text = say("log_leader"); style = "leader"; break;
    case "handover": text = say("handover"); style = "handover"; break;
    case "pit": text = say("log_pit"); break;
    case "pit_exit": text = say("log_pit_exit"); break;
    case "stop": text = say("log_stop",{number:entry.value}); break;
    case "penalty": text = say("log_penalty",{penalty}); style = "sanction"; break;
    case "penalty_clear": text = say("log_penalty_clear",{penalty}); break;
    case "repairing": text = say("log_repairing"); style = "repair"; break;
    case "repaired": text = say("log_repaired"); style = "done"; break;
    case "retired": text = say("log_retired"); style = "retired"; break;
    case "off_path": text = say("log_off_path"); style = "off-course"; break;
    case "blue": text = say("log_blue"); style = "blue"; break;
    case "blue_clear": text = say("log_blue_clear"); break;
    case "yellow": text = say("log_yellow"); style = "caution"; break;
    case "yellow_clear": text = say("log_yellow_clear"); break;
    case "finish":
      text = entry.value > 0 ? say("log_finish_pos",{pos:entry.value}) : say("log_finish");
      style = "done"; break;
    case "wall": text = say("log_wall"); style = "wall"; break;
    case "object":
    case "contact":
      text = entry.kind === "contact" ? say("log_contact") : say("log_object");
      if (entry.impact) text += " · " + say("impact_" + entry.impact);
      if (Number.isFinite(entry.closing_kmh)) {
        const speed = entry.closing_kmh.toFixed(1);
        text += " · " + say("log_closing",{speed:decimal(speed)});
      }
      style = entry.kind === "object" && entry.impact !== "strong" ? "object" : "incident";
      break;
    default: return "";
  }
  if (entry.zones?.length) text += " · " + entry.zones.map(z=>say("zone_"+z)).join(", ");
  const lap = entry.lap > 0 ? lapLabel(entry.lap) : "—";
  const action = `<strong class="${style}">${esc(text)}</strong>`;
  const line = entry.kind === "handover"
    ? action + " · " + handoverNames(entry,entry)
    : `<b>${paintedName(entry) || esc(entry.name)}</b> ` + action;
  return `<li><small>${esc(lap)}</small><span>${line}</span>${broadcast?.cue(entry) || ""}</li>`;
}

// Do not transfer a growing event list ten times a second. A slow or
// failed log request is independent of the timing and map polls.
let logRevision = null, loadingLog = null, logRetry = 0, logSession = null;
let logEntries = [];
function resetLog() {
  loadingLog?.abort();
  loadingLog = logRevision = logSession = null;
  logRetry = 0;
  logEntries = [];
}
function renderLog() {
  const keyOnly = $("log-key").checked;
  const pictures = broadcast?.entries() ?? logEntries;
  const entries = keyOnly ? pictures.filter(e=>e.kind !== "lap" && e.kind !== "split") : pictures;
  const empty = keyOnly && pictures.length ? say("log_no_key") : say("log_empty");
  updateMarkup($("session-log"),entries.map(logItem).join("") || `<li><span>${esc(empty)}</span></li>`);
}
async function syncLog(revision) {
  const log = $("session-log");
  // A new timeline must not display the previous race's events while
  // waiting for its own list, even when both races use the same circuit.
  const s = last?.session, old = logSession;
  if (s && old && (s.epoch !== old.epoch || s.track !== old.track || s.mode !== old.mode
      || !!s.replay !== !!old.replay || (s.replay && Number.isFinite(s.replay_ms)
      && Number.isFinite(old.replay_ms) && s.replay_ms < old.replay_ms))) {
    resetLog();
    renderLog();
  }
  logSession = s;
  if (loadingLog || logRevision === revision || Date.now() < logRetry) return;
  if (mapHidden() && !broadcast?.needsLog?.()) return;
  const empty = label => `<li><span>${esc(label)}</span></li>`;
  if (!revision) {
    logEntries = [];
    renderLog();
    logRevision = revision;
    return;
  }
  const request = loadingLog = new AbortController();
  try {
    const result = await json("events.json",request);
    if (request !== loadingLog) return;
    broadcast?.attachLog?.(result.revision,result.events);
    if (result.revision !== last?.event_revision) return;
    logEntries = result.events;
    logRevision = result.revision;
    renderLog();
  } catch {
    if (request !== loadingLog) return;
    logEntries = [];
    updateMarkup(log, empty(say("log_failed")));
    logRevision = null;
    logRetry = Date.now() + 2000;
  } finally { if (request === loadingLog) loadingLog = null; }
}

function setupHighlights() {
  $("log-label").textContent = say("log");
  $("log-key-label").textContent = say("log_key");
  $("log-key").addEventListener("change", () => {
    renderLog();
    $("session-log").scrollTop = 0;
  });
  $("picks").addEventListener("click", e => {
    const button = e.target.closest("button[data-driver]");
    if (last && button) inspectDriver(Number(button.dataset.driver));
  });
}
"""
