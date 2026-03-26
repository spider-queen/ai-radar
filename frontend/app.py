import os
from urllib.parse import urlencode

import requests
import streamlit as st

from styles import inject_styles
from ui_components import (
    empty_state_html,
    error_state_html,
    format_dt,
    overview_card_html,
    panel_header_html,
    report_header_html,
    stage_description,
    summary_card_html,
    timeline_item_html,
    timeline_shell_end_html,
    timeline_shell_start_html,
    to_markdown_filename,
    topbar_html,
    workspace_welcome_html,
)


API_BASE_URL = os.getenv("FRONTEND_API_BASE_URL", "http://127.0.0.1:8000")
TASKS_ENDPOINT = f"{API_BASE_URL}/api/v1/research/tasks"
POLL_INTERVAL_SECONDS = 2
STATUS_OPTIONS = ["all", "pending", "running", "completed", "failed"]


def extract_error_message(response: requests.Response) -> str:
    try:
        payload = response.json()
    except ValueError:
        return response.text or "Unknown backend error."
    error = payload.get("error", {})
    return error.get("message") or payload.get("detail") or "Unknown backend error."


def request_json(method: str, url: str, **kwargs):
    response = requests.request(method, url, timeout=60, **kwargs)
    if response.status_code >= 400:
        raise requests.HTTPError(extract_error_message(response), response=response)
    return response.json()


def fetch_tasks(*, status: str | None = None, keyword: str | None = None, limit: int = 20):
    params = {"limit": limit}
    if status and status != "all":
        params["status"] = status
    if keyword:
        params["keyword"] = keyword
    return request_json("GET", f"{TASKS_ENDPOINT}?{urlencode(params)}")


def clear_history():
    return request_json("DELETE", TASKS_ENDPOINT)


def fetch_task_status(task_id: str):
    return request_json("GET", f"{TASKS_ENDPOINT}/{task_id}")


def fetch_report(task_id: str):
    return request_json("GET", f"{TASKS_ENDPOINT}/{task_id}/report")


def fetch_events(task_id: str):
    return request_json("GET", f"{TASKS_ENDPOINT}/{task_id}/events")


def runtime_mode_label() -> str:
    search_provider = os.getenv("SEARCH_PROVIDER", "mock")
    llm_provider = os.getenv("LLM_PROVIDER", "mock")
    if search_provider == "mock" and llm_provider == "mock":
        return "Local mock mode"
    if search_provider == "real" and llm_provider == "openai":
        return "Real search + real LLM"
    return "Mixed mode"


