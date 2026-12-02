"""Streamlit app for DH Fund (2270 Financial Modeling, group DH).

Change an assumption of the fund and see the backtest against the benchmark.
All calculations come from strategy.py, which holds the same functions as the group notebook.
With the default settings the app shows the same numbers as the notebook.
"""
import base64
import json
import pathlib

import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import strategy as s

FUND_BOLD, FUND_LIGHT = "DH", "Fund"
FUND_NAME = f"{FUND_BOLD} {FUND_LIGHT}"
GROUP = "Group DH"
MEMBERS = ["Francisco Marques", "Manuel Menéres", "Martim Froes", "Lourenço Forjaz", "Vasco Ximénez"]

# Dark theme: black page, near-black panels, white text, one blue accent.
# BRAND is the Goldman Sachs blue (#7297C5); BRIGHT is a lighter step for chart lines and key numbers; PALE is for secondary marks.
# LOSS is a warm colour, used only where a loss has to look different from the brand blue.
BG, PANEL, INK, MUTED, LINE = "#000000", "#121317", "#FFFFFF", "rgba(255,255,255,0.62)", "rgba(255,255,255,0.18)"
BRAND, BRIGHT, PALE, LOSS, GREY = "#7297C5", "#8DBBF5", "#C9DCF0", "#E08A4E", "#8A8D93"
ON_BRAND = "#0A0A0A"   # text on the brand blue: dark, as white is too faint on it
SERIF = "'Newsreader', 'Times New Roman', serif"
SANS = "'Albert Sans', Helvetica, Arial, sans-serif"
FONT_URL = ("https://fonts.googleapis.com/css2?family=Albert+Sans:wght@300;400;600"
            "&family=Newsreader:opsz,wght@6..72,300;6..72,400;6..72,600&display=swap")

STOCK_NAMES = {"ALTR": "Altri", "BCP": "Millennium BCP", "COR": "Corticeira Amorim", "CTT": "CTT", "EDP": "EDP",
               "EGL": "Mota-Engil", "GALP": "Galp", "JMT": "Jerónimo Martins", "NOS": "NOS", "NVG": "Navigator",
               "RENE": "REN", "SEM": "Semapa", "SON": "Sonae", "IBS": "Ibersol", "NBA": "Novabase",
               "PHR": "Pharol", "RAM": "Ramada"}
BOND_NAMES = {"SYBD.DE": ("SPDR 0–3 Year Euro Corporate", "Short maturities"),
              "EUNT.DE": ("iShares Euro Corporate 1–5 Year", "Short to medium maturities"),
              "D5BG.DE": ("Xtrackers Euro Corporate", "All maturities"),
              "CC4.PA": ("Amundi Euro Corporate ESG", "All maturities")}
# Links shown in the footer. Leave a link empty to hide it.
LINKS = {"Notebook (Google Colab)": "https://colab.research.google.com/drive/1eLGHgRuFtqpd0ZAGR2zTLixFGEb2M6n4",
         "Source code (GitHub)": "https://github.com/mmmccm10/dh-fund-app",
         "Live app": "https://dh-fund-nova.streamlit.app"}


def logo_html():
    """The school logo for the top bar: put nova_logo.svg or nova_logo.png in an `assets` folder next to this file."""
    for name, mime in [("nova_logo.png", "image/png"), ("nova_logo.svg", "image/svg+xml")]:
        file = pathlib.Path(__file__).parent / "assets" / name
        if file.exists():
            return (f'<img class="{"dark" if name.endswith(".svg") else ""}" '
                    f'src="data:{mime};base64,{base64.b64encode(file.read_bytes()).decode()}" alt="Nova SBE">')
    return '<span class="school">Nova SBE</span>'


STRESS_PERIODS = [("Covid-19 sell-off", "2020-02-19", "2020-03-23"), ("Recovery after Covid-19", "2020-03-23", "2020-12-31"),
                  ("Rate rises of 2022", "2021-12-31", "2022-09-30"), ("Last 12 months", None, None)]

st.set_page_config(page_title=FUND_NAME, layout="wide", initial_sidebar_state="collapsed")

