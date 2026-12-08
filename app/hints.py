"""ヒント画像を生成するモジュール（DES-014 / DES-015 / DES-016）。"""

import cv2
import numpy as np


HINT_COLOR_TOLERANCE: float = 70.0  # CR-001: T-002 の20組で AC-009-2 を満たす値


def color_hint(
    search_image: np.ndarray,
    target_color: tuple[int, int, int],
    tolerance: float = HINT_COLOR_TOLERANCE,
) -> np.ndarray:
    """REQ-009: 対象の代表色に近い画素だけを残したヒントを返す。"""
    if (
        not isinstance(search_image, np.ndarray)
        or search_image.dtype != np.uint8
        or search_image.ndim != 3
        or search_image.shape[2] != 3
    ):
        raise ValueError("search_image は HxWx3 の uint8 BGR 画像でなければなりません")

    if not isinstance(target_color, (tuple, list)) or len(target_color) != 3:
        raise ValueError("target_color は BGR の3要素で指定してください")

    try:
        target_values = tuple(int(value) for value in target_color)
    except (TypeError, ValueError):
        raise ValueError("target_color は整数で指定してください")

    if any(value < 0 or value > 255 for value in target_values):
        raise ValueError("target_color の各値は 0〜255 でなければなりません")

    if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)):
        raise ValueError("tolerance は 0以上の数値でなければなりません")
    tolerance = float(tolerance)
    if not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance は 0以上の有限数でなければなりません")

    target_bgr = np.array([[target_values]], dtype=np.uint8)
    target_lab = cv2.cvtColor(target_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    image_lab = cv2.cvtColor(search_image, cv2.COLOR_BGR2LAB).astype(np.float32)

    lab_distance = np.linalg.norm(image_lab - target_lab, axis=2)
    close_pixels = lab_distance <= tolerance

    hint = np.zeros_like(search_image)
    hint[close_pixels] = search_image[close_pixels]
    return hint
"""色ヒント・輪郭ヒント（design.md DES-014〜DES-016）. 実装は T-031, T-033 で行う."""
def contour_hint(search_image: np.ndarray, sample: np.ndarray) -> np.ndarray:
    """REQ-009: 探索画像と見本画像の輪郭を並べたヒントを返す。"""
    if (
        not isinstance(search_image, np.ndarray)
        or search_image.dtype != np.uint8
        or search_image.ndim != 3
        or search_image.shape[2] != 3
    ):
        raise ValueError("search_image は HxWx3 の uint8 BGR 画像でなければなりません")

    if (
        not isinstance(sample, np.ndarray)
        or sample.dtype != np.uint8
        or sample.ndim != 3
        or sample.shape[2] != 4
    ):
        raise ValueError("sample は HxWx4 の uint8 BGRA 画像でなければなりません")

    search_gray = cv2.cvtColor(search_image, cv2.COLOR_BGR2GRAY)
    search_edges = cv2.Canny(search_gray, 100, 200)
    search_edge_hint = cv2.cvtColor(search_edges, cv2.COLOR_GRAY2BGR)

    height = search_image.shape[0]
    # CR-001: 見本は縦横比を保ったまま探索画像と同じ高さにする（DES-016）
    sample_width = max(1, round(sample.shape[1] * height / sample.shape[0]))
    # 先にアルファを拡大縮小してから輪郭を描くと, 線の太さがそろう
    alpha = cv2.resize(
        sample[:, :, 3],
        (sample_width, height),
        interpolation=cv2.INTER_NEAREST,
    )
    contours, _ = cv2.findContours(
        alpha,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE,
    )
    sample_edges = np.zeros((height, sample_width, 3), dtype=np.uint8)
    cv2.drawContours(sample_edges, contours, -1, (255, 255, 255), 2)

    search_edge_hint = cv2.resize(
        search_edge_hint,
        (search_image.shape[1], height),
        interpolation=cv2.INTER_NEAREST,
    )

    if sample_edges.shape[0] != height:
        raise ValueError("sample の高さを探索画像の高さに合わせられません")

    return np.ascontiguousarray(
        np.concatenate((search_edge_hint, sample_edges), axis=1),
        dtype=np.uint8,
    )
