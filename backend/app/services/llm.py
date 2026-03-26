from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from typing import Type, TypeVar

from openai import OpenAI
from pydantic import BaseModel, ValidationError

from ..core.config import Settings
from ..core.exceptions import ConfigurationError, UpstreamServiceError

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


def _extract_json_block(raw_text: str) -> str:
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 3:
            text = "\n".join(lines[1:-1]).strip()
    return text


def _extract_prompt_value(prompt: str, key: str) -> str:
    marker = f"{key}: "
    if marker not in prompt:
        return ""
    return prompt.split(marker, maxsplit=1)[-1].splitlines()[0].strip()


class BaseLLMService(ABC):
    @abstractmethod
    def generate_json(self, *, system_prompt: str, user_prompt: str, schema: Type[T]) -> T:
        raise NotImplementedError

    @abstractmethod
    def generate_markdown(self, *, system_prompt: str, user_prompt: str) -> str:
        raise NotImplementedError


class MockLLMService(BaseLLMService):
    def generate_json(self, *, system_prompt: str, user_prompt: str, schema: Type[T]) -> T:
        del system_prompt
        topic = _extract_prompt_value(user_prompt, "Topic")
        language = "zh" if _extract_prompt_value(user_prompt, "Output language").lower() == "chinese" else "en"

        if schema.__name__ == "PlannerOutput":
            if language == "zh":
                payload = {
                    "queries": [
                        topic,
                        f"{topic} 产品发布",
                        f"{topic} 模型更新",
                        f"{topic} 生态动向",
                    ]
                }
            else:
                payload = {
                    "queries": [
                        topic,
                        f"{topic} product launches",
                        f"{topic} model updates",
                        f"{topic} ecosystem signals",
                    ]
                }
        else:
            if language == "zh":
                payload = {
                    "title": f"{topic} 研究简报",
                    "summary": f"这是一份围绕“{topic}”生成的首轮中文调研摘要。",
                    "key_points": [
                        "产品发布与模型更新仍然是最主要的热点驱动力。",
                        "团队对成本、可观测性和工作流可靠性依旧高度关注。",
                        "开发者工具能力正在成为生态竞争中的关键因素。",
                    ],
                    "categorized_insights": {
                        "产品": ["团队正在更快地将 AI 能力包装成可感知的产品形态。"],
                        "工程化": ["可观测性与评测仍然是落地阶段的核心主题。"],
                    },
                }
            else:
                payload = {
                    "title": f"{topic} Research Brief",
                    "summary": f"This mock analysis provides a first-pass summary for {topic}.",
                    "key_points": [
                        "Product launches and model updates remain the strongest news drivers.",
                        "Teams continue to care about cost, observability, and workflow reliability.",
                        "Developer tooling is becoming a decision factor across the ecosystem.",
                    ],
                    "categorized_insights": {
                        "Products": ["Teams are shipping new AI product surfaces quickly."],
                        "Engineering": ["Observability and evals are still central themes."],
                    },
                }

        return schema.model_validate(payload)

    def generate_markdown(self, *, system_prompt: str, user_prompt: str) -> str:
        del system_prompt
        title = _extract_prompt_value(user_prompt, "Title") or "AI Research Brief"
        language = "zh" if _extract_prompt_value(user_prompt, "Output language").lower() == "chinese" else "en"
        if language == "zh":
            return (
                f"# {title}\n\n"
                "## 执行摘要\n"
                "这是一份用于本地开发与界面验证的中文 mock 报告。\n\n"
                "## 关键要点\n"
                "- 产品发布与模型更新仍然是当前最显著的热点信号。\n"
                "- 工程化能力正在持续影响 AI 应用的落地节奏。\n"
                "- 生态竞争越来越体现在工具链、评测与工作流能力上。\n\n"
                "## 主题分析\n"
                "### 产品动向\n"
                "团队正在把 AI 能力包装成更明确、更可用的产品体验。\n\n"
                "### 工程化落地\n"
                "可观测性、评测与可靠性依旧是生产环境中的重点。\n\n"
                "## 结论\n"
                "当前话题已经具备足够的信息密度，可以支持形成一版可读的 AI 热点调研报告。\n\n"
                "## 参考来源\n"
                f"{user_prompt}\n"
            )
        return (
            f"# {title}\n\n"
            "## Executive Summary\n"
            "This is a mock markdown report generated for local development and UI validation.\n\n"
            "## Key Points\n"
            "- Product launches and model updates remain the strongest visible signals.\n"
            "- Engineering readiness continues to shape adoption narratives.\n"
            "- Ecosystem momentum is driven by tooling, benchmarks, and developer workflows.\n\n"
            "## Thematic Sections\n"
            "### Products\n"
            "Teams are packaging AI capabilities into clearer product experiences.\n\n"
            "### Engineering\n"
            "Observability, evaluation, and reliability continue to matter for production use.\n\n"
            "## Conclusion\n"
            "The current topic shows enough signal density to support a first-pass AI radar report.\n\n"
            "## References\n"
            f"{user_prompt}\n"
        )


class OpenAILLMService(BaseLLMService):
    def __init__(self, settings: Settings) -> None:
        try:
            settings.require_openai_config()
        except ValueError as exc:
            raise ConfigurationError(str(exc)) from exc

        client_kwargs = {"api_key": settings.openai_api_key}
        if settings.openai_base_url:
            client_kwargs["base_url"] = settings.openai_base_url
        self.client = OpenAI(**client_kwargs)
        self.model = settings.openai_model

    def _run(self, *, system_prompt: str, user_prompt: str) -> str:
        try:
            response = self.client.responses.create(
                model=self.model,
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
        except Exception as exc:
            logger.exception("OpenAI request failed")
            raise UpstreamServiceError(
                "LLM request failed. Please verify OPENAI credentials, model name, and network access.",
                details={"provider": "openai"},
            ) from exc

        output_text = getattr(response, "output_text", "").strip()
        if not output_text:
            raise UpstreamServiceError(
                "LLM returned an empty response.",
                details={"provider": "openai"},
            )
        return output_text

    def generate_json(self, *, system_prompt: str, user_prompt: str, schema: Type[T]) -> T:
        raw_text = self._run(system_prompt=system_prompt, user_prompt=user_prompt)
        json_text = _extract_json_block(raw_text)
        try:
            return schema.model_validate(json.loads(json_text))
        except (json.JSONDecodeError, ValidationError) as exc:
            logger.exception("Failed to parse LLM JSON output")
            raise UpstreamServiceError(
                "LLM returned an unexpected JSON structure.",
                details={"provider": "openai", "schema": schema.__name__},
            ) from exc

    def generate_markdown(self, *, system_prompt: str, user_prompt: str) -> str:
        return self._run(system_prompt=system_prompt, user_prompt=user_prompt)


def get_llm_service(settings: Settings) -> BaseLLMService:
    if settings.llm_provider == "mock":
        return MockLLMService()
    if settings.llm_provider == "openai":
        return OpenAILLMService(settings)
    raise ConfigurationError(f"Unsupported LLM_PROVIDER='{settings.llm_provider}'.")
