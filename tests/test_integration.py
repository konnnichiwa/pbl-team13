"""テスト画像20組による精度のテスト（T-060）.

対応: REQ-005（AC-005-3）, REQ-009（AC-009-2） / DES-015, DES-018, DES-021.
data/test_images/pairs.csv の20組を, 難易度とカメレオンの5通りで確かめる（tasks.md T-060, CR-001）.
"""

import csv
from pathlib import Path

import numpy as np
import pytest

import assets
import game
import hints
import imaging

TEST_IMAGES = Path(__file__).resolve().parent.parent / "data" / "test_images"

# (難易度, カメレオン) の5通り
CONDITIONS = [
    (game.Difficulty.EASY, False),
    (game.Difficulty.NORMAL, False),
    (game.Difficulty.HARD, False),
    (game.Difficulty.NORMAL, True),
    (game.Difficulty.HARD, True),
]
CONDITION_IDS = ["easy", "normal", "hard", "normal+chameleon", "hard+chameleon"]

FAR = 10  # 正解範囲から離す距離（px）. AC-005-3


@pytest.fixture(scope="module")
def pairs():
    """pairs.csv の20組を (背景, 対象の名前, 対象, 種) のリストで返す."""
    objects, failed = assets.load_objects(TEST_IMAGES / "objects")
    assert failed == []
    rows = []
    with open(TEST_IMAGES / "pairs.csv", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            background = assets.load_background(TEST_IMAGES / "backgrounds" / row["background"])
            rows.append((background, row["object"], objects[row["object"]], int(row["seed"])))
    assert len(rows) == 20
    return rows


def _build(background, name, obj, seed, difficulty, chameleon):
    """種から変形の値を決めて1回分の問題を作る（変形の値も返す）."""
    rng = np.random.default_rng(seed)
    params = game.sample_params(difficulty, chameleon, rng)
    return game.build_round(background, name, obj, params, rng)


def _object_mask(round_, obj, background_shape):
    """探索画像の中で, 合成した対象の透過でない画素（A > 0）の位置."""
    p = round_.params
    transformed = imaging.transform_object(obj, p.scale, p.angle_deg, p.hue_shift_deg)
    transformed = imaging.fit_to_background(transformed, background_shape[:2])
    rect = round_.answer_rect
    assert transformed.shape[:2] == (rect.h, rect.w)  # 正解範囲 = 対象を囲む最小の長方形
    mask = np.zeros(background_shape[:2], dtype=bool)
    mask[rect.y : rect.y + rect.h, rect.x : rect.x + rect.w] = transformed[:, :, 3] > 0
    return mask


@pytest.mark.parametrize(("difficulty", "chameleon"), CONDITIONS, ids=CONDITION_IDS)
def test_req_005_ac_005_3_judgement_on_20_pairs(pairs, difficulty, chameleon):
    """REQ-005 AC-005-3: 20組中20組で, 正解範囲の中心は正解, 範囲から 10 px 以上離れた位置は不正解."""
    passed = 0
    for background, name, obj, seed in pairs:
        round_ = _build(background, name, obj, seed, difficulty, chameleon)
        rect = round_.answer_rect
        height, width = background.shape[:2]
        cx, cy = rect.x + rect.w // 2, rect.y + rect.h // 2
        far_points = [
            (rect.x - FAR, cy),
            (rect.x + rect.w - 1 + FAR, cy),
            (cx, rect.y - FAR),
            (cx, rect.y + rect.h - 1 + FAR),
        ]
        far_points = [(x, y) for x, y in far_points if 0 <= x < width and 0 <= y < height]
        assert far_points, "画像の中に正解範囲から離れた点がない"
        if rect.contains(cx, cy) and not any(rect.contains(x, y) for x, y in far_points):
            passed += 1
    assert passed == 20


@pytest.mark.parametrize(("difficulty", "chameleon"), CONDITIONS, ids=CONDITION_IDS)
def test_req_009_ac_009_2_color_hint_keeps_object_on_20_pairs(pairs, difficulty, chameleon):
    """REQ-009 AC-009-2: 色ヒントで対象の透過でない画素の 50% 以上が残る組が, 20組中18組以上."""
    ratios = []
    for background, name, obj, seed in pairs:
        round_ = _build(background, name, obj, seed, difficulty, chameleon)
        mask = _object_mask(round_, obj, background.shape)
        hint = hints.color_hint(round_.search_image, round_.target_color)
        kept = hint.sum(axis=2) > 0
        ratios.append((kept & mask).sum() / mask.sum())
    passed = sum(ratio >= 0.5 for ratio in ratios)
    assert passed >= 18, f"{passed}/20. 残った割合: {[round(r, 2) for r in ratios]}"
