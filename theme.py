"""Minimalist-ui styling for the Streamlit shell, mirroring the tokens in styles.css.

Selectors cover both the current Streamlit DOM (data-testid / role hooks) and the older
data-baseweb DOM, since the hosted Streamlit version may differ from the local one.
"""
import streamlit as st

THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500&family=Newsreader:opsz,wght@6..72,400;6..72,500&display=swap');

:root {
	--canvas: #FBFBFA;
	--surface: #FFFFFF;
	--bone: #F7F6F3;
	--line: #EAEAEA;
	--text: #2F3437;
	--ink: #111111;
	--muted: #787774;
	--red-bg: #FDEBEC;    --red-fg: #9F2F2D;
	--blue-bg: #E1F3FE;   --blue-fg: #1F6C9F;
	--green-bg: #EDF3EC;  --green-fg: #346538;
	--yellow-bg: #FBF3DB; --yellow-fg: #956400;
	--sans: 'Geist', 'SF Pro Display', 'Helvetica Neue', Arial, sans-serif;
	--serif: 'Newsreader', 'Instrument Serif', 'Lyon Text', Georgia, serif;
	--mono: 'Geist Mono', 'SF Mono', Consolas, monospace;
}

/* Streamlit chrome end users should not see: top bar (GitHub link, deploy, menu),
   footer / hosted-by badge, profile avatar. display:none so no space is reserved. */
header, footer,
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], [data-testid="stFooter"], #MainMenu,
[data-testid="appCreatorAvatar"], [class^="_profile"],
[class*="viewerBadge"], [class*="_viewerBadge"] {
	display: none !important;
}

/* Canvas and type */
.stApp { background: var(--canvas); color: var(--text); font-family: var(--sans); }
.stApp :is(p, label, li, a, input, textarea, button, [data-baseweb="select"] div) {
	font-family: var(--sans) !important;
}
[data-testid="stMainBlockContainer"], .block-container {
	max-width: 1560px;
	padding: 16px clamp(16px, 3vw, 48px) 16px;
}
h1, h2, h3, h4 {
	font-family: var(--serif) !important;
	font-weight: 400 !important;
	color: var(--ink);
	letter-spacing: -0.02em;
	line-height: 1.1;
}
h1 { font-size: clamp(30px, 3.4vw, 40px) !important; letter-spacing: -0.03em; padding-bottom: 0.25rem !important; }
h3 { font-size: 22px !important; }
.stApp p, .stApp li { line-height: 1.6; }
hr { border-color: var(--line) !important; }

/* Tabs: flat, underline only */
[role="tablist"], [data-baseweb="tab-list"] { gap: 24px; border-bottom: 1px solid var(--line); }
[data-testid="stTab"], button[data-baseweb="tab"] { background: transparent; padding: 10px 0; }
[data-testid="stTab"] p, button[data-baseweb="tab"] p { color: var(--muted); font-size: 15px; font-weight: 500; }
[data-testid="stTab"][aria-selected="true"] p, button[data-baseweb="tab"][aria-selected="true"] p { color: var(--ink); }
[data-baseweb="tab-highlight"] { background-color: var(--ink) !important; height: 2px; }
[data-baseweb="tab-border"] { display: none; }

/* The email formatter fills the window below the tab bar, scrolling inside itself.
   Top padding 16 + tab bar ~56 + panel gap 16 + bottom padding 16 = ~104px of chrome. */
iframe[data-testid="stIFrame"] {
	height: max(560px, calc(100vh - 108px)) !important;
	border: 0;
}
/* The Copy schedule button's iframe (airFormatter.COPY_BUTTON_HEIGHT) lives in a column, unlike the full-height email tab */
[data-testid="stColumn"] iframe[data-testid="stIFrame"] { height: 48px !important; }

