"""Presentation components for GroupAX. No portfolio or data-source logic lives here."""

from html import escape
import re

import streamlit as st


INK = '#172b4d'
MUTED = '#596a80'
BLUE = '#345bd3'
TEAL = '#087f6d'
RED = '#b54842'
AMBER = '#92651f'
PALETTE = [BLUE, '#7b8ba1', '#ab7b31', TEAL, '#806bb0', '#517f9c']

CSS = """
<style>
:root {
  --ax-ink:#172b4d; --ax-muted:#596a80; --ax-blue:#345bd3;
  --ax-teal:#087f6d; --ax-red:#b54842; --ax-border:#e0e6ef;
  --ax-canvas:#f4f6fa; --ax-navy:#111f37;
}
.stApp { background:var(--ax-canvas); color:var(--ax-ink); }
.stApp, .stApp button, .stApp input, .stApp select, .stApp textarea {
  font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
}
[data-testid="stMain"] .block-container {
  max-width:1520px; padding:3.4rem 2.3rem 3.5rem;
}
[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3 {
  color:var(--ax-ink); letter-spacing:-.025em; font-weight:650;
}
[data-testid="stMain"] h2 { font-size:1.3rem; padding:1.1rem 0 .45rem; }
[data-testid="stMain"] h3 { font-size:1.1rem; padding:.85rem 0 .35rem; }
[data-testid="stMain"] p { line-height:1.6; }
[data-testid="stMain"] [data-testid="stCaptionContainer"],
[data-testid="stMain"] [data-testid="stCaptionContainer"] p { color:var(--ax-muted); }
[data-testid="stMain"] [data-testid="stWidgetLabel"] p {
  color:#455670; font-size:.78rem; font-weight:600; letter-spacing:.01em;
}
[data-testid="stMain"] [data-baseweb="select"] > div,
[data-testid="stMain"] [data-baseweb="input"] {
  background:#fff; border-color:#d9e1ec; border-radius:7px;
}
[data-testid="stButton"] button, [data-testid="stDownloadButton"] button {
  border-radius:7px; font-weight:600; min-height:40px; border-color:#d5deeb;
  transition:background .15s ease,border-color .15s ease;
}
[data-testid="stButton"] button:hover, [data-testid="stDownloadButton"] button:hover {
  border-color:var(--ax-blue); color:var(--ax-blue); background:#f2f5ff;
}
[data-testid="stButton"] button:focus-visible,
[data-testid="stDownloadButton"] button:focus-visible,
[data-testid="stRadio"] label:has(input:focus-visible) {
  outline:3px solid #87a2ff; outline-offset:3px;
}
[data-testid="stButton"] button[kind="primary"],
[data-testid="stDownloadButton"] button[kind="primary"] {
  background:var(--ax-blue); border-color:var(--ax-blue); color:#fff;
}
[data-testid="stMain"] [data-testid="stMetric"] {
  padding:18px 20px; border:1px solid var(--ax-border); border-radius:10px;
  background:#fff; min-height:124px; box-shadow:0 1px 2px #172b4d03;
}
[data-testid="stMetricLabel"] { color:var(--ax-muted); font-size:.76rem; }
[data-testid="stMetricValue"] {
  color:var(--ax-ink); font-size:1.7rem; font-weight:650;
  font-variant-numeric:tabular-nums; letter-spacing:-.035em;
}
[data-testid="stMetricDelta"] { font-size:.75rem; }
[data-testid="stMain"] [data-testid="stPlotlyChart"] {
  border:1px solid var(--ax-border); border-radius:10px; background:white;
  padding:8px 6px 0; overflow:hidden;
}
.st-key-wealth_panel, .st-key-allocation_panel, .st-key-positions_panel { background:#fff; border-radius:10px; }
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-wealth_panel),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-allocation_panel),
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-positions_panel) { background:#fff; }
.st-key-wealth_panel [data-testid="stPlotlyChart"],
.st-key-allocation_panel [data-testid="stPlotlyChart"] { border:0!important; padding:0!important; }
.st-key-allocation_panel .ax-allocation { border:0; padding:0; margin:0; box-shadow:none; }
[data-testid="stMain"] [data-testid="stDataFrame"] {
  border:1px solid var(--ax-border); border-radius:9px; overflow:hidden;
}
[data-testid="stMain"] [data-testid="stExpander"] {
  border:1px solid var(--ax-border); border-radius:9px; background:white;
}
[data-testid="stMain"] [data-testid="stExpander"] summary {
  color:var(--ax-ink); min-height:46px; font-weight:600;
}
[data-testid="stMain"] [data-testid="stAlert"] {
  border-radius:8px; font-size:.85rem;
}
[data-testid="stMain"] [data-baseweb="tab-list"] {
  gap:24px; border-bottom:1px solid var(--ax-border);
}
[data-testid="stMain"] [data-baseweb="tab"] { font-weight:600; }
[data-testid="stMain"] hr { margin:1.1rem 0; border-color:var(--ax-border); }

/* Native navigation retains its keyboard and screen-reader behavior. */
[data-testid="stSidebar"] {
  background:var(--ax-navy); color:#dbe4f2; border-right:1px solid #20314d;
}
[data-testid="stSidebar"] > div:first-child { padding-top:1.2rem; }
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
  background:var(--ax-navy);
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
  color:#dbe4f2;
}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
  color:#a7b7ce; font-size:.74rem; line-height:1.5;
}
[data-testid="stSidebar"] hr { border-color:#2a3a53; margin:1rem 0; }
[data-testid="stSidebar"] [data-testid="stExpander"] {
  background:#172842; border:1px solid #34445f; border-radius:8px;
}
[data-testid="stSidebar"] [data-testid="stExpander"] summary { color:#e1e8f4; }
[data-testid="stSidebar"] [data-baseweb="input"],
[data-testid="stSidebar"] [data-baseweb="select"] > div {
  background:#f5f7fc; color:var(--ax-ink); border-color:#566780;
}
[data-testid="stSidebar"] [data-baseweb="input"] input { color:var(--ax-ink); }
[data-testid="stSidebar"] [data-testid="stButton"] button,
[data-testid="stSidebar"] [data-testid="stDownloadButton"] button {
  background:#1a2c49; border-color:#405371; color:#e2ebfa;
  font-size:.76rem; min-height:39px;
}
[data-testid="stSidebar"] [data-testid="stButton"] button:hover,
[data-testid="stSidebar"] [data-testid="stDownloadButton"] button:hover {
  background:#29436a; border-color:#7898d4; color:white;
}
[data-testid="stSidebar"] [data-testid="stProgress"] p { color:#dbe4f2; }
[data-testid="stSidebar"] [data-testid="stSelectSlider"] {
  color:#dbe4f2;
}
/* Compact, native page navigation. */
[data-testid="stSidebar"] .st-key-ax_navigation { gap:2px; }
[data-testid="stSidebar"] .st-key-ax_navigation [data-testid="stMarkdownContainer"]:has(.ax-nav-section) {
  margin-bottom:0;
}
[data-testid="stSidebar"] .st-key-ax_navigation [data-testid="stButton"] button {
  width:100%; min-height:36px; padding:7px 11px; margin:0;
  justify-content:flex-start; gap:10px; text-align:left;
  background:transparent; color:#bdcbdf; border:0; border-left:2px solid transparent;
  border-radius:3px; box-shadow:none; font-size:.81rem; font-weight:450;
}
[data-testid="stSidebar"] .st-key-ax_navigation [data-testid="stButton"] button p {
  color:inherit; font-size:.81rem; font-weight:inherit; line-height:1.4; margin:0;
}
[data-testid="stSidebar"] .st-key-ax_navigation [data-testid="stButton"] button:hover {
  background:#1b2a41; color:#fff; border-color:transparent; box-shadow:none;
}
[data-testid="stSidebar"] .st-key-ax_navigation [data-testid="stButton"] button:focus-visible {
  outline:2px solid #b6c6df; outline-offset:-2px; box-shadow:none;
}
[data-testid="stSidebar"] .st-key-ax_navigation [data-testid="stIconMaterial"] {
  color:inherit; font-size:18px; font-weight:300;
}
.ax-nav-section {
  color:#8fa2bc; font-size:9px; line-height:1.4; font-weight:600;
  text-transform:uppercase; letter-spacing:.12em; padding:15px 13px 6px;
}
@media (max-width:760px) {
  [data-testid="stSidebar"] .st-key-ax_navigation [data-testid="stButton"] button {
    min-height:44px; padding-top:10px; padding-bottom:10px;
  }
}
.ax-brand-lockup {
  display:flex; align-items:center; gap:12px; margin:0 0 22px;
  padding:0 0 20px; border-bottom:1px solid #2c3a53;
}
.ax-brand-symbol {
  width:39px; height:39px; flex-shrink:0; border:1px solid #6e8cd0;
  border-radius:8px; background:#3159c9; display:grid; place-items:center;
  color:white; font-size:17px; letter-spacing:-.08em; font-weight:750;
}
.ax-brand-name { font-size:23px; font-weight:700; color:#fff; letter-spacing:-.04em; line-height:1.15; }
.ax-brand-subtitle { color:#9eb1ce; font-size:10px; letter-spacing:.15em; text-transform:uppercase; margin-top:5px; }
.ax-nav-note { color:#93a6c2; font-size:10px; font-weight:600; letter-spacing:.13em; text-transform:uppercase; margin:5px 0 12px; }
.ax-mandate {
  background:#172842; border:1px solid #2d405d; border-radius:9px;
  padding:15px; margin:12px 0 5px; color:#e7edfa;
}
.ax-mandate-label { color:#a8b9d0; font-size:10px; font-weight:600; letter-spacing:.1em; text-transform:uppercase; }
.ax-mandate-value { font-size:19px; font-weight:650; color:#fff; margin:8px 0; letter-spacing:-.02em; }
.ax-mandate-bar { display:flex; height:5px; border-radius:4px; overflow:hidden; margin:10px 0; }
.ax-mandate-bar span:first-child { background:#7297f8; width:60%; }
.ax-mandate-bar span:last-child { background:#51b6a9; width:40%; }
.ax-mandate-detail { font-size:11px; color:#b7c6db; line-height:1.65; }
.ax-sidebar-footer { font-size:10px; color:#98a9c1; line-height:1.6; margin-top:15px; }

/* Reusable content components. */
.ax-workspace-header {
  display:flex; justify-content:space-between; align-items:flex-start;
  gap:24px; padding:0 0 24px; margin:0 0 4px; border-bottom:1px solid var(--ax-border);
}
.ax-breadcrumb {
  font-size:10px; line-height:1.4; letter-spacing:.13em; text-transform:uppercase;
  color:var(--ax-muted); font-weight:600; margin:0 0 12px;
}
.ax-breadcrumb span { color:#bdc6d4; margin:0 8px; }
.ax-workspace-title {
  color:var(--ax-ink); font-size:30px!important; letter-spacing:-.035em!important;
  line-height:1.2!important; font-weight:650!important; margin:0!important; padding:0!important;
}
.ax-workspace-subtitle { font-size:13px; color:var(--ax-muted); margin:9px 0 0; max-width:760px; line-height:1.6; }
.ax-header-meta { display:flex; flex-direction:column; align-items:flex-end; gap:10px; padding-top:2px; min-width:155px; }
.ax-badge {
  display:inline-flex; align-items:center; gap:7px; border:1px solid #d4dfed;
  padding:6px 9px; border-radius:5px; background:#fff;
  font-size:10px; color:#455a78; letter-spacing:.03em; font-weight:600; white-space:nowrap;
}
.ax-badge-dot { width:5px; height:5px; border-radius:50%; background:var(--ax-blue); display:inline-block; }
.ax-asof { font-size:11px; color:var(--ax-muted); font-variant-numeric:tabular-nums; text-align:right; }
.ax-asof strong { color:#40546f; font-weight:600; }
.st-key-scenario_controls { background:#fff; border-radius:10px; gap:12px; }
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-scenario_controls) { background:#fff; }
.st-key-scenario_controls .ax-section-heading { margin:0; }
.st-key-scenario_controls [data-testid="stMarkdownContainer"]:has(.ax-section-heading) { margin-bottom:0; }
.st-key-scenario_controls [data-testid="stCaptionContainer"] { margin-bottom:0; }
.st-key-scenario_controls [data-testid="stCaptionContainer"] p { margin-bottom:0; font-size:12px; }
[data-testid="stMain"] .st-key-scenario_controls [data-baseweb="input"] {
  border:1px solid #d9e1ec; background:#f7f9fc; border-radius:6px;
}
[data-testid="stMain"] .st-key-scenario_controls [data-baseweb="base-input"] { background:transparent; }
[data-testid="stMain"] .st-key-scenario_controls [data-baseweb="input"]:focus-within { border-color:var(--ax-blue); }
.ax-section-heading { margin:12px 0 8px; }
.ax-section-heading h2 { font-size:16px!important; letter-spacing:-.015em!important; margin:0!important; padding:0!important; font-weight:650!important; }
.ax-section-heading p { font-size:12px; color:var(--ax-muted); margin:6px 0 0; line-height:1.5; }
.ax-kpis {
  display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:14px;
  margin:5px 0 12px; align-items:stretch;
}
.ax-kpis-4 { grid-template-columns:repeat(4,minmax(0,1fr)); }
.ax-kpi {
  background:#fff; border:1px solid var(--ax-border); border-radius:10px;
  padding:20px 20px 17px; min-width:0; box-shadow:0 1px 2px #172b4d03;
}
.ax-label { font-size:10px; letter-spacing:.075em; text-transform:uppercase; font-weight:600; color:var(--ax-muted); line-height:1.4; }
.ax-value {
  font-size:clamp(23px,2.2vw,31px); line-height:1.2; letter-spacing:-.035em;
  font-variant-numeric:tabular-nums; font-weight:650; color:var(--ax-ink);
  margin:10px 0 8px; overflow-wrap:anywhere;
}
.ax-note { font-size:11px; color:var(--ax-muted); line-height:1.55; }
.ax-positive { color:var(--ax-teal); }
.ax-negative { color:var(--ax-red); }
.ax-hero {
  display:grid; grid-template-columns:1.5fr 1fr; gap:30px; align-items:center;
  padding:26px 30px; border:1px solid #263f65; border-radius:11px;
  background:#172b4d; margin:6px 0 14px; color:#fff;
}
.ax-hero-label { color:#b9c8df; font-size:10px; text-transform:uppercase; letter-spacing:.13em; font-weight:600; }
.ax-hero-value {
  color:#fff; font-size:clamp(32px,3.5vw,48px); font-weight:650; letter-spacing:-.045em;
  line-height:1.15; font-variant-numeric:tabular-nums; margin:11px 0 10px;
}
.ax-hero-context { color:#afc1dc; font-size:11px; line-height:1.6; }
.ax-hero-details { display:grid; grid-template-columns:1fr 1fr; gap:22px; border-left:1px solid #3a5073; padding-left:30px; }
.ax-hero-detail-value { color:#fff; font-size:24px; font-weight:600; letter-spacing:-.025em; font-variant-numeric:tabular-nums; margin:10px 0 6px; }
.ax-hero-return.positive { color:#80ddc4; }
.ax-hero-return.negative { color:#ffb6af; }
.ax-hero .ax-note { color:#afc1dc; font-size:10px; }
.ax-allocation {
  background:#fff; border:1px solid var(--ax-border); border-radius:10px;
  padding:22px; margin:6px 0 12px;
}
.ax-allocation > b { font-weight:650; font-size:14px; }
.ax-allocation-row { margin:18px 0; }
.ax-alloc-label { display:flex; align-items:baseline; justify-content:space-between; gap:8px; font-size:12px; line-height:1.5; flex-wrap:wrap; }
.ax-alloc-label b { font-weight:600; }
.ax-alloc-label span { color:var(--ax-muted); font-size:11px; font-variant-numeric:tabular-nums; }
.ax-track { height:7px; border-radius:4px; background:#edf1f7; position:relative; margin-top:10px; }
.ax-fill { height:7px; border-radius:4px; background:var(--ax-blue); }
.ax-target { position:absolute; width:2px; height:13px; top:-3px; border-radius:1px; background:#a7772d; }
.ax-insight {
  background:#edf2fb; border:1px solid #dce5f5; border-left:3px solid var(--ax-blue);
  border-radius:7px; padding:16px 18px; margin:10px 0; color:#405570; font-size:12px; line-height:1.65;
}
.ax-insight strong { color:var(--ax-ink); }
.ax-footer {
  display:flex; flex-wrap:wrap; gap:8px 18px; justify-content:space-between;
  border-top:1px solid var(--ax-border); padding-top:16px; margin-top:26px;
  font-size:10px; line-height:1.6; color:var(--ax-muted);
}
@media (max-width:1100px) {
  [data-testid="stMain"] .block-container { padding-left:1.5rem; padding-right:1.5rem; }
  .ax-hero { padding:24px; gap:20px; }
  .ax-hero-details { padding-left:20px; gap:16px; }
  .ax-hero-detail-value { font-size:21px; }
  .ax-kpi { padding:17px; }
}
@media (max-width:1000px) { .ax-kpis-4 { grid-template-columns:repeat(2,minmax(0,1fr)); } }
@media (max-width:760px) {
  [data-testid="stMain"] .block-container { padding:3.4rem 1rem 2.5rem; }
  .ax-workspace-header { flex-direction:column; gap:15px; padding-bottom:19px; }
  .ax-workspace-title { font-size:26px!important; }
  .ax-workspace-subtitle { font-size:12px; }
  .ax-header-meta { flex-direction:row; align-items:center; flex-wrap:wrap; gap:12px; }
  .ax-asof { text-align:left; font-size:10px; }
  .ax-breadcrumb { margin-bottom:10px; }
  .ax-hero { grid-template-columns:1fr; padding:21px; gap:22px; }
  .ax-hero-details { padding:18px 0 0; border-left:0; border-top:1px solid #3a5073; }
  .ax-hero-value { font-size:38px; }
  .ax-kpis { grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; }
  .ax-kpi { padding:15px 13px; }
  .ax-label { font-size:9px; letter-spacing:.045em; }
  .ax-value { font-size:24px; }
  .ax-note { font-size:10px; }
  .ax-allocation { padding:17px; }
  [data-testid="stMain"] [data-testid="stMetric"] { min-height:110px; padding:15px; }
  [data-testid="stMetricValue"] { font-size:1.5rem; }
}
@media (max-width:370px) {
  .ax-kpis { grid-template-columns:1fr; }
  .ax-hero-details { gap:12px; }
  .ax-hero-detail-value { font-size:19px; }
}
@media (prefers-reduced-motion:reduce) {
  .stApp button, [data-testid="stSidebar"] [role="radiogroup"] label { transition:none; }
}
</style>
"""


