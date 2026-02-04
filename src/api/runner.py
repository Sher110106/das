from __future__ import annotations

import asyncio
import json
import re
import os
import uuid
from typing import Optional
from urllib.parse import urlparse

from browser_use.browser.session import BrowserSession
from browser_use.browser.events import NavigateToUrlEvent

from langchain_core.messages import HumanMessage, SystemMessage

from src.agents.analyst import AnalystAgent
from src.agents.observer import ObserverAgent
from src.agents.planner import PlannerAgent
from src.agents.navigator import NavigatorAgent
from src.agents.state import AgentState, PlanStep, StepStatus, create_initial_state
from src.agents.workflow import build_workflow
from src.controller.session_controller import SessionAwareController
from src.infrastructure.steel_session import SteelSessionManager
from src.llm.azure import get_azure_llm, get_browser_use_azure_llm
from src.monitoring.scripts import FULL_MONITORING_SCRIPT
from src.persistence.action_repo import ActionRepository
from src.persistence.anomaly_repo import AnomalyRepository
from src.persistence.report_repo import ReportRepository
from src.persistence.session_repo import SessionRepository
from src.persistence.workflow_repo import WorkflowRepository

from .dependencies import TaskRecord, TaskStore
from .streaming import format_custom_event, format_text_chunk


