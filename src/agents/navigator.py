from browser_use import Agent
from browser_use.browser.session import BrowserSession
from browser_use.controller import Controller
import asyncio

from .state import AgentState, PlanStep, StepStatus


class NavigatorAgent:
    """
    Tactical execution agent.
    Executes browser actions based on plan steps.
    """

    def __init__(
        self,
        llm,
        browser_session: BrowserSession,
        controller: Controller,
        initial_actions: list[dict] | None = None,
        use_vision: bool = True,
    ):
        self.llm = llm
        self.browser_session = browser_session
        self.controller = controller
        self.initial_actions = initial_actions or []
        self.use_vision = use_vision
        self._initial_actions_used = False

    async def execute_step(self, state: AgentState) -> dict:
        """Execute current plan step."""
        if state["current_step_index"] >= len(state["plan"]):
            return {"success": True, "message": "All steps completed"}

        step = state["plan"][state["current_step_index"]]

        try:
            initial_actions = None
            if not self._initial_actions_used and self.initial_actions:
                initial_actions = self.initial_actions
                self._initial_actions_used = True

            agent = Agent(
                task=step.description,
                llm=self.llm,
                browser_session=self.browser_session,
                controller=self.controller,
                initial_actions=initial_actions,
                use_vision=self.use_vision,
                directly_open_url=False,
            )

            result = await agent.run(max_steps=5)

            return {
                "success": True,
                "result": str(result),
                "step_id": step.id,
            }
        except asyncio.TimeoutError:
            return {
                "success": False,
                "error": "Step timed out",
                "step_id": step.id,
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "step_id": step.id,
            }


async def navigator_node(state: AgentState) -> AgentState:
    """LangGraph node for navigation."""
    current_step = state["plan"][state["current_step_index"]]

    updated_plan = state["plan"].copy()
    updated_plan[state["current_step_index"]] = PlanStep(
        **{**current_step.__dict__, "status": StepStatus.IN_PROGRESS}
    )

    return {
        **state,
        "plan": updated_plan,
        "step_failed": False,
        "failure_reason": None,
    }
