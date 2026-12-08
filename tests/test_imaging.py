"""矩形と画像合成のテスト（T-020）."""

import cv2
import numpy as np
import pytest

import imaging


@pytest.mark.parametrize(
    ("px", "py", "expected"),
    [
        (2, 3, True),
        (5, 7, True),
        (1, 3, False),
        (6, 7, False),
        (2, 2, False),
        (2, 8, False),
    ],
)
def test_req_005_rect_contains_inclusive_pixel_boundaries(
    px: int,
    py: int,
    expected: bool,
) -> None:
    """REQ-005（AC-005-1, AC-005-2）: 矩形の境界画素を含めて判定する."""
    rect = imaging.Rect(x=2, y=3, w=4, h=5)

    assert rect.contains(px, py) is expected


def test_req_003_composite_preserves_transparency_bbox_and_background() -> None:
    """REQ-003（AC-003-2, AC-003-3）: 透過を保ち最小範囲を返し背景を変更しない."""
    background = np.full((8, 10, 3), (10, 20, 30), dtype=np.uint8)
    original_background = background.copy()
    obj = np.zeros((5, 6, 4), dtype=np.uint8)
    obj[0, 0] = (250, 240, 230, 0)
    obj[1, 2] = (100, 110, 120, 255)
    obj[2, 3] = (200, 210, 220, 128)
    obj[4, 5] = (230, 220, 210, 0)
    x, y = 2, 1

    composite, rect = imaging.composite(background, obj, x, y)

    assert composite[y, x].tolist() == background[y, x].tolist()
    assert rect == imaging.Rect(x=4, y=2, w=2, h=2)
    np.testing.assert_array_equal(composite[y + 1, x + 2], obj[1, 2, :3])
    np.testing.assert_array_equal(background, original_background)


@pytest.mark.parametrize(
    ("x", "y"),
    [
        (-1, 1),
        (5, 1),
        (2, -1),
        (2, 5),
    ],
)
def test_req_003_composite_rejects_object_outside_background(
    x: int,
    y: int,
) -> None:
    """REQ-003（AC-003-1）: 背景からはみ出す合成位置は拒否する."""
    background = np.zeros((6, 7, 3), dtype=np.uint8)
    obj = np.zeros((2, 3, 4), dtype=np.uint8)
    obj[0, 0] = (10, 20, 30, 255)

    with pytest.raises(ValueError):
        imaging.composite(background, obj, x, y)


@pytest.mark.parametrize(
    ("obj_shape", "bg_shape", "expected_shape"),
    [
        ((8, 12), (4, 6), (4, 6)),
        ((4, 16), (10, 8), (2, 8)),
        ((12, 4), (6, 10), (6, 2)),
    ],
)
def test_req_003_fit_to_background_shrinks_preserving_aspect_ratio(
    obj_shape: tuple[int, int],
    bg_shape: tuple[int, int],
    expected_shape: tuple[int, int],
) -> None:
    """REQ-003（AC-003-4）: 背景を超える対象を縦横比を保って縮小する."""
    obj = np.ones((*obj_shape, 4), dtype=np.uint8)

    fitted = imaging.fit_to_background(obj, bg_shape)

    assert fitted.shape == (*expected_shape, 4)
    assert fitted.shape[0] <= bg_shape[0]
    assert fitted.shape[1] <= bg_shape[1]
    assert fitted.shape[1] / fitted.shape[0] == pytest.approx(
        obj.shape[1] / obj.shape[0]
    )


def test_req_003_fit_to_background_keeps_fitting_object_as_copy() -> None:
    """REQ-003: 背景内に収まる対象の大きさと画素値を保ちコピーを返す."""
    obj = np.arange(4 * 6 * 4, dtype=np.uint8).reshape((4, 6, 4))

    fitted = imaging.fit_to_background(obj, (8, 9))

    assert fitted.shape == obj.shape
    assert fitted is not obj
    np.testing.assert_array_equal(fitted, obj)


