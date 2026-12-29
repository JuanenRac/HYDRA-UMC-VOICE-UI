# =============================================================================
# HYDRA-UMC-VOICE-UI - src/hydra_umc_voice_ui/intent.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0 - see LICENSE
# =============================================================================
"""Real, rule-based intent/entity parsing over already-transcribed text.

Honestly a rule-based NLU parser (regex over a small real command
vocabulary for fleet voice control), not a trained ML model - v0 for the
same reason index.py in the sibling HYDRA-UMC-DOCS-QA is real TF-IDF and
not an embedding model: a real, testable kernel today that a future
ML-based intent classifier can replace behind the same `parse_intent()`
contract.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

INTENT_START_MISSION = "start_mission"
INTENT_STOP = "stop"
INTENT_STATUS = "status"
INTENT_GO_HOME = "go_home"
# a question about an error code: read only, answered from the documentation (queries.py)
INTENT_QUERY_ERROR = "query_error"
# a question about how a node or a motor is doing: read only, answered by the server from the verdicts of the anomaly detector (node_query.py)
INTENT_QUERY_NODE = "query_node"


@dataclass(frozen=True)
class Intent:
    name: str
    entities: dict[str, str] = field(default_factory=dict)


_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        INTENT_START_MISSION,
        # "start ... mission" with at most three words in between, and a mission
        # id that is not a filler word ("start the mission now" has no id)
        re.compile(
            r"\bstart\b(?:\s+\w+){0,3}?\s+mission\b"
            r"(?:\s+(?!(?:now|for|the|a|an|please|to|at|on|in|with|and|then|again|immediately)\b)(?P<mission_id>\w+))?",
            re.IGNORECASE,
        ),
    ),
    (INTENT_STOP, re.compile(r"\b(stop|halt|abort)\b", re.IGNORECASE)),
    (
        INTENT_STATUS,
        re.compile(r"\bstatus\b(?:\s+of\s+robot\s+(?P<robot_id>\d+))?", re.IGNORECASE),
    ),
    (INTENT_GO_HOME, re.compile(r"\bgo\s+home\b", re.IGNORECASE)),
)


def parse_intent(text: str) -> Intent | None:
    """Match `text` against the real rule set, first match wins.

    Returns `None` for real, honest non-matches - never a guessed intent
    for text this rule set genuinely doesn't cover.
    """
    for name, pattern in _RULES:
        match = pattern.search(text)
        if match is None:
            continue
        entities = {key: value for key, value in match.groupdict().items() if value is not None}
        return Intent(name=name, entities=entities)
    return None


# "robot" is deliberately NOT stripped here even though it reads like an
# address/vocative filler ("hey robot, ...") - the STATUS rule's own
# pattern requires the literal word "robot" to capture robot_id ("status
# of robot 3"), and every rule below already tolerates a leading/trailing
# "robot" via .search() without stripping it. Stripping it used to silently
# destroy the robot_id entity: classify_intent("status of robot 42") lost
# entities={} where parse_intent() (which never normalizes) still returned
# {"robot_id": "42"} - a real regression only classify_intent's callers hit.
_FILLER_WORDS = re.compile(r"\b(please|kindly|could you|can you|would you|hey)\b", re.IGNORECASE)
_PUNCTUATION_NOISE = re.compile(r"[!?.,;:]+")
_WHITESPACE = re.compile(r"\s+")


def normalize_text(text: str) -> str:
    """Real, deterministic normalization applied before ambiguity-aware
    classification (see `classify_intent` below) - never applied to the
    legacy `parse_intent` above, which stays exactly as tested.

    Unicode NFKC collapses compatibility forms a real speech-to-text
    transcript can emit (e.g. full-width Latin letters from certain
    input pipelines) to their ordinary ASCII equivalent, so a command
    that's semantically identical to a known rule but encoded
    differently is never treated as an honest non-match. Punctuation
    noise and common filler phrases ("please", "could you", ...) are
    stripped so they can never coincidentally shift which rule matches
    a real transcript.
    """
    normalized = unicodedata.normalize("NFKC", text)
    normalized = _PUNCTUATION_NOISE.sub(" ", normalized)
    normalized = _FILLER_WORDS.sub(" ", normalized)
    return _WHITESPACE.sub(" ", normalized).strip()


# A command that is negated ("do not start the mission", "never stop") must not
# be turned into the command it denies; the caller asks the operator to rephrase.
# Recognizers and phone keyboards write the apostrophe of "don't" in several
# ways; they are all read as a plain one before looking for a negation.
_APOSTROPHES = re.compile("[‘’‛ʼʹ′´`]")
_NEGATION = re.compile(r"\b(?:not|never|no|dont|cannot|cant|wont|without|\w+n't)\b", re.IGNORECASE)


@dataclass(frozen=True)
class IntentClassification:
    """The real, honest outcome of `classify_intent()` - exactly one of
    three real cases a caller must handle distinctly: no rule matched,
    exactly one rule matched, or more than one rule matched (a real,
    reportable ambiguity - never silently resolved to whichever rule
    happens to be declared first)."""

    matches: tuple[Intent, ...]
    # True when the text contains a negation word next to a recognized command
    negated: bool = False
    # True when a stop is said and no negation is next to it (intent_languages.stop_requested); the gateway lets that stop win over a far
    # negation and over an ambiguity when wake.stopWins is on
    stop_requested: bool = False

    @property
    def is_no_match(self) -> bool:
        return len(self.matches) == 0

    @property
    def is_unambiguous(self) -> bool:
        return len(self.matches) == 1

    @property
    def is_ambiguous(self) -> bool:
        return len(self.matches) > 1


def classify_intent(text: str) -> IntentClassification:
    """Real, ambiguity-aware intent classification: normalizes `text`
    (see `normalize_text`), then checks EVERY rule - not first-match-wins
    like `parse_intent` - and reports every one that genuinely matches.
    A real voice transcript that matches more than one rule (e.g. a
    phrase containing both "stop" and "status") is a real, honest
    ambiguity a caller (see gateway.py's `process_voice_turn`) must ask
    the operator to clarify, never silently resolve on its own.
    """
    # the phrases of the seven other languages are an addition (see intent_languages.py); imported here because that module needs the names above
    from .intent_languages import is_negated, language_matches, stop_requested
    from .node_query import node_query_matches
    from .queries import query_matches

    normalized = normalize_text(text)
    matches: list[Intent] = []
    for name, pattern in _RULES:
        match = pattern.search(normalized)
        if match is None:
            continue
        entities = {key: value for key, value in match.groupdict().items() if value is not None}
        matches.append(Intent(name=name, entities=entities))
    plain = _APOSTROPHES.sub("'", normalized)
    for name, entities in language_matches(plain):
        known = next((index for index, match in enumerate(matches) if match.name == name), None)
        if known is None:
            matches.append(Intent(name=name, entities=entities))
        elif len(entities) > len(matches[known].entities):
            matches[known] = Intent(name=name, entities=entities)   # the same command, said with more detail (a robot number the English rule did not read)
    question = query_matches(plain)
    if question is not None:
        # "what does the status 0x05 mean" asks about a code; it is not a request for the status of the robot
        matches = [match for match in matches if match.name != INTENT_STATUS]
        matches.append(Intent(name=INTENT_QUERY_ERROR, entities=question))
    node_question = node_query_matches(plain)
    if node_question is not None:
        # "how is motor 3" asks about a node; the word "status" or "estado" in it is not a request for the status of the robot
        matches = [match for match in matches if match.name != INTENT_STATUS]
        matches.append(Intent(name=INTENT_QUERY_NODE, entities=node_question))
    # read from the words as said, punctuation included: a bare "para" is a stop, and so is "no, stop!"
    stop = stop_requested(_APOSTROPHES.sub("'", unicodedata.normalize("NFKC", text)))
    if stop and not any(match.name == INTENT_STOP for match in matches):
        matches.append(Intent(name=INTENT_STOP))
    return IntentClassification(
        matches=tuple(matches),
        negated=bool(matches) and (_NEGATION.search(plain) is not None or is_negated(plain)),
        stop_requested=stop,
    )
