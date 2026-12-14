"""Unit tests for graph/think_strip.py â provider reasoning stripping.

The pre-send answer review layer that used to live in ``graph/safety.py``
(``fast_safety_filter``, ``DeterministicReplyPolicy``, ``truncate_for_chat``)
was removed on explicit operator instruction; the agent's answer now ships as
generated. One invariant remains: provider reasoning must never reach a
candidate, so every user-visible reply passes through
:func:`strip_think_reasoning` exactly once at the converged boundary.
"""

import pytest

from app.graph.think_strip import (
    contains_tool_protocol,
    extract_text_tool_calls,
    strip_markdown_decorations,
    strip_provider_artifacts,
    strip_think_reasoning,
    strip_tool_call_markup,
    visible_offset,
)


def test_strip_think_reasoning_removes_complete_block():
    # MiniMax M2 reasoning models emit  thinkingâ¦</think>; the deliberation must
    # never reach the user â only the reply after the closing tag is sent.
    out = strip_think_reasoning(
        " thinkinginternal reasoning SECRETKEY here</think>ChÃ o báº¡n! ð"
    )
    assert "SECRETKEY" not in out
    assert " thinking" not in out
    assert out.startswith("ChÃ o báº¡n")


def test_strip_think_reasoning_of_reasoning_only_output_is_empty():
    out = strip_think_reasoning(" thinkinginternal reasoning only</think>")

    assert out == ""


def test_strip_think_reasoning_keeps_plain_reply_untouched():
    # A reply with no think tags is the user-visible answer as generated.
    out = strip_think_reasoning("ChÃ o báº¡n, báº¡n muá»n tÃ¬m viá»c á» khu vá»±c nÃ o?")

    assert out == "ChÃ o báº¡n, báº¡n muá»n tÃ¬m viá»c á» khu vá»±c nÃ o?"


@pytest.mark.parametrize(
    "raw",
    [
        "<think\ninternal reasoning after a truncated opener",
        "<think internal reasoning after a malformed opener",
        "< think>internal reasoning after a spaced opener",
    ],
)
def test_strip_think_reasoning_discards_unclosed_minimax_think_reasoning(raw):
    out = strip_think_reasoning(raw)

    assert "internal reasoning" not in out
    assert out == ""


def test_visible_offset_is_zero_without_think():
    # No deliberation: candidate-visible text starts at the very beginning.
    assert visible_offset("ChÃ o báº¡n!") == 0
    assert visible_offset("") == 0
    assert visible_offset(None) == 0


def test_visible_offset_points_past_the_last_closing_tag():
    raw = "\u003cthink\u003eSECRET\u003c/think\u003emid \u003cthink\u003emore\u003c/think\u003eChÃ o báº¡n!"

    assert visible_offset(raw) == raw.index("ChÃ o báº¡n!")


def test_visible_offset_is_none_while_a_think_block_is_open():
    # Deliberation still streaming: nothing is visible yet, so the progressive
    # sender must not spend its wait cap or look for a boundary.
    assert visible_offset("\u003cthink\u003ereasoning") is None
    assert visible_offset("mid \u003cthink\u003estill thinking") is None


# ââ Tool-call markup written as content âââââââââââââââââââââââââââââââââââââ
# Production delivered `<invoke name="search_knowledge">â¦` to a candidate: the
# provider serialized its call into the content instead of the tool_calls field.

_LEAKED_REPLY = (
    "Dáº¡, Äá» em kiá»m tra thÃ´ng tin liÃªn há» cá»§a VFIC ngay áº¡.\n"
    '<invoke name="search_knowledge">\n'
    '<parameter name="query">hotline liÃªn há» VFIC sá» Äiá»n thoáº¡i admin</parameter>\n'
    "</invoke>"
)


def test_extract_text_tool_calls_reads_the_invoke_block():
    calls = extract_text_tool_calls(_LEAKED_REPLY)
    assert calls == [
        {
            "name": "search_knowledge",
            "args": {"query": "hotline liÃªn há» VFIC sá» Äiá»n thoáº¡i admin"},
            "id": "text-call-1",
        }
    ]


