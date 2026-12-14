"""game.py のテスト.

T-040: 難易度の表と変形の値（DES-017）. 対応: REQ-008（AC-008-1）, REQ-014（AC-014-1）.
T-042: 1回分の問題の作成 build_round（DES-018）.
       対応: REQ-003, REQ-004（AC-004-1）, REQ-006（AC-006-3）, REQ-014, NFR-003.
T-044: Game の開始・回答・記録（DES-019）.
       対応: REQ-002（AC-002-2）, REQ-005（AC-005-1, AC-005-2）, REQ-006（AC-006-1, AC-006-2）,
       REQ-008（AC-008-2）, REQ-010（AC-010-1, AC-010-2）, REQ-012（AC-012-1）, NFR-003.
T-046: Game のヒント・設定変更（DES-019）.
       対応: REQ-008（AC-008-1）, REQ-009（AC-009-1, AC-009-3）, REQ-010（AC-010-2）, REQ-014（AC-014-1）.
T-074: 代表色を一番多い色にする（DES-018, DES-021, CR-001）. 対応: REQ-009.
T-080: クリア判定（DES-019, DES-022, CR-002）. 対応: REQ-015（AC-015-1〜3）, REQ-010（AC-010-1）.
T-090: 難易度の表の邪魔画像の数（DES-017, CR-003）. 対応: REQ-008, REQ-016.
"""

import numpy as np
import pytest

import game
import hints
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


# ---------------------------------------------------------------------------
# T-044: Game の開始・回答・記録（DES-019）
# ---------------------------------------------------------------------------


class FakeClock:
    """テスト用の時計. now を書き換えると時間が進む."""

    def __init__(self, now=100.0):
        self.now = now

    def __call__(self):
        return self.now


def _objects(count=3):
    """名前の違う対象画像の辞書（中身は同じ赤い円）."""
    return {f"obj{i}.png": _object() for i in range(count)}


def _game(objects=None, seed=0, clock=None, **kwargs):
    objects = _objects() if objects is None else objects
    clock = FakeClock() if clock is None else clock
    return game.Game(_background(), objects, seed=seed, clock=clock, **kwargs)


def _center(rect):
    return rect.x + rect.w // 2, rect.y + rect.h // 2


def _answer_and_continue(g):
    """正解範囲の中心で回答する. 10問でクリア（REQ-015）したら reset して続ける."""
    assert g.answer(*_center(g.current_round.answer_rect))
    if g.is_cleared:
        g.reset()


def _outside_point(rect, height=200, width=300):
    """正解範囲から 10 px 以上離れた画素座標を1つ返す."""
    for px, py in [(0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)]:
        if (
            px < rect.x - 10 or px > rect.x + rect.w + 9
            or py < rect.y - 10 or py > rect.y + rect.h + 9
        ):
            return px, py
    raise AssertionError("正解範囲から離れた点が見つからない")


def test_req_002_ac_002_2_empty_objects_raises():
    """REQ-002 AC-002-2: 対象画像が1枚もないとき ValueError."""
    with pytest.raises(ValueError, match="対象画像がありません"):
        game.Game(_background(), {}, seed=0, clock=FakeClock())


@pytest.mark.parametrize(
    "bad_background",
    [
        np.zeros((200, 300), dtype=np.uint8),
        np.zeros((200, 300, 4), dtype=np.uint8),
        np.zeros((200, 300, 3), dtype=np.float32),
    ],
)
def test_req_002_invalid_background_raises(bad_background):
    """REQ-002 / DES-019: 背景が3チャネルの uint8 でないとき ValueError."""
    with pytest.raises(ValueError):
        game.Game(bad_background, _objects(), seed=0, clock=FakeClock())


def test_req_002_ac_002_1_first_round_uses_object_from_library():
    """REQ-002 AC-002-1: 生成した時点で, ライブラリの対象から1枚を選んだラウンドがある."""
    objects = _objects()
    g = _game(objects=objects)
    assert g.current_round.object_name in objects
    np.testing.assert_array_equal(g.current_round.sample, objects[g.current_round.object_name])


def test_req_010_initial_stats_are_zero():
    """REQ-010 AC-010-2: 開始直後の正解数・ヒント使用回数・経過時間は 0."""
    g = _game()
    assert g.stats.correct_count == 0
    assert g.stats.hint_count == 0
    assert g.stats.elapsed_seconds == pytest.approx(0.0)


