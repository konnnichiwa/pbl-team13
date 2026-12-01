"""game.py のテスト.

T-040: 難易度の表と変形の値（DES-017）. 対応: REQ-008（AC-008-1）, REQ-014（AC-014-1）.
"""

import numpy as np
import pytest

import game

# requirements.md v1.0 REQ-008 の表（仕様の値. 実装の DIFFICULTY_TABLE とは独立に書く）
# 値の範囲は両端を含む. 範囲ではなく1つの値のものは (値, 値) と書く.
REQ_008_TABLE = {
    "easy": {
        "scale": (0.8, 1.0),
        "angle_deg": (0.0, 0.0),
        "hue_shift_deg": (0.0, 0.0),
        "chameleon_alpha": 0.3,
    },
    "normal": {
        "scale": (0.5, 0.8),
        "angle_deg": (-45.0, 45.0),
        "hue_shift_deg": (-30.0, 30.0),
        "chameleon_alpha": 0.5,
    },
    "hard": {
        "scale": (0.3, 0.5),
        "angle_deg": (0.0, 360.0),
        "hue_shift_deg": (-90.0, 90.0),
        "chameleon_alpha": 0.7,
    },
}

DIFFICULTIES = ["easy", "normal", "hard"]
TRIALS = 100


def _sample_many(difficulty_value, chameleon, seed=0, trials=TRIALS):
    difficulty = game.Difficulty(difficulty_value)
    rng = np.random.default_rng(seed)
    return [game.sample_params(difficulty, chameleon, rng) for _ in range(trials)]


def test_req_008_difficulty_enum_values():
    """REQ-008: 難易度は easy / normal / hard の3段階（design.md 3章 Difficulty）."""
    assert [d.value for d in game.Difficulty] == DIFFICULTIES


def test_req_008_table_has_all_difficulties():
    """REQ-008: DIFFICULTY_TABLE は3つの難易度すべてを持つ（DES-017）."""
    assert set(game.DIFFICULTY_TABLE.keys()) == set(game.Difficulty)


@pytest.mark.parametrize("difficulty_value", DIFFICULTIES)
def test_req_008_returns_transform_params(difficulty_value):
    """REQ-008: sample_params は TransformParams を返す（DES-017）."""
    params = _sample_many(difficulty_value, chameleon=False, trials=1)[0]
    assert isinstance(params, game.TransformParams)


@pytest.mark.parametrize("difficulty_value", DIFFICULTIES)
@pytest.mark.parametrize("field", ["scale", "angle_deg", "hue_shift_deg"])
def test_req_008_ac_008_1_values_within_table_range(difficulty_value, field):
    """REQ-008 AC-008-1: 100回選んだ変形の値がすべて表の範囲内（両端を含む）."""
    low, high = REQ_008_TABLE[difficulty_value][field]
    for chameleon in (False, True):
        values = [getattr(p, field) for p in _sample_many(difficulty_value, chameleon)]
        out_of_range = [v for v in values if not (low <= v <= high)]
        assert out_of_range == [], (
            f"{difficulty_value}.{field} が範囲 [{low}, {high}] の外: {out_of_range[:5]}"
        )


@pytest.mark.parametrize("difficulty_value", ["normal", "hard"])
@pytest.mark.parametrize("field", ["scale", "angle_deg", "hue_shift_deg"])
def test_req_008_ac_008_1_values_are_random_within_range(difficulty_value, field):
    """REQ-008 AC-008-1: 範囲を持つ値は毎回同じではなく, 範囲からランダムに選ばれる."""
    values = [getattr(p, field) for p in _sample_many(difficulty_value, chameleon=False)]
    assert len(set(values)) > 1


@pytest.mark.parametrize("difficulty_value", DIFFICULTIES)
def test_req_014_ac_014_1_chameleon_off_alpha_is_zero(difficulty_value):
    """REQ-014 AC-014-1: カメレオンモード OFF のとき chameleon_alpha = 0."""
    alphas = [p.chameleon_alpha for p in _sample_many(difficulty_value, chameleon=False)]
    assert all(a == 0.0 for a in alphas)


@pytest.mark.parametrize("difficulty_value", DIFFICULTIES)
def test_req_014_chameleon_on_alpha_matches_table(difficulty_value):
    """REQ-014 / REQ-008: カメレオンモード ON のとき chameleon_alpha は表の同化率."""
    expected = REQ_008_TABLE[difficulty_value]["chameleon_alpha"]
    alphas = [p.chameleon_alpha for p in _sample_many(difficulty_value, chameleon=True)]
    assert all(a == pytest.approx(expected) for a in alphas)


@pytest.mark.parametrize("difficulty_value", DIFFICULTIES)
@pytest.mark.parametrize("chameleon", [False, True])
def test_req_008_same_seed_gives_same_values(difficulty_value, chameleon):
    """REQ-008 / NFR-003: 同じ乱数の種なら同じ値の列になる."""
    first = _sample_many(difficulty_value, chameleon, seed=123)
    second = _sample_many(difficulty_value, chameleon, seed=123)
    assert first == second