def _text(value):
    return escape(str(value), quote=True)


def _date_label(value):
    return value.strftime('%d %b %Y') if hasattr(value, 'strftime') else str(value)


def inject_styles():
    """Install styles without hiding Streamlit controls or error information."""
    st.markdown(CSS, unsafe_allow_html=True)


def brand():
    st.markdown(
        '<div class="ax-brand-lockup">'
        '<div class="ax-brand-symbol" aria-hidden="true">AX</div>'
        '<div><div class="ax-brand-name">GroupAX</div>'
        '<div class="ax-brand-subtitle">Investment research</div></div></div>',
        unsafe_allow_html=True,
    )



NAV_ITEMS = {
    'Portfolio': ('Overview', 'space_dashboard'),
    'Performance': ('Performance', 'show_chart'),
    'History': ('Return history', 'calendar_month'),
    'Risk Analytics': ('Risk analytics', 'shield'),
    'Strategy Lab': ('Strategy lab', 'tune'),
    'Investor Journey': ('Investor journey', 'timeline'),
    'Trade Calculator': ('Rebalance calculator', 'calculate'),
    'Blotter': ('Trade blotter', 'swap_horiz'),
    'Factsheet': ('Factsheet', 'description'),
    'Methodology': ('Methodology', 'menu_book'),
}
NAV_SECTIONS = (
    ('Portfolio', ('Portfolio', 'Performance', 'History', 'Risk Analytics')),
    ('Analysis', ('Strategy Lab', 'Investor Journey')),
    ('Tools & reports', ('Trade Calculator', 'Blotter', 'Factsheet', 'Methodology')),
)


