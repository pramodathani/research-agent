# Tests

The suite has 498 tests in 52 files and ran in 68 seconds on 18 October 2026, most of it the terminal program's screen tests. These are the commands that run it and the linter:

```bash
.venv/bin/pytest
.venv/bin/pytest tests/test_agent_loop.py
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

The tests use stand-ins for models, Telegram and systemd, so they need no GPU, no network and no running service. The table below lists what the main files cover.

| Area | Files |
|---|---|
| The Research Analysts and the workspace | `test_research_analysts.py`, `test_workspace.py`, `test_configuration.py` |
| The agent | `test_agent_loop.py`, `test_context_compression.py`, `test_context_usage.py`, `test_steering.py`, `test_research_analyst_runtime.py`, `test_slash_commands.py`, `test_side_questions.py` |
| Models | `test_model_router.py`, `test_fallback_order.py`, `test_model_choice_route.py`, `test_claude_code_backend.py`, `test_deepseek_backend.py`, `test_ollama_backend.py`, `test_openai_compatible_backend.py` |
| Questions and permissions | `test_user_requests.py`, `test_permissions.py`, `test_telegram_requests.py`, `test_telegram_approvals.py` |
| Pictures and documents | `test_attachments.py`, `test_pictures.py` |
| Memory and skills | `test_memory.py`, `test_skills.py`, `test_subagents.py` |
| Tools | `test_bash_sandbox.py`, `test_browser_session.py`, `test_web_tools.py`, `test_file_tools.py`, `test_tool_registry.py` |
| Scheduling | `test_scheduling.py` |
| Extensions | `test_extensions.py`, `test_mcp.py`, `test_apps.py` |
| The gateway | `test_gateway.py`, `test_gateway_api.py`, `test_frontend_routes.py`, `test_token_redacting_filter.py` |
| Telegram and phones | `test_telegram.py`, `test_devices.py` |
| The journal | `test_journal.py`, `test_journal_reader.py`, `test_event_bus.py` |
| The terminal program | `test_chat_transcript.py`, `test_terminal_describers.py`, `test_gateway_client.py`, `test_message_client.py`, `test_command_catalogue.py`, `test_terminal_chat_screen.py`, `test_terminal_pages.py`, `test_terminal_attribute_names.py` |

Some things can only be checked live, and were checked in trading-agent before research-agent was copied from it: each backend against its real model, the browser against real pages, the sandbox against bwrap, the service's restart after `kill -9`, the web page in Chrome, and the terminal program against a copy of the gateway, driven key by key with Textual's test pilot. In research-agent itself, the doctor's checks pass, as the [home page](../index.md#how-to-use-it) shows.
