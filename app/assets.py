"""背景画像の一覧・読み込み."""

from pathlib import Path

import cv2
import numpy as np


class ImageLoadError(Exception):
    """画像ファイルを読み込めない場合の例外."""


def list_backgrounds(
    directory: str | Path = "data/backgrounds",
) -> list[Path]:
    """対応する画像ファイルをファイル名の昇順で返す."""
    directory_path = Path(directory)
    if not directory_path.is_dir():
        return []

    extensions = {".png", ".jpg", ".jpeg"}
    return sorted(
        (
            path
            for path in directory_path.iterdir()
            if path.is_file() and path.suffix.lower() in extensions
        ),
        key=lambda path: path.name,
    )


def load_background(path: str | Path) -> np.ndarray:
    """画像ファイルをBGR形式のuint8配列として読み込む."""
    image_path = Path(path)
    try:
        encoded = np.fromfile(image_path, dtype=np.uint8)
    except (OSError, ValueError) as error:
        raise ImageLoadError(f"Cannot read '{image_path}': {error}") from error

    try:
        image = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
    except cv2.error as error:
        raise ImageLoadError(f"Cannot decode '{image_path}': {error}") from error

    if image is None:
        raise ImageLoadError(f"Cannot decode '{image_path}': invalid image data")
    return image


def load_objects(
    directory: str | Path = "data/objects",
) -> tuple[dict[str, np.ndarray], list[str]]:
    """4チャネルPNGを読み込み、利用できないファイル名を返す."""
    directory_path = Path(directory)
    if not directory_path.is_dir():
        return {}, []

    objects: dict[str, np.ndarray] = {}
    failed_files: list[str] = []
    png_paths = sorted(
        (
            path
            for path in directory_path.iterdir()
            if path.is_file() and path.suffix == ".png"
        ),
        key=lambda path: path.name,
    )
    for image_path in png_paths:
        try:
            encoded = np.fromfile(image_path, dtype=np.uint8)
        except (OSError, ValueError):
            failed_files.append(image_path.name)
            continue

        try:
            image = cv2.imdecode(encoded, cv2.IMREAD_UNCHANGED)
        except cv2.error:
            failed_files.append(image_path.name)
            continue

        if image is None or image.ndim != 3 or image.shape[2] != 4:
            failed_files.append(image_path.name)
            continue
        objects[image_path.name] = image

    return objects, failed_files


def encode_png(image: np.ndarray) -> bytes:
    """BGR uint8画像をPNG形式のバイト列に変換する."""
    if (
        not isinstance(image, np.ndarray)
        or image.ndim != 3
        or image.shape[0] == 0
        or image.shape[1] == 0
        or image.shape[2] != 3
        or image.dtype != np.uint8
    ):
        raise ValueError("image must be a non-empty BGR uint8 array")

    success, encoded = cv2.imencode(".png", image)
    if not success:
        raise ValueError("image could not be encoded as PNG")
    return encoded.tobytes()