def test_req_003_choose_position_always_fits_within_background() -> None:
    """REQ-003（AC-003-1）: 100回の配置結果が対象全体を背景内に収める."""
    obj_shape = (3, 4)
    bg_shape = (10, 12)
    rng = np.random.default_rng(2026)

    for _ in range(100):
        x, y = imaging.choose_position(obj_shape, bg_shape, rng)

        assert 0 <= x <= bg_shape[1] - obj_shape[1]
        assert 0 <= y <= bg_shape[0] - obj_shape[0]


def test_req_003_choose_position_same_seed_is_reproducible() -> None:
    """REQ-003/NFR-003: 同じ乱数seedから同じ配置位置を生成する."""
    obj_shape = (3, 4)
    bg_shape = (10, 12)
    first_rng = np.random.default_rng(12345)
    second_rng = np.random.default_rng(12345)

    first_positions = [
        imaging.choose_position(obj_shape, bg_shape, first_rng)
        for _ in range(20)
    ]
    second_positions = [
        imaging.choose_position(obj_shape, bg_shape, second_rng)
        for _ in range(20)
    ]

    assert first_positions == second_positions


def test_req_003_choose_position_exact_fit_returns_origin() -> None:
    """REQ-003（AC-003-1）: 背景と同じ大きさの対象は原点に配置する."""
    position = imaging.choose_position(
        (10, 12),
        (10, 12),
        np.random.default_rng(0),
    )

    assert position == (0, 0)


@pytest.mark.parametrize(
    "obj_shape",
    [
        (11, 12),
        (10, 13),
    ],
)
def test_req_003_choose_position_rejects_object_larger_than_background(
    obj_shape: tuple[int, int],
) -> None:
    """REQ-003（AC-003-1）: 背景に収まらない対象の配置を拒否する."""
    with pytest.raises(ValueError):
        imaging.choose_position(
            obj_shape,
            (10, 12),
            np.random.default_rng(0),
        )


@pytest.mark.parametrize("scale", [0.5, 1.5])
def test_req_007_transform_object_scales_dimensions_within_one_pixel(
    scale: float,
) -> None:
    """REQ-007（AC-007-1）: 変形後の幅と高さは指定倍率の±1px."""
    obj = np.full((20, 30, 4), (20, 100, 200, 255), dtype=np.uint8)

    transformed = imaging.transform_object(obj, scale, 0, 0)

    assert abs(transformed.shape[1] - obj.shape[1] * scale) <= 1
    assert abs(transformed.shape[0] - obj.shape[0] * scale) <= 1


def test_req_007_transform_object_rotation_expands_canvas_without_clipping() -> None:
    """REQ-007（AC-007-2）: 回転でキャンバスを広げ、非透過画素を保つ."""
    obj = np.full((100, 120, 4), (30, 120, 220, 255), dtype=np.uint8)
    original_opaque_count = np.count_nonzero(obj[:, :, 3])

    transformed = imaging.transform_object(obj, 1.0, 30, 0)

    transformed_opaque_count = np.count_nonzero(transformed[:, :, 3])
    assert transformed.shape[0] > obj.shape[0]
    assert transformed.shape[1] > obj.shape[1]
    opaque_count_change = (
        abs(transformed_opaque_count - original_opaque_count)
        / original_opaque_count
    )
    assert opaque_count_change <= 0.05


def test_req_007_transform_object_shifts_saturated_hue_and_preserves_alpha() -> None:
    """REQ-007（AC-007-3）: 色相を指定量ずらしアルファ値を変えない."""
    source_hsv = np.array([[[20, 240, 200]]], dtype=np.uint8)
    source_bgr = cv2.cvtColor(source_hsv, cv2.COLOR_HSV2BGR)[0, 0]
    obj = np.empty((12, 12, 4), dtype=np.uint8)
    obj[:, :, :3] = source_bgr
    obj[:, :, 3] = 255
    obj[5, 5, 3] = 0
    obj[6, 6, 3] = 128
    hue_shift_deg = 60

    transformed = imaging.transform_object(obj, 1.0, 0, hue_shift_deg)

    transformed_hsv = cv2.cvtColor(
        transformed[2:4, 2:4, :3],
        cv2.COLOR_BGR2HSV,
    )
    transformed_hue = int(transformed_hsv[0, 0, 0])
    hue_delta = (transformed_hue - int(source_hsv[0, 0, 0]) + 90) % 180 - 90
    assert abs(hue_delta * 2 - hue_shift_deg) <= 2
    np.testing.assert_array_equal(transformed[:, :, 3], obj[:, :, 3])