def test_req_008_ac_008_2_default_difficulty_is_normal():
    """REQ-008 AC-008-2: 難易度を指定しないと「ふつう」の範囲で変形する（カメレオンは OFF）."""
    g = _game()
    normal = REQ_008_TABLE["normal"]
    for _ in range(20):
        p = g.current_round.params
        assert normal["scale"][0] <= p.scale <= normal["scale"][1]
        assert normal["angle_deg"][0] <= p.angle_deg <= normal["angle_deg"][1]
        assert normal["hue_shift_deg"][0] <= p.hue_shift_deg <= normal["hue_shift_deg"][1]
        assert p.chameleon_alpha == 0.0
        _answer_and_continue(g)  # CR-002: 10問でクリアするので, クリアしたら reset して続ける


def test_req_005_ac_005_1_correct_answer():
    """REQ-005 AC-005-1, REQ-006 AC-006-1: 正解範囲の中心で True, 正解数 +1, 新しいラウンドになる."""
    g = _game()
    before = g.current_round
    assert g.answer(*_center(before.answer_rect)) is True
    assert g.stats.correct_count == 1
    assert g.current_round is not before


def test_req_005_ac_005_1_rect_boundary_is_correct():
    """REQ-005 AC-005-1: 正解範囲の境界（左上・右下の画素）も正解."""
    g = _game()
    rect = g.current_round.answer_rect
    assert g.answer(rect.x, rect.y) is True
    rect = g.current_round.answer_rect
    assert g.answer(rect.x + rect.w - 1, rect.y + rect.h - 1) is True
    assert g.stats.correct_count == 2


def test_req_005_ac_005_2_wrong_answer():
    """REQ-005 AC-005-2: 正解範囲の外では False, 正解数もラウンドも変わらない."""
    g = _game()
    before = g.current_round
    assert g.answer(*_outside_point(before.answer_rect)) is False
    assert g.stats.correct_count == 0
    assert g.current_round is before


def test_req_006_ac_006_2_next_object_differs():
    """REQ-006 AC-006-2: 対象が2枚以上なら, 正解後の対象は直前と違う（50回試す）."""
    g = _game(objects=_objects(2))
    for _ in range(50):
        previous = g.current_round.object_name
        _answer_and_continue(g)  # CR-002: 10問でクリアするので, クリアしたら reset して続ける
        assert g.current_round.object_name != previous


def test_req_006_single_object_can_repeat():
    """REQ-006: 対象が1枚だけでも, 正解後に新しいラウンドを作れる."""
    g = _game(objects=_objects(1))
    assert g.answer(*_center(g.current_round.answer_rect)) is True
    assert g.current_round.object_name == "obj0.png"


def test_req_010_ac_010_1_elapsed_seconds_follow_clock():
    """REQ-010 AC-010-1: 経過時間は開始（reset）からの秒数."""
    clock = FakeClock(now=100.0)
    g = _game(clock=clock)
    clock.now = 112.5
    assert g.stats.elapsed_seconds == pytest.approx(12.5)


def test_req_012_ac_012_1_reset_clears_stats_and_makes_new_round():
    """REQ-012 AC-012-1: reset で正解数・ヒント使用回数・経過時間が 0 になり, 新しいラウンドになる."""
    clock = FakeClock(now=100.0)
    g = _game(clock=clock)
    g.answer(*_center(g.current_round.answer_rect))
    clock.now = 130.0
    before = g.current_round
    g.reset()
    assert g.stats.correct_count == 0
    assert g.stats.hint_count == 0
    assert g.stats.elapsed_seconds == pytest.approx(0.0)
    assert g.current_round is not before
    clock.now = 135.0
    assert g.stats.elapsed_seconds == pytest.approx(5.0)


def test_nfr_003_same_seed_gives_same_game():
    """NFR-003: 同じ種なら, 対象の選択・探索画像・正解範囲が同じ順で出る."""
    first = _game(seed=5)
    second = _game(seed=5)
    for _ in range(5):
        a, b = first.current_round, second.current_round
        assert a.object_name == b.object_name
        assert a.answer_rect == b.answer_rect
        np.testing.assert_array_equal(a.search_image, b.search_image)
        first.answer(*_center(a.answer_rect))
        second.answer(*_center(b.answer_rect))


# ---------------------------------------------------------------------------
# T-046: Game のヒント・設定変更（DES-019）
# ---------------------------------------------------------------------------


def _assert_bgr_image(image):
    assert isinstance(image, np.ndarray)
    assert image.ndim == 3 and image.shape[2] == 3
    assert image.dtype == np.uint8


def test_req_009_ac_009_1_color_hint():
    """REQ-009 AC-009-1: 色ヒントは color_hint と同じ BGR 画像を返し, ヒント使用回数が1増える."""
    g = _game()
    r = g.current_round
    image = g.use_hint(game.HintKind.COLOR)
    _assert_bgr_image(image)
    assert image.shape == r.search_image.shape
    np.testing.assert_array_equal(image, hints.color_hint(r.search_image, r.target_color))
    assert g.stats.hint_count == 1


