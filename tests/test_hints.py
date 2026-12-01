"""Tests for the color-hint behavior required by REQ-009 (T-030)."""

import numpy as np
import pytest

from app.hints import color_hint


def test_req_009_color_hint_keeps_pixels_matching_target_color():
    """Pixels matching the target color should remain visible in the hint."""
    target_color = (20, 100, 200)  # BGR
    search_image = np.array(
        [[target_color, (20, 100, 200)]],
        dtype=np.uint8,
    )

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

    assert result.shape == search_image.shape
    assert result.dtype == np.uint8


def test_req_009_color_hint_does_not_draw_answer_location_marker():
    """Color filtering must not add a frame, arrow, or other answer marker."""
    target_color = (20, 100, 200)  # BGR
    search_image = np.full((5, 5, 3), (220, 30, 10), dtype=np.uint8)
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
def test_req_009_color_hint_rejects_invalid_image_shape(invalid_image):
    """Non-BGR image shapes must be rejected with ValueError."""
    with pytest.raises(ValueError):
        color_hint(invalid_image, (20, 100, 200))
