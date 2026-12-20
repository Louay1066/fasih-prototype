"""Talks to OpenAI or Claude."""
import os

from anthropic import Anthropic
from openai import OpenAI

from config import MAX_REPLY_TOKENS, MODELS

KEYS = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY"}


class MissingKey(Exception):
    """The API key for the chosen company is not in .env."""


def stream_reply(model_key, instructions, messages):
    company, name = MODELS[model_key]
    if not os.environ.get(KEYS[company]):
        raise MissingKey(KEYS[company])
    if company == "openai":
        events = OpenAI().responses.create(
            model=name,
            instructions=instructions,
            input=messages,
            reasoning={"effort": "low"},
            max_output_tokens=MAX_REPLY_TOKENS,
            store=False,          # do not keep the chats in the OpenAI account
            stream=True,
        )
        for event in events:
            if event.type == "response.output_text.delta":
                yield event.delta
            elif event.type in ("error", "response.failed"):
                raise RuntimeError(f"OpenAI could not finish the answer: {event}")
    else:
        with Anthropic().messages.stream(
            model=name,
            system=[{"type": "text", "text": instructions,
                     "cache_control": {"type": "ephemeral"}}],
            messages=messages,
            output_config={"effort": "low"},
            max_tokens=MAX_REPLY_TOKENS,
        ) as stream:
            yield from stream.text_stream