def test_extract_text_tool_calls_reads_several_calls_in_order():
    raw = (
        '<invoke name="search_knowledge"><parameter name="query">a</parameter></invoke>'
        '<invoke name="list_active_projects"><parameter name="salary_min_vnd">8000000</parameter></invoke>'
    )
    calls = extract_text_tool_calls(raw)
    assert [call["name"] for call in calls] == ["search_knowledge", "list_active_projects"]
    assert calls[1]["args"] == {"salary_min_vnd": 8000000}  # a JSON-shaped value keeps its type


def test_extract_text_tool_calls_ignores_a_nameless_block():
    assert extract_text_tool_calls('<invoke><parameter name="q">x</parameter></invoke>') == []


def test_strip_tool_call_markup_removes_the_block_and_keeps_the_prose():
    assert strip_tool_call_markup(_LEAKED_REPLY).strip() == (
        "Dáº¡, Äá» em kiá»m tra thÃ´ng tin liÃªn há» cá»§a VFIC ngay áº¡."
    )


def test_strip_tool_call_markup_drops_an_unclosed_block():
    """A call cut mid-generation is not a reply: nothing after it may ship."""
    assert strip_tool_call_markup('ChÃ o anh. <invoke name="search_knowledge"> <param') == "ChÃ o anh. "


def test_strip_tool_call_markup_removes_a_lone_closing_tag():
    assert strip_tool_call_markup("Ná»i dung\n</invoke>") == "Ná»i dung\n"


def test_strip_provider_artifacts_handles_thinking_and_markup_together():
    raw = " thinkingdeliberation here</think>" + _LEAKED_REPLY
    assert strip_provider_artifacts(raw).strip() == (
        "Dáº¡, Äá» em kiá»m tra thÃ´ng tin liÃªn há» cá»§a VFIC ngay áº¡."
    )


def test_strip_provider_artifacts_keeps_a_plain_reply_untouched():
    assert strip_provider_artifacts("Dáº¡ cÃ³ áº¡.") == "Dáº¡ cÃ³ áº¡."


def test_strip_markdown_decorations_strips_bold_italics_and_code():
    raw = "Dạ, **4P Electronics**: làm linh kiện. `KPI` đạt ~~cao~~ *ổn* __đảm bảo__."
    assert strip_markdown_decorations(raw) == (
        "Dạ, 4P Electronics: làm linh kiện. KPI đạt cao ổn đảm bảo."
    )


def test_strip_markdown_decorations_downgrades_links_and_headings():
    raw = "### Cơ hội việc làm\n[Xem trang tuyển dụng](https://vficmanpower.com) nhé ạ."
    assert strip_markdown_decorations(raw) == (
        "Cơ hội việc làm\nXem trang tuyển dụng (https://vficmanpower.com) nhé ạ."
    )


def test_strip_markdown_decorations_keeps_plain_list_structure():
    raw = "- **Rorze**: đứng máy CNC\n\n\n- **Kho**: đóng gói hàng"
    # Whitespace is preserved exactly (progressive bubble offsets depend on it).
    assert strip_markdown_decorations(raw) == (
        "- Rorze: đứng máy CNC\n\n\n- Kho: đóng gói hàng"
    )


def test_strip_markdown_decorations_leaves_plain_text_untouched():
    plain = "Dạ bên em đang tuyển vị trí kho hàng tại Hải Phòng ạ.\n\nAnh/chị 18-45 tuổi nhé ạ."
    assert strip_markdown_decorations(plain) == plain


def test_strip_markdown_decorations_drops_replacement_characters():
    """Provider hiccups emit U+FFFD mid-word; the reply must never ship it."""
    raw = "gần Thuỷ Ng\ufffduyên hơn, để \ufffdn điện thoại nhé ạ"
    assert strip_markdown_decorations(raw) == (
        "gần Thuỷ Nguyên hơn, để n điện thoại nhé ạ"
    )


def test_strip_markdown_decorations_removes_an_emoji_leader():
    assert strip_markdown_decorations("✨🌟 Dạ bên em có việc nhé ạ.") == "Dạ bên em có việc nhé ạ."


def test_strip_markdown_decorations_turns_connector_dashes_into_commas():
    raw = "Lương 5 - 7 triệu — có xe đưa đón — tăng ca thoải mái"
    assert strip_markdown_decorations(raw) == "Lương 5 - 7 triệu, có xe đưa đón, tăng ca thoải mái"


