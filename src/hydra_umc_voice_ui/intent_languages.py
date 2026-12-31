# =============================================================================
# HYDRA-UMC-VOICE-UI - src/hydra_umc_voice_ui/intent_languages.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0 - see LICENSE
# =============================================================================
"""The four spoken commands in the other seven languages of the project.

The English rules of `intent.py` stay as they are; the phrases here are an addition that `classify_intent` checks too, whatever the locale of
the turn is (a recognizer may hear another language than the one the person chose for the replies). Two things keep it safe:

* a phrase is only a command when it says the whole command (a verb that starts a mission *and* the word for mission; a verb of going *and*
  "home"), and words that are also small everyday words in a language ("para" in Spanish and Portuguese is a preposition) are never a stop
  by themselves, so an ordinary sentence is not read as an order;
* every language has its words of negation, and a command that is negated ("no pares", "ne t'arrête pas", "止めないで") is reported as
  negated, which the gateway answers with a request to say it again and never as the command it denies.

A stop that is read wrongly is a spoken stop and costs nothing; a movement that is read wrongly is not executed anyway, because starting a
mission and going home always need the confirmation of the primary device. What is added here changes only what is *understood*.
"""
from __future__ import annotations

import re

from .intent import (
    _RULES,
    INTENT_GO_HOME,
    INTENT_START_MISSION,
    INTENT_STATUS,
    INTENT_STOP,
    normalize_text,
)

_I = re.IGNORECASE

# A mission id that is a real name or number and not one of the small words that follow "start the mission".
_ID = r"(?:\s+(?!(?:{skip})\b)(?P<mission_id>\w+))?"

