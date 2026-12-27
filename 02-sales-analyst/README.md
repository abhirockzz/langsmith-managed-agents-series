# Sales analyst: a LangSmith Managed Agent with a sandbox

A sandbox gives a [LangSmith Managed Agent](https://docs.langchain.com/langsmith/python/managed-agents-overview) its own isolated filesystem and shell, so it can write code and run it without touching your machine, your files or your keys. Each conversation gets a separate sandbox, and LangSmith creates, reuses and deletes it for you.

This example is a sales analyst you talk to in Slack. You drop a CSV of sales data into a DM, ask questions in plain English, and the agent answers by running pandas in its sandbox. It can also send charts back to the thread.

Blog post: [Running agent-written code safely with LangSmith Managed Agents sandboxes](https://abhirockzz.github.io/blog/langsmith-managed-agent-sandbox/)

## What you'll need

- A LangSmith account and an [API key](https://smith.langchain.com/settings) (**Settings > API Keys**)
- An OpenAI API key for the agent's model
- Python 3.11 or later and [uv](https://docs.astral.sh/uv/)
- A Slack workspace where you're allowed to install apps

> At the time of writing, LangChain offers new subscribers free LangSmith Plus until 31 December 2026.

## Set up the agent

### 1. Get the code

```bash
git clone https://github.com/abhirockzz/langsmith-managed-agents-series.git
cd langsmith-managed-agents-series/02-sales-analyst
uv sync
```

**You should see:** uv creates a `.venv` folder and installs `managed-deepagents`.

### 2. Add your keys

```bash
cp .env.example .env
```

Open `.env` and fill in `LANGSMITH_API_KEY` and `OPENAI_API_KEY`. Keep this file out of version control (the folder's `.gitignore` already does).

The agent uses `gpt-6-luna`, which is OpenAI's lowest-cost model at the time of writing. To use another provider, change `model` in `agent.py` and add that provider's key to `.env`.

### 3. Deploy the agent

```bash
uv run mda deploy
```

This takes about five minutes. The CLI builds the sandbox snapshot from `sandbox/setup.sh`, uploads your project and starts a Serverless Agent Server. Then it sets up Slack:

1. When asked how to set up Slack, choose the option where LangSmith creates and manages a new Slack app.
2. Open the authorization link the CLI prints. At the top right of the Slack page, check that the right workspace is selected, then click **Allow**.

**You should see:** the CLI reports the deployment as ready and prints its Agent Server URL and a LangSmith dashboard link. In Slack, **Sales Analyst** appears under **Direct messages** with a short welcome message.

### 4. Set scale-down to 1 hour

Your Agent Server keeps running between conversations, and by default it scales down only after a week of no traffic. To shorten that:

1. Open the dashboard link from the deploy output (or **Agent Servers > sales-analyst** in LangSmith).
2. Click the settings icon next to **Production**.
3. Under **Scaling**, set **Scale down after** to **1 hour**, then click **Save and redeploy**.

**You should see:** an "Agent Server settings saved" message.

## Try your agent

Download [`sample-data/sales.csv`](sample-data/sales.csv) to your computer, or use your own sales export.

### Ask about your data

Open your DM with **Sales Analyst** in Slack, attach the CSV, and send it with a question:

```text
Which region's revenue fell the most from Q2 to Q3, and what drove it?
```

The file lands in the sandbox under `/workspace/attachments/`. The agent loads it with pandas, works out the numbers and replies in the thread. Replies take around half a minute.

![The agent's answer in a Slack thread](images/01-first-answer.jpg)

### Ask for a chart in the same thread

Reply in the same thread:

```text
Chart monthly revenue by region and send it to me.
```

The CSV is still in this thread's sandbox, so the agent goes straight to the chart. It saves a PNG in the sandbox and attaches it to its reply.

![A monthly revenue chart sent back in Slack](images/02-chart.jpg)

### Start a new conversation

Send a new message in the DM, outside the thread:

```text
What was total revenue in the file I sent earlier?
```

A new Slack thread gets its own sandbox, so the earlier file isn't there and the agent asks you to upload it. Files you share in one conversation stay in that conversation.

![The agent in a new thread, asking for the file](images/03-new-thread.jpg)

### See what the agent ran

In LangSmith, open **Tracing** for the **sales-analyst** agent and click a run. Each `execute` step shows the exact command the agent ran in the sandbox, such as the Python it used to load and check your CSV.

![An execute step in the trace, showing the pandas code](images/04-trace-execute.jpg)

You can also open **Sandboxes** in LangSmith to see one sandbox per active conversation.

## How long a sandbox lives

Each conversation's sandbox is stopped after 10 minutes without activity. That comes from `idle_ttl_seconds=600` in `sandbox/__init__.py`, which is also the default.

You can still come back to a thread after that. Reply in it and the agent carries on with the same CSV, though the first reply can take a few extra seconds while the sandbox starts again.

A longer timeout keeps sandboxes ready for longer, but an idle sandbox still uses compute (each one here has 0.5 vCPU and 2 GiB of memory), so it costs more. To change it, edit the number and run `uv run mda deploy` again. New conversations use the new value.

## Costs

- **Model:** paid with your OpenAI key. With `gpt-6-luna`, each question in the examples above used well under one cent (the trace list shows tokens and cost per run).
- **Agent Server:** the first Serverless deployment in a workspace is free on the LangSmith plans that include deployments (shown as **Serverless (free)** on the Agent Server page). Additional deployments are billed.
- **Sandboxes:** usage counts against your plan's sandbox allowance. Each sandbox here has 0.5 vCPU and 2 GiB of memory, so the 10 minutes it stays idle before it's stopped come to about 0.01 LSU (around one cent) per conversation at the rates on the LangSmith pricing page, plus the time it spends running code.

## Clean up

The deployment keeps running until you delete it. When you're done:

```bash
uv run mda delete
```

This deletes the Agent Server, its tracing project, its Context Hub repo and the sandboxes it created. It asks before deleting anything. This also removes the sandbox snapshot. If the output says it skipped the snapshot because it is "still in use by one or more sandboxes", wait a minute and run `uv run mda delete` again.

The **Sales Analyst** app stays in your Slack workspace, but it no longer answers. To remove it, open your workspace menu in Slack, go to **Tools & settings > Manage apps** and remove **Sales Analyst**.

## Troubleshooting

- **The deploy fails with `externally-managed-environment`.** Your `setup.sh` is missing `--break-system-packages` on the `pip install` line. It's safe here, because it only changes the sandbox.
- **The deploy fails while building the snapshot for another reason.** `sandbox/setup.sh` exited with an error. The deploy output shows the failing command.
- **The agent says it has no file.** Attach the CSV in the same thread as your question. Files shared in other threads aren't visible.
- **Slack says you aren't authorized to install the app.** The authorization page picked a workspace where you can't install apps. Switch workspaces at the top right of the page.

## What's in this folder

| File | What it does |
|---|---|
| `agent.py` | Defines the agent and its model (`openai:gpt-6-luna`) |
| `instructions.md` | The system prompt: where shared files live and how to answer |
| `sandbox/__init__.py` | Turns on the sandbox. An idle sandbox is deleted after 10 minutes |
| `sandbox/setup.sh` | Installs pandas and matplotlib once, so every new sandbox starts with them |
| `channels/slack.py` | Connects the agent to Slack, which is how your files get in and charts get out |
| `identity.py` | Requires a LangSmith API key to call the agent's server directly. Leave it as it is |
| `sample-data/sales.csv` | Eleven months of sales orders across four regions, if you don't have your own data |
