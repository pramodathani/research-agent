# requests/gate_response.py

A gate decision is recorded exactly like a plan decision (decision and feedback), so the web page and Telegram need no new response type. Only the message to the Research Analyst differs: on approval it names the new stage and gives its instructions, so the Research Analyst can start at once; on a request for changes it says to rework the stage and call complete_stage again rather than present_plan.