def test_req_009_ac_009_3_contour_hint():
    """REQ-009 AC-009-3: 輪郭ヒントは contour_hint と同じ BGR 画像を返し, ヒント使用回数が1増える."""
    g = _game()
    r = g.current_round
    image = g.use_hint(game.HintKind.CONTOUR)
    _assert_bgr_image(image)
    np.testing.assert_array_equal(image, hints.contour_hint(r.search_image, r.sample))
    assert g.stats.hint_count == 1


def test_req_010_ac_010_2_hint_count_accumulates_and_round_stays():
    """REQ-010 AC-010-2: ヒントを使うたびに回数が増え, ラウンドと正解数は変わらない."""
    g = _game()
    before = g.current_round
    g.use_hint(game.HintKind.COLOR)
    g.use_hint(game.HintKind.CONTOUR)
    g.use_hint(game.HintKind.COLOR)
    assert g.stats.hint_count == 3
    assert g.stats.correct_count == 0
    assert g.current_round is before


def test_req_010_hint_count_kept_after_correct_answer_and_cleared_by_reset():
    """REQ-010 / REQ-012: ヒント使用回数は正解しても残り, reset で 0 になる."""
    g = _game()
    g.use_hint(game.HintKind.COLOR)
    g.answer(*_center(g.current_round.answer_rect))
    assert g.stats.hint_count == 1
    g.reset()
    assert g.stats.hint_count == 0


def test_req_008_set_difficulty_applies_from_next_round():
    """REQ-008 AC-008-1: set_difficulty は今のラウンドを変えず, 次のラウンドから反映する."""
    g = _game(difficulty=game.Difficulty.EASY)
    before = g.current_round
    g.set_difficulty(game.Difficulty.HARD)
    assert g.current_round is before
    assert before.params.angle_deg == 0.0  # かんたんのまま

    hard = REQ_008_TABLE["hard"]
    for _ in range(10):
        g.answer(*_center(g.current_round.answer_rect))
        assert hard["scale"][0] <= g.current_round.params.scale <= hard["scale"][1]


def test_req_014_set_chameleon_applies_from_next_round():
    """REQ-014 AC-014-1: set_chameleon は今のラウンドを変えず, 次のラウンドから反映する."""
    g = _game()  # ふつう, カメレオン OFF
    before = g.current_round
    assert before.params.chameleon_alpha == 0.0

    g.set_chameleon(True)
    assert g.current_round is before
    g.answer(*_center(before.answer_rect))
    assert g.current_round.params.chameleon_alpha == pytest.approx(0.5)

    g.set_chameleon(False)
    g.answer(*_center(g.current_round.answer_rect))
    assert g.current_round.params.chameleon_alpha == 0.0


def test_req_008_settings_also_apply_after_reset():
    """REQ-008 / REQ-014: 変更した設定は reset 後のラウンドにも使われる."""
    g = _game()
    g.set_difficulty(game.Difficulty.EASY)
    g.set_chameleon(True)
    g.reset()
    p = g.current_round.params
    assert p.angle_deg == 0.0 and p.hue_shift_deg == 0.0
    assert p.chameleon_alpha == pytest.approx(0.3)


# ---------------------------------------------------------------------------
# T-074: 代表色を一番多い色にする（DES-018, DES-021, CR-001）
# ---------------------------------------------------------------------------

WHITE = (245, 245, 245)
BLACK = (20, 20, 20)


def _white_with_black_band():
    """白い部分が約7割, 黒い部分が約3割の対象（BGRA）. 平均は灰色になる."""
    obj = np.zeros((60, 60, 4), dtype=np.uint8)
    obj[:, :] = (*WHITE, 255)
    obj[:18, :] = (*BLACK, 255)
    return obj


def test_req_009_target_color_is_dominant_not_average():
    """REQ-009（DES-018, CR-001）: target_color は平均の灰色ではなく, 一番多い色（白）."""
    obj = _white_with_black_band()

    round_ = _build(obj=obj, params=_params())

    assert _color_distance(round_.target_color, WHITE) <= 2.0
    assert _color_distance(round_.target_color, imaging.mean_color(obj)) > 30.0


def test_req_009_target_color_matches_dominant_color_of_transformed_object():
    """REQ-009（DES-018, CR-001）: 色相を変えたときも, 変形後の対象の一番多い色になる."""
    obj = np.zeros((60, 60, 4), dtype=np.uint8)
    obj[:, :] = (30, 30, 220, 255)  # 赤
    obj[:15, :] = (*BLACK, 255)
    params = _params(hue_shift_deg=120.0)

    round_ = _build(obj=obj, params=params)

    transformed = imaging.transform_object(obj, 1.0, 0.0, 120.0)
    assert round_.target_color == imaging.dominant_color(transformed)


# ---------------------------------------------------------------------------
# T-080: クリア判定（DES-019, DES-022, CR-002）
# ---------------------------------------------------------------------------


