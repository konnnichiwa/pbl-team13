"""矩形と画像合成のテスト（T-020）."""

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