def _navigate(page):
    st.session_state['_active_page'] = page


def sidebar_navigation(pages):
    """Render page buttons while keeping navigation separate from widget state."""
    selected = st.session_state.get('_active_page', st.session_state.get('page', pages[0]))
    if selected not in pages:
        selected = pages[0]
    st.session_state['_active_page'] = selected
    slug = selected.lower().replace(' ', '_')
    with st.container(key='ax_navigation'):
        st.markdown(
            '<style>'
            f'[data-testid="stSidebar"] .st-key-ax_navigation .st-key-nav_{slug} '
            '[data-testid="stButton"] button[kind="tertiary"] '
            '{background:#213047;color:#fff;border-left-color:#b6c6df;font-weight:600;}'
            '</style>', unsafe_allow_html=True)
        for section, entries in NAV_SECTIONS:
            st.markdown(f'<div class="ax-nav-section">{_text(section)}</div>', unsafe_allow_html=True)
            for name in entries:
                if name not in pages:
                    continue
                label, icon = NAV_ITEMS[name]
                st.button(label, key='nav_'+name.lower().replace(' ', '_'),
                    icon=f':material/{icon}:', type='tertiary', use_container_width=True,
                    help='Current page' if name == selected else None,
                    on_click=_navigate, args=(name,))
    return st.session_state['_active_page']


