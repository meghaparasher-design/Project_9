"""News Research Studio - Project 9."""
import json
import logging
from time import perf_counter
from datetime import date, datetime, timedelta, timezone
from html import escape
from uuid import uuid4

import altair as alt
import pandas as pd
import streamlit as st

from grounded_summary import generate_developments, render_reviewed_report, validate_developments
from langchain_config import ResearchError, SORT_OPTIONS, get_news_articles, get_news_sources
from logger_config import setup_logging
from models import MODEL_OPTIONS, model_details, model_comparison, get_active_groq_models
from authentication import require_authorized_user
from phase7_analytics import history_series, PERIODS
from workspace_data import (clean_articles, clean_settings, merge_articles, make_search, merge_searches,
                            export_workspace, read_import, csv_articles, coverage_counts, source_counts,
                            sentiment_rows, publish_day, upsert_search, saved_search_export,
                            TOPIC_DIRECTORY, DATE_PRESETS, date_preset_range, utc_today, REPORT_LANGUAGES)

st.set_page_config(page_title="News Research Studio", page_icon="🗞️", layout="wide")
setup_logging()
logger = logging.getLogger("project9.app")

st.markdown("""
<style>
:root {
  --studio-ink: #251631;
  --studio-muted: #51425d;
  --studio-plum: #663579;
  --studio-teal: #086b70;
  --studio-border: #c7b2d5;
}
.block-container {max-width:1280px; padding-top:1.8rem; padding-bottom:2rem;}
.stApp, [data-testid="stAppViewContainer"] {
  background:linear-gradient(135deg,#e6def8 0%,#f2e0eb 48%,#f8e6ce 100%);
  color:var(--studio-ink);
}
[data-testid="stHeader"] {background:#e6def8e8;}
[data-testid="stHeader"] button {color:var(--studio-ink);}
[data-testid="stSidebar"], [data-testid="stSidebarContent"] {
  background:linear-gradient(160deg,#d9c7f0 0%,#e9d8ef 52%,#cde8e6 100%);
  color:var(--studio-ink);
}
[data-testid="stSidebar"] {border-right:1px solid #b8a1ce;}
[data-testid="stAppViewContainer"] :is(h1,h2,h3,h4,h5,h6),
[data-testid="stSidebar"] :is(h1,h2,h3,h4,h5,h6) {color:var(--studio-ink);}
[data-testid="stMarkdownContainer"], [data-testid="stText"], [data-testid="stWidgetLabel"],
[data-testid="stMetricLabel"], [data-testid="stMetricValue"], [data-testid="stCaptionContainer"] {
  color:var(--studio-ink);
}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p,
[data-testid="stCaptionContainer"] span,
[data-testid="stMarkdownContainer"] small {color:var(--studio-muted); opacity:1;}
[data-testid="stWidgetLabel"] p {color:var(--studio-ink); font-weight:600;}
[data-testid="stMarkdownContainer"] a {color:#075b77; text-decoration:underline;}
[data-testid="stText"] {white-space:pre-wrap; overflow-wrap:anywhere;}
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {min-width:0;}
/* Colour the actual widget surfaces as well as their text, so labels
   remain legible even when inherited Streamlit theme colours differ. */
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"],
[data-baseweb="select"] > div, [data-testid="stDateInput"] input {
  background:#fdf7ff !important; border-color:#b8a0ca !important; color:var(--studio-ink) !important;
}
[data-testid="stAppViewContainer"] input, [data-testid="stSidebar"] input,
[data-testid="stAppViewContainer"] textarea, [data-testid="stSidebar"] textarea {
  color:var(--studio-ink) !important; caret-color:var(--studio-ink);
}
input::placeholder, textarea::placeholder {color:#584b67 !important; opacity:1;}
[data-baseweb="select"] [role="combobox"], [data-baseweb="select"] svg,
[data-baseweb="select"] [data-baseweb="select"] {color:var(--studio-ink);}
[data-baseweb="select"] > div, [data-baseweb="select"] > div > div {color:var(--studio-ink);}
[data-baseweb="tag"] {background:#ead5f0 !important; color:#391a4a !important;}
[data-baseweb="tag"] span, [data-baseweb="tag"] svg {color:#391a4a !important;}
[data-baseweb="menu"], [role="listbox"], [data-baseweb="calendar"] {
  background:#f8f0ff !important; color:var(--studio-ink) !important;
}
[role="option"] {color:var(--studio-ink) !important; background:#f8f0ff;}
[role="option"]:hover, [role="option"][aria-selected="true"] {background:#e0ccef !important; color:#251631 !important;}
[data-baseweb="calendar"] :is(p,div,button) {color:var(--studio-ink);}
[data-baseweb="calendar"] [aria-selected="true"] {color:#fff !important; background:#663579 !important;}
[data-testid="stPopoverBody"] {background:#f8f0ff; color:var(--studio-ink);}
[data-testid="stFileUploaderDropzone"] {background:#f5eafa; border:1px dashed #9975b2; color:var(--studio-ink);}
[data-testid="stFileUploaderDropzone"] small {color:var(--studio-muted);}
[data-testid="stSlider"] [data-testid="stThumbValue"], [data-testid="stSlider"] [data-testid="stTickBarMin"],
[data-testid="stSlider"] [data-testid="stTickBarMax"] {color:#542465;}
[data-testid="stExpander"] details {
  background:#f4e8fa; border:1px solid #c7b2d5; border-radius:12px;
}
[data-testid="stExpander"] summary {background:#e0cfee; color:#352144; font-weight:600;}
[data-testid="stExpander"] summary p {color:#352144;}
[data-testid="stExpander"] details[open] summary {border-bottom:1px solid #c7b2d5;}
[data-testid="stSidebar"] [data-testid="stExpander"] details {background:#edf5f4; border-color:#9abfbd;}
[data-testid="stSidebar"] [data-testid="stExpander"] summary {background:#cbe6e3; color:#17474d;}
[data-testid="stSidebar"] [data-testid="stExpander"] summary p {color:#17474d;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius:12px;}
[data-testid="stVerticalBlockBorderWrapper"] > div {border-radius:12px;}
/* Search panel is intentionally more colourful than other content cards. */
.st-key-research_launch_panel {
  background:linear-gradient(130deg,#f5e0f7,#e9defa 56%,#d8efec);
  border:1px solid #c2acd5; border-radius:16px; padding:14px;
  box-shadow:0 5px 20px #593b7912;
}
.stButton button, .stDownloadButton button, .stFormSubmitButton button,
[data-testid="stLinkButton"] a, [data-testid="stPopoverButton"] {
  background:#e9d7f3; color:#39204d !important; border:1px solid #bda1d2;
  border-radius:9px; font-weight:650; text-decoration:none;
}
.stButton button p, .stDownloadButton button p, .stFormSubmitButton button p,
[data-testid="stLinkButton"] a p, [data-testid="stPopoverButton"] p {color:inherit !important; white-space:normal; overflow-wrap:anywhere;}
.stButton button:hover, .stDownloadButton button:hover, .stFormSubmitButton button:hover,
[data-testid="stLinkButton"] a:hover, [data-testid="stPopoverButton"]:hover {
  background:#d9c0ed; color:#301640 !important; border-color:#8f6cac;
}
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primary"],
button[data-testid="stBaseButton-primary"] {
  background:linear-gradient(105deg,#673481,#086b70) !important;
  color:#fff !important; border:1px solid #613477;
}
.stButton button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover {
  background:#4d285f !important; color:#fff !important;
}
.stButton button:disabled, .stDownloadButton button:disabled, .stFormSubmitButton button:disabled {
  background:#e4dcea !important; color:#65596c !important; border-color:#b7a8c1; opacity:1;
}
[data-testid="stMetric"] {
  background:#e5d1f4; border:1px solid #b997d4; padding:16px 18px; border-radius:12px;
  border-top:5px solid #794196; box-shadow:0 4px 12px #37264a12;
}
[data-testid="stHorizontalBlock"] > :nth-child(2) [data-testid="stMetric"] {background:#c8e9e3;border-color:#8fbfb6;border-top-color:#087c76;}
[data-testid="stHorizontalBlock"] > :nth-child(3) [data-testid="stMetric"] {background:#f8dfbb;border-color:#d4b17b;border-top-color:#ad5c19;}
[data-testid="stHorizontalBlock"] > :nth-child(4) [data-testid="stMetric"] {background:#f5d5e4;border-color:#d2a0b8;border-top-color:#a74070;}
[data-testid="stMetricLabel"] p, [data-testid="stMetricValue"] {color:#251631 !important;}
[data-testid="stTabs"] [role="tablist"] {gap:5px; flex-wrap:wrap; border-bottom:2px solid #b59bc9;}
[data-testid="stTabs"] button[role="tab"] {
  background:#e4d2ef; color:#3c244c; font-weight:650; border-radius:10px 10px 0 0;
  padding:10px 14px; white-space:normal; font-size:1rem; min-height:44px;
}
[data-testid="stTabs"] button[role="tab"]:nth-of-type(2) {background:#cde7e4;color:#17474d;}
[data-testid="stTabs"] button[role="tab"]:nth-of-type(3) {background:#f5dcb5;color:#6d360d;}
[data-testid="stTabs"] button[role="tab"]:nth-of-type(4) {background:#efd0e0;color:#64223f;}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {background:#663579; color:#fff !important;}
[data-testid="stTabs"] button[role="tab"] p, [data-testid="stTabs"] button[role="tab"] span {color:inherit !important;}
[data-testid="stAlert"] [data-testid="stMarkdownContainer"],
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] p {color:#251631;}
.studio-masthead {
  display:flex; align-items:center; justify-content:space-between; gap:22px; padding:23px 30px;
  background:linear-gradient(110deg,#482357 0%,#63366d 55%,#116064 100%);
  border-left:7px solid #e4ad63; border-radius:16px; margin-bottom:22px;
  box-shadow:0 8px 18px #43285e28;
}
.studio-masthead h1 {
  font-family:Georgia,serif; font-size:clamp(2.05rem,4vw,3.2rem); font-weight:600;
  letter-spacing:-1.6px; color:#fff !important; line-height:1.13; margin:0 0 10px;
}
.studio-masthead p {font-size:1rem; color:#fff3fa !important; margin:0; line-height:1.6;}
.article-title {font-weight:750; font-size:1.13rem; color:#352144; margin:0 0 6px; overflow-wrap:anywhere;}
.evidence {background:#d8eeea; border-left:5px solid #087b76; padding:14px 16px; border-radius:9px; color:#183d40; white-space:pre-wrap; overflow-wrap:anywhere;}
.footer {background:#422653; border-radius:12px; border-top:4px solid #e4ad63; padding:18px 12px; color:#f9eefc; font-size:.86rem; text-align:center; margin-top:25px; line-height:1.75;}
.footer strong {color:#ffe1a5;}
@media(max-width:650px) {
  .studio-masthead {display:block;padding:20px;}
  .st-key-research_launch_panel {padding:8px;}
  [data-testid="stTabs"] button[role="tab"] {padding:8px 10px;font-size:.9rem;}
}
</style>
""", unsafe_allow_html=True)