# ----------------------------------------------------------------------------------------------
# Page style
# ----------------------------------------------------------------------------------------------
st.markdown(f"""
<style>
@import url('{FONT_URL}');
html, body, [class*="st-"], .stMarkdown, p, li, label, input, button {{ font-family: {SANS}; font-weight: 300; }}
span[data-testid="stIconMaterial"], [class*="material-symbols"] {{ font-family: 'Material Symbols Rounded' !important; }}
header[data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu, footer {{ display: none !important; }}
.stApp {{ background: {BG}; }}
.block-container {{ max-width: 1300px; padding: 120px 48px 48px 48px; }}
html {{ scroll-behavior: smooth; scroll-padding-top: 96px; }}
#top, #goldenvisa, #strategy, #backtest, #method, #notes {{ scroll-margin-top: 100px; }}
.nav {{ position: fixed; top: 0; left: 0; right: 0; height: 84px; background: rgba(0,0,0,0.86); backdrop-filter: blur(10px);
        z-index: 9999; display: flex; align-items: center; justify-content: space-between; padding: 0 48px;
        border-bottom: 1px solid rgba(255,255,255,0.10); }}
.nav .brand {{ display: flex; align-items: center; gap: 18px; text-decoration: none; color: {INK}; line-height: 1; }}
.nav .brand img {{ height: 34px; width: auto; display: block; }}
.nav .brand img.dark {{ filter: invert(1) brightness(2); }}   /* a black file is shown white */
.nav .brand .school {{ font-family: {SANS}; font-weight: 600; font-size: 17px; letter-spacing: 3px; text-transform: uppercase; }}
.nav .brand .fundline {{ font-family: {SERIF}; font-size: 15px; letter-spacing: 0.4px; color: {PALE}; }}
.nav {{ box-sizing: border-box; width: 100%; }}
.nav .links {{ display: flex; align-items: center; white-space: nowrap; flex: none; }}
@media (max-width: 1150px) {{ .nav .links a:not(.cta) {{ margin-left: 18px; font-size: 14px; }} }}
.nav .links a {{ font-size: 15px; font-weight: 400; color: {INK}; text-decoration: none; margin-left: 30px; letter-spacing: 0.2px; }}
.nav .links a:hover {{ color: {PALE}; }}
.nav .links a.cta {{ background: {BRAND}; color: {ON_BRAND}; padding: 10px 16px; font-weight: 600; }}
.nav .links a.cta:hover {{ background: {BRIGHT}; color: {ON_BRAND}; }}
@media (max-width: 900px) {{ .nav {{ padding: 0 16px; height: 68px; }} .nav .links a:not(.cta) {{ display: none; }}
  .block-container {{ padding: 96px 16px 32px 16px; }} }}
.eyebrow {{ display: flex; align-items: center; gap: 22px; font-size: 13.5px; font-weight: 400; letter-spacing: 1.1px;
            text-transform: uppercase; color: {INK}; margin: 0 0 26px 0; }}
.eyebrow::after {{ content: ""; width: 64px; border-top: 2px solid {INK}; }}
.hero {{ display: grid; grid-template-columns: 1.2fr 1fr; gap: 56px; align-items: end; padding: 28px 0 10px 0; }}
@media (max-width: 1000px) {{ .hero {{ grid-template-columns: 1fr; gap: 24px; }} }}
.hero h1 {{ font-family: {SERIF}; font-weight: 300; font-size: clamp(46px, 6.2vw, 86px); line-height: 1.04; margin: 0; padding: 0;
            letter-spacing: 0.4px; color: {INK}; }}
.hero h1 b {{ font-weight: 600; }}
.hero h1 span {{ display: block; padding-left: 0.9em; }}
.hero p.lead {{ font-size: 20px; line-height: 1.5; margin: 26px 0 0 0; color: {INK}; max-width: 560px; }}
.members {{ display: flex; flex-wrap: wrap; gap: 6px 22px; margin: 22px 0 0 0; font-size: 15px; color: {MUTED}; }}
.members b {{ font-weight: 400; color: {INK}; }}
h2.section {{ font-family: {SERIF}; font-weight: 300; font-size: clamp(36px, 4.2vw, 56px); line-height: 1.12; margin: 0 0 8px 0;
              padding: 0; letter-spacing: 0.3px; color: {INK}; }}
h2.section b {{ font-weight: 600; }}
.rule {{ border: 0; margin: 84px 0 0 0; }}
.split {{ display: flex; justify-content: space-between; align-items: flex-end; gap: 24px; flex-wrap: wrap; margin-bottom: 18px; }}
.split .meta {{ text-align: right; color: {MUTED}; font-size: 15px; line-height: 1.6; }}
.facts {{ display: grid; grid-template-columns: repeat(6, 1fr); border-top: 1px solid {LINE}; border-bottom: 1px solid {LINE};
          margin: 46px 0 0 0; }}
@media (max-width: 1000px) {{ .facts {{ grid-template-columns: repeat(3, 1fr); }} }}
.fact {{ padding: 18px 18px 16px 0; }}
.fact .k {{ font-size: 12.5px; letter-spacing: 1px; text-transform: uppercase; color: {MUTED}; }}
.fact .v {{ font-size: 19px; font-weight: 400; margin-top: 4px; color: {INK}; }}
.bar {{ display: flex; gap: 2px; height: 6px; margin: 30px 0 22px 0; }}
.cards {{ display: grid; grid-template-columns: 1.6fr repeat(4, 1fr); gap: 2px; }}
@media (max-width: 1000px) {{ .cards {{ grid-template-columns: 1fr 1fr; }} .card.wide {{ grid-column: 1 / -1; }} }}
.card {{ background: {PANEL}; padding: 30px 26px 28px 26px; min-height: 230px; display: flex; flex-direction: column;
         transition: background .25s ease; }}
.card:hover {{ background: #1A1C22; }}
.card .pct {{ font-family: {SERIF}; font-size: 50px; font-weight: 300; line-height: 1; color: {INK}; }}
.card .tick {{ font-size: 12.5px; letter-spacing: 1.1px; text-transform: uppercase; color: {PALE}; margin-top: 22px; font-weight: 400; }}
.card .name {{ font-size: 20px; font-weight: 400; line-height: 1.3; margin-top: 4px; color: {INK}; }}
.card .sub {{ font-size: 15px; color: {MUTED}; margin-top: 6px; line-height: 1.45; }}
.chips {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 14px; }}
.chip {{ border: 1px solid {LINE}; padding: 3px 10px; font-size: 14px; color: {INK}; }}
table.cmp {{ width: 100%; border-collapse: collapse; font-size: 17px; }}
table.cmp, table.cmp th, table.cmp td {{ border-left: 0 !important; border-right: 0 !important; border-bottom: 0 !important; color: {INK}; }}
table.cmp th {{ border-top: 0 !important; text-align: right; font-weight: 400; padding: 8px 0 8px 0; vertical-align: bottom;
                font-size: 13px; letter-spacing: 1px; text-transform: uppercase; }}
table.cmp th:first-child, table.cmp td:first-child {{ text-align: left; color: {MUTED}; }}
table.cmp td {{ text-align: right; padding: 14px 0; border-top: 1px solid {LINE} !important; font-variant-numeric: tabular-nums; }}
table.cmp td.fund {{ font-weight: 600; }}
table.cmp tr.big td {{ font-family: {SERIF}; font-size: 34px; font-weight: 300; }}
table.cmp tr.big td:first-child {{ font-family: {SANS}; font-size: 17px; }}
table.cmp tr:hover td {{ background: rgba(255,255,255,0.03); }}
table.cmp.tight td {{ padding: 9px 0; font-size: 15px; }}
table.cmp.tight th {{ font-size: 12px; }}
td.neg {{ color: {LOSS} !important; }}
.panel {{ background: {PANEL}; padding: 40px 44px 30px 44px; }}
.panel h3 {{ font-family: {SERIF}; font-weight: 300; font-size: 34px; margin: 0 0 16px 0; padding: 0; color: {INK}; }}
.three {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 2px; margin: 30px 0 30px 0; }}
@media (max-width: 900px) {{ .three {{ grid-template-columns: 1fr; }} }}
.three > div {{ background: {PANEL}; padding: 34px 30px; }}
.three h4 {{ font-family: {SERIF}; font-size: 26px; font-weight: 300; margin: 0 0 12px 0; padding: 0; color: {INK}; }}
.three p {{ font-size: 16.5px; line-height: 1.6; margin: 0; color: {MUTED}; }}
.note {{ font-size: 14.5px; color: {MUTED}; margin: 8px 0 0 0; line-height: 1.5; }}
.note sup, td sup, .fact sup {{ color: {PALE}; font-size: 0.7em; }}
.foot {{ color: {MUTED}; font-size: 13.5px; border-top: 1px solid {LINE}; margin-top: 84px; padding-top: 22px; line-height: 1.6; }}
.foot ol {{ padding-left: 18px; margin: 8px 0 18px 0; }}
.foot li {{ font-size: 13.5px; color: {MUTED}; margin-bottom: 4px; }}
div[data-testid="stExpander"] details {{ border-radius: 0; border: 1px solid {LINE}; background: {BG}; }}
.stButton > button {{ border-radius: 0; border: 1px solid rgba(255,255,255,0.55); background: transparent;
    color: {INK}; font-weight: 400; letter-spacing: 0.2px; transition: all .2s ease; }}
.stButton > button:hover {{ background: {INK}; border-color: {INK}; }}
.stButton > button:hover * {{ color: #000 !important; }}
div[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius: 0 !important; }}
div[data-baseweb="input"], div[data-baseweb="base-input"], input {{ border-radius: 0 !important; }}
[data-testid="stHeaderActionElements"] {{ display: none !important; }}
iframe {{ display: block; }}
p.intro {{ font-size: 19px; line-height: 1.55; color: {INK}; max-width: 820px; margin: 14px 0 30px 0; }}
.benefits {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 2px; }}
@media (max-width: 1000px) {{ .benefits {{ grid-template-columns: 1fr 1fr; }} }}
.benefits > div {{ background: {PANEL}; padding: 26px 24px 26px 24px; }}
.benefits b {{ font-family: {SERIF}; font-weight: 300; font-size: 34px; color: {BRIGHT}; line-height: 1; }}
.benefits h4 {{ font-size: 19px; font-weight: 600; margin: 14px 0 6px 0; padding: 0; color: {INK}; }}
.benefits p {{ font-size: 15.5px; line-height: 1.5; color: {MUTED}; margin: 0; }}
.product {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 34px; margin: 34px 0 8px 0; }}
@media (max-width: 1000px) {{ .product {{ grid-template-columns: 1fr; }} }}
.product h4 {{ font-family: {SERIF}; font-weight: 300; font-size: 25px; margin: 0 0 4px 0; padding: 0; color: {INK}; }}
.product .rows div span:first-child {{ color: {MUTED}; }} .product .rows div span:last-child {{ color: {INK}; }}
/* The fund's logo: a solid square with the initials set low and left, a hairline frame inside it, a hairline divider,
   then the word in spaced capitals with a small descriptor. Everything sits on the square's bottom edge. */
.dhl {{ display: flex; align-items: stretch; gap: 0.26em; margin: 0; padding: 0; font-size: clamp(64px, 8.2vw, 116px); line-height: 1;
        animation: rise 1s cubic-bezier(.2,.7,.2,1) both; }}
.hero .dhl {{ font-size: clamp(60px, 8.2vw, 116px); letter-spacing: 0; line-height: 1; flex-direction: row; flex-wrap: nowrap; }}
.dhl i, .dhl em {{ font-style: normal; white-space: nowrap; }}
.dhl .sq {{ position: relative; width: 1.95em; height: 1.95em; background: {BRAND}; color: {ON_BRAND}; display: flex; align-items: center;
            justify-content: center; flex: none; padding: 0; font-family: {SERIF}; font-weight: 500; font-size: 0.8em; letter-spacing: -0.02em;
            line-height: 1; overflow: hidden; }}   /* the initials are centred and sized to stay inside the square in every browser */
.dhl .sq::after {{ content: ""; position: absolute; inset: 0.07em; border: 1px solid rgba(0,0,0,0.4); pointer-events: none; }}
.dhl .w {{ display: flex; flex-direction: column; justify-content: flex-end; gap: 0.1em; padding: 0 0 0.13em 0.26em;
           border-left: 1px solid rgba(255,255,255,0.4); }}
.dhl .n {{ font-family: {SANS}; font-weight: 300; font-size: 0.4em; letter-spacing: 0.36em; text-transform: uppercase; color: {INK};
           line-height: 1; margin-right: -0.36em; }}
.dhl .t {{ font-family: {SANS}; font-weight: 400; font-size: 0.115em; letter-spacing: 0.3em; text-transform: uppercase; color: {PALE};
           line-height: 1.2; white-space: nowrap; }}
.dhl.mini {{ font-size: 23px; gap: 9px; animation: none; padding-left: 18px; border-left: 1px solid {LINE}; align-items: center; }}
.dhl.mini .sq::after {{ display: none; }}
.dhl.mini .sq {{ font-size: 0.72em; width: 2.1em; height: 2.1em; }}
.dhl.mini .w {{ border-left: 0; padding: 0; }}
@media (max-width: 900px) {{ .dhl.mini .w {{ display: none; }} .dhl.mini {{ padding-left: 12px; }} .nav .brand {{ gap: 12px; }}
  .nav .brand img {{ height: 28px; }} .nav .links a.cta {{ padding: 8px 10px; font-size: 14px; }} }}
.dhl.mini .n {{ font-size: 12.5px; letter-spacing: 4px; font-weight: 400; margin-right: 0; }}
.hstats {{ display: grid; grid-template-columns: 1fr 1fr; border-top: 1px solid {LINE}; animation: rise .9s cubic-bezier(.2,.7,.2,1) .55s both; }}
.hstats > div {{ padding: 16px 18px 14px 0; border-bottom: 1px solid {LINE}; }}
.hstats > div:nth-child(even) {{ padding-left: 22px; border-left: 1px solid {LINE}; }}
.hstats .k {{ font-size: 12.5px; letter-spacing: 1px; text-transform: uppercase; color: {MUTED}; font-weight: 400; }}
.hstats .v {{ font-family: {SERIF}; font-weight: 300; font-size: clamp(34px, 3.6vw, 50px); line-height: 1.15; color: {INK}; }}
.hstats > div:first-child .v {{ color: {BRIGHT}; }}
.hstats .d {{ font-size: 14px; color: {MUTED}; }}
.strip {{ display: grid; grid-template-columns: 1.25fr 1fr; gap: 2px; }}
@media (max-width: 1000px) {{ .strip {{ grid-template-columns: 1fr; }} }}
.strip .card {{ min-height: 0; padding: 26px 28px 24px 28px; }}
.strip .top {{ display: flex; align-items: flex-start; gap: 22px; }}
.strip .top .tick {{ margin-top: 4px; }}
.strip .pct {{ font-size: 64px; }}
.strip .sub {{ margin-top: 16px; }}
.rows {{ margin-top: 14px; }}
.rows div {{ display: flex; justify-content: space-between; gap: 16px; padding: 9px 0; border-top: 1px solid {LINE}; font-size: 15.5px; color: {INK}; }}
.rows div span:last-child {{ color: {MUTED}; text-align: right; }}
div[data-testid="stColumn"]:has(h3.rail) > div {{ position: sticky; top: 100px; max-height: calc(100vh - 112px); overflow-y: auto;
    padding-right: 8px; scrollbar-width: thin; scrollbar-color: rgba(255,255,255,0.25) transparent; }}
@media (max-width: 900px) {{ div[data-testid="stColumn"]:has(h3.rail) > div {{ position: static; max-height: none; }} }}
.stButton > button[kind="primary"], .stButton > button[data-testid="stBaseButton-primary"] {{ background: {BRAND}; border-color: {BRAND}; }}
.stButton > button[kind="primary"] *, .stButton > button[data-testid="stBaseButton-primary"] * {{ color: {ON_BRAND} !important; font-weight: 600; }}
.foot a {{ color: {INK}; text-decoration: underline; text-underline-offset: 4px; margin-right: 22px; }}
/* --- motion: the hero animates on load; other headers and blocks animate when scrolled into view --- */
@keyframes rise {{ from {{ opacity: 0; transform: translateY(34px); }} to {{ opacity: 1; transform: none; }} }}
@keyframes wipe {{ from {{ clip-path: inset(0 0 100% 0); transform: translateY(42%); }} to {{ clip-path: inset(-10% 0 -10% 0); transform: none; }} }}
@keyframes grow {{ from {{ width: 0; }} to {{ width: 64px; }} }}
.hero h1 b {{ display: block; animation: wipe 1.1s cubic-bezier(.2,.7,.2,1) both; }}
.hero h1 span {{ animation: wipe 1.1s cubic-bezier(.2,.7,.2,1) .18s both; }}
.hero .eyebrow, .hero p.lead, .hero .members, .hero .note {{ animation: rise .9s cubic-bezier(.2,.7,.2,1) .45s both; }}
.hero .eyebrow::after {{ animation: grow .9s ease .8s both; }}
/* a thin strip stays unmasked (and transparent) so the browser can still tell when the heading enters the screen */
body.reveal-on :is(h2.section, h3.pane) {{ clip-path: inset(0 0 94% 0); transform: translateY(42%); opacity: 0;
    transition: clip-path 1s cubic-bezier(.2,.7,.2,1), transform 1s cubic-bezier(.2,.7,.2,1), opacity .25s ease; }}
body.reveal-on :is(h2.section, h3.pane).in {{ clip-path: inset(-10% 0 -10% 0); transform: none; opacity: 1; }}
body.reveal-on :is(.eyebrow, h4.sub, .card, .fact, .three > div, .panel, .pf, .foot, .benefits > div, .product > div):not(.hero *) {{ opacity: 0; transform: translateY(26px);
    transition: opacity .8s ease, transform .9s cubic-bezier(.2,.7,.2,1); }}
body.reveal-on :is(.eyebrow, h4.sub, .card, .fact, .three > div, .panel, .pf, .foot, .benefits > div, .product > div).in {{ opacity: 1; transform: none; }}
body.reveal-on .eyebrow:not(.hero *)::after {{ width: 0; transition: width .9s ease .35s; }}
body.reveal-on .eyebrow.in::after {{ width: 64px; }}
body.reveal-on :is(.card, .fact, .three > div):nth-child(2) {{ transition-delay: .08s; }}
body.reveal-on :is(.card, .fact, .three > div):nth-child(3) {{ transition-delay: .16s; }}
body.reveal-on :is(.card, .fact):nth-child(4) {{ transition-delay: .24s; }}
body.reveal-on :is(.card, .fact):nth-child(5) {{ transition-delay: .32s; }}
body.reveal-on .fact:nth-child(6) {{ transition-delay: .40s; }}
@media (prefers-reduced-motion: reduce) {{
  .hero h1 b, .hero h1 span, .hero .eyebrow, .hero p.lead, .hero .members, .hero .eyebrow::after {{ animation: none; }}
  body.reveal-on :is(h2.section, h3.pane, .eyebrow, h4.sub, .card, .fact, .three > div, .panel, .pf, .foot) {{
    opacity: 1 !important; transform: none !important; clip-path: none !important; transition: none !important; }}
  body.reveal-on .eyebrow::after {{ width: 64px !important; }} }}
h3.pane {{ font-family: {SERIF}; font-weight: 300; font-size: 38px; margin: 0 0 22px 0; padding: 0; color: {INK}; }}
h4.sub {{ font-family: {SANS}; font-weight: 400; font-size: 24px; margin: 18px 0 4px 0; padding: 0; color: {INK}; }}
.pf {{ border-top: 1px solid {LINE}; padding: 16px 0 4px 0; }}
.pf-name {{ font-size: 19px; font-weight: 600; color: {INK}; display: flex; align-items: center; gap: 10px; }}
.pf-name i {{ width: 9px; height: 9px; display: inline-block; }}
.pf-sub {{ font-size: 14.5px; color: {MUTED}; margin-top: 4px; }}
div[data-testid="stColumn"]:has(h3.pane) {{ position: relative; }}
/* horizontal radios become underlined tabs */
div[role="radiogroup"][aria-orientation="horizontal"], div[role="radiogroup"]:has(> label:nth-child(3)) {{ gap: 6px 30px; border-bottom: 1px solid {LINE}; }}
div[role="radiogroup"] > label > div:first-child {{ display: none; }}
div[role="radiogroup"] > label {{ padding: 0 0 10px 0; margin: 0 0 -1px 0; border-bottom: 2px solid transparent; cursor: pointer; }}
div[role="radiogroup"] > label p {{ font-size: 17px; color: {MUTED}; font-weight: 400; }}
div[role="radiogroup"] > label:hover p {{ color: {INK}; }}
div[role="radiogroup"] > label:has(input:checked) {{ border-bottom-color: {INK}; }}
div[role="radiogroup"] > label:has(input:checked) p {{ color: {INK}; }}
table.perf td {{ vertical-align: top; padding: 18px 0; }}
table.perf .who {{ border-left: 3px solid; padding-left: 12px; color: {INK}; font-size: 15.5px; line-height: 1.3; }}
table.perf .who span {{ display: block; color: {MUTED}; font-size: 13.5px; margin-top: 2px; }}
table.perf .delta {{ font-size: 13px; color: {PALE}; margin-top: 3px; }}
.donut-title {{ font-size: 18px; font-weight: 400; color: {INK}; margin: 10px 0 4px 0; }}
.keys div {{ display: flex; align-items: center; gap: 10px; font-size: 15px; color: {MUTED}; padding: 5px 0; }}
.keys i {{ width: 9px; height: 9px; display: inline-block; flex: none; }}
.keys b {{ margin-left: auto; font-weight: 400; color: {INK}; font-variant-numeric: tabular-nums; }}
</style>
<div class="nav">
  <a class="brand" href="#top" target="_self">{logo_html()}<span class="dhl mini" aria-label="{FUND_NAME}"><i class="sq">{FUND_BOLD}</i><em class="w"><i class="n">{FUND_LIGHT}</i></em></span></a>
  <div class="links">
    <a href="#goldenvisa" target="_self">Golden Visa</a>
    <a href="#strategy" target="_self">The fund</a>
    <a href="#method" target="_self">Method</a>
    <a href="#notes" target="_self">Endnotes</a>
    <a class="cta" href="#backtest" target="_self">Explore the backtest &nbsp;→</a>
  </div>
</div>
<div id="top"></div>
""", unsafe_allow_html=True)


