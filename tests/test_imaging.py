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
