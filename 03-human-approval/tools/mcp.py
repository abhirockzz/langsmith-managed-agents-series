"""Buffer's MCP server, which the agent uses to queue posts."""

import os

from managed_deepagents import define_mcp

mcp = define_mcp(
    servers={
        "buffer": {
            "transport": "http",
            "url": "https://mcp.buffer.com/mcp",
            # Buffer's server takes a personal API key as a bearer token.
            "headers": {"Authorization": f"Bearer {os.environ.get('BUFFER_API_KEY', '')}"},
            # Only what the agent needs: find your account and channels, then create a post.
            # The agent sees these as buffer_get_account, buffer_list_channels and buffer_create_post.
            "include_tools": ["get_account", "list_channels", "create_post"],
        },
    },
)
