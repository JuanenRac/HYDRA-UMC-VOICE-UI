# =============================================================================
# HYDRA-UMC-VOICE-UI - tests/test_suggestion.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""A near miss becomes a question with a short life: only a yes, in time, from the same session, and only for a read-only action."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from hydra_umc_voice_ui.intent import INTENT_GO_HOME, INTENT_STATUS
from hydra_umc_voice_ui.risk import LEVEL_MOVEMENT, RiskTable
from hydra_umc_voice_ui.suggestion import (
    ACCEPTED,
    DECLINED,
    EXPIRED,
    OTHER_SESSION,
    UNCLEAR,
    SuggestionConfigError,
    SuggestionPolicy,
    answer_suggestion,
    parse_suggestion_policy,
    suggest,
)

NOW = datetime(2030, 1, 1, tzinfo=timezone.utc)
ON = SuggestionPolicy(enabled=True)


def test_it_is_off_by_default() -> None:
    assert SuggestionPolicy().enabled is False
    assert suggest("stauts", "s1", NOW, SuggestionPolicy()) is None


@pytest.mark.parametrize("said", ["stauts", "statuss", "satus", "status?"[:-1] + "x", "please tell me the stautus"])
def test_a_near_miss_of_a_read_only_phrase_is_offered_as_a_question(said: str) -> None:
    question = suggest(said, "s1", NOW, ON)
    assert question is not None and (question.intent_name, question.phrase, question.session_id) == (INTENT_STATUS, "status", "s1")
    assert question.expires_at == NOW + timedelta(seconds=15)


@pytest.mark.parametrize("said", ["status", "what is the status", "stop", "go home", "start the mission pcb", "hello", "", "xyz", "banana", "statistics"])
def test_what_a_rule_understood_or_is_not_close_is_not_offered(said: str) -> None:
    assert suggest(said, "s1", NOW, ON) is None


@pytest.mark.parametrize("said", ["not stauts", "never stauts", "don't stauts", "don’t stauts", "dont stauts", "no stauts", "nicht stauts", "nunca stauts"])
def test_a_negated_near_miss_is_not_offered(said: str) -> None:
    assert suggest(said, "s1", NOW, ON) is None


@pytest.mark.parametrize("said", ["stpo", "sotp", "go hmoe", "gohome", "halt?"])
def test_a_stop_or_a_movement_is_never_offered(said: str) -> None:
    policy = SuggestionPolicy(enabled=True, vocabulary={"stop": ("stop",), "go_home": ("home",), INTENT_STATUS: ("status",)})
    question = suggest(said, "s1", NOW, policy)
    assert question is None or question.intent_name == INTENT_STATUS


def test_an_action_that_a_file_made_stricter_than_read_only_is_not_offered() -> None:
    strict = RiskTable().raised(INTENT_STATUS, LEVEL_MOVEMENT)
    assert suggest("stauts", "s1", NOW, ON, strict) is None
    assert suggest("stauts", "s1", NOW, ON, RiskTable()) is not None


def test_two_phrases_that_look_equally_close_are_not_chosen_between() -> None:
    policy = SuggestionPolicy(enabled=True, cutoff=0.6, vocabulary={"status": ("status",), "query_error": ("statue",)})
    assert suggest("statuz", "s1", NOW, policy) is None
    assert suggest("statuz", "s1", NOW, SuggestionPolicy(enabled=True, cutoff=0.6, vocabulary={"status": ("status",)})) is not None


def test_the_stricter_the_cutoff_the_less_is_offered() -> None:
    assert suggest("stauts", "s1", NOW, SuggestionPolicy(enabled=True, cutoff=0.99)) is None
    assert suggest("stauts", "s1", NOW, SuggestionPolicy(enabled=True, cutoff=0.6)) is not None


@pytest.mark.parametrize("session", ["", None])
def test_a_question_needs_a_session(session: object) -> None:
    assert suggest("stauts", session, NOW, ON) is None  # type: ignore[arg-type]


