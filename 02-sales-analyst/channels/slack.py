from managed_deepagents import channels

channel = channels.slack(
    name="Sales Analyst",
    description="Drop a sales CSV in a DM or thread and ask questions about it.",
)
