"""Recruitment replies may state only the hotline and the recruitment contact.

The KB can still carry a stale staff number, and ``validate_contact_grounding``
passes whatever the evidence held. ``block_other_staff_phones`` is the
deterministic backstop: on a recruitment turn any other phone number in the
reply is an ungrounded contact, repaired by one model rewrite and suppressed on
a second violation. The TingTing support OA keeps its own DB-stored hotline.
"""

from __future__ import annotations

import json

import pytest

from app.graph.grounding import _UngroundedContact, block_other_staff_phones
from app.prompts.vfic_persona import VFIC_HOTLINE, VFIC_RECRUITMENT_CONTACT

pytestmark = pytest.mark.timeout(30)


class _ScriptedLLM:
    """Scripted responses: a string is final prose; a list is tool calls."""

    def __init__(self, replies: list) -> None:
        self._replies = list(replies)
        self.calls = 0
        self.model_name = "scripted-model"

    def bind_tools(self, _tools, **_kwargs):
        return self

    async def ainvoke(self, _messages, **_kwargs):
        from langchain_core.messages import AIMessage

        self.calls += 1
        if not self._replies:
            return AIMessage(content="")
        entry = self._replies.pop(0)
        if isinstance(entry, str):
            return AIMessage(content=entry)
        return AIMessage(content="", tool_calls=entry)

    async def astream(self, messages, **kwargs):
        from langchain_core.messages import AIMessageChunk

        message = await self.ainvoke(messages, **kwargs)
        yield AIMessageChunk(
            content=message.content,
            tool_call_chunks=[
                {
                    "name": call["name"],
                    "args": json.dumps(call.get("args", {})),
                    "id": call.get("id") or f"call-{index}",
                    "index": index,
                }
                for index, call in enumerate(getattr(message, "tool_calls", None) or [])
            ],
        )


class _FakeRetrieval:
    async def list_active_projects(self):
        return []

    async def match_documents(self, *_args, **_kwargs):
        return []

    async def match_memories(self, *_args, **_kwargs):
        return []

    async def income_summary_for_active_projects(self, *_args, **_kwargs):
        return []

    async def project_id_by_slug(self, *_args, **_kwargs):
        return "fake-pid"


def test_hotline_and_recruitment_contact_pass() -> None:
    reply = f"Anh gọi {VFIC_RECRUITMENT_CONTACT} nhé ạ. Hotline VFIC {VFIC_HOTLINE} ạ."
    assert block_other_staff_phones(reply, candidate_text="cho em xin số") == reply


def test_staff_number_is_blocked() -> None:
    blocked = block_other_staff_phones(
        "Anh gọi anh Minh Thái 0394765767 nhé ạ.",
        candidate_text="cho em xin số admin",
    )
    assert blocked == _UngroundedContact(channels=("0394765767",))


def test_candidate_own_number_echoed_back_is_not_a_staff_phone() -> None:
    reply = "Dạ em nhận số 0912345678 rồi ạ."
    assert block_other_staff_phones(reply, candidate_text="số em 0912345678") == reply


def test_company_tax_code_in_the_fixed_facts_is_not_a_staff_phone() -> None:
    reply = "Công ty Cổ phần Quốc tế Thương mại và Dịch vụ Việt Pháp, MST 0201307104 ạ."
    assert block_other_staff_phones(reply, candidate_text="VFIC là gì") == reply


def test_allowlist_follows_the_recruitment_contact_constant() -> None:
    from app.graph.grounding import _ALLOWED_RECRUITMENT_PHONES

    assert "0362248159" in _ALLOWED_RECRUITMENT_PHONES
    assert "0372294135" not in _ALLOWED_RECRUITMENT_PHONES


@pytest.mark.asyncio
async def test_staff_number_is_repaired_by_one_model_rewrite():
    pytest.importorskip("langchain_core")
    from app.graph.clients import MiniMaxAgent

    staff = "Anh gọi chị Minh Anh 0372294135 nhé ạ."
    repaired = f"Dạ anh/chị gọi {VFIC_RECRUITMENT_CONTACT} nhé ạ."
    llm = _ScriptedLLM([staff, repaired])

    reply = await MiniMaxAgent(llm, embedder=None, max_iters=3).agent(
        "cho em xin số điện thoại của chị phụ trách",
        system="Bạn là Dũng, tư vấn việc làm của Nhân lực VFIC.",
        retrieval=_FakeRetrieval(),
        embedder=None,
    )

    assert reply == repaired
    assert llm.calls == 2
    assert "0372294135" not in reply


@pytest.mark.asyncio
async def test_staff_number_suppresses_on_a_second_violation():
    pytest.importorskip("langchain_core")
    from app.graph.clients import MiniMaxAgent

    staff = "Anh gọi chị Minh Anh 0372294135 nhé ạ."
    llm = _ScriptedLLM([staff, staff])

    reply = await MiniMaxAgent(llm, embedder=None, max_iters=3).agent(
        "cho em xin số điện thoại của chị phụ trách",
        system="Bạn là Dũng, tư vấn việc làm của Nhân lực VFIC.",
        retrieval=_FakeRetrieval(),
        embedder=None,
    )

    assert reply == ""
    assert llm.calls == 2


@pytest.mark.asyncio
async def test_tingting_support_hotline_is_never_blocked():
    """The support OA quotes its own stored hotline; the allowlist must not fire."""
    pytest.importorskip("langchain_core")
    from app.graph.clients import MiniMaxAgent
    from app.graph.tingting_guide import tingting_support_system_prompt

    hotline_reply = (
        "Dạ tình huống này em chưa hỗ trợ được qua tin nhắn ạ. Anh/chị vui lòng gọi ngay "
        "hotline 02256548788 để chuyên viên hỗ trợ mình nhé ạ."
    )
    llm = _ScriptedLLM([hotline_reply])

    reply = await MiniMaxAgent(llm, embedder=None, max_iters=3).agent(
        "lương của em chưa về",
        system=tingting_support_system_prompt(include_guide=False, hotline="02256548788"),
        retrieval=_FakeRetrieval(),
        embedder=None,
    )

    assert reply == hotline_reply
    assert llm.calls == 1