def test_req_007_transform_object_zero_hue_shift_keeps_colors() -> None:
    """REQ-007（AC-007-3）: 色相変化0度では色を変えない."""
    obj = np.full((10, 12, 4), (15, 90, 220, 255), dtype=np.uint8)

    transformed = imaging.transform_object(obj, 1.0, 0, 0)

    np.testing.assert_array_equal(transformed[:, :, :3], obj[:, :, :3])


def test_req_007_transform_object_keeps_opaque_shape_connected() -> None:
    """REQ-007（AC-007-4）: 変形後も非透過画素の連結性を保つ."""
    obj = np.zeros((80, 80, 4), dtype=np.uint8)
    obj[:, :, :3] = (30, 120, 220)
    obj[10:70, 30:50, 3] = 255
    obj[30:50, 10:70, 3] = 255

    transformed = imaging.transform_object(obj, 1.2, 31, 0)
    component_count, _ = cv2.connectedComponents(
        (transformed[:, :, 3] > 0).astype(np.uint8),
        connectivity=8,
    )

    assert component_count == 2


@pytest.mark.parametrize("scale", [0, -0.5])
def test_req_007_transform_object_rejects_non_positive_scale(
    scale: float,
) -> None:
    """REQ-007: 0以下の倍率はValueErrorにする."""
    obj = np.full((10, 12, 4), (30, 120, 220, 255), dtype=np.uint8)

    with pytest.raises(ValueError):
        imaging.transform_object(obj, scale, 0, 0)


def test_req_013_surrounding_color_returns_uniform_background_color() -> None:
    """REQ-013（AC-013-1）: 単色背景の周辺色を返す."""
    background_color = np.array((37, 91, 143))
    background = np.full((80, 90, 3), background_color, dtype=np.uint8)
    rect = imaging.Rect(x=30, y=30, w=10, h=10)

    color = np.array(imaging.surrounding_color(background, rect))

    assert np.all(np.abs(color.astype(int) - background_color) <= 1)


def test_req_013_surrounding_color_excludes_rectangle_pixels() -> None:
    """REQ-013（AC-013-2）: 対象範囲の色を周辺色に含めない."""
    background_color = np.array((37, 91, 143))
    object_color = np.array((210, 20, 70))
    background = np.full((80, 90, 3), background_color, dtype=np.uint8)
    rect = imaging.Rect(x=30, y=30, w=10, h=10)
    background[rect.y : rect.y + rect.h, rect.x : rect.x + rect.w] = object_color

    color = np.array(imaging.surrounding_color(background, rect, margin=5))

    np.testing.assert_array_equal(color, background_color)


def test_req_013_surrounding_color_uses_median_of_surrounding_band() -> None:
    """REQ-013（DES-010）: 周辺帯の各チャネルの中央値を使う."""
    background_color = np.array((40, 60, 80))
    background = np.full((8, 8, 3), background_color, dtype=np.uint8)
    rect = imaging.Rect(x=3, y=3, w=2, h=2)
    background[2, 2] = (250, 0, 0)

    color = np.array(imaging.surrounding_color(background, rect, margin=1))

    np.testing.assert_array_equal(color, background_color)


def test_req_013_surrounding_color_handles_rectangle_at_image_edge() -> None:
    """REQ-013: 画像端の範囲でも周辺色を取得できる."""
    background_color = np.array((25, 80, 170))
    background = np.full((8, 9, 3), background_color, dtype=np.uint8)
    rect = imaging.Rect(x=0, y=0, w=3, h=3)

    color = np.array(imaging.surrounding_color(background, rect))

    np.testing.assert_array_equal(color, background_color)


