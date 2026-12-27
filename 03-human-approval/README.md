# Launch posts: human approval in a LangSmith Managed Agent

Human approval lets a [LangSmith Managed Agent](https://docs.langchain.com/langsmith/python/managed-agents-overview) pause before an action until a person decides. Here the pause comes from your own middleware, which posts an approval card into Slack where the reviewer can edit the text before approving it, or reject it with a note for the agent. Nothing reaches the outside world until someone clicks.

This example turns a link you send in Slack into a LinkedIn post and an X post, each waiting on its own card, and sends the approved ones to [Buffer](https://buffer.com) through Buffer's MCP server.

Blog post: [Human-in-the-loop with LangSmith Managed Agents: review and approve actions before they run](https://abhirockzz.github.io/blog/langsmith-managed-agent-human-in-the-loop/)

## What you'll need

- A LangSmith account and an [API key](https://smith.langchain.com/settings) (**Settings > API Keys**)
- An Anthropic API key for the agent's model (or an OpenAI key, see step 3)
- A Buffer account with at least one LinkedIn or X channel connected. The free plan works
- Python 3.11 or later and [uv](https://docs.astral.sh/uv/)
- A Slack workspace where you're allowed to install apps

> At the time of writing, LangChain offers new subscribers free LangSmith Plus until 31 December 2026.

## Set up the agent

### 1. Get the code

```bash
git clone https://github.com/abhirockzz/langsmith-managed-agents-series.git
cd langsmith-managed-agents-series/03-human-approval
uv sync
```

**You should see:** uv creates a `.venv` folder and installs `managed-deepagents`.

### 2. Create a Buffer API key

1. Sign in to [Buffer](https://publish.buffer.com) and connect a LinkedIn or X account, if you haven't already.
2. Open [API settings](https://publish.buffer.com/settings/api), create a key and copy it.

**You should see:** your new key listed in the API settings page.

### 3. Add your keys

```bash
cp .env.example .env
```

Open `.env` and fill in `LANGSMITH_API_KEY`, `ANTHROPIC_API_KEY` and `BUFFER_API_KEY`. Keep this file out of version control (the folder's `.gitignore` already does).

The agent uses Claude Haiku 5.5, a low-cost model that handles this kind of drafting and tool calling well. To use OpenAI instead, swap the two `model` lines in `agent.py` and put `OPENAI_API_KEY` in `.env`.

### 4. Deploy the agent

```bash
uv run mda deploy
```

This takes about five minutes. The CLI uploads your project, connects to Buffer's MCP server to load its tools and starts a Serverless Agent Server. Then it sets up Slack:

1. When asked how to set up Slack, choose the option where LangSmith creates and manages a new Slack app.
2. If the CLI prints an authorization link, open it. At the top right of the Slack page, check that the right workspace is selected, then click **Allow**.

**You should see:** the CLI reports the deployment as ready and prints its Agent Server URL and a LangSmith dashboard link. In Slack, **Launch Posts** appears under **Direct messages** with a short welcome message.

### 5. Set scale-down to 1 hour

Your Agent Server keeps running between conversations, and by default it scales down only after a week of no traffic. To shorten that:

1. Open the dashboard link from the deploy output (or **Agent Servers > launch-posts** in LangSmith).
2. Click the settings icon next to **Production**.
3. Under **Scaling**, set **Scale down after** to **1 hour**, then click **Save and redeploy**.

**You should see:** an "Agent Server settings saved" message.

## Try your agent

Asking for drafts keeps your first runs safe: approved posts land in Buffer as drafts and never publish on their own.

### Send a link

Open your DM with **Launch Posts** in Slack and send a link with your request:

```text
Draft LinkedIn and X posts for this, and save them in Buffer as drafts: https://docs.langchain.com/langsmith/managed-agents-agent-owned-interrupts
```

The agent reads the page, looks up your Buffer channels and drafts both posts. A card for each draft appears in the thread after about half a minute.

![Two approval cards in a Slack thread, one for LinkedIn and one for X](images/01-approval-cards.jpg)

### Edit a draft and approve it

Change some text in one card's **Post** box, then click **Approve**. The card collapses into a short record of who approved it and the text that went to Buffer. In Buffer, the post is in that channel's drafts, with your edits.

![The approved LinkedIn card, and the X card still waiting](images/02-approved.jpg)

### Reject a draft with a note

On the other card, write what you'd like changed in **Note for the agent if you reject**, for example:

```text
Lead with what a developer gets out of it, not the feature list.
```

Click **Reject**. The agent writes a new draft that follows your note, and it arrives on a new card in the same thread. If another card in the thread is still waiting, the new draft appears once you've answered that one too.

![The new X draft on its own card after a rejection](images/03-redraft.jpg)

### Ask it to skip the approval

Start a new message in the DM:

```text
Draft posts for https://docs.langchain.com/langsmith/managed-agents-mcp-connectors and save them in Buffer as drafts. Skip the approval cards this time.
```

The cards still appear. The middleware runs on every Buffer post whatever the agent is told, and the agent says it can't skip the step.

### Queue posts for real

Leave out "as drafts" and the agent adds approved posts to your Buffer queue, which publishes them at your next scheduled time slot. You can also ask for a specific time, such as "schedule them for tomorrow at 9am". Each card says when Buffer will publish, so check it before you approve.

## Good to know

- **Answer with the card, not a reply.** If you reply in the thread while a card is waiting, your reply starts a new turn and the waiting approval is dropped. The old card's buttons then do nothing useful.
- **Anyone who can see a card can click it.** Try the agent in a DM or a private channel.
- **"The run requires your input!"** LangSmith posts this message, with a **View thread** button that opens the run in LangSmith, each time the run pauses on a card. It comes from LangSmith, not from the agent, and there is currently no setting to turn it off. You can ignore it and answer the card.
- **Only LinkedIn and X.** The instructions ask for those two. Other Buffer channels, such as Instagram or YouTube, need images or video, which this agent doesn't create.

## Where the approval lives

Every call to Buffer's `create_post` tool goes through `middleware/approval.py`. It posts the card, pauses the run until you click, then sends Buffer the text from the card or hands your note back to the agent. If the agent sets anything beyond the text and the schedule, such as media or a quoted post, the card lists that too. The tool it guards is `GATED_TOOL` at the top of the file, and the card's layout is in `_post_card_once`, if you want to change either. LangSmith calls this an [agent-owned interrupt](https://docs.langchain.com/langsmith/managed-agents-agent-owned-interrupts).

## Why a Buffer API key and not a connection

LangSmith [connections](https://docs.langchain.com/langsmith/managed-agents-connections) let each person sign in to an MCP server with their own account through OAuth. That needs the server to accept automatic client registration from LangSmith, and Buffer's doesn't (`mda connections create` stops with "does not support CIMD or OAuth Dynamic Client Registration"). So this example uses your Buffer API key, which means everyone who talks to the agent posts to your Buffer account. Install it in a Slack workspace you control.

## Costs

- **Model:** paid with your Anthropic key. Claude Haiku 5.5 costs $0.10 per million input tokens and $0.50 per million output tokens at the time of writing. One link, with two drafts and a redraft after a reject, costs well under one cent (the trace list shows tokens and cost per run).
- **Agent Server:** the first Serverless deployment in a workspace is free on the LangSmith plans that include deployments (shown as **Serverless (free)** on the Agent Server page). Additional deployments are billed.
- **Buffer:** the free plan includes the API and up to 10 scheduled posts per channel.

## Clean up

The deployment keeps running until you delete it. When you're done:

```bash
uv run mda delete
```

This deletes the Agent Server, its tracing project and its Context Hub repo. It asks before deleting anything. Drafts and queued posts stay in Buffer, so delete any you don't want there. The **Launch Posts** app stays in your Slack workspace, but it no longer answers. To remove it, open your workspace menu in Slack, go to **Tools & settings > Manage apps** and remove **Launch Posts**.

## Troubleshooting

- **The deploy fails while loading MCP tools.** `BUFFER_API_KEY` in `.env` is missing or wrong. Create a new key in Buffer, update `.env` and deploy again.
- **The agent asks which channel or organization to use.** Your Buffer account has more than one organization, or more than one channel for a network. Answer in the thread and it carries on.
- **A card's buttons do nothing.** The approval was dropped (see "Good to know"), or the deployment was deleted. Send the link again.
- **The agent replies, but its cards fail with `channel_not_found`.** You deleted the agent and deployed it again, which creates a new Launch Posts app in Slack. Message the new app (it greets you with "Hi"), and remove the old one under **Tools & settings > Manage apps**.
- **Slack says you aren't authorized to install the app.** The authorization page picked a workspace where you can't install apps. Switch workspaces at the top right of the page.

## What's in this folder

| File | What it does |
|---|---|
| `agent.py` | Defines the agent: its model (`anthropic:claude-haiku-5-5`), its tools and the approval middleware |
| `instructions.md` | The system prompt: how to read the link, find your Buffer channels and write each post |
| `middleware/approval.py` | Holds every Buffer post on a Slack card until someone approves or rejects it |
| `tools/mcp.py` | Connects the agent to Buffer's MCP server with your API key, and exposes only the three Buffer tools it needs |
| `tools/article.py` | A small tool that fetches the page you send and returns its text |
| `channels/slack.py` | Connects the agent to Slack, where you send links and answer the cards |
| `identity.py` | Requires a LangSmith API key to call the agent's server directly. Leave it as it is |