# Phase 7.1: fail closed before creating workspace state, fetching news,
# accepting files, or rendering any report / download.
require_authorized_user(st)

# Local demo-independent session workspace. Export/import persists across sessions.
defaults = {
    "saved_articles": [], "saved_searches": [], "research": None, "report": None,
    "source_catalog": {}, "query": "", "research_mode": "Topic news", "model_option": "Fast",
    "sort": "Newest first", "count": 10, "sources": [],
    "dates": date_preset_range("1 week"), "date_preset":"1 week", "topic_choice":"Custom search",
    "sentiment":True, "coverage":True,
    "notice":None, "saved_download_format":"Markdown (.md)", "report_language":"English",
    "groq_active_ids":None,
}
for key,value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value
ss=st.session_state

def notify(message, kind="success"):
    ss.notice = (kind,message)

def apply_date_preset():
    value=date_preset_range(ss.date_preset)
    if value is not None:
        ss.dates=value


def custom_dates_changed():
    ss.date_preset="Custom range"


def choose_topic():
    value=TOPIC_DIRECTORY[ss.topic_choice]
    if value is not None:
        ss.query=value


def custom_query_changed():
    if ss.query != TOPIC_DIRECTORY.get(ss.topic_choice):
        ss.topic_choice="Custom search"

def current_settings():
    if not isinstance(ss.dates,(tuple,list)) or len(ss.dates)!=2:
        raise ValueError("Select both a start and an end date.")
    return clean_settings(dict(query=ss.query, start=ss.dates[0].isoformat(), end=ss.dates[1].isoformat(),
                               mode=ss.research_mode,model=ss.model_option,sort=ss.sort,count=ss.count,
                               sources=ss.sources,sentiment=ss.sentiment,coverage=ss.coverage,language=ss.report_language))