def test_req_013_surrounding_color_uses_rectangle_when_band_is_empty() -> None:
    """REQ-013（DES-010）: 周辺帯が空なら範囲内の中央値を返す."""
    background = np.array(
        [[[10, 20, 30], [20, 30, 40], [30, 40, 50]]],
        dtype=np.uint8,
    )
    rect = imaging.Rect(x=0, y=0, w=3, h=1)

    assert imaging.surrounding_color(background, rect) == (20, 30, 40)


def test_req_014_apply_chameleon_alpha_zero_preserves_pixels() -> None:
    """REQ-014（AC-014-2）: α=0では対象の画素値を変えない."""
    obj = np.array(
        [
            [[10, 20, 30, 0], [40, 50, 60, 128], [70, 80, 90, 255]],
            [[100, 110, 120, 1], [130, 140, 150, 200], [160, 170, 180, 0]],
        ],
        dtype=np.uint8,
    )

    transformed = imaging.apply_chameleon(obj, (200, 100, 50), alpha=0)

    np.testing.assert_array_equal(transformed, obj)


def test_req_014_apply_chameleon_alpha_one_uses_background_and_preserves_alpha() -> None:
    """REQ-014（AC-014-2, AC-014-4）: α=1で色を合わせ、アルファを保つ."""
    background_color = (42, 99, 180)
    obj = np.array(
        [
            [[10, 20, 30, 0], [40, 50, 60, 128]],
            [[70, 80, 90, 255], [100, 110, 120, 1]],
        ],
        dtype=np.uint8,
    )

    transformed = imaging.apply_chameleon(obj, background_color, alpha=1)

    opaque = obj[:, :, 3] > 0
    transformed_colors = transformed[:, :, :3][opaque].astype(int)
    assert np.all(np.abs(transformed_colors - np.array(background_color)) <= 1)
    np.testing.assert_array_equal(transformed[:, :, 3], obj[:, :, 3])


def test_req_014_apply_chameleon_moves_mean_toward_background() -> None:
    """REQ-014（AC-014-3）: αが大きいほど平均色が背景色に近づく."""
    object_color = np.array((20, 40, 60))
    background_color = (200, 140, 100)
    obj = np.empty((4, 5, 4), dtype=np.uint8)
    obj[:, :, :3] = object_color
    obj[:, :, 3] = 255

    mean_colors = [
        np.array(
            imaging.mean_color(
                imaging.apply_chameleon(obj, background_color, alpha)
            )
        )
        for alpha in (0.3, 0.5, 0.7)
    ]
    differences = [
        np.abs(mean_color.astype(int) - np.array(background_color))
        for mean_color in mean_colors
    ]

    assert np.all(differences[1] < differences[0])
    assert np.all(differences[2] < differences[1])


@pytest.mark.parametrize("alpha", [-0.1, 1.1])
def test_req_014_apply_chameleon_rejects_alpha_outside_unit_interval(
    alpha: float,
) -> None:
    """REQ-014: 0〜1の範囲外のαはValueErrorにする."""
    obj = np.full((2, 3, 4), (10, 20, 30, 255), dtype=np.uint8)

    with pytest.raises(ValueError):
        imaging.apply_chameleon(obj, (40, 50, 60), alpha)


def test_req_014_mean_color_averages_non_transparent_bgr_pixels() -> None:
    """REQ-014/REQ-009（DES-013）: 非透過画素のBGR平均を求める."""
    obj = np.array(
        [[[10, 20, 30, 255], [30, 40, 50, 128], [250, 240, 230, 0]]],
        dtype=np.uint8,
    )

    assert imaging.mean_color(obj) == (20, 30, 40)


def test_req_014_mean_color_rejects_fully_transparent_object() -> None:
    """REQ-014/REQ-009（DES-013）: 非透過画素がない対象はValueErrorにする."""
    obj = np.zeros((2, 3, 4), dtype=np.uint8)

    with pytest.raises(ValueError):
        imaging.mean_color(obj)


