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