# ----------------------------------------------------------------------------------------------
# Data and calculations (all from strategy.py)
# ----------------------------------------------------------------------------------------------
@st.cache_data(ttl=24 * 3600, show_spinner="Downloading market data (about 30 seconds)...")
def load_data():
    return s.load_all_data(s.START, s.END, s.PSI_MEMBERS, s.BOND_ETFS, s.BENCH_EQUITY, s.BENCH_BOND, s.PSI_INDEX,
                           s.RF_SERIES, s.USE_CURRENT_SHARES_FALLBACK, s.TRADING_DAYS)


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def run(_data, n_stocks, equity_weight, rebalance, cost_bps, mgmt_fee, bond_weights):
    """Run the strategy for one set of assumptions. bond_weights is a tuple of (ticker, weight)."""
    return s.run_strategy(_data, s.START, s.END, s.PSI_MEMBERS, n_stocks, equity_weight, rebalance, cost_bps, mgmt_fee,
                          dict(bond_weights), s.BENCH_EQUITY, s.BENCH_BOND, s.BENCH_EQUITY_WEIGHT, s.PSI_INDEX)


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def euro_inflation(start, end):
    """Average yearly euro-area inflation over the sample (HICP index from the ECB). None if unavailable."""
    try:
        first = (pd.Period(start, "M") - 1).strftime("%Y-%m")
        url = f"https://data-api.ecb.europa.eu/service/data/ICP/M.U2.N.000000.4.INX?format=csvdata&startPeriod={first}"
        raw = pd.read_csv(url, usecols=["TIME_PERIOD", "OBS_VALUE"])
        index = pd.Series(raw["OBS_VALUE"].values, index=pd.PeriodIndex(raw["TIME_PERIOD"], freq="M")).loc[:pd.Period(end, "M")]
        months = len(index) - 1
        return (index.iloc[-1] / index.iloc[0]) ** (12 / months) - 1 if months >= 12 else None
    except Exception:
        return None


def equity_share_path(returns, targets, stocks):
    """Share of the fund in stocks on every day: it starts at the target and drifts until the next rebalance."""
    days_all, decisions, parts = returns.index, targets.index, []
    for i, d in enumerate(decisions):
        end = decisions[i + 1] if i + 1 < len(decisions) else days_all[-1]
        days = days_all[(days_all > d) & (days_all <= end)]
        value = (1 + returns.loc[days, targets.columns]).cumprod().mul(targets.loc[d], axis=1)
        parts.append(value[stocks].sum(axis=1) / value.sum(axis=1))
    return pd.concat(parts)


def all_measures(r, rf, bench, inflation):
    """The notebook's measures plus growth of 1 euro, compound growth rate and maximum drawdown."""
    m = s.performance_measures(r, rf, bench, s.TRADING_DAYS)
    growth = (1 + r).prod()
    cagr = growth ** (s.TRADING_DAYS / len(r)) - 1
    m["Growth of €1"] = growth
    m["Compound annual growth rate"] = cagr
    m["Maximum drawdown"] = s.drawdown(r).min()
    m["Real compound annual growth rate"] = (1 + cagr) / (1 + inflation) - 1 if inflation is not None else np.nan
    return m


def window_return(r, start=None, end=None, annualize=False):
    """Compounded return of r after `start` up to `end`. Annualized with trading days if asked."""
    part = r.loc[(r.index > pd.Timestamp(start)) if start is not None else slice(None)]
    part = part.loc[:pd.Timestamp(end)] if end is not None else part
    if part.empty:
        return np.nan
    total = (1 + part).prod()
    return total ** (s.TRADING_DAYS / len(part)) - 1 if annualize else total - 1


