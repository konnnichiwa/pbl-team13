"""T-010: 背景画像の一覧・読み込みのテスト（REQ-001, NFR-001, NFR-004）."""

from pathlib import Path

import cv2
import numpy as np
import pytest

import assets


def test_req_001_list_backgrounds_sorted_supported_extensions(
    tmp_path: Path,
) -> None:
    """REQ-001（AC-001-1）: 対応拡張子のファイルをファイル名昇順で一覧する."""
    (tmp_path / "b.jpg").write_bytes(b"jpg")
    (tmp_path / "A.PNG").write_bytes(b"png")
    (tmp_path / "c.jpeg").write_bytes(b"jpeg")
    (tmp_path / "ignored.gif").write_bytes(b"gif")
    (tmp_path / "README.txt").write_text("txt", encoding="utf-8")
    (tmp_path / "directory.png").mkdir()

    assert assets.list_backgrounds(tmp_path) == [
        tmp_path / "A.PNG",
        tmp_path / "b.jpg",
        tmp_path / "c.jpeg",
    ]


def test_req_001_list_backgrounds_empty_and_missing_directory(
    tmp_path: Path,
) -> None:
    """REQ-001（AC-001-3）: 空フォルダと存在しないフォルダでは空リストを返す."""
    empty = tmp_path / "empty"
    empty.mkdir()

    assert assets.list_backgrounds(empty) == []
    assert assets.list_backgrounds(tmp_path / "missing") == []


def test_req_001_load_background_converts_grayscale_to_bgr(
    tmp_path: Path,
) -> None:
    """REQ-001（AC-001-2）/NFR-004: グレースケール画像を3チャネルBGRに変換する."""
    path = tmp_path / "gray.png"
    gray = np.full((12, 20), 73, dtype=np.uint8)
    success, encoded = cv2.imencode(".png", gray)
    assert success
    path.write_bytes(encoded.tobytes())

    image = assets.load_background(path)

    assert image.shape == (12, 20, 3)
    assert image.dtype == np.uint8
    np.testing.assert_array_equal(
        image,
        np.full((12, 20, 3), 73, dtype=np.uint8),
    )


def test_req_001_load_background_drops_alpha(tmp_path: Path) -> None:
    """REQ-001（AC-001-2）/NFR-004: 透過つき画像のアルファを捨ててBGRを返す."""
    path = tmp_path / "alpha.png"
    bgra = np.zeros((8, 10, 4), dtype=np.uint8)
    bgra[:, :, :3] = [10, 20, 30]
    bgra[:, :, 3] = 128
    success, encoded = cv2.imencode(".png", bgra)
    assert success
    path.write_bytes(encoded.tobytes())

    image = assets.load_background(path)

    assert image.shape == (8, 10, 3)
    assert image.dtype == np.uint8
    np.testing.assert_array_equal(
        image,
        np.broadcast_to(np.array([10, 20, 30], dtype=np.uint8), (8, 10, 3)),
    )


def test_req_001_load_background_supports_japanese_path(
    tmp_path: Path,
) -> None:
    """REQ-001（AC-001-2）/NFR-001/NFR-004: 日本語を含むパスを読み込める."""
    path = tmp_path / "背景画像.png"
    expected = np.full((6, 9, 3), [11, 22, 33], dtype=np.uint8)
    success, encoded = cv2.imencode(".png", expected)
    assert success
    path.write_bytes(encoded.tobytes())

    image = assets.load_background(path)

    assert image.shape == expected.shape
    assert image.dtype == np.uint8
    np.testing.assert_array_equal(image, expected)


def test_req_001_load_background_missing_and_invalid_files(
    tmp_path: Path,
) -> None:
    """REQ-001（AC-001-2）/NFR-004: 読み込めないファイルはImageLoadErrorにする."""
    missing = tmp_path / "missing.png"
    invalid = tmp_path / "invalid.jpg"
    invalid.write_bytes(b"not an image")

    with pytest.raises(assets.ImageLoadError) as missing_error:
        assets.load_background(missing)
    assert "missing.png" in str(missing_error.value)

    with pytest.raises(assets.ImageLoadError) as invalid_error:
        assets.load_background(invalid)
    assert "invalid.jpg" in str(invalid_error.value)


def test_req_002_load_objects_accepts_only_valid_bgra_pngs(
    tmp_path: Path,
) -> None:
    """REQ-002: 4チャネルPNGだけを読み込み、他は失敗一覧に含める."""
    bgra = np.zeros((8, 10, 4), dtype=np.uint8)
    bgra[:, :, :] = [10, 20, 30, 128]
    success, encoded = cv2.imencode(".png", bgra)
    assert success
    (tmp_path / "valid.png").write_bytes(encoded.tobytes())

    bgr = np.zeros((8, 10, 3), dtype=np.uint8)
    success, encoded = cv2.imencode(".png", bgr)
    assert success
    (tmp_path / "rgb.png").write_bytes(encoded.tobytes())
    (tmp_path / "broken.png").write_bytes(b"not an image")

    objects, failed_files = assets.load_objects(tmp_path)

    assert list(objects) == ["valid.png"]
    np.testing.assert_array_equal(objects["valid.png"], bgra)
    assert set(failed_files) == {"rgb.png", "broken.png"}


def test_req_002_load_objects_empty_directory_returns_empty_results(
    tmp_path: Path,
) -> None:
    """REQ-002（AC-002-2）: 対象画像がないフォルダでは空の結果を返す."""
    objects, failed_files = assets.load_objects(tmp_path)

    assert objects == {}
    assert failed_files == []


def test_req_011_encode_png_round_trip_preserves_pixels_and_dimensions() -> None:
    """REQ-011（AC-011-1）: PNG変換後も画素値と画像サイズを保持する."""
    expected = np.arange(12 * 20 * 3, dtype=np.uint8).reshape((12, 20, 3))

    encoded = assets.encode_png(expected)
    actual = cv2.imdecode(
        np.frombuffer(encoded, dtype=np.uint8),
        cv2.IMREAD_COLOR,
    )

    assert actual.shape == expected.shape
    np.testing.assert_array_equal(actual, expected)


@pytest.mark.parametrize(
    "image",
    [
        np.zeros((10, 20), dtype=np.uint8),
        np.zeros((10, 20, 4), dtype=np.uint8),
        np.zeros((10, 20, 3), dtype=np.float32),
    ],
)
def test_req_011_encode_png_rejects_invalid_shape_or_dtype(
    image: np.ndarray,
) -> None:
    """REQ-011: BGR uint8の3チャネル形状でない画像は拒否する."""
    with pytest.raises(ValueError):
        assets.encode_png(image)
