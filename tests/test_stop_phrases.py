# =============================================================================
# HYDRA-UMC-VOICE-UI - tests/test_stop_phrases.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0 - see LICENSE
# =============================================================================
"""The ordinary ways of asking for a stop, the alarm "no" before it, and the phrases the replies themselves suggest."""
import pytest

from hydra_umc_voice_ui.intent import INTENT_GO_HOME, INTENT_STOP, classify_intent

BARE = [
    "para", "¡Para!", "para para para", "para todo", "páralo", "para la misión", "paren", "quieto", "basta", "stoppe", "para tudo",
    "停", "止めろ", "とまれ", "freeze",
    "por favor para", "oye para", "para por favor", "para los robots", "para inmediatamente", "parad", "pára", "parem",
    "basta así", "停一下", "停一停", "detened",
]
ALARM = [
    "No, stop!", "no no stop", "no stop", "no, para el robot", "no, detente", "non, arrête!", "no, ferma", "não, pare", "不行，停止",
    "I cannot see, stop", "can't you stop", "No, para",
]
DENIED = ["do not stop", "don't stop", "never ever stop", "no pares", "não pare", "nicht stoppen", "ne t'arrête pas", "non ti fermare", "不要停止", "止めないで", "不要停一下", "no paréis"]
SUGGESTED_HOME = ["volte à posição inicial", "torna alla posizione iniziale", "返回原位", "retournez à la position initiale", "fahre in die Ausgangsposition", "vuelve a casa"]


@pytest.mark.parametrize("phrase", BARE + ALARM)
def test_a_stop_is_requested(phrase: str) -> None:
    result = classify_intent(phrase)
    assert result.stop_requested is True, phrase
    assert any(match.name == INTENT_STOP for match in result.matches), phrase


@pytest.mark.parametrize("phrase", DENIED)
def test_a_denied_stop_is_not_requested(phrase: str) -> None:
    assert classify_intent(phrase).stop_requested is False, phrase


@pytest.mark.parametrize("phrase", ["para qué sirve esto", "por favor para el lunes", "oye para mañana", "para los robots nuevos quiero un informe"])
def test_para_inside_a_sentence_is_not_a_stop(phrase: str) -> None:
    assert classify_intent(phrase).stop_requested is False, phrase


@pytest.mark.parametrize("phrase", SUGGESTED_HOME)
def test_a_suggested_phrase_is_understood(phrase: str) -> None:
    assert [match.name for match in classify_intent(phrase).matches] == [INTENT_GO_HOME], phrase
