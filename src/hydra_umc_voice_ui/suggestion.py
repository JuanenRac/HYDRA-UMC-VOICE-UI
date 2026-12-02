# =============================================================================
# HYDRA-UMC-VOICE-UI - src/hydra_umc_voice_ui/suggestion.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""A near miss of a spoken command becomes a QUESTION ("did you mean ...?"), never an action.

The rules of `intent.py` decide what was said; a model only talks. When a transcript matches no rule but is one or two letters away from a phrase of a
closed vocabulary ("stauts" for "status"), this module offers that phrase back as a question with a short life. The person answers yes or no; only a
yes inside the time limit, from the same session that was asked, gives the intent, and the intent still goes through the gateway like any other (its
risk level, its confirmation).

What it will never do:

- suggest a movement or a stop: only an action whose level in the risk table is `informative` can be offered, and the default vocabulary holds `status`
  alone. A stop that is asked after a delay can come too late, and a movement is never carried out on a guess;
- suggest after a negation ("not stauts"), or between two phrases that look equally close (the person is asked to say it again);
- keep a question for ever: the question carries its own expiry and a late yes is `expired`;
- answer for another session: the question belongs to one session and the same words from another one are `other_session`. There is no global
  "pending question": the caller keeps the `Suggestion` it was given, per session.

