# Trip scout: a trip-planning agent in LangSmith Studio

A trip-planning agent built with LangSmith Managed Agents in Studio, without writing code. It uses web search to find what's on for your dates, a skill to write a one-page brief with source links, and memory to keep your travel preferences between chats.

Blog post: [Building a LangSmith Managed Agent in Studio, without writing code](https://abhirockzz.github.io/blog/langsmith-managed-agent-in-studio/)

## What you'll need

- A LangSmith account on the **Plus** plan. Engine, which drafts the agent from your description, is not on the free Developer plan. See [plans and billing](https://docs.langchain.com/langsmith/billing).
- Before you confirm the plan:
  - Pick **Google Cloud (GCP)** as the region.
  - Check that **$0 is due today**, and note the next charge date.
  - Leave Engine's **scheduled runs** off. This agent doesn't need them, and they use credits.
- No API keys, no Python, nothing to install.

## What's in this folder

| File | What it is |
|---|---|
| [instructions.md](instructions.md) | Reference instructions for the agent |
| [skill/SKILL.md](skill/SKILL.md) | The `trip-brief` skill |
| [sample-briefs/](sample-briefs/) | Example briefs for Lisbon and Kyoto |

## Set up the agent

### Step 1: Describe the agent

1. In the left sidebar, open **Studio**.
2. Paste this into the **Build an agent** box. Leave the model on **Auto** and don't pick a template.

   ```text
   Build me an agent that plans short city trips: given a city and dates, it searches the web for what's on, writes a one-page brief with source links, and remembers my travel preferences.
   ```
3. Press send.

![Build an agent box with the description](images/01-describe-the-agent.jpg)

**You should see:** after about 30 seconds, a draft agent opens in **Configure agent**, with Engine's notes in a chat on the right. If Engine asks a follow-up question, such as whether you want a day-by-day itinerary, you can ignore it. The skill in Step 3 covers that.

### Step 2: Check the draft

Work down the **Configure agent** page:

1. **Basics > Model:** choose **Fast**.
2. **Instructions:** check that they cover three things: searching the web, writing a sourced one-page brief, and remembering preferences. If anything is missing, paste in [instructions.md](instructions.md).
3. **Connections:** keep **Parallel** as the web search. If Studio added **Tavily Web Search** instead (it needs a separate Tavily API key), remove it from its **⋯** menu, click **Add connection** and pick **Parallel**, which is built in and needs no key.
4. Leave **Channels** and **Schedules** empty. Under **Memory**, keep *Update memory and instructions* on **Ask**.
5. Click **Finish**.

![Connections with Parallel connected](images/02-parallel-web-search.jpg)

**You should see:** "Agent saved", then an empty chat with your agent.

### Step 3: Add the trip-brief skill

1. In the agent's chat, send:

   ```text
   Create a skill called trip-brief. Use it whenever you plan a trip. Split the research into three parts: heads-up (closures, strikes, weather warnings), what's on (events, markets, exhibitions) and getting around (passes, what to book ahead). Then write a one-page brief with three sections: Heads-up, Day by day (two or three things a day, fitted to my preferences) and Getting around. One line per item, each with a source link. If something can't be confirmed, say so.
   ```
2. The agent writes the skill and shows an **Update Memory · SKILL.md** card. Click **Approve**.
3. If it also shows an **Update Instructions · AGENTS.md** card that copies the brief format into its instructions, click **Reject**. The format belongs in the skill.

**You should see:** `trip-brief` listed under **Edit > Skills**. The agent's wording will vary. To use the version in this repository, open **Edit > Skills > trip-brief > Edit**, switch to the **</> Edit** view, paste in [skill/SKILL.md](skill/SKILL.md), close the dialog and click **Finish**.

## Try your agent

Each brief takes about a minute. If an approval card appears while the agent is working, the run waits until you click. Approve the edits you asked for, and reject ones you didn't, such as the agent rewording its own instructions.

### Plan a trip to Lisbon

1. Send this. It includes two preferences: no early starts, and food markets.

   ```text
   Lisbon, 12–15 Jan 2027. I hate early starts and love food markets.
   ```
2. Wait for the brief. You should get three sections (**Heads-up**, **Day by day** and **Getting around**), with a source link on every line and your preferences applied. See [an example](sample-briefs/lisbon.md).
3. Ask the agent to remember your preferences. Asking directly is the reliable way to save them.

   ```text
   Please remember my travel preferences for future trips: I hate early starts and I love food markets.
   ```
4. An **Update Instructions · AGENTS.md** card shows the preference line being added. Click **Approve**.

![Approval card adding the travel preferences](images/03-approve-preferences.jpg)

**You should see:** a reply confirming that the agent will avoid early starts and favour food markets on future trips.

### Plan a trip to Kyoto in a new chat

1. Open the threads list (**☰**, top left of the chat) and click **New**.
2. Send `Kyoto, 3–6 Feb 2027.` This prompt has no preferences in it.

![Kyoto brief, heads-up section](images/04-kyoto-brief.jpg)

**You should see:** a brief that applies your saved preferences without being told, with late starts and food markets worked into the days. See [an example](sample-briefs/kyoto.md).

## About the approval cards

The agent can edit its own instructions and memory. With the default **Ask** setting, every edit shows up as a card with a diff, and you decide. Expect a proposed edit on many runs. You can tick *Always approve memory updates*, but while you're learning, it's worth seeing each one.

## Costs

- **Drafting** uses a small part of the Engine allowance that comes with Plus.
- **Each brief** takes about a minute of agent time. To see time, tokens and an estimated model cost for any run, hover over it in the **Turns** list next to the chat. Expect somewhere around $0.15 to $0.40 of model usage per brief.
- **Check your account** under **Settings > Usage Dashboard** and **Settings > Invoices**.
- **Nothing runs in the background.** A Studio agent has no server, schedule or channel here, so it only costs something when you chat with it. If you don't want to keep it, delete it from Studio.

## Troubleshooting

- **Search fails or asks for an API key:** the agent is using Tavily. Switch to Parallel (Step 2.3).
- **Search returns a limit error:** built-in search has a monthly allowance shared across your organization.
- **The run seems stuck:** scroll the chat. An approval card is probably waiting for you.
- **The Kyoto brief ignores your preferences:** open **Edit > Memory** and check that the preference line was saved to AGENTS.md. If it wasn't, repeat the Lisbon follow-up and approve the card.
- **The draft doesn't match this guide:** Studio writes a fresh draft each time. Use [instructions.md](instructions.md) and [skill/SKILL.md](skill/SKILL.md).