def test_strip_markdown_decorations_collapses_only_long_punctuation_runs():
    assert strip_markdown_decorations("Ca 08:00–18:00 ạ!!!") == "Ca 08:00–18:00 ạ!"
    assert strip_markdown_decorations("Còn tuyển không ạ?!") == "Còn tuyển không ạ?!"


def test_strip_markdown_decorations_leaves_hyphens_ranges_and_single_emoji():
    for plain in (
        "Bán thời gian ạ.",
        "Ca 08:00–18:00, lương 7-8 triệu.",
        "- Rorze: đứng máy CNC\n- Kho: đóng gói hàng",
        "😊 Dạ bên em có việc nhé ạ.",
    ):
        assert strip_markdown_decorations(plain) == plain


def test_next_sendable_offset_skips_terminators_inside_parentheses():
    """The observed production cut orphaned the ')' of '(...huyện ngoài ạ?)'."""
    from app.graph.progressive import _next_sendable_offset

    raw = "Để em hỏi: (nội thành Hải Phòng hay huyện ngoài ạ?)\n\n- Anh/chị muốn làm công việc gì ạ?"
    offset = _next_sendable_offset(raw, min_offset=10)
    # The '?' inside the parenthetical is not a boundary; the cut lands right
    # after the ')' that closes it.
    assert raw[:offset].endswith("ạ?)\n")
    assert raw[offset:].startswith("\n- Anh/chị muốn làm công việc gì ạ?")


# ---------------------------------------------------------------------------
# DSML tool-call serialization (production leak, 2026-10-03)
# ---------------------------------------------------------------------------

# Verbatim shape a candidate received: the provider wrote the call as message
# content using U+FF5C FULLWIDTH VERTICAL LINE to close the namespace.
_DSML_LEAK = (
    "<｜DSML｜ calls>\n"
    '<｜DSML｜ invoke name="get_project_distance">\n'
    '<｜DSML｜ parameter name="location" string="true">'
    "312 Nguyen Cong Hoa, Hai An, Hai Phong</｜DSML｜ parameter>\n"
    '<｜DSML｜ parameter name="company" string="true">amtran</｜DSML｜ parameter>\n'
    "</｜DSML｜ invoke>\n"
    "</｜DSML｜ calls>"
)


def test_dsml_tool_call_is_parsed_so_the_result_reaches_the_model():
    calls = extract_text_tool_calls(_DSML_LEAK)

    assert len(calls) == 1
    assert calls[0]["name"] == "get_project_distance"
    assert calls[0]["args"] == {
        "location": "312 Nguyen Cong Hoa, Hai An, Hai Phong",
        "company": "amtran",
    }


def test_dsml_tool_call_never_survives_into_a_reply():
    assert "<" not in strip_provider_artifacts(_DSML_LEAK)
    assert "get_project_distance" not in strip_provider_artifacts(_DSML_LEAK)


def test_anthropic_style_calls_still_parse_after_the_dsml_fix():
    calls = extract_text_tool_calls(
        '<function_calls><invoke name="search_knowledge">'
        '<parameter name="query">luong</parameter>'
        "</invoke></function_calls>"
    )

    assert calls == [{"name": "search_knowledge", "args": {"query": "luong"}, "id": "text-call-1"}]


def test_contains_tool_protocol_catches_a_format_no_parser_knows():
    """The stripper is format-specific; the guard must not be.

    Detection is what stops the next unknown serialization from being sent to a
    candidate, so it is anchored on the delimiter rather than a known tag list.
    """
    assert contains_tool_protocol(_DSML_LEAK)
    assert contains_tool_protocol("<|spiral|>warp drive=1> tra cứu")
    assert contains_tool_protocol("<answer>chào bạn</answer>")
    assert contains_tool_protocol('<x name="get_project_distance"/>')


def test_contains_tool_protocol_leaves_ordinary_vietnamese_alone():
    """A false positive must stay cheap: the round is retried, not delivered."""
    for clean in (
        "Dạ, anh/chị cách nhà máy khoảng 12,9 km ạ.",
        "Lương 5-7 triệu/tháng tại Hải Phòng ạ.",
        "Anh gửi email ban@example.com giúp em nhé.",
        "Tổng 3 + 4 = 7",
    ):
        assert not contains_tool_protocol(clean), clean