def trailing_returns(r):
    """Latest month, year to date, 1, 3 and 5 years (annualized beyond one year) and since inception."""
    last = r.index[-1]
    back = lambda years: last - pd.DateOffset(years=years)
    return {last.strftime("%B"): window_return(r, last - pd.offsets.MonthEnd(1)),
            "Year to date": window_return(r, pd.Timestamp(last.year - 1, 12, 31)),
            "1 year": window_return(r, back(1)),
            "3 years": window_return(r, back(3), annualize=True),
            "5 years": window_return(r, back(5), annualize=True),
            "Since inception": window_return(r, annualize=True)}


def monthly_table(r):
    """Calendar months in columns, years in rows, plus the full-year return."""
    monthly = (1 + r).groupby([r.index.year, r.index.month]).prod() - 1
    table = monthly.unstack().reindex(columns=range(1, 13))
    table["Year"] = (1 + r).groupby(r.index.year).prod() - 1
    return table


# ----------------------------------------------------------------------------------------------
# Charts: Plotly in a small HTML component, with a left-to-right reveal when the chart is drawn
# ----------------------------------------------------------------------------------------------
def show_chart(traces, layout, height=460):
    base = {
        "font": {"family": "'Albert Sans', Helvetica, Arial, sans-serif", "size": 14, "color": INK},
        "paper_bgcolor": BG, "plot_bgcolor": BG, "margin": {"l": 64, "r": 28, "t": 40, "b": 36}, "showlegend": False,
        "hovermode": "x unified", "hoverlabel": {"bgcolor": PANEL, "bordercolor": PALE, "font": {"size": 14, "color": INK}},
        "xaxis": {"showgrid": False, "linecolor": "rgba(255,255,255,0.3)", "tickcolor": "rgba(255,255,255,0.3)", "ticks": "outside",
                  "tickfont": {"color": "rgba(255,255,255,0.7)"}, "showspikes": True, "spikemode": "across", "spikethickness": 1,
                  "spikecolor": "rgba(255,255,255,0.45)", "spikedash": "solid"},
        "yaxis": {"gridcolor": "rgba(255,255,255,0.09)", "zeroline": False, "tickfont": {"color": "rgba(255,255,255,0.7)"}},
    }
    for key, value in layout.items():
        base[key] = {**base[key], **value} if isinstance(value, dict) and isinstance(base.get(key), dict) else value
    html = f"""
<link rel="stylesheet" href="{FONT_URL}">
<style>
  html, body {{ margin: 0; background: {BG}; }}
  #c {{ width: 100%; height: {height}px; }}
  @keyframes reveal {{ from {{ clip-path: inset(0 100% 0 0); }} to {{ clip-path: inset(0 0 0 0); }} }}
  @keyframes fade {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
  #c .plot {{ animation: reveal 1.5s cubic-bezier(.25,.6,.2,1) both; }}
  #c .annotation {{ animation: fade .6s ease 1.3s both; }}
  @media (prefers-reduced-motion: reduce) {{ #c .plot, #c .annotation {{ animation: none; }} }}
  #legend {{ display: flex; flex-wrap: wrap; gap: 6px 24px; font: 300 14.5px 'Albert Sans', Helvetica, Arial, sans-serif; color: {INK};
             min-height: 24px; padding: 0 0 2px 2px; }}
  #legend button {{ all: unset; cursor: pointer; display: flex; align-items: center; gap: 9px; }}
  #legend button:focus-visible {{ outline: 2px solid {PALE}; outline-offset: 3px; }}
  #legend button.off {{ opacity: 0.4; text-decoration: line-through; }}
  #legend i {{ display: inline-block; width: 24px; height: 0; border-top-style: solid; }}
  #legend i.block {{ width: 12px; height: 12px; border: 0; }}
</style>
<div id="legend"></div>
<div id="c"></div>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<script>
  const traces = {json.dumps(traces)};
  const draw = () => Plotly.newPlot("c", traces, {json.dumps(base)}, {{displayModeBar: false, responsive: true}});
  // Legend in HTML: one button per named series; a click hides or shows that series (and its glow).
  const named = traces.map((t, i) => [t, i]).filter(([t]) => t.name && t.type !== "heatmap" && t.type !== "pie" && t.showlegend !== false);
  const ordered = named.some(([t]) => t.type === "bar") ? named : named.slice().reverse();   // lines are drawn back to front
  if (named.length > 1) ordered.forEach(([t]) => {{
    const b = document.createElement("button"), sw = document.createElement("i");
    if (t.type === "bar") {{ sw.className = "block"; sw.style.background = t.marker.color; }}
    else {{ sw.style.borderTopColor = t.line.color; sw.style.borderTopWidth = Math.max(2, t.line.width) + "px";
            sw.style.borderTopStyle = t.line.dash === "dot" ? "dotted" : t.line.dash === "dash" ? "dashed" : "solid"; }}
    b.append(sw, t.name); b.title = "Click to hide or show";
    b.onclick = () => {{ const off = b.classList.toggle("off");
      const group = traces.map((x, i) => x.legendgroup === t.legendgroup ? i : -1).filter(i => i >= 0);
      Plotly.restyle("c", {{visible: off ? "legendonly" : true}}, group); }};
    document.getElementById("legend").append(b);
  }});
  // wait for the web font, so labels are measured with the right letter widths
  Promise.race([document.fonts.load("300 14px 'Albert Sans'"), new Promise(r => setTimeout(r, 1500))]).then(draw, draw);
</script>"""
    components.html(html, height=height + 34)


def dates(index):
    return [d.strftime("%Y-%m-%d") for d in index]


def line(series, name, colour, width=2, dash="solid", glow=False, **extra):
    """One line trace. With glow=True a wide, faint copy is drawn underneath it."""
    x, y = dates(series.index), [round(float(v), 5) for v in series.values]
    main = {"type": "scatter", "mode": "lines", "x": x, "y": y, "name": name, "legendgroup": name,
            "line": {"color": colour, "width": width, "dash": dash}, **extra}
    if not glow:
        return [main]
    halo = {"type": "scatter", "mode": "lines", "x": x, "y": y, "name": name, "legendgroup": name, "showlegend": False,
            "hoverinfo": "skip", "opacity": 0.30, "line": {"color": colour, "width": width + 12}}
    return [halo, main]


def end_label(series, text, colour):
    return {"x": dates(series.index[-1:])[0], "y": float(series.iloc[-1]), "text": text, "showarrow": False, "xanchor": "left",
            "xshift": 8, "font": {"color": colour, "size": 14}}


def sparkline(growth, colour):
    """A small inline line chart of a growth series, for the comparison table header."""
    y = growth.resample("ME").last().values
    w, h = 120, 28
    lo, hi = y.min(), y.max()
    points = " ".join(f"{i * w / (len(y) - 1):.1f},{h - 2 - (v - lo) / (hi - lo) * (h - 4):.1f}" for i, v in enumerate(y))
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="growth over the sample">'
            f'<polyline points="{points}" fill="none" stroke="{colour}" stroke-width="2" stroke-linejoin="round"/></svg>')


def show_kpis(items, note):
    """Headline numbers that count up when they appear. items: (label, value, format, sub-line, lead)."""
    cells = "".join(
        f'<div class="kpi{" lead" if lead else ""}"><div class="label">{label}</div>'
        f'<div class="value" data-v="{value}" data-f="{fmt}">&nbsp;</div><div class="delta">{sub}</div></div>'
        for label, value, fmt, sub, lead in items)
    html = f"""
<link rel="stylesheet" href="{FONT_URL}">
<style>
  html, body {{ margin: 0; background: {BG}; color: {INK}; font-family: 'Albert Sans', Helvetica, Arial, sans-serif; font-weight: 300; }}
  .kpis {{ display: grid; grid-template-columns: repeat({len(items)}, 1fr); border-top: 1px solid {LINE}; border-bottom: 1px solid {LINE}; }}
  .kpi {{ padding: 22px 24px 20px 24px; border-left: 1px solid {LINE}; }}
  .kpi:first-child {{ padding-left: 0; border-left: 0; }}
  .label {{ font-size: 12.5px; letter-spacing: 1.1px; text-transform: uppercase; color: {MUTED}; font-weight: 400; }}
  .value {{ font-family: 'Newsreader', 'Times New Roman', serif; font-weight: 300; font-size: clamp(34px, 4.3vw, 60px); line-height: 1.15;
            font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .lead .value {{ color: {BRIGHT}; }}
  .delta {{ font-size: 14px; color: {MUTED}; }}
  .note {{ font-size: 14.5px; color: {MUTED}; margin-top: 12px; }}
  @media (max-width: 760px) {{ .kpis {{ grid-template-columns: 1fr 1fr; }} .kpi:nth-child(odd) {{ padding-left: 0; border-left: 0; }} }}
</style>
<div class="kpis">{cells}</div><div class="note">{note}</div>
<script>
  const fmt = {{
    eur0: v => "€" + Math.round(v).toLocaleString("en-GB"), pct2: v => (v * 100).toFixed(2) + "%",
    pct1: v => (v * 100).toFixed(1).replace("-", "−") + "%", num2: v => v.toFixed(2)
  }};
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.querySelectorAll(".value").forEach(el => {{
    const target = parseFloat(el.dataset.v), f = fmt[el.dataset.f], t0 = performance.now(), ms = 1100;
    const from = el.dataset.f === "eur0" ? target * 0.55 : 0;
    const step = now => {{ const p = Math.min(1, (now - t0) / ms), e = 1 - Math.pow(1 - p, 3);
      el.textContent = f(from + (target - from) * e); if (p < 1) requestAnimationFrame(step); }};
    if (still) el.textContent = f(target); else requestAnimationFrame(step);
  }});
</script>"""
    components.html(html, height=196)


# ----------------------------------------------------------------------------------------------
# Load data, then the page
# ----------------------------------------------------------------------------------------------
try:
    data = load_data()
except Exception as error:   # Yahoo's free API sometimes refuses requests for a short while
    st.error("The market data could not be downloaded right now. Yahoo Finance sometimes limits "
             "free requests for a few minutes. Please reload the page shortly.")
    st.caption(f"Technical detail: {type(error).__name__}: {error}")
    st.stop()

