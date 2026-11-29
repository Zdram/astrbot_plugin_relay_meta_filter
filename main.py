import re
from typing import Any

from astrbot.api import logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.message_components import Plain
from astrbot.api.star import Context, Star, register

_FINISH_REASON = r"finish[_ ]?reason[ \t]*:[ \t]*[A-Za-z_]+"
_REASON_SEPARATOR = r"(?:[ \t]*\\?[ \t]*(?:\r?\n|\\n)[ \t]*|[ \t]+)"
_FINISH_MESSAGE = r"finish[_ ]?message[ \t]*:[ \t]*"

_TOOL_CALL_PREFIX = re.compile(
    rf"^\s*(?:{_FINISH_REASON}{_REASON_SEPARATOR})?"
    rf"{_FINISH_MESSAGE}Model[ \t]+generated[ \t]+function[ \t]+call\(s\)[.。]?",
    re.IGNORECASE,
)
_METADATA_ONLY = re.compile(
    rf"\s*(?:{_FINISH_REASON}(?:{_REASON_SEPARATOR}{_FINISH_MESSAGE}[^\r\n]*)?"
    rf"[ \t]*\\?|{_FINISH_MESSAGE}[^\r\n]*)\s*",
    re.IGNORECASE,
)


def strip_relay_metadata(text: str) -> str:
    """Remove relay metadata while preserving the reply that follows it."""
    if prefix := _TOOL_CALL_PREFIX.match(text):
        reply = text[prefix.end() :].lstrip()
        return reply if reply.strip(" \t\r\n…．。.!！?？") else ""
    return "" if _METADATA_ONLY.fullmatch(text) else text


def _strip_chain(container: Any) -> int:
    chain = getattr(container, "chain", None)
    if not chain:
        return 0
    changed = 0
    kept = []
    for component in chain:
        text = getattr(component, "text", None)
        if isinstance(text, str) and text:
            cleaned = strip_relay_metadata(text)
            if cleaned != text:
                if not cleaned:
                    changed += 1
                    continue
                if isinstance(component, Plain):
                    component.text = cleaned
                    changed += 1
        kept.append(component)
    if changed:
        container.chain = kept
    return changed


@register(
    "astrbot_plugin_relay_meta_filter",
    "中转元数据过滤器",
    "拦截 OpenAI 兼容中转把 finishReason/finishMessage 当正文返回的问题，避免其被发送或转成语音。",
    "1.0.0",
    "",
)
class RelayMetaFilterPlugin(Star):
    def __init__(self, context: Context):
        super().__init__(context)

    @filter.on_llm_response(priority=1000000)
    async def strip_llm_metadata(self, event: AstrMessageEvent, resp: Any) -> None:
        changed = _strip_chain(getattr(resp, "result_chain", None))
        legacy = getattr(resp, "_completion_text", None)
        if isinstance(legacy, str):
            cleaned = strip_relay_metadata(legacy)
            if cleaned != legacy:
                resp._completion_text = cleaned
                changed += 1
        if changed:
            logger.info(
                "[relay_meta_filter] removed finish metadata from the LLM response"
            )

    # Clean the text before other hooks can synthesize speech from it.
    @filter.on_decorating_result(priority=1000000)
    async def strip_result_metadata(self, event: AstrMessageEvent) -> None:
        if _strip_chain(event.get_result()):
            logger.info(
                "[relay_meta_filter] removed finish metadata before sending the reply"
            )
