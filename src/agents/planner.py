from langchain_core.prompts import ChatPromptTemplate
import json

from .state import AgentState, PlanStep, StepStatus
from .prompts import PLANNER_SYSTEM_PROMPT
from src.llm.azure import get_azure_llm


class PlannerAgent:
    """
    Strategic planning agent.
    Decomposes high-level tasks into executable steps.
    """

    def __init__(self, llm=None):
        self.llm = llm or get_azure_llm(temperature=1, max_tokens=4096)
        self.prompt = ChatPromptTemplate.from_messages(
            [
                ("system", PLANNER_SYSTEM_PROMPT),
                (
                    "human",
                    "{task}\n\nCurrent URL: {current_url}\nPage content summary: {dom_summary}",
                ),
            ]
        )

    async def create_plan(self, state: AgentState) -> list[PlanStep]:
        """Create execution plan from task description."""
        chain = self.prompt | self.llm

        response = await chain.ainvoke(
            {
                "task": state["original_task"],
                "current_url": state["current_url"],
                "dom_summary": state["simplified_dom"][:2000],
            }
        )

        plan_data = self._parse_plan(response.content)

        steps: list[PlanStep] = []
        for i, step_data in enumerate(plan_data):
            steps.append(
                PlanStep(
                    id=f"step_{i+1}",
                    description=step_data["description"],
                    action_type=step_data["action_type"],
                    success_criteria=step_data["success_criteria"],
                    status=StepStatus.PENDING,
                )
            )

        return steps

    def _parse_plan(self, content: str) -> list[dict]:
        """Parse LLM response into plan steps."""
        try:
            start = content.find("[")
            end = content.rfind("]") + 1
            if start >= 0 and end > start:
                return json.loads(content[start:end])
        except json.JSONDecodeError:
            pass

        steps = []
        lines = content.split("\n")
        current_step = None

        for line in lines:
            line = line.strip()
            if line and line[0].isdigit():
                if current_step:
                    steps.append(current_step)
                current_step = {
                    "description": line.lstrip("0123456789. "),
                    "action_type": "unknown",
                    "success_criteria": "Step completed",
                }

        if current_step:
            steps.append(current_step)

        return steps


async def planner_node(state: AgentState) -> AgentState:
    """LangGraph node for planning."""
    planner = PlannerAgent()
    plan = await planner.create_plan(state)

    return {
        **state,
        "plan": plan,
        "current_step_index": 0,
    }
