# =============================================================================
# HYDRA-UMC-VOICE-UI - tests/test_speaker_risk_edges.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Edges of the enrolled voices (vectors of any scale, damaged stores, close voices) and of the risk table that can only be tightened."""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from hydra_umc_voice_ui.intent import INTENT_GO_HOME, INTENT_STATUS, INTENT_STOP
from hydra_umc_voice_ui.risk import LEVEL_INFORMATIVE, LEVEL_MOVEMENT, LEVEL_STOP, RISK_FILE_ENV, RiskTable, load_risk_table, parse_risk_table
from hydra_umc_voice_ui.speaker import MAX_STORE_BYTES, SpeakerError, SpeakerStore, clean_vector


def test_a_vector_is_scaled_to_unit_length_whatever_its_size() -> None:
    for scale in (1e-200, 1e-10, 1.0, 1e10, 1e200):
        cleaned = clean_vector([scale * (n + 1) for n in range(8)])
        assert math.isclose(math.sqrt(sum(v * v for v in cleaned)), 1.0, rel_tol=1e-9), scale


def test_a_huge_vector_keeps_its_direction_instead_of_collapsing_to_zeros() -> None:
    huge = clean_vector([1e200] * 8)
    assert all(v > 0 for v in huge)
    tiny = clean_vector([1e-200] * 8)
    assert huge == pytest.approx(tiny)


@pytest.mark.parametrize("raw", [None, "text", {}, [1] * 7, [1] * 513, [0] * 8, [True] * 8, ["1"] * 8, [1, 2, 3, 4, 5, 6, 7, float("nan")], [float("inf")] * 8])
def test_what_is_not_a_voice_vector_is_refused(raw: object) -> None:
    with pytest.raises(SpeakerError):
        clean_vector(raw)


def _vector(*head: float) -> list[float]:
    return [*head] + [0.0] * (8 - len(head))


def test_an_operator_is_found_by_voice_and_close_voices_are_not_told_apart(tmp_path: Path) -> None:
    store = SpeakerStore(tmp_path / "speakers.json", threshold=0.85, margin=0.05)
    assert store.identify(_vector(1)) is None
    store.enroll("ana", _vector(1, 0.1))
    store.enroll("luis", _vector(0, 1))
    assert store.aliases() == ["ana", "luis"]
    assert store.identify(_vector(1, 0.12)) == "ana"
    assert store.identify(_vector(0.05, 1)) == "luis"
    assert store.identify(_vector(1, 1)) is None  # halfway: below the threshold for both
    store.enroll("ana2", _vector(1, 0.11))
    assert store.identify(_vector(1, 0.105)) is None  # two operators too close to tell apart
    assert store.identify("not a vector") is None
    assert store.identify([1.0] * 9) is None  # another number of dimensions than the enrolled ones


def test_enrolling_checks_the_alias_the_dimensions_and_the_limit(tmp_path: Path) -> None:
    store = SpeakerStore(tmp_path / "speakers.json", max_speakers=2)
    for alias in ("", "has space", "x" * 129, None, 5):
        with pytest.raises(SpeakerError):
            store.enroll(alias, _vector(1))  # type: ignore[arg-type]
    store.enroll("a", _vector(1))
    store.enroll("b", _vector(0, 1))
    with pytest.raises(SpeakerError, match="enrolled already"):
        store.enroll("c", _vector(0, 0, 1))
    store.enroll("a", _vector(0, 0, 1))  # replacing one that is enrolled is not a new operator
    assert store.aliases() == ["a", "b"]
    with pytest.raises(SpeakerError, match="dimensions"):
        store.enroll("b", [1.0] * 9)


def test_forgetting_removes_the_vector_from_the_file(tmp_path: Path) -> None:
    path = tmp_path / "state" / "speakers.json"
    store = SpeakerStore(path)
    store.enroll("ana", _vector(1))
    assert "ana" in path.read_text(encoding="utf-8")
    assert store.forget("nobody") is False
    assert store.forget("ana") is True
    assert "ana" not in path.read_text(encoding="utf-8")
    assert store.aliases() == []
    assert not list(path.parent.glob("*.tmp"))


@pytest.mark.parametrize(
    "content",
    [b"not json", b"[]", b'{"speakers": []}', b'{"speakers": {"bad alias!": [1,2,3,4,5,6,7,8]}}', b'{"speakers": {"ana": "x"}}', b'{"speakers": {"ana": [0,0,0,0,0,0,0,0]}}'],
)
def test_a_damaged_store_holds_nobody(tmp_path: Path, content: bytes) -> None:
    path = tmp_path / "speakers.json"
    path.write_bytes(content)
    store = SpeakerStore(path)
    assert store.aliases() == []
    store.enroll("ana", _vector(1))  # and it can be written over
    assert store.aliases() == ["ana"]


def test_a_store_larger_than_the_limit_is_ignored(tmp_path: Path) -> None:
    path = tmp_path / "speakers.json"
    path.write_bytes(b" " * (MAX_STORE_BYTES + 1))
    assert SpeakerStore(path).aliases() == []


def test_the_risk_table_is_only_ever_raised() -> None:
    table = RiskTable()
    assert table.raised("nothing", LEVEL_MOVEMENT) is table
    assert table.raised(INTENT_STATUS, "bogus") is table
    assert table.raised(INTENT_GO_HOME, LEVEL_INFORMATIVE) is table  # never lowered
    assert table.raised(INTENT_STOP, LEVEL_STOP) is table  # same level: nothing to do
    raised = table.raised(INTENT_STATUS, LEVEL_MOVEMENT)
    assert raised.level_of(INTENT_STATUS) == LEVEL_MOVEMENT and raised.requires_confirmation(INTENT_STATUS)
    assert table.level_of(INTENT_STATUS) == LEVEL_INFORMATIVE  # the original table is untouched


def test_a_file_that_lowers_or_misnames_is_reported_entry_by_entry() -> None:
    table = parse_risk_table({"levels": {"go_home": "informative", "stop": 5, "ghost": "movement", "status": "stop"}})
    assert table.level_of(INTENT_GO_HOME) == LEVEL_MOVEMENT
    assert table.level_of(INTENT_STOP) == LEVEL_STOP
    assert table.level_of(INTENT_STATUS) == LEVEL_STOP
    assert len(table.problems) == 3


def test_a_named_file_that_is_missing_or_not_json_leaves_the_default(tmp_path: Path) -> None:
    missing = load_risk_table({RISK_FILE_ENV: str(tmp_path / "none.json")})
    assert "does not exist" in missing.problems[0] and missing.levels == RiskTable().levels
    broken = tmp_path / "broken.json"
    broken.write_text("{", encoding="utf-8")
    assert "cannot be read" in load_risk_table({RISK_FILE_ENV: str(broken)}).problems[0]
    good = tmp_path / "good.json"
    good.write_text(json.dumps({"levels": {"status": "movement"}}), encoding="utf-8")
    assert load_risk_table({RISK_FILE_ENV: str(good)}).requires_confirmation(INTENT_STATUS)
