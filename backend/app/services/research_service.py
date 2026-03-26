from ..agents.workflow import ResearchWorkflow
from ..schemas.research import ResearchRequest, ResearchResponse
from ..services.llm import BaseLLMService
from ..services.search import SearchService


class ResearchService:
    def __init__(self, search_service: SearchService, llm_service: BaseLLMService) -> None:
        self.search_service = search_service
        self.llm_service = llm_service

    def run(self, payload: ResearchRequest) -> ResearchResponse:
        return self.run_for_task(topic=payload.topic, time_range=payload.time_range)

    def run_for_task(
        self,
        *,
        topic: str,
        time_range: str,
        progress_callback=None,
        event_callback=None,
    ) -> ResearchResponse:
        workflow = ResearchWorkflow(
            search_service=self.search_service,
            llm_service=self.llm_service,
            progress_callback=progress_callback,
            event_callback=event_callback,
        )
        return workflow.run(topic=topic, time_range=time_range)