DEFAULTS = {"equity": int(round(s.EQUITY_WEIGHT * 100)), "n_stocks": s.N_STOCKS, "cost": s.COST_BPS,
            "fee": round(s.MANAGEMENT_FEE * 100, 2),
            "rebalance": s.REBALANCE, **{f"w_{t}": int(round(w * 100)) for t, w in s.BOND_ETFS.items()}}
PRESETS = {"DH Fund": {}, "60% in stocks": {"equity": 60}, "100% in stocks": {"equity": 100},
           "5 stocks": {"n_stocks": 5}, "15 stocks": {"n_stocks": 15}, "No fee": {"fee": 0.0}}
for key, value in DEFAULTS.items():
    st.session_state.setdefault(key, value)
st.session_state.setdefault("amount", 500_000)


def apply_preset(changes):
    for key, value in {**DEFAULTS, **changes}.items():
        st.session_state[key] = value


prospectus = run(data, s.N_STOCKS, s.EQUITY_WEIGHT, s.REBALANCE, s.COST_BPS, s.MANAGEMENT_FEE, tuple(s.BOND_ETFS.items()))
latest = prospectus["decision_dates"][-1]
latest_stocks = [t.replace(".LS", "") for t in prospectus["rankings"][latest].index[:s.N_STOCKS]]
eq, bd = s.EQUITY_WEIGHT, 1 - s.EQUITY_WEIGHT
as_of = prospectus["portfolio"]["net"].index[-1]
bench_name = f"{s.BENCH_EQUITY_WEIGHT:.0%} PSI + {1 - s.BENCH_EQUITY_WEIGHT:.0%} euro corporate bond ETF"
first_day = prospectus["decision_dates"][0]
st.session_state.setdefault("entry", first_day.date())

# --- Hero with the headline results, fund facts and strategy ---
p_net, p_bench, p_rf = prospectus["portfolio"]["net"], prospectus["benchmark"]["gross"], prospectus["rf"]
P, PB = all_measures(p_net, p_rf, p_bench, None), all_measures(p_bench, p_rf, None, None)
headline = [("€1 invested became", f"€{P['Growth of €1']:.2f}", f"benchmark €{PB['Growth of €1']:.2f}"),
            ("Annualized mean return", f"{P['Annualized mean return']:.2%}", f"benchmark {PB['Annualized mean return']:.2%}"),
            ("Sharpe ratio", f"{P['Sharpe ratio']:.2f}", f"benchmark {PB['Sharpe ratio']:.2f}"),
            ("Maximum drawdown", f"{P['Maximum drawdown']:.1%}".replace("-", "−"), f"benchmark {PB['Maximum drawdown']:.1%}".replace("-", "−"))]
facts = [("Rebalancing", s.REBALANCE.capitalize()), ("Holdings", f"{s.N_STOCKS} stocks, {len(s.BOND_ETFS)} bond ETFs"),
         ("Trading cost", f"{s.COST_BPS / 100:.2f}% of value traded"), ("Benchmark", bench_name),
         ("Management fee", f"{s.MANAGEMENT_FEE:.2%} a year"), ("Backtest", f"{pd.Timestamp(s.START).strftime('%b %Y')} – {as_of.strftime('%b %Y')}")]
st.markdown(f"""
<div class="hero">
  <div>
    <p class="eyebrow">2270 Financial Modeling &nbsp;·&nbsp; {GROUP}</p>
    <div class="dhl" role="heading" aria-level="1" aria-label="{FUND_NAME}"><i class="sq">{FUND_BOLD}</i><em class="w"><i class="n">{FUND_LIGHT}</i><i class="t">Portugal · Golden Visa</i></em></div>
    <p class="lead">Portugal's ten largest listed companies and euro investment-grade corporate bonds, in one
    rules-based portfolio built for the Golden Visa fund route.</p>
    <div class="members">{"".join(f"<span><b>{m}</b></span>" for m in MEMBERS)}</div>
  </div>
  <div>
    <div class="hstats">{"".join(f'<div><div class="k">{k}</div><div class="v">{v}</div><div class="d">{d}</div></div>' for k, v, d in headline)}</div>
    <p class="note">Backtest with the fund's settings, after trading costs and the management fee<sup>1</sup>. The benchmark leaves out dividends<sup>3</sup>.</p>
  </div>
</div>
<div class="facts">{"".join(f'<div class="fact"><div class="k">{k}</div><div class="v">{v}</div></div>' for k, v in facts)}</div>
<hr class="rule" id="goldenvisa">
<p class="eyebrow">Why this fund</p>
<h2 class="section"><b>A Golden Visa</b> through Portuguese companies</h2>
<p class="intro">Portugal's Golden Visa is a residence permit for investors from outside the European Union. Since the property route
closed in 2023, the main way in is an investment of at least €500,000 in a qualifying fund. DH Fund is designed around that route.</p>
<div class="benefits">
  <div><b>01</b><h4>Residence in Portugal</h4><p>The right to live, work and study in Portugal, for the investor and close family members.</p></div>
  <div><b>02</b><h4>Travel in Schengen</h4><p>Visa-free travel across the Schengen area with a Portuguese residence permit.</p></div>
  <div><b>03</b><h4>Little time required</h4><p>The stay requirement is short: about a week in Portugal a year, on average.</p></div>
  <div><b>04</b><h4>A route to stay</h4><p>After the qualifying period, a path to permanent residence and, under the nationality law in force, to citizenship.</p></div>
</div>
<div class="product">
  <div>
    <h4>What the route asks of a fund</h4>
    <div class="rows">
      <div><span>Minimum investment</span><span>€500,000</span></div>
      <div><span>Invested in Portuguese companies</span><span>At least 60%</span></div>
      <div><span>Fund maturity when you invest</span><span>At least 5 years</span></div>
      <div><span>Property</span><span>Not allowed</span></div>
    </div>
  </div>
  <div>
    <h4>How DH Fund answers</h4>
    <div class="rows">
      <div><span>Portuguese companies</span><span>{eq:.0%} target, 5 points above the minimum</span></div>
      <div><span>What it holds</span><span>{s.N_STOCKS} listed stocks and {len(s.BOND_ETFS)} bond ETFs</span></div>
      <div><span>How it is run</span><span>By rule, reviewed every quarter</span></div>
      <div><span>Costs</span><span>{s.MANAGEMENT_FEE:.1%} a year, plus {s.COST_BPS / 100:.2f}% on trades</span></div>
    </div>
  </div>
  <div>
    <h4>What an investor should know</h4>
    <div class="rows">
      <div><span>Largest fall in the backtest</span><span>{P['Maximum drawdown']:.0%}</span></div>
      <div><span>Yearly swings (volatility)</span><span>{P['Annualized volatility']:.0%}</span></div>
      <div><span>Concentration</span><span>Ten stocks from one small market</span></div>
      <div><span>The 60% line</span><span>Crossed on some days in March 2020</span></div>
    </div>
  </div>
</div>
<p class="note">A course project, not a fund on sale. The Golden Visa rules above are a summary as we understand them in 2026 and they change;
check them with AIMA, the Portuguese immigration agency, and a lawyer before relying on them. Whether a fund qualifies is decided by the
regulator, not by its manager<sup>4</sup>.</p>
<hr class="rule" id="strategy">
<p class="eyebrow">The portfolio</p>
<h2 class="section"><b>Two sleeves,</b> one rule</h2>
<div class="bar" role="img" aria-label="{eq:.0%} Portuguese stocks, {bd:.0%} bond ETFs">
  <div style="flex:{eq}; background:{BRAND}"></div><div style="flex:{bd}; background:{PALE}"></div>
</div>
<div class="strip">
  <div class="card">
    <div class="top"><div class="pct">{eq:.0%}</div><div><div class="tick">Portuguese stocks</div>
    <div class="name">The ten largest companies of the PSI, Portugal's main stock index, {eq / s.N_STOCKS:.1%} each</div></div></div>
    <div class="sub">Chosen by market value at the close of {latest.strftime('%d %B %Y')}, and reviewed every quarter:</div>
    <div class="chips">{"".join(f'<span class="chip">{STOCK_NAMES.get(t, t)}</span>' for t in latest_stocks)}</div>
  </div>
  <div class="card">
    <div class="top"><div class="pct">{bd:.0%}</div><div><div class="tick">Euro corporate bonds</div>
    <div class="name">Four investment-grade bond funds, {bd / len(s.BOND_ETFS):.2%} each</div></div></div>
    <div class="rows">{"".join(f'<div><span>{BOND_NAMES[t][0]}</span><span>{BOND_NAMES[t][1]}</span></div>' for t in s.BOND_ETFS)}</div>
  </div>
</div>
<hr class="rule" id="backtest">
<div class="split">
  <div><p class="eyebrow">Historical performance</p><h2 class="section"><b>Explore</b> the backtest</h2></div>
  <div class="meta">{pd.Timestamp(s.START).strftime('%B %Y')} – {pd.Timestamp(s.END).strftime('%B %Y')}<br>
  {len(prospectus["portfolio"]["net"]):,} daily returns</div>
</div>
""", unsafe_allow_html=True)

# --- Workspace: portfolios on the left, analysis on the right ---
rail, main = st.columns([1, 2.45], gap="large")