LANGUAGE_RULES: dict[str, tuple[tuple[str, re.Pattern[str]], ...]] = {
    "es": (
        (INTENT_START_MISSION, re.compile(r"\b(?:inicia|inicies|iniciar|empieza|empieces|empezar|comienza|comiences|comenzar|arranca|arrancar)\b(?:\s+\w+){0,3}?\s+misi[oó]n\b" + _ID.format(skip="ahora|para|la|una|por|de|con|y|otra|vez"), _I)),
        (INTENT_STOP, re.compile(r"\b(?:detente|det[eé]n|detened|deteneos|detengan|det[eé]nganse|detener|alto|frena|frenar|parar|par[aá]\s+(?:el\s+robot|ya|ahora))\b", _I)),
        (INTENT_STATUS, re.compile(r"\b(?:estado|situaci[oó]n)\b(?:\s+del\s+robot\s+(?P<robot_id>\d+))?", _I)),
        (INTENT_GO_HOME, re.compile(r"\b(?:vuelve|vuelvas|volver|regresa|regreses|regresar|ve|vayas|ir|vete)\s+(?:\w+\s+)?a\s+casa\b", _I)),
    ),
    "de": (
        (INTENT_START_MISSION, re.compile(r"\b(?:starte|starten|beginne|beginnen)\b(?:\s+\w+){0,3}?\s+(?:mission|auftrag)\b" + _ID.format(skip="jetzt|f[uü]r|die|eine|den|bitte|und|dann|noch|mal"), _I)),
        (INTENT_STOP, re.compile(r"\b(?:stopp|stoppe|stoppen|stop|halt|anhalten|abbrechen|brich\s+ab)\b", _I)),
        (INTENT_STATUS, re.compile(r"\b(?:status|zustand)\b(?:\s+von\s+roboter\s+(?P<robot_id>\d+))?", _I)),
        (INTENT_GO_HOME, re.compile(r"\b(?:fahr|fahre|fahren|geh|gehe|gehen|kehre|kehr|komm|kommen)\b(?:\s+\w+){0,2}?\s+(?:nach\s+hause|heim|in\s+die\s+ausgangsposition)\b|\b(?:nach\s+hause|heim)\s+(?:\w+\s+)?(?:fahr|fahre|fahren|geh|gehe|gehen|kommen)\b", _I)),
    ),
    "fr": (
        (INTENT_START_MISSION, re.compile(r"\b(?:d[eé]marre|d[eé]marrer|d[eé]marrez|lance|lancer|lancez|commence|commencer|commencez)\b(?:\s+\w+){0,3}?\s+mission\b" + _ID.format(skip="maintenant|pour|la|une|s'il|et|puis|encore"), _I)),
        (INTENT_STOP, re.compile(r"\b(?:arr[eê]te|arr[eê]ter|arr[eê]tez|stop|halte)\b", _I)),
        (INTENT_STATUS, re.compile(r"\b(?:[eé]tat|statut)\b(?:\s+du\s+robot\s+(?P<robot_id>\d+))?", _I)),
        (INTENT_GO_HOME, re.compile(r"\b(?:rentre|rentrer|rentrez|retourne|retourner|retournez|va|aller|allez)\b(?:\s+\w+){0,2}?\s+(?:[àa]\s+la\s+(?:maison|position\s+initiale))\b", _I)),
    ),
    "it": (
        (INTENT_START_MISSION, re.compile(r"\b(?:avvia|avviare|inizia|iniziare|comincia|cominciare)\b(?:\s+\w+){0,3}?\s+missione\b" + _ID.format(skip="ora|per|la|una|e|poi|ancora|adesso"), _I)),
        (INTENT_STOP, re.compile(r"\b(?:ferma|fermati|fermarti|fermare|stop|arresta|arrestati)\b", _I)),
        (INTENT_STATUS, re.compile(r"\b(?:stato|situazione)\b(?:\s+del\s+robot\s+(?P<robot_id>\d+))?", _I)),
        (INTENT_GO_HOME, re.compile(r"\b(?:torna|tornare|vai|andare|rientra|rientrare)\b(?:\s+\w+){0,2}?\s+(?:a\s+casa|alla\s+posizione\s+iniziale)\b", _I)),
    ),
    "pt": (
        (INTENT_START_MISSION, re.compile(r"\b(?:inicia|inicies|iniciar|come[cç]a|comeces|come[cç]ar|arranca|arrancar)\b(?:\s+\w+){0,3}?\s+miss[aã]o\b" + _ID.format(skip="agora|para|a|uma|e|depois|outra|vez"), _I)),
        (INTENT_STOP, re.compile(r"\b(?:pare|pares|parar|interrompe|interromper|stop|p[aá]ra\s+(?:o\s+rob[oô]|j[aá]|agora))\b", _I)),
        (INTENT_STATUS, re.compile(r"\b(?:estado|situa[cç][aã]o)\b(?:\s+do\s+rob[oô]\s+(?P<robot_id>\d+))?", _I)),
        (INTENT_GO_HOME, re.compile(r"\b(?:volta|volte|voltes|voltar|regressa|regresses|regressar|vai|vás|ir)\b(?:\s+\w+){0,2}?\s+(?:[àa]\s+casa|para\s+casa|[àa]\s+posi[cç][aã]o\s+inicial)\b", _I)),
    ),
    # Japanese and Chinese are written without spaces, so their phrases are looked for as they are.
    "ja": (
        (INTENT_START_MISSION, re.compile(r"(?:ミッション.{0,3}?(?:開始|スタート|始め)|(?:開始|スタート).{0,3}?ミッション)(?:\s*(?P<mission_id>[A-Za-z0-9]+))?")),
        (INTENT_STOP, re.compile(r"(?:止まれ|止まって|止めて|止めない|止まら|停止|ストップ|中止)")),
        (INTENT_STATUS, re.compile(r"(?:状態|ステータス)(?:.{0,6}?ロボット\s*(?P<robot_id>\d+))?")),
        (INTENT_GO_HOME, re.compile(r"(?:ホーム|家|基地)(?:に|へ)(?:帰|戻)|(?:帰|戻)(?:って|れ|る).{0,3}?(?:ホーム|家)")),
    ),
    "zh": (
        (INTENT_START_MISSION, re.compile(r"(?:开始|启动|执行).{0,4}?任务(?:\s*(?P<mission_id>[A-Za-z0-9]+))?")),
        (INTENT_STOP, re.compile(r"(?:停止|停下|急停|立即停|停一下|停一停)")),
        (INTENT_STATUS, re.compile(r"(?:状态|情况)(?:.{0,4}?机器人\s*(?P<robot_id>\d+))?")),
        (INTENT_GO_HOME, re.compile(r"(?:回家|返回(?:基地|家)|回到(?:基地|家)|回基地|(?:返回|回到)原位)")),
    ),
}

# The words of negation of each language, found in the whole sentence (a command with one of them is never run as it was said).
NEGATIONS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:no|nunca|jam[aá]s|sin)\b", _I),                            # Spanish
    re.compile(r"\b(?:nicht|nie|niemals|kein|keine|ohne)\b", _I),                # German
    re.compile(r"\b(?:ne|pas|jamais|sans)\b|\bn'", _I),                          # French ("ne", and "n'" once the apostrophe is a plain one)
    re.compile(r"\b(?:non|mai|senza)\b", _I),                                    # Italian
    re.compile(r"\b(?:n[aã]o|nunca|sem)\b", _I),                                 # Portuguese
    re.compile(r"(?:ないで|ません|しない|なくて|やめて|やめろ|不要)"),               # Japanese
    re.compile(r"(?:不要|别|不能|不可以|没有|不)"),                                # Chinese
)


def language_matches(text: str) -> list[tuple[str, dict[str, str]]]:
    """The intents of `text` in the seven added languages, as (name, entities), each name once (the phrase that says it with the most detail)."""
    found: dict[str, dict[str, str]] = {}
    for rules in LANGUAGE_RULES.values():
        for name, pattern in rules:
            match = pattern.search(text)
            if match is None:
                continue
            entities = {key: value for key, value in match.groupdict().items() if value is not None}
            if name not in found or len(entities) > len(found[name]):
                found[name] = entities
    return list(found.items())


