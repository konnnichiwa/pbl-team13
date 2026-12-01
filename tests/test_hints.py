"""Tests for REQ-009 (T-030)."""

import numpy as np
import pytest

from app.hints import color_hint


def test_req_009_keeps_matching_pixel():
    """REQ-009: 代表色と同じ画素は残す"""
    target = (20, 100, 200)
    image = np.full((1, 2, 3), target, dtype=np.uint8)

    hint = color_hint(image, target)

    np.testing.assert_array_equal(hint, image)


def test_req_009_turns_different_pixel_black():
    """REQ-009: 大きく異なる色は黒にする"""
    target = (20, 100, 200)
    image = np.array([[[20, 100, 200], [220, 30, 10]]], dtype=np.uint8)

    hint = color_hint(image, target)

    np.testing.assert_array_equal(
        hint,
        np.array([[[20, 100, 200], [0, 0, 0]]], dtype=np.uint8),
    )


def test_req_009_preserves_output_shape():
    """REQ-009: 出力サイズは入力と同じ"""
    image = np.zeros((4, 7, 3), dtype=np.uint8)

    hint = color_hint(image, (20, 100, 200))

    assert hint.shape == image.shape
    assert hint.dtype == np.uint8


def test_req_009_does_not_draw_answer_marker():
    """REQ-009: 正解範囲を示す枠や印を描かない"""
    target = (20, 100, 200)
    image = np.zeros((5, 5, 3), dtype=np.uint8)
    image[2, 2] = target

    hint = color_hint(image, target)

    assert not np.any(hint[:2, :])  # 黒以外が存在しない領域
    np.testing.assert_array_equal(hint[2, 2], np.array(target, dtype=np.uint8))
    assert np.count_nonzero(hint) > 0


@pytest.mark.parametrize(
    "invalid_image",
    [
        np.zeros((4, 5), dtype=np.uint8),
        np.zeros((4, 5, 4), dtype=np.uint8),
    ],
)
def test_req_009_rejects_invalid_shape(invalid_image):
    """REQ-009: 不正な画像形式は ValueError"""
    with pytest.raises(ValueError):
        color_hint(invalid_image, (20, 100, 200))