def workspace_header(page_title, subtitle, as_of, case_label='Official strategy'):
    st.markdown(
        '<header class="ax-workspace-header"><div>'
        '<div class="ax-breadcrumb">Investment workspace<span>/</span>'
        f'{_text(page_title)}</div><h1 class="ax-workspace-title">{_text(page_title)}</h1>'
        f'<p class="ax-workspace-subtitle">{_text(subtitle)}</p></div>'
        '<div class="ax-header-meta"><div class="ax-badge">'
        f'<span class="ax-badge-dot" aria-hidden="true"></span>{_text(case_label)}</div>'
        f'<div class="ax-asof">As of <strong>{_text(_date_label(as_of))}</strong></div>'
        '</div></header>',
        unsafe_allow_html=True,
    )


def section_heading(title, subtitle=''):
    description = f'<p>{_text(subtitle)}</p>' if subtitle else ''
    st.markdown(
        f'<div class="ax-section-heading"><h2>{_text(title)}</h2>{description}</div>',
        unsafe_allow_html=True,
    )


def metric_cards(items):
    """Render escaped metric content. Accept 3/4-tuples or labeled dictionaries."""
    tones = {'neutral': INK, 'positive': TEAL, 'negative': RED, 'accent': BLUE, 'muted': MUTED}
    cards = []
    for item in items:
        if isinstance(item, dict):
            label, value, note = item['label'], item['value'], item.get('note', '')
            color = tones.get(item.get('tone', 'neutral'), INK)
        else:
            label, value, note = item[:3]
            requested = str(item[3]) if len(item) > 3 else INK
            color = requested if re.fullmatch(r'#[0-9a-fA-F]{3,8}', requested) else INK
        cards.append(
            f'<div class="ax-kpi"><div class="ax-label">{_text(label)}</div>'
            f'<div class="ax-value" style="color:{color}">{_text(value)}</div>'
            f'<div class="ax-note">{_text(note)}</div></div>'
        )
    grid_class = 'ax-kpis ax-kpis-4' if len(cards) == 4 else 'ax-kpis'
    st.markdown(f'<div class="{grid_class}">' + ''.join(cards) + '</div>', unsafe_allow_html=True)


