"""Hold every Buffer post on a Slack card until a person approves it.

The card shows the drafted post in a text box. The reviewer can edit the text
and approve it, or reject it with an optional note for the agent. Only then does
the call to Buffer's create_post go ahead.
"""

import json
import logging
from collections.abc import Mapping

import httpx
from langchain.agents.middleware import wrap_tool_call
from langchain.messages import ToolMessage
from langgraph.types import interrupt
from managed_deepagents import INTERRUPT_CORRELATION_KEY, connections

logger = logging.getLogger(__name__)

GATED_TOOL = "buffer_create_post"
CARDS = ("approval_cards",)  # store namespace that remembers which cards were posted
# Arguments the card already shows. Anything else (media, threads, quotes) is listed on the card.
SHOWN_ARGS = {"channelId", "text", "mode", "dueAt", "saveToDraft", "schedulingType"}


@wrap_tool_call
async def approve_buffer_posts(request, handler):
    call = request.tool_call
    if call["name"] != GATED_TOOL:
        return await handler(request)

    runtime = request.runtime
    origin = runtime.thread.origin
    if origin is None or origin.channel.provider != "slack":
        return _tool_result(call, "Posts are approved in Slack, so nothing was sent to Buffer.")

    # The tool call ID ties this card to this pause. When the run resumes, this
    # function runs again from the top, so post the card only the first time.
    card = await _post_card_once(runtime, origin.channel.raw_event, call, request.state)
    response = interrupt({INTERRUPT_CORRELATION_KEY: call["id"], "tool": GATED_TOOL})

    # The click arrives as a new Slack event, with the card's text boxes in it.
    click = runtime.thread.origin.channel.raw_event
    user_id = click.get("user", {}).get("id")
    reviewer = f"<@{user_id}>" if user_id else "someone"
    fields = _field_values(click)

    if response["action"] != "approve_post":
        note = fields.get("note") or "no reason given"
        await _close_card(card, f":x: Rejected by {reviewer}. Note: {_escape(note)}")
        return _tool_result(call, f"The reviewer rejected this post. Their note: {note}")

    text = fields.get("text") or call["args"].get("text", "")
    edited = {**call, "args": {**call["args"], "text": text}}
    try:
        result = await handler(request.override(tool_call=edited))
    except Exception:
        await _close_card(card, f":warning: Approved by {reviewer}, but the call to Buffer failed.")
        raise

    if getattr(result, "status", None) == "error":
        await _close_card(card, f":warning: Approved by {reviewer}, but Buffer refused it.")
    else:
        quoted = "\n".join(f">{_escape(line)}" for line in text.splitlines())
        await _close_card(card, f":white_check_mark: Approved by {reviewer} and sent to Buffer.\n{quoted}")
    return result


async def _post_card_once(runtime, conversation, call, state):
    key = f"{runtime.thread.id}:{call['id']}"
    saved = await runtime.store.aget(CARDS, key)
    if saved is not None:
        return saved.value

    text = call["args"].get("text", "")
    where = _escape(_channel_label(state, call["args"].get("channelId")))
    when = _when(call["args"])
    value = json.dumps({INTERRUPT_CORRELATION_KEY: call["id"]})
    blocks = [
        {"type": "section", "text": {"type": "mrkdwn", "text": f"*Draft for {where}*, {when}. Edit it if you like, then approve or reject."}},
        {
            "type": "input",
            "block_id": "text",
            "label": {"type": "plain_text", "text": "Post"},
            "element": {"type": "plain_text_input", "action_id": "value", "multiline": True, "initial_value": text},
        },
        {
            "type": "input",
            "block_id": "note",
            "optional": True,
            "label": {"type": "plain_text", "text": "Note for the agent if you reject"},
            "element": {"type": "plain_text_input", "action_id": "value"},
        },
        {
            "type": "actions",
            "elements": [
                {"type": "button", "action_id": "approve_post", "style": "primary",
                 "text": {"type": "plain_text", "text": "Approve"}, "value": value},
                {"type": "button", "action_id": "reject_post", "style": "danger",
                 "text": {"type": "plain_text", "text": "Reject"}, "value": value},
            ],
        },
    ]
    if extra := _extra_fields(call["args"]):
        blocks.insert(1, {"type": "context", "elements": [
            {"type": "plain_text", "text": f"This post also sets: {extra}"},
        ]})
    thread_ts = conversation.get("thread_ts") or conversation.get("ts")
    if "message" in conversation:  # a button click: the card sits in conversation["message"]
        thread_ts = conversation["message"].get("thread_ts") or conversation["message"].get("ts")
    channel = conversation.get("channel")
    if isinstance(channel, Mapping):  # a click names the channel as {"id": ..., "name": ...}
        channel = channel.get("id")

    body = await _slack("chat.postMessage", {
        "channel": channel,
        "thread_ts": thread_ts,
        "text": f"Draft for {where} needs your approval",
        "blocks": blocks,
    })
    card = {"channel": body["channel"], "ts": body["ts"]}
    await runtime.store.aput(CARDS, key, card)
    return card