@pytest.mark.parametrize("said", [None, 5, [], "x" * 300])
def test_text_that_is_not_text_offers_nothing_and_never_raises(said: object) -> None:
    assert suggest(said, "s1", NOW, ON) is None  # type: ignore[arg-type]


@pytest.mark.parametrize("reply", ["yes", "Yes!", "yeah", "correct", "sí", "ja", "oui", "sim", "はい", "yes please"])
def test_a_yes_in_time_from_the_same_session_gives_the_intent(reply: str) -> None:
    question = suggest("stauts", "s1", NOW, ON)
    assert question is not None
    result = answer_suggestion(question, reply, "s1", NOW + timedelta(seconds=5))
    assert (result.outcome, result.intent.name if result.intent else None) == (ACCEPTED, INTENT_STATUS)


@pytest.mark.parametrize("reply", ["no", "nope", "nein", "non", "não", "いいえ", "No, wrong"])
def test_a_no_gives_nothing(reply: str) -> None:
    question = suggest("stauts", "s1", NOW, ON)
    result = answer_suggestion(question, reply, "s1", NOW + timedelta(seconds=1))  # type: ignore[arg-type]
    assert (result.outcome, result.intent) == (DECLINED, None)


@pytest.mark.parametrize("reply", ["", "maybe", "status", "yes no", "no yes", "x" * 100, None, 7])
def test_anything_else_is_unclear_and_gives_nothing(reply: object) -> None:
    question = suggest("stauts", "s1", NOW, ON)
    result = answer_suggestion(question, reply, "s1", NOW + timedelta(seconds=1))  # type: ignore[arg-type]
    assert (result.outcome, result.intent) == (UNCLEAR, None)


def test_a_late_yes_is_expired_and_the_limit_itself_is_late() -> None:
    question = suggest("stauts", "s1", NOW, ON)
    assert question is not None
    assert answer_suggestion(question, "yes", "s1", question.expires_at - timedelta(microseconds=1)).outcome == ACCEPTED
    for late in (question.expires_at, question.expires_at + timedelta(hours=1)):
        assert answer_suggestion(question, "yes", "s1", late).intent is None
        assert answer_suggestion(question, "yes", "s1", late).outcome == EXPIRED


def test_a_yes_from_another_session_is_not_taken_even_when_it_is_in_time() -> None:
    question = suggest("stauts", "s1", NOW, ON)
    assert question is not None
    result = answer_suggestion(question, "yes", "s2", NOW + timedelta(seconds=1))
    assert (result.outcome, result.intent) == (OTHER_SESSION, None)


def test_two_sessions_have_their_own_questions() -> None:
    first, second = suggest("stauts", "a", NOW, ON), suggest("satus", "b", NOW, ON)
    assert first is not None and second is not None and first.session_id != second.session_id
    assert answer_suggestion(first, "yes", "b", NOW).intent is None
    assert answer_suggestion(second, "yes", "b", NOW).intent is not None


def test_the_policy_is_checked() -> None:
    for bad in ({"enabled": 1}, {"cutoff": 0.2}, {"cutoff": 2}, {"cutoff": True}, {"ttl_s": 0}, {"ttl_s": 1000}, {"vocabulary": {}}, {"vocabulary": {"status": ()}},
                {"vocabulary": {"status": ("a",)}}, {"vocabulary": {"status": ("two words",)}}, {"vocabulary": {"status": (3,)}}, {"vocabulary": {"status": ("x" * 50,)}}):
        with pytest.raises(SuggestionConfigError):
            SuggestionPolicy(**bad)  # type: ignore[arg-type]
    parsed = parse_suggestion_policy({"enabled": True, "ttl_s": 30, "vocabulary": {"status": ["status", "estado"]}})
    assert (parsed.enabled, parsed.ttl_s, parsed.vocabulary) == (True, 30, {"status": ("status", "estado")})
    for raw in ([], "x", {"typo": 1}, {"vocabulary": 3}):
        with pytest.raises(SuggestionConfigError):
            parse_suggestion_policy(raw)
    assert INTENT_GO_HOME not in SuggestionPolicy().vocabulary