with rail:
    st.markdown('<h3 class="pane rail">Your investment</h3>', unsafe_allow_html=True)
    st.number_input("Amount invested (€)", 10_000, 10_000_000, step=50_000, key="amount")
    st.date_input("Entry date", key="entry", min_value=first_day.date(), max_value=(as_of - pd.DateOffset(months=1)).date(),
                  format="DD/MM/YYYY", help="The day you would have bought the fund. If the market was closed, the previous trading day is used.")
    changed = any(st.session_state[k] != v for k, v in DEFAULTS.items())
    st.markdown(f'<h3 class="pane" style="margin-top:26px">Portfolios</h3>'
                f'<div class="pf"><div class="pf-name"><i style="background:{PALE}"></i>DH Fund</div>'
                f'<div class="pf-sub">{eq:.0%} stocks · {s.N_STOCKS} companies · {s.REBALANCE} · {s.MANAGEMENT_FEE:.1%} fee</div></div>',
                unsafe_allow_html=True)
    compare = st.toggle("Compare with yours", value=True, help="Show DH Fund beside your portfolio.") if changed else True
    st.markdown(f'<div class="pf" style="margin-top:18px"><div class="pf-name"><i style="background:{BRIGHT}"></i>Your portfolio</div>'
                f'<div class="pf-sub">Start from a scenario or set each assumption.</div></div>', unsafe_allow_html=True)
    names = list(PRESETS)
    for row in range(0, len(names), 2):
        for col, name in zip(st.columns(2), names[row:row + 2]):
            active = all(st.session_state[k] == v for k, v in {**DEFAULTS, **PRESETS[name]}.items())
            col.button(name, on_click=apply_preset, args=(PRESETS[name],), use_container_width=True,
                       type="primary" if active else "secondary")
    st.slider("Share in Portuguese stocks (%)", 60, 100, step=5, key="equity",
              help="The Golden Visa fund route requires at least 60%. DH Fund uses 65%.")
    st.slider("Number of stocks held", 5, 15, key="n_stocks", help="The largest PSI members by market capitalisation.")
    st.slider("Trading cost (basis points; 100 = 1%)", 0, 50, step=5, key="cost",
              help="Charged on the value traded at each rebalance, including the first purchase.")
    st.slider("Management fee (% a year)", 0.0, 3.0, step=0.25, key="fee",
              help="Charged on the value of the fund every trading day. DH Fund charges 1.5%. The benchmark pays no fee.")
    with st.expander("Bond ETF weights and rebalancing"):
        for ticker in s.BOND_ETFS:
            st.number_input(f"{ticker.split('.')[0]} (%)", 0, 100, step=5, key=f"w_{ticker}",
                            help=f"{BOND_NAMES[ticker][0]}. Weights are rescaled to add up to 100%.")
        st.radio("Rebalancing", ["quarterly", "annual"], key="rebalance")

raw_weights = {t: st.session_state[f"w_{t}"] for t in s.BOND_ETFS}
if sum(raw_weights.values()) == 0:
    rail.warning("All bond ETF weights are zero, so the fund's own weights are used.")
    raw_weights = {t: w * 100 for t, w in s.BOND_ETFS.items()}
bond_weights = tuple((t, w / sum(raw_weights.values())) for t, w in raw_weights.items())
amount = st.session_state["amount"]
equity_weight = st.session_state["equity"] / 100
mgmt_fee = st.session_state["fee"] / 100
result = run(data, st.session_state["n_stocks"], equity_weight, st.session_state["rebalance"], st.session_state["cost"], mgmt_fee, bond_weights)

net, bench, psi, rf = result["portfolio"]["net"], result["benchmark"]["gross"], result["psi"], result["rf"]
base_net = prospectus["portfolio"]["net"]
start_day = result["decision_dates"][0]
inflation = euro_inflation(s.START, s.END)
M = pd.DataFrame({"Fund": all_measures(net, rf, bench, inflation),
                  "Benchmark": all_measures(bench, rf, None, inflation),
                  "PSI": all_measures(psi, rf, bench, inflation)})
B = all_measures(base_net, rf, bench, inflation)
is_prospectus = all(st.session_state[k] == v for k, v in DEFAULTS.items())
show_base = compare and not is_prospectus          # a second portfolio is on screen
mine = "DH Fund" if is_prospectus else "Your portfolio"
pct = lambda v, d=1: "—" if pd.isna(v) else f'{v:.{d}%}'.replace("-", "−")
neg = lambda v: ' class="neg"' if pd.notna(v) and v < 0 else ""


def scenario_rows():
    out = []
    for name, a, b in STRESS_PERIODS:
        a = a or (as_of - pd.DateOffset(years=1)).strftime("%Y-%m-%d")
        b = b or as_of.strftime("%Y-%m-%d")
        label = f'{pd.Timestamp(a).strftime("%d %b %Y")} – {pd.Timestamp(b).strftime("%d %b %Y")}'
        out.append((name, label, window_return(net, a, b), window_return(base_net, a, b), window_return(bench, a, b)))
    return out


fmt = {"Growth of €1": "€{:.2f}", "Sharpe ratio": "{:.2f}", "Beta": "{:.2f}", "Information ratio": "{:.2f}"}
rows_spec = [("Growth of €1", "Growth of €1"), ("Annualized mean return", "Annualized mean return"),
             ("Compound annual growth rate", "Compound annual growth rate"), ("Annualized volatility", "Annualized volatility"),
             ("Sharpe ratio", "Sharpe ratio"), ("Maximum drawdown", "Maximum drawdown"),
             ("Real compound annual growth rate", "Real compound annual growth rate"),
             ("Beta", "Beta vs benchmark"), ("Alpha (annualized)", "Annualized alpha vs benchmark<sup>3</sup>"),
             ("Information ratio", "Information ratio vs benchmark<sup>3</sup>"), ("Tracking error (annualized)", "Tracking error vs benchmark")]
own = {"Beta": "1.00", "Alpha (annualized)": "0.00%", "Information ratio": "—", "Tracking error (annualized)": "0.00%"}

