# First run

The first run checks the machine, starts the gateway by hand, and sends a Research Analyst its first message.

## 1. The doctor

The doctor checks everything the agent depends on and explains each problem it finds:

```bash
bin/research-agent doctor
```

It checks Python, the access token, each model backend, the Claude token and the absence of `ANTHROPIC_API_KEY`, the DeepSeek key, SearXNG, Telegram, the files the Research Analysts read for planted instructions, the MCP servers, the bash sandbox, Chrome, Telegram pairing and the service. Each line starts with `[ ok ]`, `[warn]` or `[FAIL]`. While Telegram is switched off, the pairing check gives a warning, which is expected.

## 2. The gateway

Start the gateway in a terminal:

```bash
bin/research-agent serve
```

On its first start it creates the workspace: your files in `workspace/shared/`, including `ResearchRules.md` and the four starter subagents in `workspace/shared/agents/`, one folder per Research Analyst in `workspace/research_analysts/`, and one project folder per Research Analyst in `workspace/projects/`. Each Research Analyst then starts, resumes its saved session if there is one, and waits for a message.

## 3. The web page

Open <http://127.0.0.1:8140>. The page asks for the access token, the value of `RESEARCH_AGENT_GATEWAY_ACCESS_TOKEN` in `.env`, and keeps it in the browser. The Research Analysts page then shows the general Research Analyst.

## 4. A first message

Open **Chat** and send `/status`, which is answered by code without a model. Then ask something the Research Analyst must think about, such as:

> What time is it in India? Use your get_time tool.

The tool call appears as a card, and the answer as the text is written. The same works from a terminal:

```bash
bin/research-agent send --research-analyst general "What time is it in India?"
```

While `workspace/shared/User.md` is still the template, the Research Analyst first interviews you: about your background, your research interests, how you publish and how you want to hear from it. It then proposes a filled-in User.md, which you accept on the Files page, as [Your files](../research_analysts/your-files.md#proposals) explains. On this machine User.md is already filled in, so the interview does not run.

When this works, stop the gateway with Ctrl+C and set it up as [the service](service.md).
