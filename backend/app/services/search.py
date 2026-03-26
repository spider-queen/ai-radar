from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Dict, List
from urllib.parse import urlparse

import requests
from pydantic import BaseModel, Field

from ..core.config import Settings
from ..core.exceptions import ConfigurationError, UpstreamServiceError

logger = logging.getLogger(__name__)


class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str
    published_at: str | None = None
    source: str = Field(default="unknown")


class BaseSearchProvider(ABC):
    @abstractmethod
    def search(self, query: str, time_range: str) -> List[SearchResult]:
        raise NotImplementedError


class MockSearchProvider(BaseSearchProvider):
    """Deterministic mock search provider for local MVP runs."""

    def __init__(self) -> None:
        self._article_bank: Dict[str, List[SearchResult]] = {
            "agent": [
                SearchResult(
                    title="AI Agent frameworks accelerate enterprise prototyping",
                    url="https://example.com/ai-agent-frameworks",
                    snippet=(
                        "Teams are evaluating agent orchestration frameworks, workflow memory, "
                        "and tool calling for internal copilots."
                    ),
                    published_at="2026-03-24",
                    source="Example News",
                ),
                SearchResult(
                    title="Open-source agent stacks focus on observability and evals",
                    url="https://example.com/agent-observability",
                    snippet=(
                        "Recent releases highlight tracing, guardrails, and benchmark suites "
                        "as must-have capabilities for agent builders."
                    ),
                    published_at="2026-03-23",
                    source="Example News",
                ),
            ],
            "openai": [
                SearchResult(
                    title="OpenAI expands developer tooling for production workflows",
                    url="https://example.com/openai-developer-workflows",
                    snippet=(
                        "The latest platform updates emphasize structured outputs, "
                        "better tool orchestration, and deployment ergonomics."
                    ),
                    published_at="2026-03-25",
                    source="Example News",
                ),
                SearchResult(
                    title="Model ecosystem competition pushes faster iteration cycles",
                    url="https://example.com/model-ecosystem-competition",
                    snippet=(
                        "Vendors are shipping smaller, cheaper, and more controllable models "
                        "to win production AI workloads."
                    ),
                    published_at="2026-03-22",
                    source="Example News",
                ),
            ],
            "default": [
                SearchResult(
                    title="AI product teams emphasize cost control and workflow ROI",
                    url="https://example.com/ai-roi-cost-control",
                    snippet=(
                        "AI adoption stories increasingly focus on measurable workflow gains, "
                        "governance, and operational discipline."
                    ),
                    published_at="2026-03-21",
                    source="Example News",
                ),
                SearchResult(
                    title="Foundation model tooling matures toward repeatable delivery",
                    url="https://example.com/fm-tooling-delivery",
                    snippet=(
                        "Observability, prompt versioning, and evaluation pipelines are "
                        "becoming standard pieces of applied AI stacks."
                    ),
                    published_at="2026-03-20",
                    source="Example News",
                ),
            ],
        }

    def search(self, query: str, time_range: str) -> List[SearchResult]:
        del time_range
        lowered = query.lower()
        if "agent" in lowered:
            return self._article_bank["agent"]
        if "openai" in lowered:
            return self._article_bank["openai"]
        return self._article_bank["default"]


class RealSearchProvider(BaseSearchProvider):
    """Serper-backed web search provider with normalized results."""

    def __init__(self, settings: Settings) -> None:
        self.api_key = settings.serper_api_key
        self.api_url = settings.serper_api_url
        self.timeout = settings.request_timeout_seconds

    def search(self, query: str, time_range: str) -> List[SearchResult]:
        headers = {
            "X-API-KEY": self.api_key or "",
            "Content-Type": "application/json",
        }
        payload = {
            "q": query,
            "gl": "us",
            "hl": "en",
            "tbs": self._time_filter(time_range),
            "num": 10,
        }
        response = requests.post(
            self.api_url,
            headers=headers,
            json=payload,
            timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()
        organic_results = data.get("organic", [])
        normalized: List[SearchResult] = []
        for item in organic_results:
            url = item.get("link")
            if not url:
                continue
            source_name = item.get("source") or urlparse(url).netloc
            normalized.append(
                SearchResult(
                    title=item.get("title") or "Untitled result",
                    url=url,
                    snippet=item.get("snippet") or "",
                    published_at=item.get("date"),
                    source=source_name,
                )
            )
        return normalized

    @staticmethod
    def _time_filter(time_range: str) -> str:
        mapping = {
            "24h": "qdr:d",
            "7d": "qdr:w",
            "30d": "qdr:m",
        }
        return mapping.get(time_range, "qdr:w")


class SearchService:
    def __init__(
        self,
        provider: BaseSearchProvider,
        *,
        fallback_provider: BaseSearchProvider | None = None,
    ) -> None:
        self.provider = provider
        self.fallback_provider = fallback_provider

    def search_queries(self, queries: List[str], time_range: str) -> List[SearchResult]:
        merged: List[SearchResult] = []
        for query in queries:
            try:
                merged.extend(self.provider.search(query=query, time_range=time_range))
            except Exception as exc:
                logger.warning("Search provider failed for query '%s': %s", query, exc)
                if self.fallback_provider is None:
                    raise UpstreamServiceError(
                        "Search request failed and no fallback provider is available.",
                        details={"query": query},
                    ) from exc
                logger.warning("Falling back to MockSearchProvider for query '%s'", query)
                merged.extend(self.fallback_provider.search(query=query, time_range=time_range))
        return self._dedupe_by_url(merged)

    @staticmethod
    def _dedupe_by_url(results: List[SearchResult]) -> List[SearchResult]:
        deduped: Dict[str, SearchResult] = {}
        for result in results:
            deduped[result.url] = result
        return list(deduped.values())


def get_search_service(settings: Settings) -> SearchService:
    if settings.search_provider == "mock":
        logger.info("Using MockSearchProvider")
        return SearchService(MockSearchProvider())

    if settings.search_provider == "real":
        if not settings.serper_api_key:
            logger.warning("SERPER_API_KEY missing; falling back to MockSearchProvider")
            if settings.search_fallback_to_mock:
                return SearchService(MockSearchProvider())
            raise ConfigurationError("SERPER_API_KEY is required when SEARCH_PROVIDER=real.")

        provider = RealSearchProvider(settings)
        logger.info("Using RealSearchProvider")
        fallback_provider = MockSearchProvider() if settings.search_fallback_to_mock else None
        return SearchService(provider, fallback_provider=fallback_provider)

    raise ConfigurationError(f"Unsupported SEARCH_PROVIDER='{settings.search_provider}'.")