def load_search(settings):
    ss.query=settings["query"]
    ss.topic_choice="Custom search"
    ss.date_preset="Custom range"
    ss.dates=(date.fromisoformat(settings["start"]),date.fromisoformat(settings["end"]))
    ss.research_mode=settings["mode"]
    ss.model_option=settings["model"]
    ss.sort=settings["sort"]
    ss.count=settings["count"]
    ss.sources=settings["sources"][:]
    ss.sentiment=settings["sentiment"]
    ss.coverage=settings["coverage"]
    ss.report_language=settings.get("language","English")
    notify("Saved search loaded. Select Find reporting to retrieve fresh results.")

def save_articles(rows):
    try:
        merged=merge_articles(ss.saved_articles,rows)
        n=len(merged)-len(ss.saved_articles)
        ss.saved_articles=merged
        notify(f"Saved {n} new article(s). Export your collection to keep it across sessions.")
    except ValueError as exc:
        notify(str(exc),"warning")

def remove_article(url):
    ss.saved_articles=[a for a in ss.saved_articles if a["url"]!=url]
    notify("Article removed from the saved collection.")

def save_search(research):
    try:
        # Only archive a reviewed draft if all current approvals and edits still match it.
        current = [{"article_id":x["article_id"],
                    "claim":ss.get(f'{research["run_id"]}_{x["article_id"]}_claim',x["claim"]).strip(),
                    "evidence":x["evidence"]}
                   for x in (research["developments"] or [])
                   if ss.get(f'{research["run_id"]}_{x["article_id"]}_approved',False)]
        report = ss.report
        signature = json.dumps(current, ensure_ascii=False, sort_keys=True)
        draft = report["text"] if report and report["signature"] == signature else ""
        snapshot = {"articles":research["articles"],"retrieved_at_utc":research["retrieved_at_utc"],
                    "model_id":research["model_id"],"reviewed_draft":draft}
        saved = make_search(research["settings"], snapshot)
        ss.saved_searches, created = upsert_search(ss.saved_searches, saved)
        notify(("Search saved" if created else "Saved search refreshed") + " with its retrieved articles" +
               (" and reviewed draft." if draft else ". No approved draft is included."))
    except ValueError as exc:
        notify(str(exc),"warning")

def clear_search(search_id):
    ss.saved_searches=[s for s in ss.saved_searches if s["id"]!=search_id]
    notify("Saved search removed.")

def new_research(settings, articles, origin):
    ss.report=None
    ss.research=dict(run_id=uuid4().hex, query=settings["query"], settings=settings,
                     articles=articles, developments=None, model_id=None, selected_model=None, origin=origin,
                     retrieved_at_utc=datetime.now(timezone.utc).isoformat(),error=None)

def generate_current(model_option=None, language=None):
    r=ss.research
    if r is None or not r["articles"]:
        return
    option=model_option or r["settings"]["model"]
    report_language=language or r["settings"].get("language","English")
    r["settings"]["language"]=report_language
    # New claim widgets must not inherit approvals from a previous generation.
    r["run_id"]=uuid4().hex
    ss.report=None
    r.update(developments=None,model_id=None,selected_model=None,error=None,ai_elapsed_seconds=None)
    provider, configured_id = model_details(option)
    if provider == "groq" and ss.groq_active_ids is not None and configured_id not in ss.groq_active_ids:
        r["error"]="The selected model is not listed in the last Groq catalogue check. Refresh availability or select another model; articles remain available."
        return
    ai_start=perf_counter()
    try:
        with st.spinner("Selecting source excerpts and validating AI claims…"):
            r["developments"]=generate_developments(r["query"],r["articles"],model_option=option,research_mode=r["settings"]["mode"],language=report_language)
        r["model_id"]=model_details(option)[1]
        r["selected_model"]=option
        r["settings"]["model"]=option
        r["ai_elapsed_seconds"]=round(perf_counter()-ai_start,2)
    except ResearchError as exc:
        r["error"]=str(exc)
    except Exception as exc:
        logger.error("Unexpected generation error | error_type=%s",type(exc).__name__)
        r["error"]="AI analysis failed unexpectedly. Check project logs; source articles remain available."

