from deepagents.middleware.subagents import GENERAL_PURPOSE_SUBAGENT
from managed_deepagents import define_deep_agent

from middleware.approval import approve_buffer_posts
from tools.article import read_article

agent = define_deep_agent(
    name="launch-posts",
    model="anthropic:claude-haiku-5-5",
    # model="openai:gpt-6-luna",  # OpenAI option: set OPENAI_API_KEY in .env instead
    tools=[read_article],
    middleware=[approve_buffer_posts],
    # Subagents don't get this agent's middleware, so the built-in helper
    # subagent gets no Buffer tools. Only the main agent can post, and every
    # post it makes goes through the approval card.
    subagents=[{**GENERAL_PURPOSE_SUBAGENT, "mcp": []}],
)