def _answer_correct(g, times):
    for _ in range(times):
        assert g.answer(*_center(g.current_round.answer_rect)) is True


def test_req_015_clear_goal_is_10():
    """REQ-015（DES-022）: クリアに必要な正解数は 10."""
    assert game.CLEAR_GOAL == 10


def test_req_015_ac_015_1_cleared_at_goal():
    """REQ-015 AC-015-1: 9問目までは未クリア, 10問目の正解でクリアになる."""
    g = _game()
    assert g.is_cleared is False
    _answer_correct(g, game.CLEAR_GOAL - 1)
    assert g.is_cleared is False
    _answer_correct(g, 1)
    assert g.is_cleared is True
    assert g.stats.correct_count == game.CLEAR_GOAL


def test_req_015_ac_015_1_no_new_round_after_clear():
    """REQ-015 AC-015-1: クリアした正解の後は, 新しいラウンドを作らない."""
    g = _game()
    _answer_correct(g, game.CLEAR_GOAL - 1)
    last = g.current_round
    _answer_correct(g, 1)
    assert g.current_round is last


def test_req_015_ac_015_2_answer_after_clear_changes_nothing():
    """REQ-015 AC-015-2: クリア後の回答は False で, 正解数もラウンドも変わらない."""
    g = _game()
    _answer_correct(g, game.CLEAR_GOAL)
    last = g.current_round
    assert g.answer(*_center(last.answer_rect)) is False
    assert g.stats.correct_count == game.CLEAR_GOAL
    assert g.current_round is last


def test_req_015_ac_015_2_hint_after_clear_raises():
    """REQ-015 AC-015-2: クリア後のヒントは ValueError で, ヒント使用回数は変わらない."""
    g = _game()
    g.use_hint(game.HintKind.COLOR)
    _answer_correct(g, game.CLEAR_GOAL)
    with pytest.raises(ValueError):
        g.use_hint(game.HintKind.CONTOUR)
    assert g.stats.hint_count == 1


def test_req_010_ac_010_1_elapsed_stops_after_clear():
    """REQ-010 AC-010-1 / REQ-015 AC-015-2: クリア後は経過時間が増えない."""
    clock = FakeClock(now=100.0)
    g = _game(clock=clock)
    clock.now = 130.0
    _answer_correct(g, game.CLEAR_GOAL)
    clock.now = 500.0
    assert g.stats.elapsed_seconds == pytest.approx(30.0)


def test_req_015_ac_015_3_reset_after_clear_starts_new_game():
    """REQ-015 AC-015-3: クリア後の reset で未クリアに戻り, 記録が 0, 時間も再び進む."""
    clock = FakeClock(now=100.0)
    g = _game(clock=clock)
    _answer_correct(g, game.CLEAR_GOAL)
    clock.now = 200.0
    g.reset()
    assert g.is_cleared is False
    assert g.stats.correct_count == 0
    assert g.stats.hint_count == 0
    clock.now = 207.0
    assert g.stats.elapsed_seconds == pytest.approx(7.0)
    assert g.answer(*_center(g.current_round.answer_rect)) is True


# ---------------------------------------------------------------------------
# T-090: 難易度の表の邪魔画像の数（DES-017, CR-003）
# ---------------------------------------------------------------------------

REQ_008_DISTRACTORS = {"easy": 5, "normal": 15, "hard": 30}  # requirements.md v1.3 REQ-008 の表


@pytest.mark.parametrize("difficulty_value", DIFFICULTIES)
@pytest.mark.parametrize("chameleon", [False, True])
def test_req_016_distractor_count_matches_table(difficulty_value, chameleon):
    """REQ-008 / REQ-016（DES-017）: 邪魔画像の数は表の値（5 / 15 / 30）."""
    counts = {p.distractor_count for p in _sample_many(difficulty_value, chameleon, trials=10)}
    assert counts == {REQ_008_DISTRACTORS[difficulty_value]}


@pytest.mark.parametrize("difficulty_value", DIFFICULTIES)
def test_req_016_params_remember_difficulty(difficulty_value):
    """REQ-016（DES-017）: TransformParams.difficulty は値を選んだ難易度（邪魔画像の変形に使う）."""
    params = _sample_many(difficulty_value, chameleon=False, trials=1)[0]
    assert params.difficulty is game.Difficulty(difficulty_value)


def test_req_016_transform_params_defaults():
    """REQ-016（DES-017）: 項目を省いて作った TransformParams は, 邪魔画像 0 個・難易度なし."""
    params = game.TransformParams(scale=1.0, angle_deg=0.0, hue_shift_deg=0.0, chameleon_alpha=0.0)
    assert params.distractor_count == 0
    assert params.difficulty is None
