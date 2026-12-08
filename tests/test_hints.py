"""Tests for the color-hint behavior required by REQ-009 (T-030)."""
"""色ヒントのテスト（REQ-009 / T-030）."""

import numpy as np
import pytest

import app.hints as hints
from app.hints import color_hint


def test_req_009_color_hint_keeps_pixels_matching_target_color():
    """Pixels matching the target color should remain visible in the hint."""
    target_color = (20, 100, 200)  # BGR
    search_image = np.array(
        [[target_color, (20, 100, 200)]],
        dtype=np.uint8,
    )
from hints import color_hint


def test_req_009_color_hint_keeps_pixels_matching_target_color():
    """REQ-009: 代表色と同じ色の画素は元の色のまま残る."""
    target_color = (20, 100, 200)  # BGR
    search_image = np.array([[target_color]], dtype=np.uint8)

    result = color_hint(search_image, target_color)

    np.testing.assert_array_equal(result, search_image)


def test_req_009_color_hint_turns_distant_colors_black():
    """Pixels far from the target color in Lab space should become black."""
    target_color = (20, 100, 200)  # BGR
    distant_color = (220, 30, 10)
    search_image = np.array(
        [[target_color, distant_color]],
        dtype=np.uint8,
    )

    result = color_hint(search_image, target_color)

    np.testing.assert_array_equal(
        result,
        np.array([[target_color, (0, 0, 0)]], dtype=np.uint8),
    )


def test_req_009_color_hint_preserves_image_dimensions_and_dtype():
    """The hint must have the same HxWx3 dimensions and uint8 dtype as input."""
    search_image = np.full((4, 7, 3), (20, 100, 200), dtype=np.uint8)

    result = color_hint(search_image, (20, 100, 200))
    """REQ-009: 代表色から大きく異なる画素は黒になる."""
    target_color = (20, 100, 200)  # BGR
    distant_color = (220, 30, 10)
    search_image = np.array([[distant_color]], dtype=np.uint8)

    result = color_hint(search_image, target_color)

    np.testing.assert_array_equal(result, np.zeros_like(search_image))


def test_req_009_color_hint_preserves_image_dimensions_and_dtype():
    """REQ-009: 出力は入力と同じ大きさのBGR uint8画像である."""
    target_color = (20, 100, 200)
    search_image = np.full((4, 7, 3), target_color, dtype=np.uint8)

    result = color_hint(search_image, target_color)

    assert result.shape == search_image.shape
    assert result.dtype == np.uint8


def test_req_009_color_hint_does_not_draw_answer_location_marker():
    """Color filtering must not add a frame, arrow, or other answer marker."""
    target_color = (20, 100, 200)  # BGR
    search_image = np.full((5, 5, 3), (220, 30, 10), dtype=np.uint8)
def test_req_009_color_hint_does_not_add_answer_marker():
    """REQ-009: 色ヒントに正解位置を示す枠や印を追加しない."""
    target_color = (20, 100, 200)
    distant_color = (220, 30, 10)
    search_image = np.full((5, 5, 3), distant_color, dtype=np.uint8)
    search_image[2, 2] = target_color
    expected = np.zeros_like(search_image)
    expected[2, 2] = target_color

    result = color_hint(search_image, target_color)

    # In particular, pixels outside the matching target-color region stay black;
    # this detects annotations such as a drawn box or arrow.
    np.testing.assert_array_equal(result, expected)


@pytest.mark.parametrize(
    "invalid_image",
    [
        np.zeros((4, 5), dtype=np.uint8),
        np.zeros((4, 5, 4), dtype=np.uint8),
    ],
    ids=["grayscale", "four-channel"],
)
def test_req_009_color_hint_rejects_non_bgr_image_shapes(invalid_image):
    """REQ-009: BGR形式でない入力はValueErrorになる."""
    with pytest.raises(ValueError):
        color_hint(invalid_image, (20, 100, 200))


def test_req_009_contour_hint_keeps_search_height_and_adds_sample_width():
    """REQ-009: 輪郭ヒントは探索画像と同じ高さで、幅が探索画像より大きい。"""
    search_image = np.zeros((32, 40, 3), dtype=np.uint8)
    sample = np.zeros((8, 8, 4), dtype=np.uint8)
    sample[:, :, 3] = 255

    result = hints.contour_hint(search_image, sample)

    assert result.shape[0] == search_image.shape[0]
    assert result.shape[1] > search_image.shape[1]


def test_req_009_contour_hint_solid_search_has_black_edge_area():
    """REQ-009: 単色の探索画像からはエッジが検出されず、探索側は黒になる。"""
    search_image = np.full((32, 40, 3), 100, dtype=np.uint8)
    sample = np.zeros((8, 8, 4), dtype=np.uint8)
    sample[:, :, 3] = 255

    result = hints.contour_hint(search_image, sample)

    np.testing.assert_array_equal(
        result[:, :search_image.shape[1]],
        np.zeros_like(search_image),
    )


# ---------------------------------------------------------------------------
# T-072: 許容範囲と輪郭ヒントの縦横比（DES-014, DES-016, CR-001）
# ---------------------------------------------------------------------------


def test_req_009_hint_color_tolerance_is_70():
    """REQ-009（DES-014, CR-001）: 色ヒントの許容範囲は 70（AC-009-2 を満たす値）."""
    assert hints.HINT_COLOR_TOLERANCE == 70.0


@pytest.mark.parametrize(
    ("search_hw", "sample_hw"),
    [
        ((100, 60), (20, 80)),  # 横長の見本
        ((40, 50), (80, 20)),  # 縦長の見本
        ((90, 120), (30, 30)),  # 正方形の見本
    ],
    ids=["wide", "tall", "square"],
)
def test_req_009_contour_hint_keeps_sample_aspect_ratio(search_hw, sample_hw):
    """REQ-009（DES-016, CR-001）: 見本部分の幅は round(見本の幅 × 探索画像の高さ / 見本の高さ)."""
    search_image = np.zeros((*search_hw, 3), dtype=np.uint8)
    sample = np.zeros((*sample_hw, 4), dtype=np.uint8)
    sample[:, :, 3] = 255
    expected_sample_width = max(1, round(sample_hw[1] * search_hw[0] / sample_hw[0]))

    result = hints.contour_hint(search_image, sample)

    assert result.shape == (search_hw[0], search_hw[1] + expected_sample_width, 3)


def test_req_009_contour_hint_square_sample_outline_stays_square():
    """REQ-009（DES-016, CR-001）: 正方形の見本の輪郭は, 縦に伸びずに正方形のまま."""
    search_image = np.zeros((200, 300, 3), dtype=np.uint8)
    sample = np.zeros((40, 40, 4), dtype=np.uint8)
    sample[5:35, 5:35, 3] = 255

    result = hints.contour_hint(search_image, sample)

    sample_part = result[:, search_image.shape[1]:].max(axis=2)
    ys, xs = np.nonzero(sample_part)
    outline_height = ys.max() - ys.min() + 1
    outline_width = xs.max() - xs.min() + 1
    assert abs(outline_width / outline_height - 1.0) <= 0.1
