"""テスト画像20組による精度のテスト（T-060）.

対応: REQ-005（AC-005-3）, REQ-009（AC-009-2） / DES-015, DES-018, DES-021.
data/test_images/pairs.csv の20組を, 難易度とカメレオンの5通りで確かめる（tasks.md T-060, CR-001）.
T-094（CR-003）: 邪魔画像あり（テスト用の対象のうち, 探す対象以外を使う）. 判定は正解の形（answer_mask）,
色ヒントは対象の見えている画素（visible_mask）で数える（requirements.md v1.3）.
"""

import csv
from pathlib import Path

import cv2

import numpy as np
import pytest

import assets
import game
import hints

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
    """pairs.csv の20組を (背景, 対象の名前, 対象, 種, 邪魔画像に使う画像) のリストで返す."""
    objects, failed = assets.load_objects(TEST_IMAGES / "objects")
    assert failed == []
    rows = []
    with open(TEST_IMAGES / "pairs.csv", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            background = assets.load_background(TEST_IMAGES / "backgrounds" / row["background"])
            others = {name: image for name, image in objects.items() if name != row["object"]}
            rows.append((background, row["object"], objects[row["object"]], int(row["seed"]), others))
    assert len(rows) == 20
    return rows


def _build(background, name, obj, seed, difficulty, chameleon, others):
    """種から変形の値を決めて, 邪魔画像つきの1回分の問題を作る."""
    rng = np.random.default_rng(seed)
    params = game.sample_params(difficulty, chameleon, rng)
    return game.build_round(background, name, obj, params, rng, distractors=others)


def _nearest(mask, cx, cy):
    """mask が True の画素のうち, (cx, cy) に最も近い画素の座標."""
    ys, xs = np.nonzero(mask)
    i = int(np.argmin((xs - cx) ** 2 + (ys - cy) ** 2))
    return int(xs[i]), int(ys[i])


@pytest.mark.parametrize(("difficulty", "chameleon"), CONDITIONS, ids=CONDITION_IDS)
def test_req_005_ac_005_3_judgement_on_20_pairs(pairs, difficulty, chameleon):
    """REQ-005 AC-005-3（v1.3）: 20組中20組で, 見えている画素のうち中心に最も近い画素は正解,
    見えている画素から 10 px 以上離れた画素のうち中心に最も近い画素は不正解（邪魔画像あり）."""
    passed = 0
    for background, name, obj, seed, others in pairs:
        round_ = _build(background, name, obj, seed, difficulty, chameleon, others)
        rect = round_.answer_rect
        cx, cy = rect.x + rect.w // 2, rect.y + rect.h // 2
        hit = _nearest(round_.visible_mask, cx, cy)
        kernel = np.ones((2 * FAR + 1, 2 * FAR + 1), dtype=np.uint8)
        far = cv2.dilate(round_.visible_mask.astype(np.uint8), kernel) == 0  # 10 px 以上離れた画素
        miss = _nearest(far, cx, cy)
        if round_.answer_mask[hit[1], hit[0]] and not round_.answer_mask[miss[1], miss[0]]:
            passed += 1
    assert passed == 20


@pytest.mark.parametrize(("difficulty", "chameleon"), CONDITIONS, ids=CONDITION_IDS)
def test_req_009_ac_009_2_color_hint_keeps_object_on_20_pairs(pairs, difficulty, chameleon):
    """REQ-009 AC-009-2（v1.3）: 色ヒントで対象の見えている画素の 50% 以上が残る組が, 20組中18組以上（邪魔画像あり）."""
    ratios = []
    for background, name, obj, seed, others in pairs:
        round_ = _build(background, name, obj, seed, difficulty, chameleon, others)
        mask = round_.visible_mask  # 対象の見えている画素（v1.3）
        hint = hints.color_hint(round_.search_image, round_.target_color)
        kept = hint.sum(axis=2) > 0
        ratios.append((kept & mask).sum() / mask.sum())
    passed = sum(ratio >= 0.5 for ratio in ratios)
    assert passed >= 18, f"{passed}/20. 残った割合: {[round(r, 2) for r in ratios]}"