def is_negated(text: str) -> bool:
    """Whether the sentence carries a word of negation of any of the added languages."""
    return any(pattern.search(text) is not None for pattern in NEGATIONS)


# --- a spoken stop wins over a negation that is not next to it -------------------------------------------------------------------------------

_WORD = re.compile(r"[\w']+")
_AFTER_STOP = re.compile(r"^(?:pas|jamais|nicht)$", _I)
_CJK_NEGATIONS = NEGATIONS[-2:]     # Japanese and Chinese: the negation is written inside the same run of characters
# what separates an exclamation from what follows it: in "no, stop!" the "no" does not deny the stop
_CLAUSE_BREAK = re.compile(r"[,.!?;:\u2026\u00a1\u00bf\u3001\u3002]+")
# words that may stand between a negation and the verb it denies ("do not ever stop", "ne t'arrête pas", "non ti fermare")
_BETWEEN = frozenset(("to", "the", "ever", "even", "yet", "me", "te", "t'", "ti", "se", "nos", "vos", "lo"))
_DENIERS = re.compile(r"^(?:not|never|dont|cannot|cant|wont|without|\w+n't|nicht|nie|niemals|kein|keine|ohne|ne|n'|pas|jamais|sans|mai|senza)$", _I)
# "no" is also what one shouts before a stop: in Spanish and Portuguese it only denies the forms of a negative order
_SOFT_DENIERS = re.compile(r"^(?:no|n[aã]o|nunca|jam[aá]s|sin|sem)$", _I)
_NEGATIVE_ORDER = re.compile(r"^(?:pares|pare|parar|parad|paren|parem|pareis|par[eé]is|detener|frenar|interrompe|interromper)\b", _I)
_ITALIAN_STOP = re.compile(r"^(?:ferm|arrest)", _I)
# words that are a stop only when they are all that is said: "para" inside a sentence is a preposition
_BARE_WORD = r"(?:para|pára|parad|paraos|párense|parense|paren|parem|páralo|paralo|párate|parate|quietos?|basta|freeze)"
# what is shouted or asked around that word without making it part of a sentence
_BARE_CALL = r"(?:por\s+favor|oye|oiga|eh|ey|ei|olha)"
_BARE_MORE = r"(?:todo|todos|tudo|ya|así|asi|ahora|mismo|inmediatamente|imediatamente|de\s+inmediato|la\s+misi[oó]n|(?:(?:el|los|os)\s+)?(?:robot|rob[oô])s?(?:\s+\d+)?)"
_BARE_STOP = re.compile(
    rf"(?:(?:{_BARE_CALL}\s+)*{_BARE_WORD}(?:\s+(?:{_BARE_WORD}|{_BARE_CALL}|{_BARE_MORE}))*|停|止めろ|とまれ)",
    _I,
)


def _stop_patterns() -> list[re.Pattern[str]]:
    patterns = [pattern for name, pattern in _RULES if name == INTENT_STOP]
    for rules in LANGUAGE_RULES.values():
        patterns.extend(pattern for name, pattern in rules if name == INTENT_STOP)
    return patterns


def _denied(before: list[str], stop_word: str) -> bool:
    """Whether the word right before the stop (past a filler or two) denies it."""
    words = list(before)
    for _ in range(2):
        if words and words[-1].lower() in _BETWEEN:
            words.pop()
    if not words:
        return False
    word = words[-1]
    if _DENIERS.match(word):
        return True
    if word.lower() == "non":
        return _ITALIAN_STOP.match(stop_word) is not None
    return _SOFT_DENIERS.match(word) is not None and _NEGATIVE_ORDER.match(stop_word) is not None


def stop_requested(text: str) -> bool:
    """Whether `text` says a stop that nothing next to it denies: "No, stop!", "no no stop", "stop the mission status" and a bare "¡Para!" ask for a
    stop; "don't stop", "no pares", "ne t'arrête pas" and "止めないで" do not. The text keeps its punctuation: each clause is read on its own, and in
    doubt it is a stop (a stop read wrongly costs nothing)."""
    for clause in _CLAUSE_BREAK.split(text):
        clause = normalize_text(clause)
        if not clause:
            continue
        if _BARE_STOP.fullmatch(clause):
            return True
        for pattern in _stop_patterns():
            for match in pattern.finditer(clause):
                after = _WORD.findall(clause[match.end():])[:1]
                if after and _AFTER_STOP.fullmatch(after[0]):
                    continue
                if _denied(_WORD.findall(clause[:match.start()]), match.group(0)):
                    continue
                around = clause[max(0, match.start() - 3):match.end() + 4]
                if not clause.isascii() and any(negation.search(around) is not None for negation in _CJK_NEGATIONS):
                    continue
                return True
    return False
