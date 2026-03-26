from __future__ import annotations

import json

from sqlalchemy.orm import Session

from ..models.research_report import ResearchReport
from ..schemas.research import ResearchResponse


class ReportRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def upsert(self, *, task_id: str, report: ResearchResponse) -> ResearchReport:
        existing = self.get_by_task_id(task_id)
        if existing is None:
            existing = ResearchReport(
                task_id=task_id,
                title=report.title,
                summary=report.summary,
                key_points_json=json.dumps(report.key_points),
                markdown_report=report.markdown_report,
                sources_json=json.dumps([item.model_dump(mode="json") for item in report.sources]),
                categorized_insights_json=json.dumps(report.categorized_insights),
            )
        else:
            existing.title = report.title
            existing.summary = report.summary
            existing.key_points_json = json.dumps(report.key_points)
            existing.markdown_report = report.markdown_report
            existing.sources_json = json.dumps([item.model_dump(mode="json") for item in report.sources])
            existing.categorized_insights_json = json.dumps(report.categorized_insights)

        self.db.add(existing)
        self.db.commit()
        self.db.refresh(existing)
        return existing

    def get_by_task_id(self, task_id: str) -> ResearchReport | None:
        return self.db.query(ResearchReport).filter(ResearchReport.task_id == task_id).first()

    def delete_all(self) -> int:
        count = self.db.query(ResearchReport).count()
        self.db.query(ResearchReport).delete()
        self.db.commit()
        return count