with main:
    st.markdown('<h3 class="pane">Analysis</h3>', unsafe_allow_html=True)
    entry = pd.Timestamp(st.session_state["entry"])
    earlier = net.index[net.index <= entry]
    buy_day = earlier[-1] if len(earlier) else start_day
    since = lambda r: r.loc[r.index > buy_day]
    value, b_value = amount * (1 + since(net)).prod(), amount * (1 + since(bench)).prod()
    per_year = lambda v: (v / amount) ** (s.TRADING_DAYS / len(since(net))) - 1
    extra = f"DH Fund €{amount * (1 + since(base_net)).prod():,.0f} · " if show_base else ""
    show_kpis([(f"€{amount:,.0f} invested on {buy_day.strftime('%d %b %Y')} is worth", value, "eur0", f"{extra}benchmark €{b_value:,.0f}", True),
               ("Gain", value - amount, "eur0", f"{value / amount - 1:+.1%} in total".replace("-", "−"), False),
               ("Return per year", per_year(value), "pct2", f"compounded · benchmark {per_year(b_value):.2%}", False),
               ("Largest fall on the way", s.drawdown(since(net)).min(), "pct1",
                f"benchmark {s.drawdown(since(bench)).min():.1%}".replace("-", "−"), False)],
              f"Value at the end of the backtest, {as_of.strftime('%d %B %Y')}, after trading costs and a {mgmt_fee:.2%} yearly management fee. "
              + ("These are the settings of DH Fund." if is_prospectus else "You changed the assumptions, so this is not DH Fund as designed."))
    tab = st.radio("Analysis", ["Performance", "Risk", "Returns", "Scenarios", "Holdings", "Allocations"], horizontal=True,
                   label_visibility="collapsed", key="tab")

    # ---------------- Allocations ----------------
    if tab == "Allocations":
        st.markdown('<h4 class="sub">Allocations</h4><p class="note">How the fund is split between Portuguese stocks and each bond ETF.</p>',
                    unsafe_allow_html=True)
        palette = [BRIGHT, "#E3ECF8", "#A9BFD8", "#7C8FA6", "#55606E"]

        def donut(col, title, eq_w, weights, n):
            labels = [f"Portuguese stocks ({n})"] + [BOND_NAMES[t][0] for t, _ in weights]
            values = [eq_w] + [(1 - eq_w) * w for _, w in weights]
            with col:
                st.markdown(f'<p class="donut-title">{title}</p>', unsafe_allow_html=True)
                show_chart([{"type": "pie", "labels": labels, "values": [round(v, 4) for v in values], "hole": 0.6, "sort": False,
                             "direction": "clockwise", "textinfo": "none", "marker": {"colors": palette, "line": {"color": BG, "width": 2}},
                             "hovertemplate": "%{label}: %{percent}<extra></extra>"}],
                           {"hovermode": "closest", "margin": {"l": 10, "r": 10, "t": 10, "b": 10},
                            "annotations": [{"text": f"{eq_w:.0%}<br><span style='font-size:13px'>in stocks</span>", "showarrow": False,
                                             "font": {"size": 30, "color": INK, "family": "Newsreader, serif"}}]}, height=270)
                st.markdown('<div class="keys">' + "".join(
                    f'<div><i style="background:{c}"></i>{l}<b>{v:.1%}</b></div>' for c, l, v in zip(palette, labels, values) if v > 0)
                    + "</div>", unsafe_allow_html=True)

        left, right = st.columns(2, gap="large")
        donut(left, mine, equity_weight, bond_weights, st.session_state["n_stocks"])
        if show_base:
            donut(right, "DH Fund", s.EQUITY_WEIGHT, tuple(s.BOND_ETFS.items()), s.N_STOCKS)
        else:
            chosen = [t.replace(".LS", "") for t in result["rankings"][latest].index[:st.session_state["n_stocks"]]]
            right.markdown(f'<p class="donut-title">Stocks held now</p><p class="note">Chosen at the close of {latest.strftime("%d %B %Y")}, '
                           f'{equity_weight / len(chosen):.1%} of the fund each.</p><div class="chips">'
                           + "".join(f'<span class="chip">{STOCK_NAMES.get(t, t)}</span>' for t in chosen) + "</div>", unsafe_allow_html=True)

    # ---------------- Performance ----------------
    elif tab in ("Performance", "Risk", "Returns"):
        top, chips = st.columns([2, 1])
        top.markdown(f'<h4 class="sub">{"Risk and the 60% rule" if tab == "Risk" else tab}</h4><p class="note">With {st.session_state["rebalance"]} rebalancing, after trading costs and the management fee.</p>',
                     unsafe_allow_html=True)
        period = chips.radio("Period", ["1Y", "3Y", "5Y", "Max"], index=3, horizontal=True, label_visibility="collapsed", key="period")
        cut = None if period == "Max" else as_of - pd.DateOffset(years=int(period[0]))
        win = lambda r: r if cut is None else r.loc[r.index > cut]
        first = win(net).index[0]
        base_day = start_day if cut is None else net.index[net.index.get_loc(first) - 1]
        span = f"{first.strftime('%b %Y')} – {as_of.strftime('%b %Y')}"

        def stats(r):
            m = s.performance_measures(r, win(rf), None, s.TRADING_DAYS)
            return {"Cumulative return": (1 + r).prod() - 1, "Annualized return": m["Annualized mean return"],
                    "Annualized volatility": m["Annualized volatility"], "Sharpe ratio": m["Sharpe ratio"],
                    "Maximum drawdown": s.drawdown(r).min()}

        ref = stats(win(bench))

        def perf_row(name, colour, r, deltas=True):
            st_ = stats(win(r))
            cells = ""
            for k, v in st_.items():
                text = f"{v:.2f}" if k == "Sharpe ratio" else pct(v)
                d = v - ref[k]
                arrow = "" if not deltas else (f'<div class="delta">{"↑" if d >= 0 else "↓"} '
                                               f'{abs(d):.2f}</div>' if k == "Sharpe ratio" else
                                               f'<div class="delta">{"↑" if d >= 0 else "↓"} {abs(d):.1%}</div>')
                cells += f"<td>{text}{arrow}</td>"
            return f'<tr><td><div class="who" style="border-color:{colour}">{name}<span>{span}</span></div></td>{cells}</tr>'

        if tab == "Performance":
            table = perf_row(mine, BRIGHT, net)
            if show_base:
                table += perf_row("DH Fund", PALE, base_net)
            table += perf_row(f"Benchmark", INK, bench, deltas=False)
            st.markdown('<table class="cmp perf"><tr><th></th>' + "".join(f"<th>{k}</th>" for k in ref) + f"</tr>{table}</table>"
                        f'<p class="note">Arrows show whether a figure is higher or lower than the benchmark ({bench_name}) over the same period, '
                        f'not whether that is better.</p>',
                        unsafe_allow_html=True)

        if tab == "Performance":
            view = "Growth"
        elif tab == "Risk":
            view = st.radio("Risk view", ["Share in stocks vs the 60% rule", "Drawdown", "Rolling 1-year return"], horizontal=True,
                            label_visibility="collapsed", key="risk_view")
        else:
            view = "Calendar years"
        if view.startswith("Growth"):
            grow = lambda r: s.cumulative(win(r), base_day) * amount
            g = {"fund": grow(net), "bench": grow(bench), "psi": grow(psi)}
            hover = "€%{y:,.0f}"
            traces = line(g["psi"], "PSI index (price only)", GREY, 1.5, "dot", hovertemplate=hover)
            traces += line(g["bench"], f"Benchmark ({bench_name})", INK, 1.6, hovertemplate=hover)
            if show_base:
                traces += line(grow(base_net), "DH Fund", PALE, 1.6, "dash", hovertemplate=hover)
            traces += line(g["fund"], f"{mine} (after costs and fee)", BRIGHT, 2.6, glow=True, hovertemplate=hover)
            show_chart(traces, {"yaxis": {"tickprefix": "€", "tickformat": ",.0f"}, "margin": {"l": 84, "r": 92, "t": 16, "b": 36},
                                "annotations": [end_label(g["fund"], f"€{g['fund'].iloc[-1]:,.0f}", BRIGHT),
                                                end_label(g["bench"], f"€{g['bench'].iloc[-1]:,.0f}", INK)]}, height=430)
            st.markdown(f'<p class="note">Value of €{amount:,.0f} invested at the close of {base_day.strftime("%d %B %Y")}.</p>',
                        unsafe_allow_html=True)
        elif view == "Drawdown":
            hover = "%{y:.1%}"
            traces = line(s.drawdown(win(bench)), f"Benchmark ({bench_name})", INK, 1.6, hovertemplate=hover)
            traces += line(s.drawdown(win(net)), f"{mine} (after costs and fee)", BRIGHT, 2.4, hovertemplate=hover,
                           fill="tozeroy", fillcolor="rgba(141,187,245,0.18)")
            show_chart(traces, {"yaxis": {"tickformat": ".0%"}, "margin": {"l": 64, "r": 28, "t": 16, "b": 36}}, height=430)
            st.markdown('<p class="note">Fall from the highest value reached so far in the period.</p>', unsafe_allow_html=True)
        elif view == "Rolling 1-year return":
            roll = lambda r: win(((1 + r).rolling(s.TRADING_DAYS).apply(np.prod, raw=True) - 1).dropna())
            hover = "%{y:.1%}"
            traces = line(roll(bench), f"Benchmark ({bench_name})", INK, 1.6, hovertemplate=hover)
            traces += line(roll(net), f"{mine} (after costs and fee)", BRIGHT, 2.4, glow=True, hovertemplate=hover)
            show_chart(traces, {"yaxis": {"tickformat": ".0%", "zeroline": True, "zerolinecolor": "rgba(255,255,255,0.45)"},
                                "margin": {"l": 64, "r": 28, "t": 16, "b": 36}}, height=430)
            st.markdown(f'<p class="note">Return over the previous {s.TRADING_DAYS} trading days, on every day.</p>', unsafe_allow_html=True)
        elif view.startswith("Share"):
            stocks = [t for t in data["stocks"] if t in result["targets"].columns]
            share = win(equity_share_path(data["returns"], result["targets"], stocks))
            traces = line(pd.Series(0.60, index=share.index), "Golden Visa minimum (60%)", INK, 1.5, "dash", hovertemplate="%{y:.0%}")
            traces += line(share, "Share of the fund in Portuguese stocks", BRIGHT, 2, hovertemplate="%{y:.1%}")
            show_chart(traces, {"yaxis": {"tickformat": ".0%", "range": [min(0.55, share.min() - 0.02), max(share.max() + 0.02, 0.72)]},
                                "margin": {"l": 64, "r": 28, "t": 16, "b": 36}}, height=430)
            st.markdown(f'<p class="note">Between rebalances the share in stocks drifts with prices. Lowest share in the period: '
                        f'{share.min():.1%}. Days below 60%: {int((share < 0.60).sum())} of {len(share):,}.</p>', unsafe_allow_html=True)
        else:
            years = s.calendar_year_returns({f"{mine} (after costs and fee)": win(net), f"Benchmark ({bench_name})": win(bench)})
            bar = lambda col, colour: {"type": "bar", "x": [str(y) for y in years.index], "y": [round(float(v), 4) for v in years[col]],
                                       "name": col, "legendgroup": col, "marker": {"color": colour, "line": {"color": BG, "width": 2}},
                                       "hovertemplate": "%{y:.1%}"}
            show_chart([bar(years.columns[0], BRIGHT), bar(years.columns[1], "#E6E6E6")],
                       {"yaxis": {"tickformat": ".0%", "zeroline": True, "zerolinecolor": "rgba(255,255,255,0.5)"}, "bargap": 0.3,
                        "bargroupgap": 0.06, "xaxis": {"type": "category", "showspikes": False},
                        "margin": {"l": 64, "r": 28, "t": 16, "b": 36}}, height=430)
            st.markdown('<p class="note">The first and last years of the period can be partial.</p>', unsafe_allow_html=True)

        if tab == "Returns":
            # trailing returns and monthly returns
            T = pd.DataFrame({mine: trailing_returns(net), "Benchmark": trailing_returns(bench)})
            trail_head = "".join(f"<th>{c}{'<sup>2</sup>' if c in ('3 years', '5 years', 'Since inception') else ''}</th>" for c in T.index)
            trail_rows = "".join(f'<tr><td>{name}</td>' + "".join(f'<td{neg(v)}>{pct(v)}</td>' for v in T[name]) + "</tr>" for name in T.columns)
            st.markdown(f'<h4 class="sub" style="margin-top:44px">Returns after costs and fee<sup> 1</sup></h4>'
                        f'<table class="cmp"><tr><th></th>{trail_head}</tr>{trail_rows}</table>'
                        f'<p class="note">As of {as_of.strftime("%d %B %Y")}. Past performance does not predict future returns.</p>'
                        '<h4 class="sub" style="margin-top:44px">Monthly returns</h4>', unsafe_allow_html=True)
            monthly = monthly_table(net)
            month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
            monthly_view = st.radio("Monthly returns", ["Chart", "Table"], horizontal=True, label_visibility="collapsed", key="monthly_view")
            if monthly_view == "Chart":
                z = monthly[range(1, 13)]
                limit = float(np.nanmax(np.abs(z.values)))
                show_chart([{"type": "heatmap", "x": month_names, "y": [str(y) for y in z.index],
                             "z": [[None if pd.isna(v) else round(float(v), 4) for v in row] for row in z.values],
                             "colorscale": [[0, LOSS], [0.5, "#1B1C21"], [1, BRIGHT]], "zmin": -limit, "zmax": limit, "zmid": 0,
                             "showscale": False, "xgap": 2, "ygap": 2, "texttemplate": "%{z:.1%}", "textfont": {"size": 12, "color": INK},
                             "hovertemplate": "%{x} %{y}: %{z:.2%}<extra></extra>", "hoverongaps": False}],
                           {"hovermode": "closest", "margin": {"l": 50, "r": 8, "t": 30, "b": 12},
                            "xaxis": {"side": "top", "showspikes": False, "ticks": "", "type": "category", "showline": False},
                            "yaxis": {"autorange": "reversed", "showgrid": False, "type": "category", "tickfont": {"color": INK}}},
                           height=38 * len(z) + 56)
                st.markdown('<p class="note">Blue is a gain, orange is a loss; a stronger colour is a larger move.</p>', unsafe_allow_html=True)
            else:
                head_ = "".join(f"<th>{m_}</th>" for m_ in month_names + ["Year"])
                body_ = "".join(f"<tr><td>{year}</td>" + "".join(f'<td{neg(v)}>{pct(v)}</td>' for v in row) + "</tr>"
                                for year, row in zip(monthly.index, monthly.values))
                st.markdown(f'<table class="cmp tight"><tr><th>Year</th>{head_}</tr>{body_}</table>'
                            '<p class="note">The first and last years are partial.</p>', unsafe_allow_html=True)

        if tab == "Performance":
            # all measures
            def cell(key, column):
                if column == "Benchmark" and key in own:
                    return own[key]
                value = M.loc[key, column]
                return "—" if pd.isna(value) else fmt.get(key, "{:.2%}").format(value).replace("-", "−")

            body = "".join(f'<tr class="{"big" if key == "Growth of €1" else ""}"><td>{label}</td><td class="fund">{cell(key, "Fund")}</td>'
                           f'<td>{cell(key, "Benchmark")}</td><td>{cell(key, "PSI")}</td></tr>'
                           for key, label in rows_spec if not (key.startswith("Real") and inflation is None))
            st.markdown(f"""
<div class="panel" style="margin-top: 48px">
  <h3>All measures, full period</h3>
  <table class="cmp">
    <tr><th>Measure</th>
      <th>{mine}<br>{sparkline(s.cumulative(net, start_day), BRIGHT)}</th>
      <th>Benchmark<br>{sparkline(s.cumulative(bench, start_day), INK)}</th>
      <th>PSI index<br>{sparkline(s.cumulative(psi, start_day), GREY)}</th></tr>
    {body}
  </table>
  <p class="note"><sup>3</sup> The benchmark's stock part is a price index without dividends (roughly 5% a year on that part), so the
  fund's alpha and information ratio are overstated. The annualized mean return is the average daily return times {s.TRADING_DAYS};
  the compound rate is what an investor earned per year.</p>
</div>""", unsafe_allow_html=True)

    # ---------------- Scenarios ----------------
    elif tab == "Scenarios":
        st.markdown('<h4 class="sub">Scenarios</h4><p class="note">How the portfolio behaved in four periods of the sample, after trading costs and the management fee.</p>',
                    unsafe_allow_html=True)
        sc = scenario_rows()
        x = [f"<b>{n}</b><br>{l}" for n, l, *_ in sc]
        bar = lambda name, values, colour: {"type": "bar", "x": x, "y": [round(float(v), 4) for v in values], "name": name,
                                            "legendgroup": name, "marker": {"color": colour, "line": {"color": BG, "width": 2}},
                                            "hovertemplate": "%{y:.1%}<extra>" + name + "</extra>"}
        bars = [bar("Benchmark", [r[4] for r in sc], "#E6E6E6")]
        if show_base:
            bars.append(bar("DH Fund", [r[3] for r in sc], PALE))
        bars.append(bar(mine, [r[2] for r in sc], BRIGHT))
        show_chart(bars, {"hovermode": "closest", "yaxis": {"tickformat": ".0%", "zeroline": True, "zerolinecolor": "rgba(255,255,255,0.5)"},
                          "bargap": 0.34, "bargroupgap": 0.08, "xaxis": {"type": "category", "showspikes": False, "tickfont": {"size": 12.5}},
                          "margin": {"l": 64, "r": 16, "t": 16, "b": 64}}, height=440)
        rows_ = "".join(f'<tr><td>{n}<br><span class="note">{l}</span></td><td class="fund{" neg" if f < 0 else ""}">{pct(f)}</td>'
                        + (f'<td{neg(p)}>{pct(p)}</td>' if show_base else "") + f'<td{neg(c)}>{pct(c)}</td><td{neg(f - c)}>{pct(f - c)}</td></tr>'
                        for n, l, f, p, c in sc)
        st.markdown('<table class="cmp" style="margin-top:20px"><tr><th>Period</th><th>' + mine + "</th>"
                    + ("<th>DH Fund</th>" if show_base else "") + f"<th>Benchmark</th><th>Difference</th></tr>{rows_}</table>"
                    '<p class="note">Difference is the portfolio minus the benchmark.</p>', unsafe_allow_html=True)

    # ---------------- Holdings ----------------
    else:
        st.markdown('<h4 class="sub">Holdings through time</h4><p class="note">Each column is a decision date. A filled cell means the '
                    'company was among the largest PSI members on that date and was held for the following period.</p>', unsafe_allow_html=True)
        stocks = [t for t in data["stocks"] if t in result["targets"].columns]
        held = (result["targets"][stocks] > 0)
        held = held.loc[:, held.any()]
        order = held.sum().sort_values().index
        labels = [STOCK_NAMES.get(t.replace(".LS", ""), t) for t in order]
        quarter = [f"{d.year} Q{(d.month - 1) // 3 + 1}" for d in held.index]
        show_chart([{"type": "heatmap", "x": quarter, "y": labels, "z": held[order].T.astype(int).values.tolist(),
                     "colorscale": [[0, "#1B1C21"], [1, BRAND]], "showscale": False, "xgap": 2, "ygap": 2, "zmin": 0, "zmax": 1,
                     "customdata": [[("Held" if v else "Not held") for v in held[t]] for t in order],
                     "hovertemplate": "%{y}<br>%{x}: %{customdata}<extra></extra>"}],
                   {"hovermode": "closest", "margin": {"l": 140, "r": 8, "t": 12, "b": 56},
                    "xaxis": {"type": "category", "showspikes": False, "tickangle": -45, "nticks": 12, "ticks": "", "showline": False},
                    "yaxis": {"showgrid": False, "tickfont": {"color": INK}}}, height=max(300, 30 * len(order) + 70))
        turnover = result["portfolio"]["rebalances"]
        st.markdown(f'<p class="note">{len(turnover)} decision dates. Value traded at a typical rebalance: '
                    f'{turnover["value traded"].iloc[1:].mean():.1%} of the fund. Total trading costs over the sample: '
                    f'{turnover["cost"].sum():.2%} of fund value.</p>', unsafe_allow_html=True)