/* Buttons */
.stButton > button {
	background: var(--ink);
	color: #FFFFFF;
	border: 1px solid var(--ink);
	border-radius: 6px;
	box-shadow: none;
	min-height: 2.5em;
	padding: 0.5em 1.1em;
	font-size: 14px;
	font-weight: 500;
	transition: background 150ms ease, transform 150ms ease;
}
.stButton > button p { color: #FFFFFF; }
.stButton > button:hover { background: #333333; border-color: #333333; color: #FFFFFF; }
.stButton > button:focus:not(:active) { background: var(--ink); border-color: var(--ink); color: #FFFFFF; outline: none; }
.stButton > button:focus-visible { outline: 2px solid var(--ink); outline-offset: 2px; }
.stButton > button:active { background: #333333; transform: scale(0.98); box-shadow: none; }

/* Inputs */
[data-testid="stTextAreaRootElement"], [data-testid="stTextInputRootElement"], [data-testid="stSelectbox"] [role="group"],
[data-baseweb="textarea"], [data-baseweb="input"], [data-baseweb="select"] > div {
	background: var(--surface);
	border: 1px solid var(--line);
	border-radius: 8px;
	box-shadow: none;
}
[data-testid="stTextAreaRootElement"] textarea, [data-testid="stTextInputRootElement"] input,
[data-baseweb="textarea"] textarea, [data-baseweb="input"] input { background: transparent; color: var(--text); }
[data-testid="stTextAreaRootElement"]:focus-within, [data-testid="stTextInputRootElement"]:focus-within,
[data-testid="stSelectbox"] [role="group"]:focus-within,
[data-baseweb="textarea"]:focus-within, [data-baseweb="input"]:focus-within, [data-baseweb="select"] > div:focus-within {
	border-color: var(--ink);
}
[data-testid="stWidgetLabel"] p { color: var(--text); font-size: 14px; }
[data-testid="stTooltipIcon"] { color: var(--muted); }

/* Status messages use the pastel palette */
[data-testid="stAlert"] { border: 1px solid var(--line); border-radius: 8px; }
[data-testid="stAlertContentWarning"] { color: var(--yellow-fg); }
[data-testid="stAlertContentInfo"] { color: var(--blue-fg); }
[data-testid="stAlertContentError"] { color: var(--red-fg); }
[data-testid="stAlertContentSuccess"] { color: var(--green-fg); }
div[data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) { background: var(--yellow-bg); }
div[data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) { background: var(--blue-bg); }
div[data-testid="stAlert"]:has([data-testid="stAlertContentError"]) { background: var(--red-bg); }
div[data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) { background: var(--green-bg); }

/* Right Rez pricing: label + read-only air price row in the input column */
.pricing-label {
	font-size: 12px; letter-spacing: 0.06em; text-transform: uppercase;
	color: var(--muted); margin: 16px 0 6px; padding-top: 12px; border-top: 1px solid var(--line);
}
.pricing-row {
	display: flex; justify-content: space-between; align-items: baseline;
	padding: 8px 0; border-bottom: 1px solid var(--line); font-size: 14px; color: var(--text);
}
.pricing-num { font-family: var(--mono); color: var(--ink); }
.pricing-pending { font-size: 13px; color: var(--muted); }
.pricing-slot { min-height: 84px; display: flex; align-items: center; }
.pricing-slot .pricing-row { width: 100%; }

/* Bundled price summary under the schedule table: calculation left, land-price check note right */
.price-summary {
	display: flex; align-items: stretch; justify-content: space-between; gap: 16px; flex-wrap: wrap;
	margin: 24px 0 8px; padding: 20px 20px;
	background: var(--surface); border: 1px solid var(--line); border-radius: 8px;
}
.price-calc { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.price-cell { display: flex; flex-direction: column; gap: 4px; min-width: 88px; }
.price-cap { font-size: 12px; letter-spacing: 0.05em; text-transform: uppercase; color: var(--muted); }
.price-val { font-family: var(--mono); font-size: 17px; color: var(--ink); }
.price-op { align-self: center; color: var(--muted); font-size: 18px; }
.price-total { padding: 8px 14px; background: var(--green-bg); border-radius: 6px; }
.price-total .price-cap { color: var(--green-fg); }
.price-total .price-val { font-family: var(--serif); font-size: 30px; letter-spacing: -0.02em; line-height: 1.1; color: var(--green-fg); }
.price-note {
	flex: 1 1 220px; max-width: 360px; align-self: center;
	display: flex; align-items: flex-start; gap: 10px;
	padding: 12px 16px; background: var(--yellow-bg); color: var(--yellow-fg);
	border-radius: 6px; font-size: 13px; line-height: 1.5;
}
/* Compact card for Previous Requests: hugs its content instead of stretching full width */
.price-summary.compact { display: flex; width: fit-content; max-width: 100%; margin: 12px 0; padding: 10px 12px; gap: 12px; }
.price-summary.compact .price-calc { gap: 8px; }
.price-summary.compact .price-cell { min-width: 0; gap: 2px; }
.price-summary.compact .price-val { font-size: 15px; }
.price-summary.compact .price-total { padding: 6px 12px; }
.price-summary.compact .price-total .price-val { font-size: 24px; }
.price-summary.compact .price-note { flex: 1 1 200px; max-width: 300px; padding: 8px 12px; font-size: 12px; }
.price-note strong { font-weight: 600; }
.price-note-icon { flex: 0 0 18px; width: 18px; height: 18px; margin-top: 2px; }

/* Schedule source picker: 2 x 2 grid of flat buttons that fills the column */
.source-label { font-size: 14px; color: var(--text); margin-bottom: 6px; }
.source-help {
	display: flex; align-items: flex-start; gap: 10px;
	margin: -6px 0 8px; padding: 8px 12px;
	background: var(--bone); border: 1px solid var(--line); border-radius: 6px;
	font-size: 13px; line-height: 1.5; color: var(--text);
}
.source-help-icon { flex: 0 0 16px; width: 16px; height: 16px; margin-top: 2px; color: var(--muted); }
.st-key-source_group { width: 100% !important; }
.st-key-source_group [role="radiogroup"] {
	display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px;
	width: 100% !important; max-width: none !important; flex: 1 1 100%;
}
.st-key-source_group button[data-variant="segmented_control"] {
	width: 100%; justify-content: center; min-height: 34px; padding: 0 12px;
	margin: 0 !important; z-index: auto !important; box-sizing: border-box;
	background: var(--surface); color: var(--text); border: 1px solid var(--line) !important; border-radius: 6px;
	box-shadow: none !important; font-size: 13px; font-weight: 500;
	transition: background 150ms ease, border-color 150ms ease;
}
.st-key-source_group button[data-variant="segmented_control"]:not([aria-checked="true"]):hover { border-color: var(--ink); background: var(--surface); }
.st-key-source_group button[data-variant="segmented_control"][aria-checked="true"],
.st-key-source_group button[data-variant="segmented_control"][aria-checked="true"]:hover,
.st-key-source_group button[data-variant="segmented_control"][aria-checked="true"]:focus {
	background: var(--ink) !important; border-color: var(--ink) !important; color: #FFFFFF !important; font-weight: 600;
}
.st-key-source_group button[data-variant="segmented_control"][aria-checked="true"] p { color: #FFFFFF; }

/* ---- Redesign additions ---- */
.page-sub { color: var(--muted); font-size: 14px; margin: -2px 0 20px; }

/* Numbered step labels in the input column */
.step-label {
	display: flex; align-items: center; gap: 8px;
	font-size: 14px; font-weight: 500; color: var(--ink); margin: 18px 0 8px;
}
.step-label:first-child { margin-top: 4px; }
.step-no {
	display: inline-flex; align-items: center; justify-content: center;
	width: 20px; height: 20px; border-radius: 50%;
	border: 1px solid var(--ink); font-family: var(--mono); font-size: 11px; font-weight: 500; color: var(--ink);
}
.step-note { font-size: 12px; font-weight: 400; color: var(--muted); margin-left: 2px; }
.step-note::before { content: "·"; margin-right: 6px; }

/* Buttons: Format is the one primary action; Clear is a quiet text button */
.st-key-format_btn, .st-key-format_btn [data-testid="stButton"] { width: 100%; }
.st-key-format_btn button { width: 100%; min-height: 42px; }
.st-key-clear_button, .st-key-clear_button [data-testid="stButton"] { width: 100%; }
.st-key-clear_button button { width: 100%; min-height: 42px; background: var(--red-bg); border: 1px solid var(--red-fg); color: var(--red-fg); }
.st-key-clear_button button p { color: var(--red-fg); }
.st-key-clear_button button:hover, .st-key-clear_button button:focus:not(:active) { background: #F9D9DB; border-color: var(--red-fg); color: var(--red-fg); }
.st-key-clear_button button:hover p { color: var(--red-fg); }
.st-key-clear_button button:focus-visible { outline: 2px solid var(--red-fg); outline-offset: 2px; }
.st-key-clear_button button:active { background: #F4C7CA; }

/* Schedule table: real 1px borders on every cell, white cells, safe fonts so it pastes cleanly into email/Word */
.sched-table {
	border-collapse: collapse !important; border: 1px solid #333 !important;
	margin: 12px 0 8px; width: auto; max-width: 100%;
	font-family: Arial, Helvetica, sans-serif; font-size: 13px; color: #111;
	font-variant-numeric: tabular-nums;
}
.sched-table thead tr { text-align: left !important; }
.sched-table th, .sched-table td {
	border: 1px solid #333 !important; background: #FFFFFF !important; color: #111 !important;
	padding: 6px 7px !important; text-align: left !important; vertical-align: top; line-height: 1.4;
}
.sched-wrap { max-width: 100%; overflow-x: auto; }
.sched-table th { font-weight: 700; white-space: nowrap; }
.sched-table td:nth-child(4), .sched-table td:nth-child(6) { white-space: nowrap; }  /* Dep / Arr date columns */

@media (max-width: 1350px) {
	.sched-table th, .sched-table td:nth-child(4), .sched-table td:nth-child(6) { white-space: normal; }
}

/* Result header strip, run headers, chips */
.run-head { display: flex; align-items: center; gap: 10px; margin: 2px 0 10px; flex-wrap: wrap; }
.run-no { font-family: var(--serif); font-size: 20px; letter-spacing: -0.02em; color: var(--ink); }
.chip {
	font-size: 11px; letter-spacing: 0.05em; text-transform: uppercase; font-weight: 500;
	padding: 3px 8px; border-radius: 4px; background: var(--bone); border: 1px solid var(--line); color: var(--text);
}
.run-time { font-size: 13px; color: var(--muted); font-variant-numeric: tabular-nums; }

.mini-label { font-size: 13px; font-weight: 500; color: var(--muted); margin: 10px 0 2px; }

/* Disclaimer: same red sentence, normal size */
.disclaimer { color: #C62828; font-size: 15px; font-weight: 600; line-height: 1.5; margin: 14px 0 16px; }

/* Empty state before the first run */
.empty-state {
	margin-top: 8px; padding: 28px 28px 24px;
	background: var(--surface); border: 1px dashed var(--line); border-radius: 8px;
}
.empty-title { font-family: var(--serif); font-size: 22px; letter-spacing: -0.02em; color: var(--ink); margin-bottom: 10px; }
.empty-state ol { margin: 0; padding-left: 20px; color: var(--muted); font-size: 14px; line-height: 1.8; }
.empty-state strong { color: var(--ink); font-weight: 500; }
.empty-state ol > li { margin-bottom: 6px; }
.source-guide { margin: 6px 0 8px; padding-left: 18px; font-size: 13px; line-height: 1.6; }
.source-guide ul { margin: 2px 0 4px; padding-left: 18px; }
.source-warning { display: block; font-size: 13px; font-weight: 600; color: var(--yellow-fg); }
.empty-section { margin-top: 18px; padding-top: 14px; border-top: 1px solid var(--line); }
.empty-section-title { font-size: 14px; font-weight: 600; color: var(--ink); margin-bottom: 4px; }
.empty-section p { margin: 0; font-size: 13px; line-height: 1.6; color: var(--muted); }
.empty-section strong { color: var(--ink); font-weight: 500; }

/* Expanders */
[data-testid="stExpander"] { border: 1px solid var(--line); border-radius: 8px; background: var(--surface); }
</style>
"""


def inject_theme():
	st.markdown(THEME_CSS, unsafe_allow_html=True)