def run_live(settings):
    ss.research=None
    ss.report=None
    try:
        with st.spinner("Retrieving source articles…"):
            articles=get_news_articles(settings["query"], start_date=settings["start"], end_date=settings["end"],
                                       sort_by=SORT_OPTIONS[settings["sort"]], page_size=settings["count"], sources=settings["sources"],
                                       research_mode=settings["mode"])
        new_research(settings,articles,"Live NewsAPI search")
        if articles:
            generate_current()
    except ResearchError as exc:
        st.error(str(exc))
    except Exception as exc:
        logger.error("Unexpected retrieval error | error_type=%s",type(exc).__name__)
        st.error("News retrieval failed unexpectedly. Check the project log.")

def render_article(a, key, allow_save=True):
    st.markdown('<p class="article-title">'+escape(a["title"])+'</p>',unsafe_allow_html=True)
    st.caption(a["source"]+"  •  "+a["published_at"])
    if a["description"]:
        st.text(a["description"])
    a1,a2=st.columns([2,2])
    a1.link_button("Read original ↗" if allow_save else "Open saved source ↗",a["url"],use_container_width=True)
    if allow_save:
        already=any(x["url"]==a["url"] for x in ss.saved_articles)
        a2.button("Saved ✓" if already else "Save article",key=key,disabled=already,
                  on_click=save_articles,args=([a],),use_container_width=True)
    else:
        a2.button("Remove",key=key,on_click=remove_article,args=(a["url"],),use_container_width=True)

def json_download(label, content, filename, key):
    st.download_button(label,content,file_name=filename,mime="application/json",key=key,use_container_width=True)

def saved_download(search, area, compact=False):
    ext = "md" if ss.saved_download_format == "Markdown (.md)" else "txt"
    filename, content, mime = saved_search_export(search, ext)
    st.download_button("↓" if compact else f"Download (.{ext})",content,
                       file_name=filename,mime=mime,key=f"{area}_download_{search['id']}",
                       use_container_width=True,help=f"Download this saved search as .{ext}. Includes its saved snapshot, if available.")

