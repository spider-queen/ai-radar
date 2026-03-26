from __future__ import annotations

import json
import logging
from typing import Annotated, Callable, Dict, List, TypedDict

from langgraph.graph import END, StateGraph
from typing_extensions import NotRequired

from .prompts import (
    analyst_system_prompt,
    build_analyst_user_prompt,
    build_planner_user_prompt,
    build_writer_user_prompt,
    planner_system_prompt,
    writer_system_prompt,
)
from ..schemas.research import AnalystOutput, PlannerOutput, ResearchResponse, SourceItem
from ..services.llm import BaseLLMService
from ..services.search import SearchResult, SearchService

logger = logging.getLogger(__name__)


def _merge_lists(existing: List, new: List) -> List:
    return existing + new


class ResearchState(TypedDict):
    topic: str
    time_range: str
    output_language: str
    plan_queries: Annotated[List[str], _merge_lists]
    raw_results: Annotated[List[SearchResult], _merge_lists]
    title: NotRequired[str]
    summary: NotRequired[str]
    key_points: NotRequired[List[str]]
    markdown_report: NotRequired[str]
    sources: NotRequired[List[SourceItem]]
    categorized_insights: NotRequired[Dict[str, List[str]]]


class ResearchWorkflow:
    def __init__(
        self,
        search_service: SearchService,
        llm_service: BaseLLMService,
        progress_callback: Callable[[str, int], None] | None = None,
        event_callback: Callable[[str | None, str, str], None] | None = None,
    ) -> None:
        self.search_service = search_service
        self.llm_service = llm_service
        self.progress_callback = progress_callback
        self.event_callback = event_callback
        self.graph = self._build_graph()

    def _build_graph(self):
        workflow = StateGraph(ResearchState)
        workflow.add_node("planner", self.planner)
        workflow.add_node("researcher", self.researcher)
        workflow.add_node("analyst", self.analyst)
        workflow.add_node("writer", self.writer)
        workflow.set_entry_point("planner")
        workflow.add_edge("planner", "researcher")
        workflow.add_edge("researcher", "analyst")
        workflow.add_edge("analyst", "writer")
        workflow.add_edge("writer", END)
        return workflow.compile()

    def run(self, topic: str, time_range: str) -> ResearchResponse:
        output_language = self._detect_output_language(topic)
        final_state = self.graph.invoke(
            {
                "topic": topic,
                "time_range": time_range,
                "output_language": output_language,
                "plan_queries": [],
                "raw_results": [],
            }
        )
        return ResearchResponse(
            title=final_state["title"],
            summary=final_state["summary"],
            key_points=final_state["key_points"],
            markdown_report=final_state["markdown_report"],
            sources=final_state["sources"],
            categorized_insights=final_state.get("categorized_insights", {}),
        )

    def planner(self, state: ResearchState) -> Dict[str, List[str]]:
        self._mark_stage("planner", 25)
        self._emit_event("planner", "started", "Planner started generating search queries.")
        logger.info("workflow node start | planner")
        try:
            planner_output = self.llm_service.generate_json(
                system_prompt=planner_system_prompt(state["output_language"]),
                user_prompt=build_planner_user_prompt(
                    topic=state["topic"],
                    time_range=state["time_range"],
                    language=state["output_language"],
                ),
                schema=PlannerOutput,
            )
            queries = list(dict.fromkeys(planner_output.queries))[:5]
            self._emit_event("planner", "info", f"Planner generated {len(queries)} search queries.")
            self._emit_event("planner", "finished", "Planner finished.")
            logger.info("workflow node end | planner | queries=%s", len(queries))
            return {"plan_queries": queries}
        except Exception as exc:
            self._emit_event("planner", "failed", str(exc))
            raise

    def researcher(self, state: ResearchState) -> Dict[str, List[SearchResult]]:
        self._mark_stage("researcher", 50)
        self._emit_event("researcher", "started", "Researcher started collecting source candidates.")
        logger.info("workflow node start | researcher")
        try:
            results = self.search_service.search_queries(
                queries=state["plan_queries"],
                time_range=state["time_range"],
            )
            self._emit_event("researcher", "info", f"Researcher collected {len(results)} deduplicated results.")
            self._emit_event("researcher", "finished", "Researcher finished.")
            logger.info("workflow node end | researcher | results=%s", len(results))
            return {"raw_results": results}
        except Exception as exc:
            self._emit_event("researcher", "failed", str(exc))
            raise

    def analyst(self, state: ResearchState) -> Dict[str, object]:
        self._mark_stage("analyst", 75)
        self._emit_event("analyst", "started", "Analyst started summarizing findings.")
        logger.info("workflow node start | analyst")
        try:
            results_payload = [
                {
                    "title": item.title,
                    "url": item.url,
                    "snippet": item.snippet,
                    "published_at": item.published_at,
                    "source": item.source,
                }
                for item in state["raw_results"]
            ]
            analyst_output = self.llm_service.generate_json(
                system_prompt=analyst_system_prompt(state["output_language"]),
                user_prompt=build_analyst_user_prompt(
                    topic=state["topic"],
                    time_range=state["time_range"],
                    search_results=json.dumps(results_payload, indent=2),
                    language=state["output_language"],
                ),
                schema=AnalystOutput,
            )
            sources = [
                SourceItem(
                    title=item.title,
                    url=item.url,
                    snippet=item.snippet,
                    published_at=item.published_at,
                    source=item.source,
                )
                for item in state["raw_results"]
            ]
            self._emit_event("analyst", "info", f"Analyst extracted {len(analyst_output.key_points)} key points.")
            self._emit_event("analyst", "finished", "Analyst finished.")
            logger.info("workflow node end | analyst | key_points=%s", len(analyst_output.key_points))
            return {
                "title": analyst_output.title,
                "summary": analyst_output.summary,
                "key_points": analyst_output.key_points,
                "categorized_insights": analyst_output.categorized_insights,
                "sources": sources,
            }
        except Exception as exc:
            self._emit_event("analyst", "failed", str(exc))
            raise

    def writer(self, state: ResearchState) -> Dict[str, str]:
        self._mark_stage("writer", 100)
        self._emit_event("writer", "started", "Writer started composing the markdown report.")
        logger.info("workflow node start | writer")
        try:
            source_lines = "\n".join(
                f"- {source.title} | {source.source or 'Unknown'} | {source.url}"
                for source in state.get("sources", [])
            )
            report = self.llm_service.generate_markdown(
                system_prompt=writer_system_prompt(state["output_language"]),
                user_prompt=build_writer_user_prompt(
                    topic=state["topic"],
                    time_range=state["time_range"],
                    title=state["title"],
                    summary=state["summary"],
                    key_points=state.get("key_points", []),
                    categorized_insights=state.get("categorized_insights", {}),
                    sources=source_lines,
                    language=state["output_language"],
                ),
            )
            self._emit_event("writer", "info", "Writer produced the final markdown report.")
            self._emit_event("writer", "finished", "Writer finished.")
            logger.info("workflow node end | writer")
            return {"markdown_report": report}
        except Exception as exc:
            self._emit_event("writer", "failed", str(exc))
            raise

    def _mark_stage(self, stage: str, progress: int) -> None:
        if self.progress_callback is not None:
            self.progress_callback(stage, progress)

    def _emit_event(self, stage: str | None, event_type: str, message: str) -> None:
        if self.event_callback is not None:
            self.event_callback(stage, event_type, message)

    @staticmethod
    def _detect_output_language(topic: str) -> str:
        return "zh" if any("\u4e00" <= char <= "\u9fff" for char in topic) else "en"
