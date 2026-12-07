"""game.py のテスト.

T-040: 難易度の表と変形の値（DES-017）. 対応: REQ-008（AC-008-1）, REQ-014（AC-014-1）.
T-042: 1回分の問題の作成 build_round（DES-018）.
       対応: REQ-003, REQ-004（AC-004-1）, REQ-006（AC-006-3）, REQ-014, NFR-003.
"""

import numpy as np
import pytest

import game
import imaging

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


# ---------------------------------------------------------------------------
# T-042: build_round（DES-018）
# ---------------------------------------------------------------------------

BG_COLOR = (40, 120, 60)  # 背景の色（BGR）. 対象の赤と大きく違う緑系
OBJ_COLOR = (0, 0, 255)  # 対象の色（BGR）. 赤


def _background(height=200, width=300):
    """単色の背景（BGR, uint8）."""
    return np.full((height, width, 3), BG_COLOR, dtype=np.uint8)


def _object(size=40):
    """赤い円の対象（BGRA, uint8）. 円の外側は透過."""
    obj = np.zeros((size, size, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:size, 0:size]
    center = (size - 1) / 2
    inside = (xx - center) ** 2 + (yy - center) ** 2 <= (size / 2) ** 2
    obj[inside] = (*OBJ_COLOR, 255)
    return obj


def _params(scale=1.0, angle_deg=0.0, hue_shift_deg=0.0, chameleon_alpha=0.0):
    return game.TransformParams(
        scale=scale,
        angle_deg=angle_deg,
        hue_shift_deg=hue_shift_deg,
        chameleon_alpha=chameleon_alpha,
    )


def _build(background=None, obj=None, params=None, seed=0, name="red_circle.png"):
    background = _background() if background is None else background
    obj = _object() if obj is None else obj
    params = _params() if params is None else params
    return game.build_round(background, name, obj, params, np.random.default_rng(seed))


def _color_distance(a, b):
    return float(np.linalg.norm(np.asarray(a, dtype=float) - np.asarray(b, dtype=float)))


PARAM_CASES = [
    _params(),
    _params(scale=0.5, angle_deg=30.0, hue_shift_deg=20.0),
    _params(scale=0.8, angle_deg=200.0, hue_shift_deg=-60.0, chameleon_alpha=0.7),
]


def test_req_004_ac_004_1_sample_is_untransformed_object():
    """REQ-004 AC-004-1: sample は変形前の対象画像と一致する（変形・カメレオンをしても）."""
    obj = _object()
    original = obj.copy()
    round_ = _build(obj=obj, params=_params(scale=0.5, angle_deg=45.0, hue_shift_deg=40.0, chameleon_alpha=0.7))
    np.testing.assert_array_equal(round_.sample, original)


def test_req_004_sample_is_a_copy():
    """REQ-004 / DES-018: sample は obj のコピーで, 呼び出し後に obj を変えても影響しない."""
    obj = _object()
    round_ = _build(obj=obj)
    expected = round_.sample.copy()
    obj[:] = 0
    np.testing.assert_array_equal(round_.sample, expected)


def test_req_003_round_keeps_name_and_params():
    """REQ-003 / DES-018: Round に対象のファイル名と変形の値が入る."""
    params = _params(scale=0.5, angle_deg=30.0, hue_shift_deg=20.0, chameleon_alpha=0.5)
    round_ = _build(params=params, name="cat.png")
    assert round_.object_name == "cat.png"
    assert round_.params == params


@pytest.mark.parametrize("params", PARAM_CASES)
@pytest.mark.parametrize("seed", range(10))
def test_req_003_answer_rect_inside_background(params, seed):
    """REQ-003 AC-003-1: answer_rect は背景の内側にあり, 探索画像は背景と同じ大きさの BGR uint8."""
    background = _background()
    round_ = _build(background=background, params=params, seed=seed)
    rect = round_.answer_rect
    height, width = background.shape[:2]
    assert isinstance(rect, imaging.Rect)
    assert 0 <= rect.x and 0 <= rect.y
    assert rect.w >= 1 and rect.h >= 1
    assert rect.x + rect.w <= width and rect.y + rect.h <= height
    assert round_.search_image.shape == background.shape
    assert round_.search_image.dtype == np.uint8


def test_req_003_ac_003_4_large_object_fits_inside_background():
    """REQ-003 AC-003-4: 背景より大きい対象も背景の内側に収めて合成する."""
    background = _background(height=60, width=80)
    round_ = _build(background=background, obj=_object(size=150))
    rect = round_.answer_rect
    assert rect.x + rect.w <= 80 and rect.y + rect.h <= 60


def test_req_003_object_is_drawn_inside_answer_rect():
    """REQ-003: 正解範囲の中に対象（赤）が合成されている."""
    round_ = _build()
    rect = round_.answer_rect
    center = round_.search_image[rect.y + rect.h // 2, rect.x + rect.w // 2]
    np.testing.assert_array_equal(center, np.array(OBJ_COLOR, dtype=np.uint8))


@pytest.mark.parametrize("params", PARAM_CASES)
def test_nfr_003_same_seed_gives_same_round(params):
    """NFR-003: 同じ引数・同じ種なら, 探索画像と正解範囲が同じになる."""
    first = _build(params=params, seed=42)
    second = _build(params=params, seed=42)
    np.testing.assert_array_equal(first.search_image, second.search_image)
    assert first.answer_rect == second.answer_rect
    assert first.target_color == second.target_color


def test_req_006_ac_006_3_background_is_not_modified():
    """REQ-006 AC-006-3: build_round は引数の背景を書き換えない."""
    background = _background()
    original = background.copy()
    _build(background=background, seed=1)
    _build(background=background, seed=2)
    np.testing.assert_array_equal(background, original)


def test_req_006_ac_006_3_previous_object_does_not_remain():
    """REQ-006 AC-006-3: 2回続けて作っても, 2回目の探索画像に1回目の対象は残らない.

    2回目の正解範囲の外側は, すべて元の背景と同じ画素値でなければならない.
    """
    background = _background()
    first = _build(background=background, seed=1)
    second = _build(background=background, seed=2)
    assert first.answer_rect != second.answer_rect  # 位置が違うことを前提にする

    rect = second.answer_rect
    outside = np.ones(background.shape[:2], dtype=bool)
    outside[rect.y : rect.y + rect.h, rect.x : rect.x + rect.w] = False
    np.testing.assert_array_equal(second.search_image[outside], background[outside])


def test_req_014_target_color_is_object_mean_color_without_chameleon():
    """REQ-014 / DES-018: カメレオンなし・色相変化なしなら target_color は対象の色（赤）."""
    round_ = _build(params=_params(chameleon_alpha=0.0))
    assert _color_distance(round_.target_color, OBJ_COLOR) <= 1.0


@pytest.mark.parametrize("alpha", [0.3, 0.5, 0.7])
def test_req_014_chameleon_makes_target_color_closer_to_surrounding(alpha):
    """REQ-014: α > 0 のとき, α = 0 より target_color が周辺の背景色に近い."""
    background = _background()
    without = _build(background=background, params=_params(chameleon_alpha=0.0), seed=7)
    with_chameleon = _build(background=background, params=_params(chameleon_alpha=alpha), seed=7)
    assert with_chameleon.answer_rect == without.answer_rect  # 同じ種なら同じ位置

    surrounding = imaging.surrounding_color(background, with_chameleon.answer_rect)
    assert _color_distance(with_chameleon.target_color, surrounding) < _color_distance(
        without.target_color, surrounding
    )