# Sidebar controls: saved filters do not disturb the already retrieved result.
with st.sidebar:
    st.markdown("## Research settings")
    mode_label, mode_information = st.columns([4,1.8],vertical_alignment="center",gap="small")
    mode_label.markdown("**Research mode**")
    if mode_information.button("ⓘ",key="research_mode_info_button",use_container_width=True):
        ss["show_research_mode_info"] = not ss.get("show_research_mode_info",False)
    st.selectbox("Research mode",["Topic news","Company research"],key="research_mode",label_visibility="collapsed")
    if ss.get("show_research_mode_info",False):
        st.info("**Topic news:** Explore a subject, industry, event or trend.\n\n"
                "**Company research:** Focus on a named company's reported developments. "
                "Enter the company name in the search field.")
    def model_label(name):
        provider, model_id = model_details(name)
        if provider == "groq" and ss.groq_active_ids is not None:
            return name + (" · listed" if model_id in ss.groq_active_ids else " · not listed")
        return name

    st.selectbox("AI model",list(MODEL_OPTIONS),key="model_option",format_func=model_label)
    if ss.groq_active_ids is not None:
        selected_provider, selected_id = model_details(ss.model_option)
        if selected_provider == "groq" and selected_id not in ss.groq_active_ids:
            st.warning("This model is not listed in the latest Groq catalogue. Pick another or refresh availability.")
    provider, model_name=model_details(ss.model_option)
    st.caption(f"{provider.title()} · {model_name or 'Set GEMINI_MODEL in .env'}")
    model_info = {
        "Fast": ("Designed for quick research scans and concise analysis. Good for everyday topics "
                 "and initial exploration. It uses the configured Fast Groq model."),
        "Balanced": ("Designed for a more detailed research pass while balancing responsiveness "
                     "and analytical depth. Use this for broader topics or more complex reporting."),
        "Alternative": ("Uses a different Groq model to explore another analysis approach. "
                        "Useful when you want to compare results or try another available model."),
        "Project default": ("Uses the GROQ_MODEL value from your project configuration. "
                            "Choose this to keep using your preferred existing Groq model."),
        "Backup · Gemini": ("Optional Google Gemini provider. Configure GEMINI_API_KEY and "
                           "GEMINI_MODEL in .env and install requirements_gemini.txt. "
                           "Select it manually when you want to use Gemini; it does not switch automatically."),
    }
    # A native popover displays a real information control below the selected model.
    with st.popover(f"ⓘ About {ss.model_option}",use_container_width=True):
        st.markdown(f"**{ss.model_option}**")
        st.write(model_info[ss.model_option])
        st.caption(f"Provider: {provider.title()}")
        st.caption(f"Model: {model_name or 'Not configured'}")
        st.caption("Actual speed, output quality, usage limits and cost depend on your configured model and API plan.")
    with st.popover("ⓘ Compare model quality, cost & speed",use_container_width=True):
        st.caption("Provider reference figures, checked 20 Dec 2026. Prices are USD per million input/output tokens; token speed is advertised, not a benchmark of this app.")
        if st.button("Check Groq model availability",key="check_groq_catalogue",use_container_width=True):
            try:
                with st.spinner("Checking Groq model catalogue…"):
                    ss.groq_active_ids=get_active_groq_models()
                st.rerun()
            except ResearchError as exc:
                ss.groq_active_ids=None
                st.warning(str(exc))
        if ss.groq_active_ids is not None:
            st.caption(f"Groq returned {len(ss.groq_active_ids)} active IDs. Listed does not guarantee quota or successful generation.")
        for row in model_comparison(ss.groq_active_ids):
            with st.container(border=True):
                st.markdown("**"+row["Profile"]+"**")
                st.text(row["Model ID"])
                st.caption(row["Best for"])
                st.write("Cost: "+row["USD / 1M input / output tokens"])
                st.write("Speed: "+row["Advertised tokens/s"]+" tokens/s" if row["Advertised tokens/s"]!="Not listed" else "Speed: Not listed")
                st.caption(row["Stage"]+" · Availability: "+row["Groq catalogue"])
        st.caption("Preview models may change. Actual end-to-end latency, pricing and quality depend on account access, token usage and the task; verify the provider's current documentation.")
        st.link_button("Groq model documentation", "https://console.groq.com/docs/models",use_container_width=True)
    st.divider()
    st.markdown("### Extras")
    st.toggle("Sentiment analysis",key="sentiment")
    st.toggle("Coverage trend",key="coverage")
    with st.expander(f"Saved searches ({len(ss.saved_searches)})", expanded=True):
        st.selectbox("Download format", ["Markdown (.md)","Plain text (.txt)"],key="saved_download_format")
        if not ss.saved_searches:
            st.caption("Save a research result from Review & report.")
        for saved in ss.saved_searches:
            settings = saved["settings"]
            load, dl, remove = st.columns([3.4,1.15,1.15],gap="small")
            load.button(settings["query"],key=f"sidebar_load_{saved['id']}",
                        on_click=load_search,args=(settings,),use_container_width=True,
                        help="Load search settings")
            with dl:
                saved_download(saved,"sidebar",compact=True)
            remove.button("×",key=f"sidebar_remove_{saved['id']}",on_click=clear_search,
                          args=(saved["id"],),use_container_width=True,help="Remove saved search")
        json_download("Export saved searches (JSON)",export_workspace([],ss.saved_searches),
                      "saved_searches.json","sidebar_saved_searches_export")
        saved_file=st.file_uploader("Import saved searches",type=["json"],key="sidebar_saved_search_import")
        if st.button("Import searches",disabled=saved_file is None,key="sidebar_import_searches",use_container_width=True):
            try:
                _, incoming=read_import(saved_file.getvalue(),saved_file.name)
                if not incoming:
                    raise ValueError("This file contains no saved searches.")
                ss.saved_searches=merge_searches(ss.saved_searches,incoming)
                notify("Saved searches imported. Matching entries are not duplicated.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    with st.expander("How to use"):
        st.markdown("1. Choose research settings and enter a topic or company.\n2. Select Find reporting to retrieve metadata and AI-selected claims.\n3. Inspect evidence and approve only supported claims.\n4. Browse charts, save articles or search settings, and export the reviewed draft.\n5. Import a saved JSON/CSV collection to reuse it.")
    with st.expander("Good to know"):
        st.markdown("- Only titles and descriptions are analysed, not full articles.\n- Date availability, API quotas and model access depend on your plans.\n- Sentiment describes wording, not investment prospects. Coverage charts describe only the retrieved sample.\n- Saved items remain in this browser session until you export them. Importing keeps the metadata, not previous AI approvals.\n- Exact source excerpts do not independently verify AI claims. Not investment advice.")
    st.selectbox("Language / भाषा / Sprache",list(REPORT_LANGUAGES),key="report_language",
                 format_func=lambda name:{"English":"English","Hindi":"Hindi · हिन्दी","German":"German · Deutsch"}[name])
    st.caption("Sets the language of AI claims and reviewed reports. Original article sources and evidence stay unchanged.")

st.markdown("""<div class="studio-masthead">
<div><h1>News Research Studio</h1><p>Explore reporting, compare sources and build an evidence-backed brief.</p></div>
</div>""",unsafe_allow_html=True)
st.subheader("Topic explorer")
# The keyed container enables targeted styling; older Streamlit builds
# that lack the key argument retain the standard bordered container.
try:
    research_launch_panel = st.container(border=True, key="research_launch_panel")
except TypeError:
    research_launch_panel = st.container(border=True)
with research_launch_panel:
    topic_col,query_col=st.columns([1.15,1.85],vertical_alignment="bottom",gap="medium")
    company_mode = ss.research_mode=="Company research"
    topic_col.selectbox("Browse research themes",list(TOPIC_DIRECTORY),key="topic_choice",on_change=choose_topic,
                        disabled=company_mode)
    query_col.text_input("Company name" if company_mode else "Search a topic",key="query",max_chars=300,
                         placeholder="e.g. Tata Motors" if company_mode else "Enter your own keywords, e.g. hydrogen fuel",
                         on_change=custom_query_changed)
    if company_mode:
        st.caption("Company research searches the exact company name, then selects evidence about that company's operations and announcements. Try a shorter brand name if results are sparse.")
    with st.expander("Refine search — dates, order and sources",expanded=True):
        window_col,dates_col,sort_col=st.columns([1,1.5,1.15],gap="medium",vertical_alignment="bottom")
        window_col.selectbox("Time window",list(DATE_PRESETS),key="date_preset",on_change=apply_date_preset)
        with dates_col:
            label_col,info_col=st.columns([4,1.8],vertical_alignment="center",gap="small")
            label_col.markdown("**Date range (UTC)**")
            if info_col.button("ⓘ",key="date_range_info_button",use_container_width=True):
                ss["show_date_range_info"] = not ss.get("show_date_range_info",False)
            st.date_input("Publication dates (UTC)",key="dates",label_visibility="collapsed",on_change=custom_dates_changed)
            if ss.get("show_date_range_info",False):
                st.info("Rolling periods include today: 4 days, 1 week (7 days), 1 month (30 days), or 1 year (365 days). "
                        "Edit the calendar for custom dates. NewsAPI Developer access supports about one month of history; a full year requires longer historical access.")
        sort_col.selectbox("Sort results",list(SORT_OPTIONS),key="sort")
        dates=ss.dates
        if isinstance(dates,(tuple,list)) and len(dates)==2 and (dates[1]-dates[0]).days>30:
            st.warning("This date range may exceed the history permitted by your NewsAPI plan. Developer access supports only about a month. Choose a shorter window if the API rejects it.")
        count_col,source_col,source_button=st.columns([1.1,2.05,1.1],gap="medium",vertical_alignment="bottom")
        count_col.slider("Articles to retrieve",1,30,key="count")
        # Previously chosen sources remain valid if the catalogue is not loaded.
        options=sorted(set(ss.source_catalog)|set(ss.sources),key=lambda k:ss.source_catalog.get(k,k).lower())
        source_col.multiselect("Publishers",options,key="sources",format_func=lambda k:ss.source_catalog.get(k,k),
                               max_selections=20,placeholder="All publishers")
        if source_button.button("Load publishers",use_container_width=True,key="load_publishers"):
            try:
                with st.spinner("Loading publisher list…"):
                    ss.source_catalog=get_news_sources()
                notify(f"{len(ss.source_catalog)} publishers available.")
                st.rerun()
            except ResearchError as exc:
                st.warning(str(exc))
    action_col,detail_col=st.columns([1.2,2.8],vertical_alignment="center")
    submitted=action_col.button("Find reporting",type="primary",use_container_width=True,key="run_research")
    detail_col.caption(f"{ss.research_mode} · {ss.model_option} model · up to {ss.count} articles")


if submitted:
    try:
        settings=current_settings()
        if date.fromisoformat(settings["end"])>utc_today():
            raise ValueError("End date cannot be in the future.")
        run_live(settings)
    except ValueError as exc:
        st.warning(str(exc))
if ss.notice:
    kind,msg=ss.notice
    getattr(st,kind)(msg)
    ss.notice=None

r=ss.research
if r:
    st.markdown("### Research results")
    st.subheader(r["query"])
    st.caption(f'{r["origin"]} • {r["retrieved_at_utc"][:19]} UTC • {r["settings"]["mode"]} • {r["selected_model"] or "AI not completed"}')
    if r["origin"].startswith("Live"):
        settings=r["settings"]
        st.caption(f'Applied filters: {settings["start"]} to {settings["end"]} · {settings["sort"]} · up to {settings["count"]} articles · {len(settings["sources"])} selected sources (0 = all)')
    result_language=r["settings"].get("language","English")
    st.caption("Report language: "+result_language)
    if r["model_id"]:
        st.caption("Model used: "+r["model_id"])
        if r.get("ai_elapsed_seconds") is not None:
            st.caption(f'AI analysis and evidence-validation time: {r["ai_elapsed_seconds"]:.2f} s (one run, not a benchmark)')
    if r["error"]:
        st.error(r["error"])
    if r["developments"] is None and r["articles"]:
        if st.button("Run AI on these articles" if not r["error"] else "Retry AI using current sidebar settings",key="retry"):
            generate_current(ss.model_option,ss.report_language)
            st.rerun()
    elif r["articles"] and result_language!=ss.report_language:
        st.info("The current result remains in "+result_language+". Regenerating in "+ss.report_language+" will replace the current AI claims and reset review approvals; saved searches are unaffected.")
        if st.button("Generate claims in "+ss.report_language,key="regenerate_language"):
            generate_current(ss.model_option,ss.report_language)
            st.rerun()
    if not r["articles"]:
        st.warning("No usable articles found. Try broader dates, fewer filters, or another query.")
    articles=r["articles"]
    developments=r["developments"] or []
    by_id={a["id"]:a for a in articles}
    prefix=r["run_id"]
    reviewed=[{"article_id":x["article_id"],"claim":ss.get(f'{prefix}_{x["article_id"]}_claim',x["claim"]).strip(),"evidence":x["evidence"]}
              for x in developments if ss.get(f'{prefix}_{x["article_id"]}_approved',False)]
    for col,label,value in zip(st.columns(4),["Articles retrieved","Publishers","AI developments","Claims approved"],
                               [len(articles),len(source_counts(articles)),len(developments),len(reviewed)]):
        col.metric(label,value)
else:
    st.info("Choose a theme or type a query to begin, or import a previous collection in Saved workspace.")

summary_tab, article_tab, analytics_tab, saved_tab=st.tabs(["Review & report","Articles","Coverage & sentiment","Saved workspace"])

with summary_tab:
    if not r:
        st.write("Your evidence review and downloadable report will appear here after a research scan.")
    else:
        sc1,sc2=st.columns(2)
        sc1.button("Save this search",key="save_run_settings",on_click=save_search,args=(r,),use_container_width=True,disabled=not r["origin"].startswith("Live"))
        sc2.button("Save all retrieved articles",key="save_run_articles",on_click=save_articles,args=(articles,),disabled=not articles,use_container_width=True)
        if r["developments"] is None:
            st.info("AI claims are not available. Retrieved articles remain available in the Articles tab.")
        elif not developments:
            st.info("No relevant developments were selected from the supplied excerpts.")
        else:
            st.warning("Evidence matching confirms only that the excerpt is present. Review its relevance and claim support before approving.")
            st.progress(len(reviewed)/len(developments),text=f"{len(reviewed)} of {len(developments)} claims approved")
            reviewed=[]
            for item in developments:
                aid=item["article_id"]
                a=by_id[aid]
                with st.container(border=True):
                    st.markdown('<p class="article-title">'+escape(a["title"])+'</p>',unsafe_allow_html=True)
                    st.caption(f'{aid} · {a["source"]} · {a["published_at"]}')
                    ev,cl=st.columns([1,1.2])
                    with ev:
                        st.markdown("**Exact source excerpt**")
                        st.markdown('<div class="evidence">'+escape(item["evidence"])+'</div>',unsafe_allow_html=True)
                        with st.expander("View supplied metadata"):
                            st.text(a["title"])
                            st.text(a["description"])
                        st.link_button("Open original article",a["url"])
                    with cl:
                        claim=st.text_area("Review or edit claim",value=item["claim"],key=f"{prefix}_{aid}_claim",height=105)
                        approved=st.checkbox("I checked the claim and its evidence",key=f"{prefix}_{aid}_approved")
                        if approved:
                            reviewed.append({"article_id":aid,"claim":claim.strip(),"evidence":item["evidence"]})
            signature=json.dumps(reviewed,ensure_ascii=False,sort_keys=True)
            if st.button("Create reviewed draft",type="primary",disabled=not reviewed,key="create_report"):
                try:
                    validate_developments(reviewed,articles)
                    report_text=render_reviewed_report(reviewed,articles,r["settings"].get("language","English"))
                    ss.report={"signature":signature,"text":report_text,"reviewed_developments":reviewed}
                except ValueError as exc:
                    st.error("Review could not be saved: "+str(exc))
            if ss.report and ss.report["signature"]==signature:
                st.subheader("Reviewed research draft")
                st.markdown(ss.report["text"])
                d1,d2,d3=st.columns(3)
                d1.download_button("Download Markdown report",ss.report["text"],"reviewed_research_draft.md",mime="text/markdown",use_container_width=True)
                d2.download_button("Download text report",ss.report["text"],"reviewed_research_draft.txt",mime="text/plain",use_container_width=True)
                with d3:
                    json_download("Download evidence record",json.dumps({**r, "reviewed_developments":reviewed, "reviewed_draft":ss.report["text"],"review_status":"user_reviewed_not_independently_verified"},ensure_ascii=False,indent=2),"research_review_record.json","report_json")
            elif ss.report:
                st.info("Review selections changed. Regenerate the reviewed draft.")

with article_tab:
    if not r or not articles:
        st.write("Retrieved articles will appear here.")
    else:
        st.subheader("Article explorer")
        left,right=st.columns(2)
        search_text=left.text_input("Filter title or description",key=f"filter_{prefix}").casefold()
        publishers=right.multiselect("Filter retrieved publishers",sorted(source_counts(articles)),key=f"pub_{prefix}")
        display=[a for a in articles if (not publishers or a["source"] in publishers) and
                 search_text in (a["title"]+" "+a["description"]).casefold()]
        st.caption(f"Showing {len(display)} of {len(articles)} articles")
        st.download_button("Export visible articles (CSV)",csv_articles(display),"retrieved_articles.csv",mime="text/csv",key="visible_csv")
        for a in display:
            with st.container(border=True):
                render_article(a,f"save_{prefix}_{a['id']}")

with analytics_tab:
    if not r or not articles:
        st.write("Charts will use the actual retrieved or imported article metadata.")
    else:
        st.caption("Sample-level analytics; not the complete volume or sentiment of all news.")
        sources_df=pd.DataFrame(source_counts(articles).items(),columns=["Publisher","Articles"])
        st.subheader("Publisher mix")
        st.altair_chart(alt.Chart(sources_df).mark_bar(color="#713b93",cornerRadiusEnd=4).encode(
            x=alt.X("Articles:Q",axis=alt.Axis(tickMinStep=1)),y=alt.Y("Publisher:N",sort="-x"),
            tooltip=["Publisher","Articles"]).properties(height=max(180,min(520,30*len(sources_df)))),use_container_width=True)
        if ss.coverage:
            st.subheader("Historical news analysis")
            start=end=None
            if r["origin"].startswith("Live"):
                start=date.fromisoformat(r["settings"]["start"])
                end=date.fromisoformat(r["settings"]["end"])
            observed=[d for a in articles if (d:=publish_day(a["published_at"])) is not None]
            if start is not None and end is not None:
                span=(end-start).days+1
            elif observed:
                span=(max(observed)-min(observed)).days+1
            else:
                span=0
            default_period=2 if span>90 else 1 if span>30 else 0
            granularity=st.radio("Group coverage by",PERIODS,index=default_period,horizontal=True,
                                 key=f"history_granularity_{prefix}")
            history=history_series(articles,granularity,start,end)
            if history and any(row["Articles"] for row in history):
                df=pd.DataFrame(history)
                df["Period"]=pd.to_datetime(df["Period"])
                st.altair_chart(alt.Chart(df).mark_area(opacity=.48,color="#36a99d",line={"color":"#086b70"},point=True).encode(
                    x=alt.X("Period:T",title="UTC period start"),y=alt.Y("Articles:Q",axis=alt.Axis(tickMinStep=1)),
                    tooltip=[alt.Tooltip("Period:T",format="%Y-%m-%d"),"Articles:Q","Publishers:Q"]).properties(height=260),use_container_width=True)
                h1,h2=st.columns(2)
                h1.metric("Dated articles in range",int(df["Articles"].sum()))
                peak=df.loc[df["Articles"].idxmax()]
                h2.metric("Peak sampled period",peak["Period"].strftime("%Y-%m-%d"))
                st.caption("Period labels are UTC start dates (weeks start Monday). Counts describe this limited sample, not total coverage. First/last periods may be partial. Very wide ranges omit empty periods. "+str(sum(publish_day(a["published_at"]) is None for a in articles))+" article(s) have missing or invalid dates.")
                with st.expander("View historical period table"):
                    st.dataframe(pd.DataFrame(history),hide_index=True,use_container_width=True)
                st.download_button("Download historical analysis (CSV)",pd.DataFrame(history).to_csv(index=False),
                                   "historical_coverage.csv",mime="text/csv",key=f"history_csv_{prefix}")
            else:
                st.info("No dated articles are available for the trend.")
        else:
            st.caption("Coverage trend is off. Enable it in the sidebar.")
        if ss.sentiment:
            st.subheader("Sentiment of article wording")
            try:
                from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
                rows=sentiment_rows(articles,SentimentIntensityAnalyzer())
            except ImportError:
                st.warning("Install vaderSentiment using requirements_upgrade.txt to enable sentiment analysis.")
            else:
                senti=pd.DataFrame(rows)
                labels=["Positive","Neutral","Negative"]
                counts=senti["sentiment"].value_counts().reindex(labels,fill_value=0)
                for col,label in zip(st.columns(3),labels):
                    col.metric(label,f"{counts[label]} ({counts[label]/len(rows):.0%})")
                chart_df=pd.DataFrame({"Sentiment":labels,"Articles":[int(counts[k]) for k in labels]})
                st.altair_chart(alt.Chart(chart_df).mark_bar(cornerRadiusEnd=6).encode(
                    x=alt.X("Sentiment:N",sort=labels),y=alt.Y("Articles:Q",axis=alt.Axis(tickMinStep=1)),
                    color=alt.Color("Sentiment:N",scale=alt.Scale(domain=labels,range=["#087c76","#bd751c","#ac3e6c"]),legend=None),
                    tooltip=["Sentiment","Articles"]).properties(height=240),use_container_width=True)
                st.caption("VADER lexicon-based estimates: positive ≥ 0.05, negative ≤ −0.05; otherwise neutral. Headlines can be ambiguous.")
                st.dataframe(senti,use_container_width=True,hide_index=True)
                export_senti=senti.copy()
                for field in ("title","source"):
                    export_senti[field]=export_senti[field].map(lambda v: "'"+v if v.lstrip().startswith(("=","+","-","@")) else v)
                st.download_button("Export sentiment CSV",export_senti.to_csv(index=False),"sentiment.csv",mime="text/csv")
        else:
            st.caption("Sentiment analysis is off. Enable it in the sidebar.")

with saved_tab:
    st.subheader("Saved workspace")
    st.caption("Save during this session, then download a portable JSON backup. No articles or credentials are silently written to disk.")
    p1,p2=st.columns(2)
    p1.metric("Saved articles",len(ss.saved_articles))
    p2.metric("Saved searches",len(ss.saved_searches))
    p1,p2=st.columns(2)
    with p1:
        json_download("Download workspace (JSON)",export_workspace(ss.saved_articles,ss.saved_searches),"news_research_workspace.json","workspace_export")
    with p2:
        st.download_button("Download saved articles (CSV)",csv_articles(ss.saved_articles),"saved_articles.csv",mime="text/csv",key="saved_csv",use_container_width=True)
    with st.container(border=True):
        st.markdown("**Import from your computer**")
        uploaded=st.file_uploader("Choose saved workspace JSON, older evidence record JSON or article CSV",type=["json","csv"],key="import_file")
        if st.button("Import collection",disabled=uploaded is None,key="do_import"):
            try:
                imported_articles, imported_searches=read_import(uploaded.getvalue(),uploaded.name)
                merged_articles=merge_articles(ss.saved_articles,imported_articles)
                merged_searches=merge_searches(ss.saved_searches,imported_searches)
                n=len(merged_articles)-len(ss.saved_articles)
                m=len(merged_searches)-len(ss.saved_searches)
                ss.saved_articles,ss.saved_searches=merged_articles,merged_searches
                notify(f"Imported {n} new articles and {m} saved searches. Duplicates skipped.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    st.markdown("### Saved searches")
    if not ss.saved_searches:
        st.caption("Save a completed live search from Review & report.")
    for s in ss.saved_searches:
        settings=s["settings"]
        with st.container(border=True):
            st.text(settings["query"])
            st.caption(f'{settings["start"]} to {settings["end"]} · {settings["sort"]} · {settings["model"]} · {settings.get("language","English")}')
            snapshot=s.get("snapshot")
            st.caption(f"{len(snapshot['articles'])} archived articles" + (" · Reviewed draft saved" if snapshot["reviewed_draft"] else "") if snapshot else "Settings only — rerun and save to include articles")
            a,d,b=st.columns(3)
            a.button("Load filters",key=f"load_{s['id']}",on_click=load_search,args=(settings,),use_container_width=True)
            with d:
                saved_download(s,"workspace")
            b.button("Remove search",key=f"del_{s['id']}",on_click=clear_search,args=(s["id"],),use_container_width=True)
    st.markdown("### Saved articles")
    if not ss.saved_articles:
        st.caption("Use Save article in the Articles tab, or import a collection.")
    else:
        # Analyse a subset explicitly, without silently pretending saved data is live.
        choices={a["url"]:a for a in ss.saved_articles}
        picked=st.multiselect("Select saved articles to analyse (up to 30)",list(choices),
                              format_func=lambda u:choices[u]["title"],max_selections=30,key="saved_selection")
        st.caption("Enter your research query above and choose a model before analysing. Live date/source/sort filters do not apply to this selected snapshot.")
        p1,p2=st.columns(2)
        preview=p1.button("Explore selected metadata",disabled=not picked,key="preview_saved",use_container_width=True)
        analyze=p2.button("Analyse selected with AI",disabled=not picked,key="analyse_saved",use_container_width=True)
        if preview or analyze:
            try:
                settings=current_settings()
                new_research(settings,clean_articles([choices[u] for u in picked if u in choices]),"Saved/imported metadata · no live retrieval")
                if analyze:
                    generate_current()
                st.rerun()
            except ValueError as exc:
                st.warning(str(exc))
        for i,a in enumerate(ss.saved_articles):
            with st.container(border=True):
                render_article(a,f"remove_saved_{i}_{a['id']}",allow_save=False)

st.markdown('<div class="footer">News Research Studio · Project 9 &nbsp; | &nbsp; <strong>Made by Megha Parasher</strong><br>Python · Streamlit · NewsAPI · LangChain · Groq · Optional Gemini</div>',unsafe_allow_html=True)
