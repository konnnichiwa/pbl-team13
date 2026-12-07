"""ゲーム進行（design.md DES-017〜DES-019）.

T-041: 型（design.md 3章）と難易度の表・変形の値（DES-017）.
T-043: 1回分の問題の作成 build_round（DES-018）.
Game（DES-019）は T-045, T-047 で実装する.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import numpy as np

import imaging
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


def build_round(
    background: np.ndarray,
    object_name: str,
    obj: np.ndarray,
    params: TransformParams,
    rng: np.random.Generator,
) -> Round:
    """1回分の問題を作る（DES-018. REQ-003, REQ-004, REQ-006, REQ-007, REQ-013, REQ-014, NFR-003）.

    処理順: 変形（DES-007）→ 背景に収まる大きさに縮小（DES-008）→ 位置の決定（DES-009）
    → 周辺の背景色（DES-010）→ カメレオン（DES-011. alpha > 0 のときだけ）→ 合成（DES-012）
    → 代表色（DES-013）.

    引数の background と obj は書き換えない. 毎回元の背景に合成するので, 前の対象は残らない（AC-006-3）.
    imaging.py の ValueError はそのまま上に伝える.
    """
    transformed = imaging.transform_object(
        obj, params.scale, params.angle_deg, params.hue_shift_deg
    )
    transformed = imaging.fit_to_background(transformed, background.shape[:2])
    x, y = imaging.choose_position(transformed.shape[:2], background.shape[:2], rng)

    if params.chameleon_alpha > 0:
        # 周辺色は合成前の背景から求める（AC-013-2）. 合成予定の範囲は対象画像の大きさそのもの.
        planned = Rect(x, y, transformed.shape[1], transformed.shape[0])
        bg_color = imaging.surrounding_color(background, planned)
        transformed = imaging.apply_chameleon(transformed, bg_color, params.chameleon_alpha)

    search_image, answer_rect = imaging.composite(background, transformed, x, y)
    return Round(
        object_name=object_name,
        sample=obj.copy(),
        search_image=search_image,
        answer_rect=answer_rect,
        params=params,
        target_color=imaging.mean_color(transformed),
    )
