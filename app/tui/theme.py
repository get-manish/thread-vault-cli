"""app/tui/theme.py — Cyberpunk Intelligence Console CSS.

Key design rules enforced here:
  • Button height is ALWAYS 3 (top-border + label + bottom-border).
  • Any Horizontal that contains Buttons must be height 3+.
  • No @media — responsive layout is handled in Python on_resize().
  • Colors: cyan primary, purple secondary, amber accent, crimson danger.
"""

MAIN_CSS = """
/* ════════════════════════════════════════════════════════════
   GLOBALS
   ════════════════════════════════════════════════════════════ */
Screen  { background: #030008; color: #c0e0f8; }
Header  { background: #0a001a; color: #00e5c8; text-style: bold; }
Footer  { background: #0a001a; color: #1e4433; }
Footer > .footer--key       { background: #0d0025; color: #00e5c8; }
Footer > .footer--highlight { color: #bf00ff; }

/* ════════════════════════════════════════════════════════════
   BUTTONS
   Every button needs height 3 (border+label+border).
   ════════════════════════════════════════════════════════════ */
Button {
    background: #0a0020;
    border: solid #2a0055;
    color: #c8a0ff;
    margin: 0 1;
    min-width: 10;
    height: 3;
    text-style: bold;
}
Button:hover          { background: #1e0044; color: #00ffdd; border: solid #00e5c8; }
Button:focus          { border: solid #bf00ff; background: #140030; }

Button.-primary       { border: solid #00e5c8; color: #00ffdd; background: #001a12; }
Button.-primary:hover { background: #00e5c8; color: #030008; }

Button.-danger        { border: solid #cc1133; color: #ff6688; background: #180006; }
Button.-danger:hover  { background: #cc1133; color: #030008; }

Button.-amber         { border: solid #cc9900; color: #ffcc33; background: #140e00; }
Button.-amber:hover   { background: #cc9900; color: #030008; }

Button.-sel           { border: solid #bf00ff; color: #df80ff; background: #100018; }
Button.-sel:hover     { background: #bf00ff; color: #030008; }

Button:disabled       { color: #1a1a2e; border: solid #0f0020; background: #030008; }

/* ════════════════════════════════════════════════════════════
   INPUTS
   ════════════════════════════════════════════════════════════ */
Input {
    background: #050010;
    border: solid #1e0040;
    color: #00e5c8;
}
Input:focus { border: solid #00e5c8; background: #080018; }

/* ════════════════════════════════════════════════════════════
   DATA TABLE
   ════════════════════════════════════════════════════════════ */
DataTable                      { background: #04000a; color: #a0d8cc; }
DataTable > .datatable--header { background: #0a001a; color: #bf00ff; text-style: bold; }
DataTable > .datatable--cursor { background: #1a003a; color: #ffffff; text-style: bold; }
DataTable > .datatable--hover  { background: #0d001a; }

/* ════════════════════════════════════════════════════════════
   CHECKBOXES / MISC
   ════════════════════════════════════════════════════════════ */
Checkbox       { background: transparent; color: #9060c8; }
Checkbox:focus { border: solid #bf00ff; }

TabbedContent                    { height: 1fr; }
TabbedContent ContentSwitcher    { height: 1fr; }
TabPane                          { padding: 0 1; overflow-y: auto; }
Tabs                             { background: #05000f; }
Tab                              { background: #050010; color: #1e3344; }
Tab.-active                      { color: #00e5c8; background: #0a001a; text-style: bold; }
Tab:hover                        { color: #bf00ff; }

/* ════════════════════════════════════════════════════════════
   SHARED UTILITY CLASSES
   ════════════════════════════════════════════════════════════ */
.panel-title {
    color: #bf00ff;
    text-style: bold;
    padding: 0 2;
    background: #0a001a;
    border-bottom: solid #250044;
    height: 2;
    align: left middle;
}
.lk  { color: #1e3344; width: 14; min-width: 14; }
.lv  { color: #00e5c8; width: 1fr; overflow: hidden; }
.dim { color: #1e3344; }
.ok  { color: #00cc66; text-style: bold; }
.wrn { color: #e5a800; text-style: bold; }
.err { color: #ff3355; text-style: bold; }
.run { color: #bf00ff; text-style: bold; }

.badge-idle { color: #1e2a3a; }
.badge-ok   { color: #00cc66; text-style: bold; }
.badge-warn { color: #e5a800; text-style: bold; }
.badge-err  { color: #ff3355; text-style: bold; }
.badge-run  { color: #bf00ff; text-style: bold; }

.hint { color: #1a2e3a; text-style: italic; }
.empty-hint {
    color: #1a2e3a;
    content-align: center middle;
    padding: 2 4;
    text-style: italic;
    width: 100%;
}

/* ════════════════════════════════════════════════════════════
   AUTH SCREEN
   ════════════════════════════════════════════════════════════ */
#auth-body  { layout: horizontal; height: 1fr; }

#auth-left {
    width: 44;
    min-width: 30;
    max-width: 58;
    border-right: solid #0d001f;
    layout: vertical;
    background: #040009;
}
#auth-logo {
    color: #bf00ff;
    text-style: bold;
    content-align: center middle;
    padding: 1 1;
    height: auto;
    width: 100%;
}
#auth-app-title {
    color: #00e5c8;
    text-style: bold;
    content-align: center middle;
    width: 100%;
    height: 1;
}
#auth-app-sub {
    color: #1a3a4a;
    content-align: center middle;
    width: 100%;
    height: 2;
    padding: 0 1;
}
#auth-status-box {
    background: #050010;
    border: solid #0d001f;
    border-top: solid #1a0030;
    padding: 1 2;
    margin: 1 1;
    height: auto;
}
.ast-row { layout: horizontal; height: 1; width: 100%; }
.ast-key { color: #1e3344; width: 12; min-width: 12; }
.ast-val { color: #00e5c8; width: 1fr; overflow: hidden; }
.ast-usr { color: #bf00ff; }
#auth-version { color: #0d2233; content-align: center middle; width: 100%; height: 1; margin-top: 1; }

#auth-right { width: 1fr; layout: vertical; padding: 1 2; }
#auth-right-title {
    color: #bf00ff; text-style: bold;
    content-align: center middle; width: 100%; height: 2;
}
#auth-err   { color: #ff3355; content-align: center middle; width: 100%; height: 1; }
#auth-spin  { color: #9060c8; content-align: center middle; width: 100%; height: 1; }

.acard {
    background: #06000f; border: solid #1a0030;
    padding: 1 2; margin-bottom: 1; height: auto; width: 100%;
}
.acard:focus-within { border: solid #00e5c8; background: #080018; }
.acard-title { color: #00e5c8; text-style: bold; height: 1; width: 100%; margin-bottom: 0; }
.acard-sub   { color: #1a3a44; height: 1; width: 100%; margin-bottom: 1; }

#auth-state-bar {
    border-top: solid #0d001f; height: 3;
    align: center middle; width: 100%; margin-top: 1;
}
#auth-state-text { text-style: bold; content-align: center middle; width: 100%; }

#auth-shortcuts {
    background: #050010; border-top: solid #0d001f;
    height: 2; padding: 0 2; align: left middle;
}
.sk  { color: #00e5c8; text-style: bold; }
.sl  { color: #1e3344; margin-right: 2; }

/* Manual login */
#ml-wrap { align: center middle; height: 1fr; }
#ml-box  {
    background: #050010; border: solid #bf00ff;
    padding: 1 3; width: 90%; max-width: 72; height: auto;
}
#ml-box Label { color: #bf00ff; text-style: bold; width: 100%; margin-bottom: 1; }
#ml-box .hint { color: #1a3044; margin-bottom: 1; height: auto; }
#ml-box Input { width: 100%; }
#ml-btns      { width: 100%; height: auto; margin-top: 1; align: left middle; }
#ml-err       { color: #ff3355; width: 100%; height: 1; }

/* ════════════════════════════════════════════════════════════
   THREAD EXPLORER
   ════════════════════════════════════════════════════════════ */
#exp-header {
    background: #07001a; border-bottom: solid #1a0030;
    height: 3; padding: 0 2; align: left middle;
}
.exp-title   { color: #bf00ff; text-style: bold; }
.exp-badge   { color: #00cc66; text-style: bold; margin-left: 2; }
.exp-badge-c { color: #1a4433; margin-left: 2; }
.exp-count   { color: #1e3344; margin-left: 2; }
.exp-user    { color: #9060c8; width: 1fr; content-align: right middle; }
.exp-db      { color: #1e3344; margin-left: 2; }

#exp-body { layout: horizontal; height: 1fr; }

/* Filter panel */
#exp-left {
    width: 22; min-width: 18; max-width: 28;
    border-right: solid #0d001f; layout: vertical; background: #040009;
}
#exp-search {
    height: auto; padding: 0 1; align: left middle;
    background: #050010; border-bottom: solid #0d001f;
}
#exp-search Input { width: 100%; }
#exp-filters  { padding: 1 1; height: auto; }
.fsec-title   { color: #1e3344; text-style: bold; height: 1; width: 100%; margin-bottom: 1; }
.fopt         { color: #6040a0; height: 1; width: 100%; padding: 0 1; }
.fopt.-active { color: #00e5c8; background: #0a001a; text-style: bold; }
.fsep         { color: #0d0022; height: 1; width: 100%; }

/* Center thread list */
#exp-center { width: 1fr; layout: vertical; border-right: solid #0d001f; }
#exp-table  { height: 1fr; min-height: 4; }
#exp-foot   {
    background: #050010; border-top: solid #0d001f;
    height: 2; padding: 0 2; align: left middle;
}
.exp-foot-stat   { color: #1e3344; margin-right: 2; }
.exp-foot-status { color: #00e5c8; }

/* Preview panel */
#exp-right {
    width: 28; min-width: 22; max-width: 38;
    layout: vertical; background: #040009;
}
#exp-preview-hdr {
    background: #050010; border-bottom: solid #0d001f;
    padding: 0 2; height: 3; align: left middle;
    color: #bf00ff; text-style: bold;
}
#exp-preview-body { height: 1fr; padding: 1 2; overflow-y: auto; }
.prow { layout: horizontal; height: 1; width: 100%; }
.pk   { color: #1e3344; width: 12; min-width: 12; }
.pv   { color: #00e5c8; width: 1fr; overflow: hidden; }
.pv-ok  { color: #00cc66; }
.pv-wrn { color: #e5a800; }
#exp-preview-empty {
    color: #0d2233; content-align: center middle;
    width: 100%; height: 1fr; text-style: italic;
}

/* ════════════════════════════════════════════════════════════
   THREAD DETAIL
   ════════════════════════════════════════════════════════════ */
#detail-wrap   { layout: vertical; height: 1fr; align: center middle; padding: 2 4; }
#detail-header { color: #00e5c8; text-style: bold; content-align: center middle; width: 100%; height: 1; }
#detail-target { color: #bf00ff; content-align: center middle; width: 100%; height: 1; margin-bottom: 2; }
#detail-cards  { layout: horizontal; height: auto; align: center middle; width: 100%; }

.mcard {
    background: #06000f; border: solid #1a0030;
    padding: 1 2; margin: 0 1; width: 1fr; height: auto; min-height: 14;
}
.mcard:focus         { border: solid #bf00ff; background: #0f001a; }
.mcard.-selected     { border: solid #00e5c8; background: #001a12; }
.mcard-label  { color: #bf00ff; text-style: bold; content-align: center middle; width: 100%; height: 1; }
.mcard-title  { color: #00e5c8; text-style: bold; content-align: center middle; width: 100%; height: 1; margin-bottom: 1; }
.mcard-line   { color: #1e3344; height: 1; width: 100%; content-align: center middle; }
.mcard-hint   { color: #1a3a44; content-align: center middle; width: 100%; height: 1; margin-top: 1; text-style: italic; }

#detail-cache {
    background: #0a1500; border: solid #2a3800;
    padding: 0 2; margin-top: 1; height: 3; align: center middle; width: 100%;
}
#detail-cache-text { color: #e5a800; content-align: center middle; width: 100%; }

/* ════════════════════════════════════════════════════════════
   SCRAPE REVIEW
   ════════════════════════════════════════════════════════════ */
#rv-wrap { layout: vertical; height: 1fr; }

#rv-body { layout: horizontal; height: 1fr; }

/* Left panel styles */
#rv-left {
    width: 38;
    min-width: 34;
    max-width: 44;
    border-right: solid #0d001f;
    layout: vertical;
    background: #040009;
    overflow-y: auto;
}

.ctrl-sec {
    padding: 1 2;
    border-bottom: solid #0d001f;
    height: auto;
}

.ctrl-sec-title {
    color: #bf00ff;
    text-style: bold;
    margin-bottom: 1;
}

.ctrl-btn {
    width: 100%;
    margin: 0;
    margin-bottom: 1;
}

.ctrl-btn-half {
    width: 1fr;
    margin: 0;
}

.maint-row {
    layout: horizontal;
    height: 3;
    margin-bottom: 1;
}

.maint-row Button {
    margin: 0;
}

.maint-row Button:first-child {
    margin-right: 1;
}

.st-sel-left {
    color: #bf00ff;
    text-style: bold;
}

/* Center Panel styles */
#rv-center {
    width: 1fr;
    layout: vertical;
    border-right: solid #0d001f;
}

.panel-title-text {
    color: #bf00ff;
    text-style: bold;
    padding: 0 2;
    background: #0a001a;
    border-bottom: solid #250044;
    height: 2;
    align: left middle;
    width: 100%;
}

#rv-table {
    height: 1fr;
    min-height: 4;
}

#rv-stats {
    background: #050010;
    border-top: solid #0d001f;
    height: 2;
    padding: 0 2;
    align: left middle;
}

.st-del { color: #cc1133; margin-right: 2; }
.st-pen { color: #e5a800; margin-right: 2; }
.st-tot { color: #00aa88; margin-right: 2; }
.st-sel { color: #bf00ff; }
.st-sep { color: #0d001f; margin: 0 1; }

/* Right Panel styles */
#rv-right {
    width: 38;
    min-width: 34;
    max-width: 44;
    layout: vertical;
    background: #040009;
}

#rv-job-metrics {
    padding: 1 1;
    height: auto;
    border-bottom: solid #0d001f;
}

/* ════════════════════════════════════════════════════════════
   EXECUTION SCREEN
   ════════════════════════════════════════════════════════════ */
#exec-wrap { layout: vertical; height: 1fr; }

#exec-header {
    background: #07001a; border-bottom: solid #1a0030;
    height: auto; layout: vertical;
}
#exec-hdr-row1 { layout: horizontal; height: 1; align: left middle; padding: 0 2; background: #050010; border-bottom: solid #0d001f; }
#exec-hdr-row2 { layout: horizontal; height: 1; align: left middle; padding: 0 2; }
.eh-title  { color: #00e5c8; text-style: bold; margin-right: 2; }
.eh-thread { color: #9060c8; margin-right: 2; }
.eh-mode   { color: #1e3344; margin-right: 2; }
.eh-sep    { color: #0d001f; margin: 0 1; }

#exec-body { layout: horizontal; height: 1fr; }

/* Metrics panel */
#exec-metrics {
    width: 30; min-width: 24; max-width: 40;
    layout: vertical; background: #040009; border-right: solid #0d001f;
}
.msec-title {
    color: #bf00ff; text-style: bold;
    padding: 0 2; height: 2; align: left middle;
    background: #06000f; border-bottom: solid #0d001f;
}
.mrow  { layout: horizontal; height: 1; width: 100%; padding: 0 2; }
.mk    { color: #1e3344; width: 14; min-width: 14; }
.mv    { color: #00e5c8; width: 1fr; overflow: hidden; }
.mv-ct { color: #00cc66; text-style: bold; }
.mv-rl { color: #bf00ff; text-style: bold; }
.mv-er { color: #ff3355; text-style: bold; }
.mv-id { color: #1e2a3a; }

/* Queue visualiser */
#exec-queue-viz { padding: 1 2; height: auto; border-bottom: solid #0d001f; }
.qv-node        { color: #00e5c8; height: 1; width: 100%; content-align: center middle; }
.qv-node.-active { color: #bf00ff; text-style: bold; }
.qv-node.-done   { color: #00cc66; }
.qv-node.-idle   { color: #1e2a3a; }
.qv-arrow        { color: #0d2233; height: 1; width: 100%; content-align: center middle; }
.qv-depth        { color: #1e3344; height: 1; width: 100%; content-align: center middle; }

/* Rate limit widget */
#rl-widget {
    background: #0f0005; border: solid #4a0010;
    padding: 1 2; margin: 1 1; height: auto; display: none;
}
#rl-widget.-vis { display: block; }
#rl-title     { color: #ff3355; text-style: bold; height: 1; content-align: center middle; width: 100%; }
#rl-bar       { color: #4a0010; height: 1; width: 100%; }
#rl-countdown { color: #e5a800; height: 1; content-align: center middle; width: 100%; }
#rl-details   { color: #1e3344; height: 1; content-align: center middle; width: 100%; }

/* Activity log */
#exec-center { width: 1fr; layout: vertical; border-right: solid #0d001f; }
#exec-log-hdr {
    background: #06000f; border-bottom: solid #0d001f;
    padding: 0 2; height: 2; align: left middle;
    color: #bf00ff; text-style: bold;
}
#exec-log { height: 1fr; color: #006655; }

/* Control panel */
#exec-ctrl {
    width: 22; min-width: 18; max-width: 30;
    layout: vertical; background: #040009;
}
#exec-ctrl-hdr {
    background: #06000f; border-bottom: solid #0d001f;
    padding: 0 2; height: 2; align: left middle;
    color: #bf00ff; text-style: bold;
}
#exec-ctrl-body { padding: 1 1; height: auto; }
.ctrl-btn { width: 100%; margin-bottom: 1; }

/* Startup Screen */
#startup-wrap {
    align: center middle;
    height: 1fr;
    layout: vertical;
    background: #040009;
}
#startup-logo {
    color: #bf00ff;
    text-style: bold;
    content-align: center middle;
    padding: 1 1;
    height: auto;
    width: auto;
}
#startup-title {
    color: #00e5c8;
    text-style: bold;
    content-align: center middle;
    width: 100%;
    height: 1;
    margin-bottom: 1;
}
#startup-subtitle {
    color: #1a3a4a;
    content-align: center middle;
    width: 100%;
    height: 2;
    padding: 0 1;
    margin-bottom: 2;
}
#startup-status {
    color: #bf00ff;
    text-style: bold;
    content-align: center middle;
    width: 100%;
    height: 1;
    margin-bottom: 1;
}
#startup-detail {
    color: #9060c8;
    content-align: center middle;
    width: 100%;
    height: 1;
}

/* Responsive layout via Python on_resize() — no @media needed */
"""