def portfolio_hero(value, total_return, capital, as_of, case_label='Official strategy'):
    tone = 'positive' if total_return > 0 else 'negative' if total_return < 0 else ''
    st.markdown(
        '<section class="ax-hero" aria-label="Portfolio summary"><div>'
        '<div class="ax-hero-label">Portfolio value</div>'
        f'<div class="ax-hero-value">${value:,.2f}</div>'
        f'<div class="ax-hero-context">{_text(case_label)} · {_text(_date_label(as_of))} · USD</div>'
        '</div><div class="ax-hero-details"><div>'
        '<div class="ax-hero-label">Cumulative return</div>'
        f'<div class="ax-hero-detail-value ax-hero-return {tone}">{total_return:+.2%}</div>'
        '<div class="ax-note">Since historical inception</div></div><div>'
        '<div class="ax-hero-label">Initial investment</div>'
        f'<div class="ax-hero-detail-value">${capital:,.0f}</div>'
        '<div class="ax-note">Including entry trading costs</div></div>'
        '</div></section>',
        unsafe_allow_html=True,
    )


def apply_chart_theme(fig, title='', pct=False, height=430):
    """Apply consistent chart typography and spacing without altering data."""
    fig.update_layout(
        template='plotly_white', height=height,
        paper_bgcolor='#ffffff', plot_bgcolor='#ffffff', colorway=PALETTE,
        margin=dict(l=18, r=18, t=48 if title else 22, b=58),
        font=dict(family='Inter, Arial, sans-serif', size=11, color=MUTED),
        title=dict(text=title, x=.015, xanchor='left', font=dict(size=14, color=INK)),
        legend=dict(orientation='h', x=0, xanchor='left', y=-.17, yanchor='top',
                    font=dict(size=10, color=MUTED), bgcolor='rgba(0,0,0,0)'),
        hoverlabel=dict(bgcolor='#ffffff', bordercolor='#d9e1ed',
                        font=dict(family='Inter, Arial, sans-serif', size=12, color=INK)),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, showline=False,
                     tickfont=dict(size=10, color='#65758c'), automargin=True,
                     title_font=dict(size=11, color=MUTED))
    fig.update_yaxes(gridcolor='#edf1f6', gridwidth=1, zerolinecolor='#dce3ee',
                     showline=False, tickfont=dict(size=10, color='#65758c'),
                     title_font=dict(size=11, color=MUTED), automargin=True)
    if pct:
        fig.update_yaxes(tickformat='.0%')
    return fig
