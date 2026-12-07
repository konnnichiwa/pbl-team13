"""ゲーム進行（design.md DES-017〜DES-019）.

T-041: 型（design.md 3章）と難易度の表・変形の値（DES-017）を定義する.
build_round（DES-018）は T-043, Game（DES-019）は T-045, T-047 で実装する.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    # imaging.Rect は T-021 で実装する. 型注釈にだけ使うので, 実行時には読み込まない.
    from imaging import Rect


class Difficulty(Enum):
    """難易度（REQ-008）."""

    EASY = "easy"
    NORMAL = "normal"
    HARD = "hard"


class HintKind(Enum):
    """ヒントの種類（REQ-009）."""

    COLOR = "color"
    CONTOUR = "contour"


@dataclass(frozen=True)
class TransformParams:
    """探索対象の変形の値（REQ-007, REQ-014）."""

    scale: float
    angle_deg: float
    hue_shift_deg: float
    chameleon_alpha: float


@dataclass
class Round:
    """1回分の問題（DES-018 で作る）."""

    object_name: str
    sample: np.ndarray  # 変形前の対象画像. BGRA, uint8
    search_image: np.ndarray  # 探索画像. BGR, uint8
    answer_rect: Rect
    params: TransformParams
    target_color: tuple[int, int, int]  # 合成後の対象の代表色. BGR


@dataclass
class Stats:
    """記録（REQ-010）."""

    correct_count: int
    hint_count: int
    elapsed_seconds: float


# requirements.md REQ-008 の表（DES-017）. 数値を変えるとき（TBD-02）はここだけを直す.
# キー名は TransformParams の項目名と同じにする. 範囲は (下限, 上限), 1つの値のものは (値, 値).
DIFFICULTY_TABLE: dict[Difficulty, dict[str, tuple[float, float] | float]] = {
    Difficulty.EASY: {
        "scale": (0.8, 1.0),
        "angle_deg": (0.0, 0.0),
        "hue_shift_deg": (0.0, 0.0),
        "chameleon_alpha": 0.3,
    },
    Difficulty.NORMAL: {
        "scale": (0.5, 0.8),
        "angle_deg": (-45.0, 45.0),
        "hue_shift_deg": (-30.0, 30.0),
        "chameleon_alpha": 0.5,
    },
    Difficulty.HARD: {
        "scale": (0.3, 0.5),
        "angle_deg": (0.0, 360.0),
        "hue_shift_deg": (-90.0, 90.0),
        "chameleon_alpha": 0.7,
    },
}


def sample_params(
    difficulty: Difficulty, chameleon: bool, rng: np.random.Generator
) -> TransformParams:
    """難易度の表の範囲から一様に変形の値を選ぶ（DES-017. REQ-008 AC-008-1, REQ-014 AC-014-1）.

    乱数は scale → angle_deg → hue_shift_deg の順に必ず3回使う（範囲が1つの値でも使う）.
    こうすると, 難易度に関係なく乱数の使い方が同じになり, 結果を再現しやすい（NFR-003）.
    カメレオンモードが OFF のとき chameleon_alpha は 0.0, ON のとき表の同化率.
    """
    row = DIFFICULTY_TABLE[difficulty]

    def pick(key: str) -> float:
        low, high = row[key]
        return float(rng.uniform(low, high))

    scale = pick("scale")
    angle_deg = pick("angle_deg")
    hue_shift_deg = pick("hue_shift_deg")
    chameleon_alpha = float(row["chameleon_alpha"]) if chameleon else 0.0
    return TransformParams(
        scale=scale,
        angle_deg=angle_deg,
        hue_shift_deg=hue_shift_deg,
        chameleon_alpha=chameleon_alpha,
    )
