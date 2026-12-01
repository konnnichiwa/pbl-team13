"""Hint image generation for AI Kakurenbo."""

import cv2
import numpy as np


HINT_COLOR_TOLERANCE = 40.0


def color_hint(
    search_image: np.ndarray,
    target_color: tuple[int, int, int],
    tolerance: float = HINT_COLOR_TOLERANCE,
) -> np.ndarray:
    """Keep pixels close to target_color in Lab space; turn others black.

    Args:
        search_image: BGR uint8 image with shape (H, W, 3).
        target_color: Target BGR color, with each channel in [0, 255].
        tolerance: Maximum Euclidean distance in OpenCV's Lab representation.

    Returns:
        A new BGR uint8 image with the same shape as search_image.

    Raises:
        ValueError: If an input has an invalid shape, type, or value.
    """
    if (
        not isinstance(search_image, np.ndarray)
        or search_image.ndim != 3
        or search_image.shape[2] != 3
        or search_image.dtype != np.uint8
    ):
        raise ValueError("search_image must be a BGR uint8 image with shape (H, W, 3)")

    if (
        not isinstance(target_color, (tuple, list, np.ndarray))
        or len(target_color) != 3
        or any(not isinstance(channel, (int, np.integer)) for channel in target_color)
        or any(channel < 0 or channel > 255 for channel in target_color)
    ):
        raise ValueError("target_color must contain three BGR channel values in [0, 255]")

    if not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance must be a finite non-negative number")

    target_bgr = np.asarray(target_color, dtype=np.uint8).reshape(1, 1, 3)
    target_lab = cv2.cvtColor(target_bgr, cv2.COLOR_BGR2LAB)[0, 0].astype(np.float32)
    image_lab = cv2.cvtColor(search_image, cv2.COLOR_BGR2LAB).astype(np.float32)

    distances = np.linalg.norm(image_lab - target_lab, axis=2)
    result = np.zeros_like(search_image)
    result[distances <= tolerance] = search_image[distances <= tolerance]
    return result
