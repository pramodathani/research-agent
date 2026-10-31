"""The message a Research Analyst receives when the user decides a gate card: the gate passed, or the stage needs rework.

A gate card is a plan card whose content names a project stage under "gate". Its decision is recorded like a plan's, but the Research Analyst is told about its project's stage rather than about a plan.

Typical usage example:

  text = GateResponse(request, 'approve', '', next_stage).message()
"""

from research_agent.requests import plan_response as plan_response_module
from research_agent.requests import user_request as user_request_module
from research_agent.research_analysts import project_stages


class GateResponse:
    """The Research Analyst's message after a gate decision."""

    def __init__(
        self,
        request: user_request_module.UserRequest,
        decision: str,
        feedback: str,
        next_stage: project_stages.ProjectStage | None,
    ):
        """Creates the response.

        Args:
            request (user_request_module.UserRequest): The gate card.
            decision (str): "approve" or "revise".
            feedback (str): What the user wants changed, or a note with an approval.
            next_stage (project_stages.ProjectStage | None): The stage the project moved to on approval, or None when it did not move, because the decision was a revision or the user had already moved the project.
        """
        self._request = request
        self._decision = decision
        self._feedback = feedback.strip()
        self._next_stage = next_stage

    def message(self) -> str:
        """The message the Research Analyst receives.

        Returns:
            str: What was decided and what to do next.
        """
        title = self._request.title()
        request_id = self._request.request_id
        if self._decision == plan_response_module.REVISE:
            return f'The user did not pass the {title} (request {request_id}) and wants changes:\n{self._feedback}\nRework this stage, then call complete_stage again.'
        if self._next_stage is None:
            text = f'The user approved the {title} (request {request_id}), but the project had already been moved to another stage, so it stays where your stage section says.'
        else:
            text = f'The user approved the {title} (request {request_id}). The project is now in {self._next_stage.title}.\nWhat to do in this stage: {self._next_stage.instructions}'
        if self._feedback:
            text = f'{text}\nThey added: {self._feedback}'
        return text
