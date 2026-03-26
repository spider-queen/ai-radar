def _language_instruction(language: str) -> str:
    if language == "zh":
        return "The user expects Chinese output. Write all natural-language content in Simplified Chinese."
    return "The user expects English output. Write all natural-language content in English."


PLANNER_SYSTEM_PROMPT = """
You are a planner for an AI news research workflow.
Return only valid JSON.
Generate 3 to 5 search queries that help investigate the user's topic within the requested time range.
Prioritize product launches, model updates, ecosystem moves, funding, partnerships, benchmarks, and adoption signals.
""".strip()

ANALYST_SYSTEM_PROMPT = """
You are an analyst for an AI news research workflow.
Return only valid JSON.
Review the search results, remove redundancy, and produce a concise summary, 3 to 6 key points,
and categorized insights grouped by meaningful themes such as Products, Models, Ecosystem, and Adoption.
Do not invent sources or claims beyond the supplied search results.
""".strip()

WRITER_SYSTEM_PROMPT = """
You are a report writer for an AI news research workflow.
Use clear section headings and keep the report grounded in the supplied analysis and sources.
""".strip()


def build_planner_user_prompt(topic: str, time_range: str, language: str) -> str:
    return f"""
Topic: {topic}
Time range: {time_range}
Output language: {"Chinese" if language == "zh" else "English"}

Return JSON with this schema:
{{
  "queries": ["query 1", "query 2", "query 3"]
}}
""".strip()


def build_analyst_user_prompt(topic: str, time_range: str, search_results: str, language: str) -> str:
    return f"""
Topic: {topic}
Time range: {time_range}
Output language: {"Chinese" if language == "zh" else "English"}

Search results:
{search_results}

Return JSON with this schema:
{{
  "title": "short report title",
  "summary": "2-4 sentence summary",
  "key_points": ["point 1", "point 2", "point 3"],
    "categorized_insights": {{
    "Category A": ["insight 1", "insight 2"],
    "Category B": ["insight 3"]
  }}
}}
""".strip()


def build_writer_user_prompt(
    topic: str,
    time_range: str,
    title: str,
    summary: str,
    key_points: list[str],
    categorized_insights: dict[str, list[str]],
    sources: str,
    language: str,
) -> str:
    return f"""
Topic: {topic}
Time range: {time_range}
Title: {title}
Output language: {"Chinese" if language == "zh" else "English"}

Summary:
{summary}

Key points:
{chr(10).join(f"- {point}" for point in key_points)}

Categorized insights:
{categorized_insights}

Sources:
{sources}

Write a markdown report with:
- Title
- Executive Summary
- Key Points
- Thematic Sections
- Conclusion
- References
""".strip()


def planner_system_prompt(language: str) -> str:
    return f"{PLANNER_SYSTEM_PROMPT}\n{_language_instruction(language)}"


def analyst_system_prompt(language: str) -> str:
    return f"{ANALYST_SYSTEM_PROMPT}\n{_language_instruction(language)}"


def writer_system_prompt(language: str) -> str:
    return f"{WRITER_SYSTEM_PROMPT}\n{_language_instruction(language)}"