The switch is `enabled` and it is OFF by default. The vocabulary, the closeness needed (`cutoff`) and the life of a question (`ttl_s`) come from the
configuration (`parse_suggestion_policy`). Nothing here raises for text it does not understand: it offers nothing.
"""
from __future__ import annotations

import difflib
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .intent import _APOSTROPHES, _NEGATION as _ENGLISH_NEGATION, INTENT_STATUS, Intent, classify_intent, normalize_text
from .risk import LEVEL_INFORMATIVE, RiskTable

DEFAULT_VOCABULARY: dict[str, tuple[str, ...]] = {INTENT_STATUS: ("status",)}
MAX_PHRASES = 64
MAX_PHRASE_CHARS = 40
MAX_ANSWER_CHARS = 64
YES_WORDS = frozenset({"yes", "yeah", "yep", "correct", "right", "si", "sí", "ja", "oui", "sim", "はい", "是", "对", "對"})
NO_WORDS = frozenset({"no", "nope", "nein", "non", "não", "nao", "wrong", "いいえ", "不", "否"})
_NEGATION = re.compile(r"\b(?:not|never|no|dont|cannot|cant|wont|without|nicht|nunca|jamais|nao|não|mai)\b", re.IGNORECASE)
_WORD = re.compile(r"\w+", re.UNICODE)
_KNOWN_KEYS = {"enabled", "cutoff", "ttl_s", "vocabulary"}

ACCEPTED = "accepted"
DECLINED = "declined"
EXPIRED = "expired"
OTHER_SESSION = "other_session"
UNCLEAR = "unclear"


class SuggestionConfigError(ValueError):
    """The suggestion policy cannot be used."""


@dataclass(frozen=True)
class SuggestionPolicy:
    enabled: bool = False
    # how alike two words must be, from 0 to 1 (difflib ratio): a stricter cutoff offers less
    cutoff: float = 0.8
    ttl_s: float = 15.0
    vocabulary: dict[str, tuple[str, ...]] = field(default_factory=lambda: dict(DEFAULT_VOCABULARY))

    def __post_init__(self) -> None:
        if not isinstance(self.enabled, bool):
            raise SuggestionConfigError("enabled must be true or false")
        for name, value, low, high in (("cutoff", self.cutoff, 0.5, 1.0), ("ttl_s", self.ttl_s, 1.0, 120.0)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
                raise SuggestionConfigError(f"{name} must be a number from {low} to {high}")
        if not isinstance(self.vocabulary, dict) or not self.vocabulary:
            raise SuggestionConfigError("vocabulary must be an object with at least one action")
        for intent, phrases in self.vocabulary.items():
            if not isinstance(intent, str) or not isinstance(phrases, (list, tuple)) or not 1 <= len(phrases) <= MAX_PHRASES:
                raise SuggestionConfigError(f"vocabulary.{intent}: a list of 1 to {MAX_PHRASES} phrases")
            for phrase in phrases:
                if not isinstance(phrase, str) or not 3 <= len(phrase.strip()) <= MAX_PHRASE_CHARS or len(_WORD.findall(phrase)) != 1:
                    raise SuggestionConfigError(f"vocabulary.{intent}: a phrase is one word of 3 to {MAX_PHRASE_CHARS} characters")


def parse_suggestion_policy(raw: object) -> SuggestionPolicy:
    if not isinstance(raw, dict) or set(raw) - _KNOWN_KEYS:
        raise SuggestionConfigError(f"the policy is an object with only {', '.join(sorted(_KNOWN_KEYS))}")
    kwargs = dict(raw)
    if "vocabulary" in kwargs and isinstance(kwargs["vocabulary"], dict):
        kwargs["vocabulary"] = {name: tuple(phrases) if isinstance(phrases, list) else phrases for name, phrases in kwargs["vocabulary"].items()}
    return SuggestionPolicy(**kwargs)


@dataclass(frozen=True)
class Suggestion:
    """The question that was asked: kept by the caller, for one session."""

    session_id: str
    intent_name: str
    phrase: str
    expires_at: datetime


@dataclass(frozen=True)
class SuggestionAnswer:
    outcome: str
    intent: Intent | None = None


def _key(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold().strip()


def suggest(text: str, session_id: str, now: datetime, policy: SuggestionPolicy, risk: RiskTable | None = None) -> Suggestion | None:
    """The question to ask for a transcript that no rule understood, or None. Never raises."""
    try:
        return _suggest(text, session_id, now, policy, risk if risk is not None else RiskTable())
    except Exception:  # noqa: BLE001 - nothing offered is the safe answer
        return None


def _suggest(text: str, session_id: str, now: datetime, policy: SuggestionPolicy, risk: RiskTable) -> Suggestion | None:
    if not policy.enabled or not isinstance(text, str) or not session_id or len(text) > 256:
        return None
    if not classify_intent(text).is_no_match:
        return None  # a rule understood it: the gateway decides, nothing is guessed
    cleaned = normalize_text(text)
    plain = unicodedata.normalize("NFKC", cleaned)
    plain = _APOSTROPHES.sub("'", plain)
    if _ENGLISH_NEGATION.search(plain) or _NEGATION.search(plain):
        return None
    candidates: dict[str, tuple[float, str]] = {}
    for intent, phrases in policy.vocabulary.items():
        if risk.level_of(intent) != LEVEL_INFORMATIVE:
            continue  # only what is read-only can be offered
        for phrase in phrases:
            target = _key(phrase)
            for word in _WORD.findall(plain):
                ratio = difflib.SequenceMatcher(None, _key(word), target).ratio()
                if ratio >= policy.cutoff and (intent not in candidates or ratio > candidates[intent][0]):
                    candidates[intent] = (ratio, phrase)
    if not candidates:
        return None
    ranked = sorted(candidates.items(), key=lambda item: -item[1][0])
    if len(ranked) > 1 and ranked[0][1][0] - ranked[1][1][0] < 0.05:
        return None  # two actions look equally close: ask to say it again, do not choose
    intent, (_, phrase) = ranked[0]
    return Suggestion(session_id, intent, phrase, now + timedelta(seconds=policy.ttl_s))


def answer_suggestion(suggestion: Suggestion, text: str, session_id: str, now: datetime) -> SuggestionAnswer:
    """What the answer to the question means. Only a yes, in time and from the same session, gives the intent."""
    if session_id != suggestion.session_id:
        return SuggestionAnswer(OTHER_SESSION)
    if now >= suggestion.expires_at:
        return SuggestionAnswer(EXPIRED)
    if not isinstance(text, str) or len(text) > MAX_ANSWER_CHARS:
        return SuggestionAnswer(UNCLEAR)
    words = set(_WORD.findall(_key(unicodedata.normalize("NFKC", text))))
    said_yes, said_no = bool(words & YES_WORDS), bool(words & NO_WORDS)
    if said_yes and said_no:
        return SuggestionAnswer(UNCLEAR)  # "yes no" is not an answer
    if said_no:
        return SuggestionAnswer(DECLINED)
    if said_yes:
        return SuggestionAnswer(ACCEPTED, Intent(name=suggestion.intent_name))
    return SuggestionAnswer(UNCLEAR)
