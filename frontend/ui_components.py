from __future__ import annotations

import re
from datetime import datetime

import streamlit as st


STATUS_LABELS = {
    "pending": "Pending",
    "running": "Running",
    "completed": "Completed",
    "failed": "Failed",
}

STAGE_COPY = {
    "planner": "Planning search strategy",
    "researcher": "Collecting source candidates",
    "analyst": "Synthesizing findings",
    "writer": "Writing the final report",
    "queued": "Waiting to start",
}

EVENT_LABELS = {
    "started": "Started",
    "finished": "Finished",
    "failed": "Failed",
    "info": "Info",
}

EVENT_ICONS = {
    "started": ">",
    "finished": "-",
    "failed": "!",
    "info": "*",
}


def format_dt(raw: str) -> str:
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return raw


def to_markdown_filename(topic: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", topic.strip().lower()).strip("-")
    return f"{cleaned or 'ai-radar-report'}.md"


def stage_description(stage: str | None) -> str:
    return STAGE_COPY.get(stage or "queued", "Processing task")


def status_badge_html(status: str) -> str:
    label = STATUS_LABELS.get(status, status.title())
    return f'<span class="status-badge {status}">{label}</span>'


def mode_badge_html(label: str, value: str) -> str:
    return f'<span class="mode-badge">{label}: {value}</span>'


def meta_chip_html(label: str, value: str) -> str:
    return f'<span class="meta-chip">{label}: {value}</span>'


def panel_header_html(title: str, copy: str) -> str:
    copy_html = f'<p class="panel-copy">{copy}</p>' if copy else ""
    return '<div class="panel-shell">' f'<h3 class="panel-title">{title}</h3>' f"{copy_html}" "</div>"


def topbar_html(mode: str, search_provider: str, llm_provider: str) -> str:
    return (
        '<section class="topbar">'
        '<div class="topbar-row">'
        '<div>'
        '<h1 class="brand-title">AI Radar</h1>'
        '<p class="brand-copy">Track AI topics, follow task progress, and review structured reports.</p>'
        "</div>"
        "</div>"
        "</section>"
    )


def overview_card_html(status: dict) -> str:
    stage = status.get("current_stage") or "queued"
    return (
        '<section class="overview-shell">'
        '<div class="overview-head">'
        '<div>'
        f'<h2 class="overview-topic">{status["topic"]}</h2>'
        '<div class="chip-row report-meta">'
        f'{status_badge_html(status["status"])}'
        f'{meta_chip_html("Stage", stage.title())}'
        f'{meta_chip_html("Time Range", status["time_range"])}'
        f'{meta_chip_html("Updated", format_dt(status["updated_at"]))}'
        "</div>"
        "</div>"
        f'<span class="mode-badge">Task ID: {status["task_id"]}</span>'
        "</div>"
        '<div class="overview-meta">'
        '<div class="overview-stat">'
        '<div class="overview-label">Progress</div>'
        f'<div class="overview-value">{status.get("progress", 0)}%</div>'
        "</div>"
        '<div class="overview-stat">'
        '<div class="overview-label">Current Stage</div>'
        f'<div class="overview-value">{stage.title()}</div>'
        "</div>"
        '<div class="overview-stat">'
        '<div class="overview-label">Report</div>'
        f'<div class="overview-value">{"Ready" if status.get("report_available") else "Pending"}</div>'
        "</div>"
        '<div class="overview-stat">'
        '<div class="overview-label">Created</div>'
        f'<div class="overview-value">{format_dt(status["created_at"])}</div>'
        "</div>"
        "</div>"
        "</section>"
    )


def timeline_shell_start_html() -> str:
    return (
        '<section class="timeline-shell">'
        '<h3 class="panel-title">Execution Timeline</h3>'
        '<div class="timeline-wrap">'
    )


def timeline_shell_end_html() -> str:
    return "</div></section>"


def timeline_item_html(event: dict) -> str:
    event_type = event["event_type"]
    label = EVENT_LABELS.get(event_type, event_type.title())
    icon = EVENT_ICONS.get(event_type, "*")
    stage = (event.get("stage") or "task").title()
    return (
        f'<div class="timeline-row {event_type}">'
        '<div class="timeline-head">'
        f'<div class="timeline-title"><span class="event-badge {event_type}">{icon} {label}</span>{stage}</div>'
        f'<div class="timeline-time">{format_dt(event["created_at"])}</div>'
        "</div>"
        f'<p class="timeline-message">{event["message"]}</p>'
        "</div>"
    )


def report_header_html(report: dict, status: dict) -> str:
    topic = status["topic"]
    time_range = status["time_range"]
    source_count = len(report.get("sources", []))
    return (
        '<section class="report-shell">'
        '<div class="report-heading">'
        '<div>'
        f'<h3 class="report-title">{report["title"]}</h3>'
        f'<p class="report-copy">{report["summary"]}</p>'
        '<div class="chip-row report-meta">'
        f'{meta_chip_html("Topic", topic)}'
        f'{meta_chip_html("Window", time_range)}'
        f'{status_badge_html(status["status"])}'
        f'{meta_chip_html("Sources", str(source_count))}'
        "</div>"
        "</div>"
        "</div>"
        "</section>"
    )


def summary_card_html(summary: str) -> str:
    return (
        '<section class="summary-shell">'
        '<h3 class="panel-title">Executive Summary</h3>'
        f'<p class="panel-copy">{summary}</p>'
        "</section>"
    )


def empty_state_html(title: str, copy: str) -> str:
    return (
        '<section class="empty-shell">'
        f'<h3 class="panel-title">{title}</h3>'
        f'<p class="empty-copy">{copy}</p>'
        "</section>"
    )


def error_state_html(title: str, copy: str) -> str:
    return (
        '<section class="danger-shell">'
        f'<h3 class="danger-title">{title}</h3>'
        f'<p class="danger-copy">{copy}</p>'
        "</section>"
    )


def workspace_welcome_html(task_count: int) -> str:
    return (
        '<section class="overview-shell">'
        '<div class="overview-head">'
        '<div>'
        '<h2 class="overview-topic">Start a new research task</h2>'
        '<p class="report-copy">Use the left panel to create a topic and generate a structured report.</p>'
        '<div class="chip-row report-meta">'
        f'{meta_chip_html("Saved tasks", str(task_count))}'
        f'{meta_chip_html("Example", "OpenAI latest updates")}'
        f'{meta_chip_html("Example", "AI Agent trends in the last 7 days")}'
        f'{meta_chip_html("Example", "具身智能最新动态")}'
        "</div>"
        "</div>"
        "</div>"
        "</section>"
    )