# --- Portfolio construction ---
st.markdown(f"""
<hr class="rule" id="method">
<p class="eyebrow">Method</p>
<h2 class="section"><b>Portfolio</b> construction</h2>
<div class="three">
  <div><h4>The investor</h4><p>The fund is designed for an investor who uses the Golden Visa fund route, which requires
  at least 60% in Portuguese companies. The fund targets {eq:.0%}, five points above that minimum.</p></div>
  <div><h4>The quarterly rule</h4><p>At the close of the last trading day of each quarter, the PSI members of that date
  are ranked by market capitalisation and the ten largest are held in equal weights. The holdings apply from the next
  trading day and drift until the next quarter. Only information available on the decision date is used.</p></div>
  <div><h4>The comparison</h4><p>The benchmark holds {bench_name.replace(" + ", " and ")} (a euro corporate bond ETF) and
  is rebalanced on the same dates. The PSI index line is shown for reference; it is a price index without dividends.</p></div>
</div>
""", unsafe_allow_html=True)
with st.expander("Calculation notes and data"):
    st.markdown(
        f"- **Returns.** Daily, from prices adjusted for dividends and coupons. Annualized with {s.TRADING_DAYS} trading days.\n"
        "- **Alpha and beta.** From a regression of the fund's excess return on the benchmark's excess return. Beta is not annualized.\n"
        "- **Risk-free rate.** The 3-month Euribor from the ECB; each day uses the previous month's average.\n"
        "- **Costs.** Charged on the value traded at each decision date, including the first purchase. The benchmark bears no costs.\n"
        f"- **Management fee.** {s.MANAGEMENT_FEE:.1%} a year of fund value, charged every trading day. Only the fund pays it.\n"
        "- **Company size.** Yahoo Close x number of shares. Yahoo's share-count history is incomplete before 2018 and "
        "delisted companies are missing, so the ranking is an approximation.\n"
        "- **Real growth rate.** The compound growth rate divided by average euro-area inflation (HICP, from the ECB).\n"
        "- **Data.** Yahoo Finance (prices, share counts) and the ECB Data Portal, downloaded when the app starts.\n"
        "- **Source code.** The calculations are the functions of the group's notebook (`strategy.py`).")
st.markdown(f"""
<div class="foot" id="notes">
  <b style="font-weight:400; color:{INK}; letter-spacing:1px; text-transform:uppercase; font-size:12.5px">Important information</b>
  <ol>
    <li>Backtested results, not the returns of a real fund. They are after the trading cost and the management fee selected above, and before taxes. The benchmark pays neither.</li>
    <li>Periods longer than one year are annualized.</li>
    <li>The benchmark's equity part is the PSI index from Yahoo Finance, a price index without dividends. This understates the
    benchmark and flatters the fund's alpha and information ratio.</li>
    <li>DH Fund is a student project. It is not registered with the CMVM, the Portuguese securities regulator, and it cannot be used
    for a Golden Visa application.</li>
  </ol>
  <p style="margin: 0 0 14px 0">{"".join(f'<a href="{url}" target="_blank" rel="noopener">{name} ↗</a>' for name, url in LINKS.items() if url)}</p>
  {GROUP} &nbsp;·&nbsp; 2270 Financial Modeling &nbsp;·&nbsp; 2026–27. A student project that is not affiliated with any asset
  manager. Past performance does not predict future returns. This is not investment advice.
</div>""", unsafe_allow_html=True)

# --- Motion: mark headers and blocks as they scroll into view (the styles above do the animation) ---
# The page works without this script: elements are only hidden once it has switched the animations on.
components.html("""
<script>
  const win = window.parent, doc = win.document;
  if (!win.__revealOn) {
    win.__revealOn = true;
    const targets = "h2.section, h3.pane, h4.sub, .eyebrow, .card, .fact, .three > div, .panel, .pf, .foot, .benefits > div, .product > div";
    const seen = new win.IntersectionObserver(entries => entries.forEach(e => {
      if (e.isIntersecting) { e.target.classList.add("in"); seen.unobserve(e.target); }
    }), {threshold: 0, rootMargin: "0px 0px -8% 0px"});
    const scan = () => doc.querySelectorAll(targets).forEach(el => {
      if (!el.dataset.rv && !el.closest(".hero")) { el.dataset.rv = "1"; seen.observe(el); }
    });
    // top bar links: scroll to the section (the page scrolls inside a container, so plain #links can fail)
    doc.addEventListener("click", event => {
      const link = event.target.closest && event.target.closest(".nav a[href^='#']");
      if (!link) return;
      const target = doc.getElementById(link.getAttribute("href").slice(1));
      if (target) { event.preventDefault(); target.scrollIntoView({behavior: "smooth", block: "start"}); }
    });
    doc.body.classList.add("reveal-on");
    scan();
    new win.MutationObserver(scan).observe(doc.body, {childList: true, subtree: true});
    // safety net: never leave content hidden if it is on screen but was not picked up
    win.setInterval(() => doc.querySelectorAll("[data-rv]:not(.in)").forEach(el => {
      const r = el.getBoundingClientRect(); if (r.top < win.innerHeight * 0.95 && r.bottom > 0) el.classList.add("in");
    }), 700);
  }
</script>""", height=0)
