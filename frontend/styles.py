from __future__ import annotations

import streamlit as st


def inject_styles() -> None:
    st.markdown(
        """
<style>
:root {
  --bg: #f3f6fb;
  --panel: rgba(255, 255, 255, 0.92);
  --panel-strong: #ffffff;
  --panel-muted: #f8fbff;
  --border: rgba(15, 23, 42, 0.08);
  --text: #142033;
  --muted: #5f6d83;
  --primary: #335cbb;
  --primary-soft: #eef3ff;
  --success: #157f5b;
  --success-soft: #eaf8f1;
  --warning: #9a6700;
  --warning-soft: #fff7db;
  --danger: #b42318;
  --danger-soft: #fff1ef;
  --shadow: 0 14px 34px rgba(15, 23, 42, 0.08);
  --radius-xl: 22px;
  --radius-lg: 18px;
  --radius-md: 14px;
  --radius-sm: 12px;
}

.stApp {
  background:
    radial-gradient(circle at top right, rgba(51, 92, 187, 0.08), transparent 24%),
    linear-gradient(180deg, #f8fbff 0%, var(--bg) 100%);
}

.block-container {
  max-width: 1380px;
  padding-top: 1.15rem;
  padding-bottom: 2rem;
}

[data-testid="stHeader"] {
  background: transparent;
}

[data-testid="stForm"] {
  border: none;
  padding: 0;
}

[data-testid="stTextInput"] input,
[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
  border-radius: 14px;
}

[data-testid="stButton"] button,
[data-testid="stDownloadButton"] button,
[data-testid="baseButton-primary"] {
  border-radius: 14px;
}

[data-testid="stButton"] button {
  width: 100%;
  justify-content: flex-start;
  text-align: left;
  min-height: 66px;
  white-space: pre-line;
  font-weight: 700;
  border: 1px solid rgba(15, 23, 42, 0.08);
  background: rgba(255, 255, 255, 0.88);
  box-shadow: 0 10px 26px rgba(15, 23, 42, 0.04);
  color: var(--text);
}

[data-testid="stButton"] button:hover {
  border-color: rgba(51, 92, 187, 0.24);
  background: #f8fbff;
}

[data-testid="stButton"] button[kind="primary"] {
  background: linear-gradient(180deg, #eef4ff 0%, #f7faff 100%);
  color: #17377f;
  border-color: rgba(51, 92, 187, 0.28);
  box-shadow: 0 14px 28px rgba(51, 92, 187, 0.12);
}

.topbar,
.panel-shell,
.overview-shell,
.timeline-shell,
.report-shell,
.summary-shell,
.danger-shell,
.empty-shell {
  background: var(--panel);
  border: 1px solid var(--border);
  box-shadow: var(--shadow);
  backdrop-filter: blur(16px);
}

.topbar {
  border-radius: 20px;
  padding: 1rem 1.15rem;
  margin-bottom: 1rem;
}

.topbar-row {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: flex-start;
}

.brand-title {
  margin: 0;
  color: var(--text);
  font-size: 1.65rem;
  line-height: 1.05;
  letter-spacing: -0.035em;
}

.brand-copy {
  margin: 0.3rem 0 0;
  color: var(--muted);
  line-height: 1.45;
  max-width: 38rem;
  font-size: 0.98rem;
}

.badge-row,
.chip-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.55rem;
}

.mode-badge,
.status-badge,
.meta-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  border-radius: 999px;
  padding: 0.38rem 0.7rem;
  font-size: 0.8rem;
  font-weight: 700;
}

.mode-badge {
  background: #eef2f8;
  color: #344255;
}

.status-badge.pending {
  color: var(--warning);
  background: var(--warning-soft);
}

.status-badge.running {
  color: var(--primary);
  background: var(--primary-soft);
}

.status-badge.completed {
  color: var(--success);
  background: var(--success-soft);
}

.status-badge.failed {
  color: var(--danger);
  background: var(--danger-soft);
}

.panel-shell {
  border-radius: var(--radius-lg);
  padding: 1rem 1rem 0.95rem;
  margin-bottom: 0.9rem;
}

.panel-title {
  margin: 0;
  color: var(--text);
  font-size: 1rem;
  font-weight: 800;
  letter-spacing: -0.02em;
}

.panel-copy {
  margin: 0.28rem 0 0;
  color: var(--muted);
  font-size: 0.9rem;
  line-height: 1.55;
}

.overview-shell {
  border-radius: 22px;
  padding: 1.2rem 1.2rem 1.05rem;
}

.overview-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 1rem;
}

.overview-topic {
  margin: 0;
  color: var(--text);
  font-size: 1.55rem;
  line-height: 1.18;
  letter-spacing: -0.03em;
}

.overview-meta {
  margin-top: 0.8rem;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.75rem;
}

.overview-stat {
  border-radius: 16px;
  border: 1px solid rgba(15, 23, 42, 0.06);
  background: rgba(248, 250, 252, 0.88);
  padding: 0.85rem 0.9rem;
}

.overview-label {
  color: var(--muted);
  font-size: 0.78rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.overview-value {
  margin-top: 0.35rem;
  color: var(--text);
  font-size: 1rem;
  font-weight: 800;
  line-height: 1.3;
}

.overview-subtle {
  margin-top: 0.25rem;
  color: var(--muted);
  font-size: 0.82rem;
  line-height: 1.45;
}

.timeline-shell {
  border-radius: 20px;
  padding: 1rem 1rem 0.35rem;
}

.timeline-wrap {
  position: relative;
  padding-left: 1.2rem;
}

.timeline-wrap::before {
  content: "";
  position: absolute;
  left: 0.34rem;
  top: 0.25rem;
  bottom: 0.25rem;
  width: 2px;
  background: linear-gradient(180deg, rgba(51, 92, 187, 0.2), rgba(51, 92, 187, 0.04));
}

.timeline-row {
  position: relative;
  padding-left: 1.1rem;
  margin-bottom: 1rem;
}

.timeline-row::before {
  content: "";
  position: absolute;
  left: -0.18rem;
  top: 0.38rem;
  width: 10px;
  height: 10px;
  border-radius: 999px;
  background: #cbd5e1;
  border: 2px solid #ffffff;
  box-shadow: 0 0 0 2px rgba(203, 213, 225, 0.32);
}

.timeline-row.started::before,
.timeline-row.info::before {
  background: #335cbb;
  box-shadow: 0 0 0 2px rgba(51, 92, 187, 0.16);
}

.timeline-row.finished::before {
  background: #157f5b;
  box-shadow: 0 0 0 2px rgba(21, 127, 91, 0.16);
}

.timeline-row.failed::before {
  background: #b42318;
  box-shadow: 0 0 0 2px rgba(180, 35, 24, 0.14);
}

.timeline-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
}

.timeline-title {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  color: var(--text);
  font-size: 0.92rem;
  font-weight: 800;
}

.event-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.32rem;
  border-radius: 999px;
  padding: 0.24rem 0.54rem;
  font-size: 0.74rem;
  font-weight: 800;
}

.event-badge.started,
.event-badge.info {
  color: var(--primary);
  background: var(--primary-soft);
}

.event-badge.finished {
  color: var(--success);
  background: var(--success-soft);
}

.event-badge.failed {
  color: var(--danger);
  background: var(--danger-soft);
}

.timeline-time {
  color: var(--muted);
  font-size: 0.78rem;
  white-space: nowrap;
}

.timeline-message {
  margin: 0.28rem 0 0;
  color: var(--muted);
  line-height: 1.52;
  font-size: 0.88rem;
}

.summary-shell,
.report-shell,
.danger-shell,
.empty-shell {
  border-radius: 20px;
  padding: 1rem 1.05rem;
}

.report-heading {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: flex-start;
}

.report-title {
  margin: 0;
  color: var(--text);
  font-size: 1.15rem;
  line-height: 1.35;
  letter-spacing: -0.03em;
}

.report-copy {
  margin: 0.35rem 0 0;
  color: var(--muted);
  line-height: 1.7;
  font-size: 0.94rem;
}

.report-meta {
  margin-top: 0.8rem;
}

.danger-shell {
  background: linear-gradient(180deg, #fff 0%, #fff5f4 100%);
  border-color: rgba(180, 35, 24, 0.16);
}

.danger-title {
  margin: 0 0 0.3rem 0;
  color: var(--danger);
  font-size: 1rem;
  font-weight: 800;
}

.danger-copy,
.empty-copy {
  margin: 0;
  color: var(--muted);
  line-height: 1.55;
}

.empty-shell {
  background: linear-gradient(180deg, #ffffff 0%, #f8fbff 100%);
}

.report-body-anchor + div [data-testid="stMarkdownContainer"] {
  color: var(--text);
  font-size: 0.98rem;
  line-height: 1.82;
}

.report-body-anchor + div [data-testid="stMarkdownContainer"] h1 {
  margin: 0 0 1.15rem;
  font-size: 1.7rem;
  line-height: 1.25;
  letter-spacing: -0.03em;
  font-weight: 800;
}

.report-body-anchor + div [data-testid="stMarkdownContainer"] h2 {
  margin: 2rem 0 0.85rem;
  font-size: 1.32rem;
  line-height: 1.35;
  letter-spacing: -0.02em;
  font-weight: 750;
}

.report-body-anchor + div [data-testid="stMarkdownContainer"] h3 {
  margin: 1.35rem 0 0.55rem;
  font-size: 1.08rem;
  line-height: 1.45;
  font-weight: 700;
}

.report-body-anchor + div [data-testid="stMarkdownContainer"] p {
  margin: 0 0 0.95rem;
  line-height: 1.88;
}

.report-body-anchor + div [data-testid="stMarkdownContainer"] ul,
.report-body-anchor + div [data-testid="stMarkdownContainer"] ol {
  margin: 0.55rem 0 1.1rem 1.2rem;
  padding-left: 1rem;
}

.report-body-anchor + div [data-testid="stMarkdownContainer"] li {
  margin: 0.35rem 0;
  padding-left: 0.15rem;
  line-height: 1.78;
}

.report-body-anchor + div [data-testid="stMarkdownContainer"] strong {
  color: #1f2f4f;
  font-weight: 750;
}

.report-body-anchor + div [data-testid="stMarkdownContainer"] hr {
  margin: 1.4rem 0;
  border: none;
  border-top: 1px solid rgba(15, 23, 42, 0.08);
}

@media (max-width: 1100px) {
  .overview-meta {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .topbar-row,
  .report-heading {
    flex-direction: column;
  }
}
</style>
        """,
        unsafe_allow_html=True,
    )
