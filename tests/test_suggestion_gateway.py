# =============================================================================
# HYDRA-UMC-VOICE-UI - tests/test_suggestion_gateway.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The question "did you mean status?" inside a voice turn: off by default, signed, short-lived, per session, and never an action by itself."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from hydra_umc_voice_ui.gateway import VoiceTurn, decode_suggestion, process_voice_turn
from hydra_umc_voice_ui.messages import LANGUAGES
from hydra_umc_voice_ui.suggestion import SuggestionPolicy
from hydra_umc_voice_ui.voice_config import VoiceConfig, parse_voice_config

NOW = datetime(2030, 1, 1, tzinfo=timezone.utc)
ON = VoiceConfig(suggestions=SuggestionPolicy(enabled=True))


def _turn(text: str, token: str | None = None, subject: str = "alice", locale: str = "en-US") -> VoiceTurn:
    return VoiceTurn(request_id="r1", transcript=text, locale=locale, subject=subject, suggestion_token=token)


def _question(text: str = "stauts", **kwargs):
    return process_voice_turn(_turn(text, **kwargs), now=NOW, voice_config=ON)


def test_it_is_off_by_default_and_a_near_miss_is_just_not_understood() -> None:
    reply = process_voice_turn(_turn("stauts"), now=NOW, voice_config=VoiceConfig())
    assert reply.message_code == "no_match" and reply.suggestion is None
    assert "suggestionToken" not in reply.to_payload()


def test_a_near_miss_is_offered_back_as_a_question_with_a_signed_token() -> None:
    reply = _question()
    payload = reply.to_payload()
    assert reply.message_code == "suggest" and reply.intent is None and not reply.requires_confirmation
    assert reply.message_params == {"phrase": "status"}
    assert payload["suggestionToken"] and payload["suggestionValiditySeconds"] >= 0
    asked = decode_suggestion(payload["suggestionToken"])
    assert asked is not None and asked.intent_name == "status" and asked.session_id == "alice"


def test_a_yes_in_time_from_the_same_session_gives_the_status_answer() -> None:
    token = _question().to_payload()["suggestionToken"]
    reply = process_voice_turn(_turn("yes", token), now=NOW + timedelta(seconds=5), voice_config=ON)
    assert reply.message_code == "status" and reply.intent is not None and reply.intent.name == "status"


def test_a_no_does_nothing() -> None:
    token = _question().to_payload()["suggestionToken"]
    reply = process_voice_turn(_turn("no", token), now=NOW + timedelta(seconds=5), voice_config=ON)
    assert reply.message_code == "suggest_declined" and reply.intent is None


def test_a_late_yes_or_a_yes_from_another_session_is_not_an_answer() -> None:
    token = _question().to_payload()["suggestionToken"]
    late = process_voice_turn(_turn("yes", token), now=NOW + timedelta(seconds=60), voice_config=ON)
    other = process_voice_turn(_turn("yes", token, subject="bob"), now=NOW + timedelta(seconds=5), voice_config=ON)
    assert late.intent is None and other.intent is None
    assert late.message_code == "no_match" and other.message_code == "no_match"


def test_a_forged_or_broken_token_is_ignored() -> None:
    token = _question().to_payload()["suggestionToken"]
    body, _, signature = token.rpartition(".")
    flipped = ("1" if signature[0] == "0" else "0") + signature[1:]  # always a different signature
    for bad in (body + "." + flipped, "x", "", body, "a.b", "?" * 2000):
        assert decode_suggestion(bad) is None
        reply = process_voice_turn(_turn("yes", bad), now=NOW + timedelta(seconds=5), voice_config=ON)
        assert reply.intent is None


def test_a_token_is_not_read_when_the_option_is_off() -> None:
    token = _question().to_payload()["suggestionToken"]
    reply = process_voice_turn(_turn("yes", token), now=NOW + timedelta(seconds=5), voice_config=VoiceConfig())
    assert reply.intent is None


def test_a_stop_or_a_movement_is_never_offered() -> None:
    for text in ("stpo", "go hoem"):
        assert _question(text).suggestion is None


def test_the_question_is_in_the_language_of_the_turn() -> None:
    for language in LANGUAGES:
        reply = process_voice_turn(_turn("stauts", locale=language), now=NOW, voice_config=ON)
        assert reply.message_code == "suggest" and reply.text_language == language and "status" in reply.text


def test_the_configuration_file_switches_it_on_and_reports_what_it_ignores() -> None:
    config = parse_voice_config({"suggestions": {"enabled": True, "ttl_s": 20}})
    assert config.suggestions.enabled and config.suggestions.ttl_s == 20 and config.problems == ()
    assert not parse_voice_config({}).suggestions.enabled
    broken = parse_voice_config({"suggestions": {"enabled": "yes"}})
    assert not broken.suggestions.enabled and any("suggestions" in problem for problem in broken.problems)
    assert parse_voice_config({"suggestions": {"bogus": 1}}).problems


def test_the_wire_field_is_validated() -> None:
    turn = VoiceTurn.from_payload({"requestId": "r1", "transcript": "yes", "locale": "en", "suggestionToken": "abc"})
    assert turn.suggestion_token == "abc"
    for bad in (5, "x" * 2000):
        try:
            VoiceTurn.from_payload({"requestId": "r1", "transcript": "yes", "locale": "en", "suggestionToken": bad})
        except ValueError:
            continue
        raise AssertionError("a bad suggestionToken was accepted")
