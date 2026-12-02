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