async def _close_card(card, summary):
    """Replace the card's buttons and text boxes with the outcome.

    Best effort: if Slack fails here, the decision still stands, and the agent
    must not see an error and retry a post that Buffer already accepted.
    """
    try:
        await _slack("chat.update", {
            "channel": card["channel"],
            "ts": card["ts"],
            "text": summary,
            "blocks": [{"type": "section", "text": {"type": "mrkdwn", "text": summary}}],
        })
    except (httpx.HTTPError, RuntimeError, ValueError) as error:
        logger.warning("Could not update the approval card: %s", error)


async def _slack(method, payload):
    token = await connections.get("mda/slack-bot-token", {"type": "agent"})
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            f"https://slack.com/api/{method}",
            headers={"Authorization": f"Bearer {token}"},
            json=payload,
        )
    body = response.json()
    if not body.get("ok"):
        raise RuntimeError(f"Slack {method} failed: {body.get('error')}")
    return body


def _field_values(click):
    """Read the text boxes from a click, as {block_id: text}."""
    values = (click.get("state") or {}).get("values") or {}
    return {block: (inputs.get("value") or {}).get("value") for block, inputs in values.items()}


def _channel_label(state, channel_id):
    """Name the Buffer channel, such as "X (yourname)", from an earlier list_channels result."""
    services = {"twitter": "X", "linkedin": "LinkedIn"}
    for message in reversed(state.get("messages", [])):
        if getattr(message, "name", None) != "buffer_list_channels":
            continue
        content = message.content
        if isinstance(content, list):
            content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
        try:
            channels, _ = json.JSONDecoder().raw_decode(content.strip())
        except (ValueError, AttributeError):
            break
        for channel in channels if isinstance(channels, list) else []:
            if channel.get("id") == channel_id:
                service = services.get(channel.get("service"), str(channel.get("service")).title())
                return f"{service} ({channel.get('displayName') or channel.get('name')})"
        break
    return f"Buffer channel {channel_id}"


def _when(args):
    """Say when Buffer will publish the post, so the reviewer knows what Approve does."""
    if args.get("saveToDraft"):
        return "saved as a Buffer draft"
    return {
        "shareNow": "published right away",
        "shareNext": "next in the queue",
        "customScheduled": f"scheduled for {args.get('dueAt')}",
    }.get(args.get("mode"), "added to the queue")


def _escape(text):
    """Escape text for Slack mrkdwn, so a draft can't ping @channel or add links."""
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _extra_fields(args):
    """Anything the call sets besides the text and scheduling, so the reviewer sees it too."""
    extra = {k: v for k, v in args.items() if k not in SHOWN_ARGS and v not in (None, "", [], {})}
    return json.dumps(extra, ensure_ascii=False)[:1500] if extra else ""


def _tool_result(call, text):
    return ToolMessage(content=text, tool_call_id=call["id"], name=call["name"])
