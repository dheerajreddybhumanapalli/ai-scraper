import logging
from pathlib import Path

from django.conf import settings
from langchain_core.messages import HumanMessage, SystemMessage

from scraper.models import Job, JobStatus
from scraper.services.browser import Browser
from scraper.services.elastic import ElasticService
from scraper.services.fetch import Fetcher
from scraper.services.llm import LLMService
from scraper.services.memory import Memory

from .context import ToolContext, clear_context, get_context, set_context
from .graph import AgentGraph
from .prompt import AGENT_SYSTEM_PROMPT, build_user_prompt
from .tools import ALL_TOOLS

logger = logging.getLogger(__name__)


class AgentService:
    def __init__(self, source, memory=None, fetcher=None, elastic=None, llm=None):
        self.source = source
        self.memory = memory or Memory()
        self.fetcher = fetcher or Fetcher(proxy_url=source.proxy_url, user_agent=source.user_agent)
        self.elastic = elastic or ElasticService(
            sink_dir=getattr(settings, "ES_FALLBACK_DIR", "") or None
        )
        self.llm = llm or LLMService()

    def _job_dir(self, job):
        path = Path(settings.JOB_ROOT) / str(job.id)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def run(self):
        steps = list(self.source.steps.filter(is_active=True).order_by("order"))
        if not steps:
            raise ValueError(f"Source {self.source.slug} has no active steps")
        results = {}
        for step in steps:
            job, _ = Job.objects.get_or_create(source=self.source, step=step)
            job.status = JobStatus.RUNNING
            job.output_dir = str(self._job_dir(job))
            job.error = ""
            job.save()
            context = ToolContext(
                job=job,
                source=self.source,
                step=step,
                memory=self.memory,
                fetcher=self.fetcher,
                browser=Browser(proxy_url=self.source.proxy_url, user_agent=self.source.user_agent),
                elastic=self.elastic,
                llm=self.llm,
                output_dir=self._job_dir(job),
            )
            set_context(context)
            try:
                if self.source.is_pipeline_mode:
                    self._run_pipeline(step)
                else:
                    self._run_agent(step)
                job.status = JobStatus.COMPLETED
                job.result = {**(job.result or {}), "summary": context.summary}
                job.save()
                results[step.name] = {"status": "completed", "summary": context.summary}
            except Exception as exc:
                logger.exception("step failed: %s", step)
                job.status = JobStatus.FAILED
                job.error = f"{type(exc).__name__}: {exc}"
                job.save()
                results[step.name] = {"status": "failed", "error": job.error}
                raise
            finally:
                if context.browser is not None:
                    try:
                        context.browser.close()
                    except Exception:  # pragma: no cover
                        pass
                clear_context()
        return results

    def _run_agent(self, step):
        context = get_context()
        columns = self.source.schema.get_columns() if self.source.schema else []
        messages = [
            SystemMessage(content=AGENT_SYSTEM_PROMPT),
            HumanMessage(
                content=build_user_prompt(
                    self.source,
                    step,
                    columns,
                    self.source.transformation,
                    context.memory.keys(context.job.id),
                )
            ),
        ]
        AgentGraph(self.llm, ALL_TOOLS).invoke(messages)

    def _run_pipeline(self, step):
        tools_by_name = {tool.name: tool for tool in ALL_TOOLS}
        for index, item in enumerate(self.source.pipeline):
            name = item.get("tool")
            if name not in tools_by_name:
                raise ValueError(f"Pipeline item {index} uses unknown tool {name!r}")
            if name == "finish_step":
                raise ValueError("finish_step is not allowed in a pipeline")
            args = item.get("args", {})
            logger.info("pipeline step %s -> %s", index, name)
            result = tools_by_name[name].invoke(args)
            if isinstance(result, str) and result.startswith("Error"):
                raise RuntimeError(f"Pipeline item {index} ({name}) failed: {result}")
        context = get_context()
        context.summary = (
            f"Pipeline completed {len(self.source.pipeline)} steps; "
            f"{context.counters.get('ingested', 0)} documents ingested"
        )
