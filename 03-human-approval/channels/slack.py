from managed_deepagents import channels

channel = channels.slack(
    name="Launch Posts",
    description="Drafts LinkedIn and X posts for a link and queues them in Buffer after you approve them.",
)