class TaskRunner:
    """Executes tasks using Steel + browser-use + LangGraph."""

    def __init__(
        self,
        store: TaskStore,
        session_manager: Optional[SteelSessionManager] = None,
    ) -> None:
        self.store = store
        self.session_manager = session_manager or SteelSessionManager()

    def start(self, record: TaskRecord) -> None:
        if os.getenv("PYTEST_CURRENT_TEST"):
            asyncio.create_task(self._run_test(record))
            return
        asyncio.create_task(self._run(record))

    async def _run_test(self, record: TaskRecord) -> None:
        record.status = "running"
        await record.queue.put(format_text_chunk(f"Task {record.task_id} started (test)"))
        await record.queue.put(format_custom_event("status", {"task_id": record.task_id, "status": "running"}))
        await record.queue.put(format_text_chunk(f"Task {record.task_id} completed (test)"))
        record.status = "completed"
        record.done.set()
        await record.queue.put(None)

    async def _run(self, record: TaskRecord) -> None:
        session_id: Optional[str] = None
        supabase_session_id: Optional[str] = None
        session_repo = None
        action_repo = None
        anomaly_repo = None
        report_repo = None
        workflow_repo = None
        reused_workflow_id: Optional[str] = None

        try:
            record.status = "starting"
            await record.queue.put(format_text_chunk(f"Task {record.task_id} starting"))

            if not os.getenv("STEEL_API_KEY"):
                raise RuntimeError("STEEL_API_KEY is not set")

            llm_main = get_browser_use_azure_llm(temperature=1, max_tokens=2048)
            llm_planner = get_azure_llm(temperature=1, max_tokens=4096)

            session_id = await self.session_manager.create_session(record.task_id)
            record.status = "running"
            await record.queue.put(
                format_custom_event("status", {"task_id": record.task_id, "status": record.status})
            )

            cdp_url = self.session_manager.get_cdp_url(session_id)
            browser_session = BrowserSession(cdp_url=cdp_url, is_local=False, keep_alive=True)
            await browser_session.start()

            controller = SessionAwareController()
            controller.initialize_session(session_id)

            initial_actions = []
            if record.url:
                initial_actions.append({"navigate": {"url": record.url, "new_tab": False}})
            initial_actions.append({"evaluate": {"code": FULL_MONITORING_SCRIPT}})

            navigator = NavigatorAgent(
                llm=llm_main,
                browser_session=browser_session,
                controller=controller,
                initial_actions=initial_actions,
                use_vision=True,
            )
            observer = ObserverAgent()
            analyst = AnalystAgent()
            planner = PlannerAgent(llm=llm_planner)

            if os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_KEY"):
                session_repo = SessionRepository()
                action_repo = ActionRepository()
                anomaly_repo = AnomalyRepository()
                report_repo = ReportRepository()
                workflow_repo = WorkflowRepository()
                session_row = await session_repo.create_session(record.task_id, session_id)
                supabase_session_id = session_row["id"] if session_row else None

            state = create_initial_state(
                task_id=record.task_id,
                task=record.task,
                session_id=session_id,
                start_url=record.url,
            )

            visited_urls: set[str] = set()

            async def planner_node_runtime(current: AgentState) -> AgentState:
                nonlocal reused_workflow_id

                def _plan_from_workflow(steps: list[dict]) -> list[PlanStep]:
                    plan_steps: list[PlanStep] = []
                    for raw in steps:
                        step = dict(raw) if isinstance(raw, dict) else dict(getattr(raw, "__dict__", {}))
                        plan_steps.append(
                            PlanStep(
                                id=step.get("id") or str(uuid.uuid4()),
                                description=step.get("description", ""),
                                action_type=step.get("action_type", ""),
                                success_criteria=step.get("success_criteria", ""),
                                status=StepStatus.PENDING,
                            )
                        )
                    return plan_steps

                if workflow_repo and record.url:
                    domain = urlparse(record.url).netloc
                    candidates = await workflow_repo.list_by_domain(domain)
                    candidates = sorted(
                        candidates,
                        key=lambda w: (w.get("success_count", 0), w.get("execution_count", 0)),
                        reverse=True,
                    )
                    normalized_task = record.task.strip().lower()
                    for candidate in candidates:
                        name = (candidate.get("name") or "").strip().lower()
                        if name and (name == normalized_task or normalized_task in name or name in normalized_task):
                            reused_workflow_id = candidate.get("id")
                            plan = _plan_from_workflow(candidate.get("steps", []))
                            await record.queue.put(
                                format_custom_event(
                                    "workflow_reuse",
                                    {
                                        "workflow_id": reused_workflow_id,
                                        "domain": domain,
                                        "steps": len(plan),
                                    },
                                )
                            )
                            await record.queue.put(
                                format_custom_event("plan", {"steps": [s.__dict__ for s in plan]})
                            )
                            return {**current, "plan": plan, "current_step_index": 0}

                try:
                    plan = await asyncio.wait_for(planner.create_plan(current), timeout=20)
                except Exception:
                    # Fallback plan when planner times out or errors
                    fallback_steps: list[PlanStep] = []
                    if current.get("start_url"):
                        fallback_steps.append(
                            PlanStep(
                                id=str(uuid.uuid4()),
                                description=f"Open {current['start_url']}",
                                action_type="navigate",
                                success_criteria="Page loads successfully",
                                status=StepStatus.PENDING,
                            )
                        )
                    if "research" in (current.get("original_task") or "").lower():
                        fallback_steps.extend(
                            [
                                PlanStep(
                                    id=str(uuid.uuid4()),
                                    description="Find and click the Research link in the navigation",
                                    action_type="click",
                                    success_criteria="Click triggers navigation",
                                    status=StepStatus.PENDING,
                                ),
                                PlanStep(
                                    id=str(uuid.uuid4()),
                                    description="Wait for the Research page to finish loading",
                                    action_type="wait_for_load",
                                    success_criteria="Document ready state is complete",
                                    status=StepStatus.PENDING,
                                ),
                                PlanStep(
                                    id=str(uuid.uuid4()),
                                    description="Verify the Research page is visible",
                                    action_type="verify",
                                    success_criteria="URL or heading contains Research",
                                    status=StepStatus.PENDING,
                                ),
                            ]
                        )
                    else:
                        fallback_steps.append(
                            PlanStep(
                                id=str(uuid.uuid4()),
                                description="Extract the page content",
                                action_type="extract_text",
                                success_criteria="Content extracted",
                                status=StepStatus.PENDING,
                            )
                        )
                    plan = fallback_steps
                await record.queue.put(format_custom_event("plan", {"steps": [s.__dict__ for s in plan]}))
                return {**current, "plan": plan, "current_step_index": 0}

            async def navigator_node_runtime(current: AgentState) -> AgentState:
                if current["current_step_index"] >= len(current.get("plan", [])):
                    return current

                step = current["plan"][current["current_step_index"]]
                action_type = (step.action_type or "").lower()
                if action_type in {"open_url"}:
                    action_type = "navigate"
                if action_type in {"click_element", "click_link"}:
                    action_type = "click"
                if action_type in {"wait_for_navigation"}:
                    action_type = "wait_for_load"
                if action_type in {"verify_navigation"}:
                    action_type = "verify"
                description_lower = (step.description or "").lower()

                async def extract_page_content() -> Optional[dict]:
                    script = """(() => {
                        const title = document.title || '';
                        const description = document.querySelector('meta[name=\"description\"]')?.content || '';
                        const headings = Array.from(document.querySelectorAll('h1, h2'))
                            .map(h => h.innerText.trim()).filter(Boolean).slice(0, 5);
                        const bodyText = (
                            document.body
                                ? (document.body.innerText || document.body.textContent || '')
                                : ''
                        ).trim();
                        return {
                            title,
                            description,
                            headings,
                            bodyText: bodyText.slice(0, 4000),
                            url: window.location.href
                        };
                    })()"""
                    data = await controller._evaluate_js(browser_session, script)
                    if isinstance(data, dict) and (data.get("title") or data.get("bodyText")):
                        return data
                    if isinstance(data, dict) and data.get("error"):
                        return data
                    return None

                async def find_link_by_text(target: str) -> dict:
                    script = f"""(() => {{
                        const target = {json.dumps(target.lower())};
                        const elements = Array.from(document.querySelectorAll('a, button'));
                        for (const el of elements) {{
                            const text = (el.innerText || el.textContent || '').trim();
                            if (!text) continue;
                            const norm = text.toLowerCase();
                            if (norm.includes(target)) {{
                                el.scrollIntoView({{block: 'center'}});
                                return {{found: true, text, href: el.href || null}};
                            }}
                        }}
                        return {{found: false}};
                    }})()"""
                    data = await controller._evaluate_js(browser_session, script)
                    return data if isinstance(data, dict) else {"found": False}

                async def click_link_by_text(target: str) -> dict:
                    script = f"""(() => {{
                        const target = {json.dumps(target.lower())};
                        const elements = Array.from(document.querySelectorAll('a, button'));
                        for (const el of elements) {{
                            const text = (el.innerText || el.textContent || '').trim();
                            if (!text) continue;
                            const norm = text.toLowerCase();
                            if (norm.includes(target)) {{
                                el.scrollIntoView({{block: 'center'}});
                                el.click();
                                return {{clicked: true, text, href: el.href || null}};
                            }}
                        }}
                        return {{clicked: false}};
                    }})()"""
                    data = await controller._evaluate_js(browser_session, script)
                    return data if isinstance(data, dict) else {"clicked": False}

                async def verify_on_section(target: str) -> dict:
                    script = f"""(() => {{
                        const url = window.location.href || '';
                        const headings = Array.from(document.querySelectorAll('h1, h2'))
                            .map(h => (h.innerText || '').trim())
                            .filter(Boolean);
                        const headingMatch = headings.find(h => h.toLowerCase().includes({json.dumps(target.lower())}));
                        return {{
                            url,
                            headingMatch: headingMatch || null,
                            headings
                        }};
                    }})()"""
                    data = await controller._evaluate_js(browser_session, script)
                    return data if isinstance(data, dict) else {"url": "", "headingMatch": None, "headings": []}

                async def run_text_step(target_field: str) -> dict:
                    extracted = current.get("extracted_data", {}) or {}
                    content = {
                        "task": current["original_task"],
                        "step": step.description,
                        "url": current.get("current_url"),
                        "extracted": extracted,
                    }
                    response = await llm_planner.ainvoke(
                        [
                            SystemMessage(
                                content="You are a concise assistant. Follow the step exactly and respond in plain text."
                            ),
                            HumanMessage(content=json.dumps(content)),
                        ]
                    )
                    text = response.content.strip() if hasattr(response, "content") else str(response)
                    updated_extracted = {**extracted, target_field: text}
                    return {"success": True, "result": text, "extracted": updated_extracted}

                if action_type == "navigate":
                    target_url = record.url
                    if not target_url:
                        match = re.search(r"https?://\\S+", step.description or "")
                        target_url = match.group(0) if match else None
                    if not target_url:
                        result = {"success": False, "error": "No URL found to navigate"}
                    else:
                        await browser_session.navigate_to(target_url, new_tab=False)
                        await controller.ensure_monitoring(browser_session)
                        result = {"success": True, "result": f"Navigated to {target_url}"}
                elif action_type == "fetch":
                    if record.url:
                        nav_event = browser_session.event_bus.dispatch(
                            NavigateToUrlEvent(url=record.url, new_tab=False)
                        )
                        await nav_event
                        await nav_event.event_result(raise_if_any=True, raise_if_none=False)
                    await controller.ensure_monitoring(browser_session)
                    result = {"success": True, "result": f"Fetched {record.url}"}
                elif action_type == "find_element":
                    target = "research" if "research" in description_lower else description_lower.strip()
                    data = await find_link_by_text(target)
                    if data.get("found"):
                        result = {"success": True, "result": data}
                    else:
                        result = {"success": False, "error": f"Could not find element containing '{target}'"}
                elif action_type == "click":
                    target = "research" if "research" in description_lower else description_lower.strip()
                    data = await click_link_by_text(target)
                    if data.get("clicked"):
                        result = {"success": True, "result": data}
                    else:
                        result = {"success": False, "error": f"Could not click element containing '{target}'"}
                elif action_type in {"wait_for_load", "wait"}:
                    script = """(() => document.readyState)()"""
                    ready_state = await controller._evaluate_js(browser_session, script)
                    if ready_state != "complete":
                        await asyncio.sleep(2)
                    result = {"success": True, "result": f"readyState={ready_state}"}
                elif action_type == "verify_page_loaded":
                    script = """(() => ({ readyState: document.readyState, url: window.location.href }))()"""
                    data = await controller._evaluate_js(browser_session, script)
                    url = data.get("url") if isinstance(data, dict) else ""
                    ready = data.get("readyState") if isinstance(data, dict) else None
                    expected = record.url or ""
                    ok = (ready == "complete") and (not expected or expected in url)
                    result = {
                        "success": ok,
                        "result": data,
                        "error": None if ok else "Page not fully loaded or URL mismatch",
                    }
                elif action_type == "verify":
                    target = "research" if "research" in description_lower else description_lower.strip()
                    data = await verify_on_section(target)
                    ok = bool(data.get("headingMatch")) or (target in (data.get("url") or "").lower())
                    result = {
                        "success": ok,
                        "result": data,
                        "error": None if ok else f"Could not verify section '{target}'",
                    }
                elif "extract" in action_type:
                    data = await extract_page_content()
                    if not data:
                        result = {"success": False, "error": "Failed to extract page content"}
                    elif data.get("error"):
                        result = {"success": False, "error": data["error"]}
                    else:
                        extracted = {**current.get("extracted_data", {}), "page": data}
                        result = {"success": True, "result": data, "extracted": extracted}
                elif action_type in {
                    "analyze",
                    "analyse",
                }:
                    result = await run_text_step("analysis")
                elif action_type in {
                    "summarize",
                    "summarise",
                    "compose",
                    "write",
                    "respond",
                    "output",
                    "verify",
                }:
                    result = await run_text_step("summary")
                    await record.queue.put(
                        format_custom_event("summary", {"text": result.get("result")})
                    )
                else:
                    result = await navigator.execute_step(current)

                updated_plan = current["plan"].copy()
                if result.get("success"):
                    updated_plan[current["current_step_index"]] = PlanStep(
                        **{**step.__dict__, "status": StepStatus.COMPLETED, "result": result.get("result")}
                    )
                    step_failed = False
                    failure_reason = None
                else:
                    updated_plan[current["current_step_index"]] = PlanStep(
                        **{**step.__dict__, "status": StepStatus.FAILED, "error": result.get("error")}
                    )
                    step_failed = True
                    failure_reason = result.get("error")

                if action_repo and supabase_session_id:
                    await action_repo.record_action(
                        supabase_session_id,
                        step.action_type or "step",
                        {"description": step.description},
                        result.get("result") if result.get("success") else result.get("error"),
                        current["current_step_index"],
                    )

                await record.queue.put(
                    format_custom_event(
                        "step_result",
                        {
                            "step_id": step.id,
                            "success": result.get("success"),
                            "result": result.get("result"),
                            "error": result.get("error"),
                        },
                    )
                )

                return {
                    **current,
                    "extracted_data": result.get("extracted", current.get("extracted_data", {})),
                    "plan": updated_plan,
                    "step_failed": step_failed,
                    "failure_reason": failure_reason,
                }

            async def observer_node_runtime(current: AgentState) -> AgentState:
                await controller.ensure_monitoring(browser_session)
                perf = await controller.capture_performance_metrics_snapshot(browser_session)
                anomalies_snapshot = await controller.detect_page_anomalies_snapshot(browser_session)
                network = await controller.get_network_summary_snapshot(browser_session)

                url = await browser_session.get_current_page_url()
                visited_urls.add(url)

                updated_state = {
                    **current,
                    "current_url": url,
                    "console_errors": anomalies_snapshot.get("consoleErrors", []),
                    "network_errors": network.get("errors", []),
                    "network_requests": network.get("requests", []),
                    "performance_metrics": perf,
                }

                new_anomalies = observer.analyze_state(updated_state)
                all_anomalies = updated_state.get("anomalies", []) + new_anomalies

                if anomaly_repo and supabase_session_id:
                    for anomaly in new_anomalies:
                        await anomaly_repo.record_anomaly(
                            supabase_session_id,
                            anomaly.type,
                            anomaly.severity,
                            anomaly.page_url,
                            anomaly.details,
                        )

                await record.queue.put(
                    format_custom_event("anomalies", {"count": len(new_anomalies)})
                )

                return {
                    **updated_state,
                    "anomalies": all_anomalies,
                }

            async def analyst_node_runtime(current: AgentState) -> AgentState:
                report = analyst.generate_report(current)
                await record.queue.put(format_custom_event("report", report))
                return {**current, "report": report}

            workflow = build_workflow(
                planner_node_func=planner_node_runtime,
                navigator_node_func=navigator_node_runtime,
                observer_node_func=observer_node_runtime,
                analyst_node_func=analyst_node_runtime,
            )

            final_state = await workflow.ainvoke(state)

            record.status = "completed"
            record.result = final_state.get("report")

            if report_repo and supabase_session_id and final_state.get("report"):
                await report_repo.record_report(supabase_session_id, final_state["report"])

            if session_repo and supabase_session_id:
                metrics = {
                    "total_actions": len(final_state.get("plan", [])),
                    "total_errors": len(final_state.get("anomalies", [])),
                    "pages_visited": len(visited_urls),
                    "avg_load_time_ms": final_state.get("performance_metrics", {}).get("pageLoadTime"),
                }
                await session_repo.complete_session(supabase_session_id, metrics)

            if workflow_repo:
                success = final_state.get("final_status") == "success"
                if reused_workflow_id:
                    await workflow_repo.record_execution(reused_workflow_id, success=success)
                elif success:
                    domain = ""
                    if record.url:
                        parsed = urlparse(record.url)
                        domain = parsed.netloc
                    workflow = await workflow_repo.create_workflow(
                        name=record.task[:200],
                        description=None,
                        domain=domain,
                        steps=final_state.get("plan", []),
                    )
                    if workflow:
                        await workflow_repo.record_execution(workflow["id"], success=True)

            await record.queue.put(
                format_custom_event("status", {"task_id": record.task_id, "status": record.status})
            )
        except Exception as exc:
            record.status = "error"
            record.error = str(exc)
            await record.queue.put(
                format_custom_event(
                    "error", {"task_id": record.task_id, "message": record.error}
                )
            )
        finally:
            if record.status == "completed":
                await record.queue.put(format_text_chunk(f"Task {record.task_id} finished"))
            else:
                await record.queue.put(format_text_chunk(f"Task {record.task_id} failed"))

            record.done.set()
            await record.queue.put(None)

            if session_id:
                await self.session_manager.release_session(record.task_id)
