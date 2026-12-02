"""対象画像の変形・カメレオン・合成（design.md DES-006〜DES-013）."""

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class Rect:
    """画像上の画素範囲を表す長方形."""

    x: int
    y: int
    w: int
    h: int

    def contains(self, px: int, py: int) -> bool:
        """座標が長方形内（境界を含む）にあるかを返す."""
        return (
            self.x <= px <= self.x + self.w - 1
            and self.y <= py <= self.y + self.h - 1
        )


def composite(
    background: np.ndarray,
    obj: np.ndarray,
    x: int,
    y: int,
) -> tuple[np.ndarray, Rect]:
    """BGRA対象を背景に合成し、透過でない画素の最小範囲を返す."""
    if (
        not isinstance(background, np.ndarray)
        or background.ndim != 3
        or background.shape[0] == 0
        or background.shape[1] == 0
        or background.shape[2] != 3
        or background.dtype != np.uint8
        or not isinstance(obj, np.ndarray)
        or obj.ndim != 3
        or obj.shape[0] == 0
        or obj.shape[1] == 0
        or obj.shape[2] != 4
        or obj.dtype != np.uint8
    ):
        raise ValueError("background must be BGR and obj must be BGRA uint8 images")

    bg_height, bg_width = background.shape[:2]
    obj_height, obj_width = obj.shape[:2]
    if x < 0 or y < 0 or x + obj_width > bg_width or y + obj_height > bg_height:
        raise ValueError("object must fit entirely inside the background")

    opaque_y, opaque_x = np.nonzero(obj[:, :, 3] > 0)
    if opaque_x.size == 0:
        raise ValueError("object must contain at least one non-transparent pixel")

    alpha = obj[:, :, 3:4].astype(np.float32) / 255.0
    background_region = background[y : y + obj_height, x : x + obj_width]
    blended = (
        obj[:, :, :3].astype(np.float32) * alpha
        + background_region.astype(np.float32) * (1.0 - alpha)
    )
    result = background.copy()
    result[y : y + obj_height, x : x + obj_width] = np.rint(blended).astype(
        np.uint8
    )

    left = int(opaque_x.min())
    top = int(opaque_y.min())
    right = int(opaque_x.max())
    bottom = int(opaque_y.max())
    rect = Rect(
        x=x + left,
        y=y + top,
        w=right - left + 1,
        h=bottom - top + 1,
    )
    return result, rect


def fit_to_background(
    obj: np.ndarray,
    bg_shape: tuple[int, int],
) -> np.ndarray:
    """BGRA対象を背景内に収め、縮小不要なら同じ内容のコピーを返す."""
    if (
        not isinstance(obj, np.ndarray)
        or obj.ndim != 3
        or obj.shape[0] == 0
        or obj.shape[1] == 0
        or obj.shape[2] != 4
        or obj.dtype != np.uint8
        or not isinstance(bg_shape, tuple)
        or len(bg_shape) != 2
        or any(
            not isinstance(dimension, (int, np.integer)) or dimension < 1
            for dimension in bg_shape
        )
    ):
        raise ValueError(
            "obj must be a non-empty BGRA uint8 image and "
            "bg_shape must be positive (H, W)"
        )

    bg_height, bg_width = bg_shape
    obj_height, obj_width = obj.shape[:2]
    scale = min(bg_height / obj_height, bg_width / obj_width, 1.0)
    if scale == 1.0:
        return obj.copy()

    new_width = min(bg_width, max(1, int(round(obj_width * scale))))
    new_height = min(bg_height, max(1, int(round(obj_height * scale))))
    return cv2.resize(
        obj,
        (new_width, new_height),
        interpolation=cv2.INTER_AREA,
    )


def choose_position(
    obj_shape: tuple[int, int],
    bg_shape: tuple[int, int],
    rng: np.random.Generator,
) -> tuple[int, int]:
    """背景内に収まる左上座標を一様に選ぶ."""
    try:
        obj_height, obj_width = obj_shape
        bg_height, bg_width = bg_shape
    except (TypeError, ValueError) as error:
        raise ValueError("obj_shape and bg_shape must be (height, width)") from error

    if any(
        not isinstance(dimension, (int, np.integer)) or dimension < 1
        for dimension in (obj_height, obj_width, bg_height, bg_width)
    ):
        raise ValueError("image dimensions must be positive integers")
    if obj_height > bg_height or obj_width > bg_width:
        raise ValueError("object must fit inside the background")

    x = int(rng.integers(0, bg_width - obj_width + 1))
    y = int(rng.integers(0, bg_height - obj_height + 1))
    return x, y


def transform_object(
    obj: np.ndarray,
    scale: float,
    angle_deg: float,
    hue_shift_deg: float,
) -> np.ndarray:
    """BGRA対象を色相・大きさ・回転の順に変形して切り抜く."""
    if (
        not isinstance(obj, np.ndarray)
        or obj.ndim != 3
        or obj.shape[0] == 0
        or obj.shape[1] == 0
        or obj.shape[2] != 4
        or obj.dtype != np.uint8
    ):
        raise ValueError("obj must be a non-empty BGRA uint8 image")
    if scale <= 0:
        raise ValueError("scale must be greater than zero")

    transformed = obj.copy()
    if hue_shift_deg != 0:
        hsv = cv2.cvtColor(transformed[:, :, :3], cv2.COLOR_BGR2HSV)
        hue_delta = int(round(hue_shift_deg / 2))
        hue = hsv[:, :, 0].astype(np.int16)
        hsv[:, :, 0] = ((hue + hue_delta) % 180).astype(np.uint8)
        transformed[:, :, :3] = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)

    if scale != 1:
        height, width = transformed.shape[:2]
        new_width = max(1, int(round(width * scale)))
        new_height = max(1, int(round(height * scale)))
        interpolation = cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR
        transformed = cv2.resize(
            transformed,
            (new_width, new_height),
            interpolation=interpolation,
        )

    if angle_deg % 360 != 0:
        height, width = transformed.shape[:2]
        rotation = cv2.getRotationMatrix2D((width / 2, height / 2), angle_deg, 1)
        cos_angle = abs(rotation[0, 0])
        sin_angle = abs(rotation[0, 1])
        new_width = int(np.ceil(width * cos_angle + height * sin_angle))
        new_height = int(np.ceil(height * cos_angle + width * sin_angle))
        rotation[0, 2] += (new_width - width) / 2
        rotation[1, 2] += (new_height - height) / 2
        transformed = cv2.warpAffine(
            transformed,
            rotation,
            (new_width, new_height),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(0, 0, 0, 0),
        )

    opaque_y, opaque_x = np.nonzero(transformed[:, :, 3] > 0)
    if opaque_x.size == 0:
        raise ValueError("obj must contain at least one non-transparent pixel")

    left = int(opaque_x.min())
    top = int(opaque_y.min())
    right = int(opaque_x.max())
    bottom = int(opaque_y.max())
    return transformed[top : bottom + 1, left : right + 1].copy()