def init_state() -> None:
    defaults = {
        "active_task_id": None,
        "active_status": None,
        "active_report": None,
        "active_events": [],
        "error": None,
        "info_message": None,
        "history_status_filter": "all",
        "history_keyword_filter": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def render_compact_header() -> None:
    st.markdown(
        topbar_html(
            runtime_mode_label(),
            os.getenv("SEARCH_PROVIDER", "mock"),
            os.getenv("LLM_PROVIDER", "mock"),
        ),
        unsafe_allow_html=True,
    )


def render_new_research_panel() -> None:
    st.markdown(
        panel_header_html(
            "New Research",
            "",
        ),
        unsafe_allow_html=True,
    )

    with st.form("research_form"):
        topic = st.text_input(
            "Research topic",
            placeholder="Example: AI Agent trends in the last 7 days",
        )
        time_range = st.selectbox("Time Range", options=["24h", "7d", "30d"], index=1)
        submitted = st.form_submit_button("Start Research", type="primary", use_container_width=True)

    if submitted:
        st.session_state.error = None
        st.session_state.active_report = None
        st.session_state.active_events = []
        st.session_state.info_message = None
        if not topic.strip():
            st.session_state.error = "Please enter a research topic before starting."
        else:
            try:
                created = request_json(
                    "POST",
                    TASKS_ENDPOINT,
                    json={"topic": topic.strip(), "time_range": time_range},
                )
                st.session_state.active_task_id = created["task_id"]
            except requests.RequestException as exc:
                st.session_state.error = str(exc)


def render_history_panel() -> None:
    st.markdown(
        panel_header_html(
            "Task History",
            "",
        ),
        unsafe_allow_html=True,
    )

    st.session_state.history_status_filter = st.selectbox(
        "Status",
        STATUS_OPTIONS,
        index=STATUS_OPTIONS.index(st.session_state.history_status_filter),
    )
    st.session_state.history_keyword_filter = st.text_input(
        "Keyword",
        value=st.session_state.history_keyword_filter,
        placeholder="Filter by topic",
    )

    action_col1, action_col2 = st.columns(2)
    with action_col1:
        if st.button("Refresh", use_container_width=True):
            st.rerun()
    with action_col2:
        if st.button("Clear History", use_container_width=True):
            try:
                cleared = clear_history()
                st.session_state.active_task_id = None
                st.session_state.active_status = None
                st.session_state.active_report = None
                st.session_state.active_events = []
                st.session_state.info_message = (
                    f"History cleared: {cleared['deleted_tasks']} tasks, "
                    f"{cleared['deleted_reports']} reports, {cleared['deleted_events']} events removed."
                )
                st.rerun()
            except requests.RequestException as exc:
                st.session_state.error = str(exc)

    try:
        tasks = fetch_tasks(
            status=st.session_state.history_status_filter,
            keyword=st.session_state.history_keyword_filter.strip() or None,
            limit=30,
        )
    except requests.RequestException as exc:
        st.markdown(error_state_html("History unavailable", str(exc)), unsafe_allow_html=True)
        return 0

    if not tasks:
        st.markdown(
            empty_state_html("No matching tasks", "Try broadening the status or keyword filters."),
            unsafe_allow_html=True,
        )
        return 0

    for task in tasks:
        selected = st.session_state.active_task_id == task["task_id"]
        stage = task.get("current_stage") or "queued"
        label = (
            f"{task['topic']}\n"
            f"{task['status'].upper()}  |  {stage}  |  {task['progress']}%  |  {format_dt(task['created_at'])}"
        )
        if st.button(
            label,
            key=f"task-nav-{task['task_id']}",
            type="primary" if selected else "secondary",
            use_container_width=True,
        ):
            st.session_state.active_task_id = task["task_id"]
            st.session_state.active_report = None
            st.session_state.active_events = []
            st.session_state.error = None
    return len(tasks)


def render_workspace_welcome(task_count: int) -> None:
    st.markdown(workspace_welcome_html(task_count), unsafe_allow_html=True)


def render_status_side_panel(status: dict) -> None:
    st.markdown(
        panel_header_html(
            "Task Context",
            "",
        ),
        unsafe_allow_html=True,
    )

    st.markdown(f"**Topic**  \n{status['topic']}")
    st.markdown(f"**Current stage**  \n`{(status.get('current_stage') or 'queued').title()}`")
    st.markdown(f"**Progress**  \n{status.get('progress', 0)}%")
    st.markdown(f"**Updated**  \n{format_dt(status['updated_at'])}")
    st.markdown(f"**Task ID**  \n`{status['task_id']}`")

    stage_copy = stage_description(status.get("current_stage"))
    if status["status"] == "pending":
        st.info("Task is queued and waiting to start.")
    elif status["status"] == "running":
        st.info(stage_copy)
    elif status["status"] == "completed":
        st.success("The report is ready to review.")
    elif status["status"] == "failed":
        st.markdown(
            error_state_html("Task failed", status.get("error_message") or "Unexpected task failure."),
            unsafe_allow_html=True,
        )


def render_timeline(events: list[dict]) -> None:
    if not events:
        st.markdown(
            empty_state_html("Timeline is empty", "Task events will appear here once execution starts."),
            unsafe_allow_html=True,
        )
        return

    html = [timeline_shell_start_html()]
    html.extend(timeline_item_html(event) for event in events)
    html.append(timeline_shell_end_html())
    st.markdown("".join(html), unsafe_allow_html=True)


def render_report_workspace(report: dict, status: dict) -> None:
    report_header_col, report_action_col = st.columns([2.3, 0.9])
    with report_header_col:
        st.markdown(report_header_html(report, status), unsafe_allow_html=True)
    with report_action_col:
        st.download_button(
            "Download Markdown",
            data=report["markdown_report"],
            file_name=to_markdown_filename(report["title"]),
            mime="text/markdown",
            use_container_width=True,
        )

    tab_overview, tab_report, tab_sources = st.tabs(["Overview", "Report", "Sources"])

    with tab_overview:
        summary_col, keypoints_col = st.columns([1.15, 1])
        with summary_col:
            st.markdown(summary_card_html(report["summary"]), unsafe_allow_html=True)
        with keypoints_col:
            st.markdown(
                '<section class="summary-shell"><h3 class="panel-title">Key Points</h3></section>',
                unsafe_allow_html=True,
            )
            for item in report.get("key_points", []):
                st.markdown(f"- {item}")

        categorized_insights = report.get("categorized_insights") or {}
        if categorized_insights:
            st.markdown(
                panel_header_html(
                    "Insight Groups",
                    "",
                ),
                unsafe_allow_html=True,
            )
            insight_cols = st.columns(2)
            pairs = list(categorized_insights.items())
            for index, (category, items) in enumerate(pairs):
                with insight_cols[index % 2]:
                    with st.expander(category, expanded=False):
                        for item in items:
                            st.markdown(f"- {item}")

    with tab_report:
        st.markdown(
            '<section class="report-shell"><h3 class="panel-title">Report Body</h3></section>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="report-body-anchor"></div>', unsafe_allow_html=True)
        st.markdown(report["markdown_report"])
        with st.expander("View raw markdown", expanded=False):
            st.text_area(
                "Raw markdown",
                value=report["markdown_report"],
                height=260,
                key=f"markdown-raw-{report['task_id']}",
                label_visibility="collapsed",
            )

    with tab_sources:
        st.markdown(
            '<section class="summary-shell"><h3 class="panel-title">Sources</h3></section>',
            unsafe_allow_html=True,
        )
        with st.expander(f"Show sources ({len(report.get('sources', []))})", expanded=True):
            for source in report.get("sources", []):
                st.markdown(f"- [{source['title']}]({source['url']})")
                meta_parts = [
                    part for part in [source.get("source"), source.get("published_at")] if part
                ]
                if meta_parts:
                    st.caption(" | ".join(meta_parts))
                if source.get("snippet"):
                    st.caption(source["snippet"])


@st.fragment(run_every=POLL_INTERVAL_SECONDS)
def render_main_workspace(history_count: int) -> None:
    active_task_id = st.session_state.active_task_id
    if not active_task_id:
        render_workspace_welcome(history_count)
        return

    try:
        status = fetch_task_status(active_task_id)
        events = fetch_events(active_task_id)
        st.session_state.active_status = status
        st.session_state.active_events = events
        if status["status"] == "completed" and st.session_state.active_report is None:
            st.session_state.active_report = fetch_report(active_task_id)
        elif status["status"] != "completed":
            st.session_state.active_report = None
    except requests.RequestException as exc:
        st.markdown(error_state_html("Workspace unavailable", str(exc)), unsafe_allow_html=True)
        return

    status = st.session_state.active_status
    events = st.session_state.active_events

    st.markdown(overview_card_html(status), unsafe_allow_html=True)
    st.progress(int(status.get("progress", 0)), text=f"Progress {status.get('progress', 0)}%")

    timeline_col, context_col = st.columns([1.45, 0.85], gap="large")
    with timeline_col:
        render_timeline(events)
    with context_col:
        render_status_side_panel(status)

    if status["status"] == "failed":
        st.markdown(
            error_state_html(
                "Execution stopped",
                status.get("error_message") or "The task ended unexpectedly.",
            ),
            unsafe_allow_html=True,
        )

    if status.get("report_available") and st.session_state.active_report:
        st.markdown(
            panel_header_html(
                "Research Report",
                "",
            ),
            unsafe_allow_html=True,
        )
        render_report_workspace(st.session_state.active_report, status)


st.set_page_config(page_title="AI Radar", page_icon=":mag:", layout="wide")
inject_styles()
init_state()

render_compact_header()

if st.session_state.error:
    st.markdown(error_state_html("Request error", st.session_state.error), unsafe_allow_html=True)
elif st.session_state.info_message:
    st.success(st.session_state.info_message)

sidebar_col, workspace_col = st.columns([0.82, 2.18], gap="large")

with sidebar_col:
    render_new_research_panel()
    history_count = render_history_panel()

with workspace_col:
    render_main_workspace(history_count)