# ---------------------------------------------------------------------------
# T-070: 一番多い色 dominant_color（DES-021, CR-001）
# ---------------------------------------------------------------------------


def _two_color_object(main_bgr, sub_bgr, main_pixels: int, sub_pixels: int) -> np.ndarray:
    """main_bgr の画素が main_pixels 個, sub_bgr の画素が sub_pixels 個の 1 行の対象."""
    pixels = [list(main_bgr) + [255]] * main_pixels + [list(sub_bgr) + [255]] * sub_pixels
    return np.array([pixels], dtype=np.uint8)


def test_req_009_dominant_color_single_color_object() -> None:
    """REQ-009（DES-021）: 1色だけの対象では, その色（±1）を返す."""
    obj = np.zeros((20, 30, 4), dtype=np.uint8)
    obj[5:15, 5:25] = (12, 200, 90, 255)

    color = imaging.dominant_color(obj)

    assert all(abs(c - e) <= 1 for c, e in zip(color, (12, 200, 90)))


def test_req_009_dominant_color_picks_majority_not_average() -> None:
    """REQ-009（DES-021）: 2色の対象では, 平均の中間色ではなく画素の多い方の色を返す."""
    obj = _two_color_object((245, 245, 245), (20, 20, 20), main_pixels=70, sub_pixels=30)

    color = imaging.dominant_color(obj)

    assert all(abs(c - 245) <= 1 for c in color)
    assert imaging.mean_color(obj) != color  # 平均（灰色）とは違う


def test_req_009_dominant_color_ignores_dark_outline() -> None:
    """REQ-009（DES-021）: 黒い輪郭線に囲まれた赤い円では, 黒ではなく赤を返す."""
    obj = np.zeros((100, 100, 4), dtype=np.uint8)
    cv2.circle(obj, (50, 50), 45, (40, 40, 40, 255), -1)
    cv2.circle(obj, (50, 50), 40, (30, 30, 220, 255), -1)

    color = imaging.dominant_color(obj)

    assert all(abs(c - e) <= 1 for c, e in zip(color, (30, 30, 220)))


def test_req_009_dominant_color_ignores_semi_transparent_edge() -> None:
    """REQ-009（DES-021）: アルファ値が min_alpha（128）未満の画素は数えない."""
    obj = np.array(
        [[[10, 200, 10, 255]] * 3 + [[200, 10, 10, 100]] * 10],
        dtype=np.uint8,
    )

    color = imaging.dominant_color(obj)

    assert all(abs(c - e) <= 1 for c, e in zip(color, (10, 200, 10)))


def test_req_009_dominant_color_averages_within_the_majority_bin() -> None:
    """REQ-009（DES-021）: 一番多い箱（32 刻み）に入る画素の平均を返す."""
    obj = np.array(
        [[[100, 100, 100, 255], [104, 102, 110, 255], [250, 0, 0, 255]]],
        dtype=np.uint8,
    )

    assert imaging.dominant_color(obj) == (102, 101, 105)


def test_req_009_dominant_color_tie_is_deterministic() -> None:
    """REQ-009（DES-021）: 数が同じ箱が複数あるときは, 箱の番号が小さい方を選ぶ."""
    obj = _two_color_object((200, 0, 0), (0, 0, 200), main_pixels=5, sub_pixels=5)

    assert imaging.dominant_color(obj) == (0, 0, 200)


@pytest.mark.parametrize(
    "obj",
    [
        np.zeros((4, 4, 3), dtype=np.uint8),
        np.zeros((4, 4, 4), dtype=np.float32),
        np.zeros((4, 4, 4), dtype=np.uint8),
        np.full((4, 4, 4), (10, 10, 10, 127), dtype=np.uint8),
    ],
)
def test_req_009_dominant_color_rejects_invalid_object(obj: np.ndarray) -> None:
    """REQ-009（DES-021）: 4チャネル uint8 でない, または数える画素がないとき ValueError."""
    with pytest.raises(ValueError):
        imaging.dominant_color(obj)
