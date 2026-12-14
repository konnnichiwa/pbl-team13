"""ゲーム進行（design.md DES-017〜DES-019）.

T-041: 型（design.md 3章）と難易度の表・変形の値（DES-017）.
T-043: 1回分の問題の作成 build_round（DES-018）.
T-045: Game の開始・回答・記録（DES-019 の前半）.
T-047: Game のヒント・設定変更（DES-019 の後半）.
T-081: クリア判定（DES-019, DES-022. CR-002）.
T-091: 難易度の表の邪魔画像の数（DES-017. CR-003）.
T-093: 邪魔画像の合成と正解の形（DES-018, DES-023. CR-003）.
T-095: 対象の形で判定する Game.answer と, 邪魔画像を渡す Game（DES-019. CR-003）.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
import cv2
import numpy as np

import hints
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
    distractor_count: int = 0  # 邪魔画像の数（REQ-016. CR-003）
    difficulty: Difficulty | None = None  # 値を選んだ難易度（邪魔画像の変形に使う. CR-003）


@dataclass
class Round:
    """1回分の問題（DES-018 で作る）."""

    object_name: str
    sample: np.ndarray  # 変形前の対象画像. BGRA, uint8
    search_image: np.ndarray  # 探索画像. BGR, uint8
    answer_rect: Rect
    params: TransformParams
    target_color: tuple[int, int, int]  # 合成後の対象の代表色. BGR
    visible_mask: np.ndarray  # 対象の見えている画素（bool, H×W. CR-003）
    answer_mask: np.ndarray  # 正解の形 = visible_mask を ANSWER_TOLERANCE_PX 広げたもの（bool, H×W）
    distractors: tuple[tuple[str, Rect], ...]  # 合成した邪魔画像の名前と位置（描いた順）


@dataclass
class Stats:
    """記録（REQ-010）."""

    correct_count: int
    hint_count: int
    elapsed_seconds: float


# クリアに必要な正解数（DES-022. REQ-015）. 変えるときはここだけを直す.
CLEAR_GOAL: int = 10

# 邪魔画像と判定の定数（DES-023. CR-003）
MAX_HIDDEN_RATIO: float = 0.3  # 対象の透過でない画素が邪魔画像に隠れてよい割合の上限（AC-016-3）
ANSWER_TOLERANCE_PX: int = 6  # 正解の形を広げる幅（クリック位置の誤差. REQ-005）
DISTRACTOR_TRIES: int = 10  # 上の層の邪魔画像の位置を選び直す回数
COVER_ALPHA: int = 128  # 邪魔画像のアルファ値がこれ以上なら, その下の対象は隠れたとみなす

# requirements.md REQ-008 の表（DES-017）. 数値を変えるとき（TBD-02）はここだけを直す.
# キー名は TransformParams の項目名と同じにする（"distractors" だけは distractor_count に入れる. CR-003）. 範囲は (下限, 上限), 1つの値のものは (値, 値).
DIFFICULTY_TABLE: dict[Difficulty, dict[str, tuple[float, float] | float | int]] = {
    Difficulty.EASY: {
        "scale": (0.8, 1.0),
        "angle_deg": (0.0, 0.0),
        "hue_shift_deg": (0.0, 0.0),
        "chameleon_alpha": 0.3,
        "distractors": 5,
    },
    Difficulty.NORMAL: {
        "scale": (0.5, 0.8),
        "angle_deg": (-45.0, 45.0),
        "hue_shift_deg": (-30.0, 30.0),
        "chameleon_alpha": 0.5,
        "distractors": 15,
    },
    Difficulty.HARD: {
        "scale": (0.3, 0.5),
        "angle_deg": (0.0, 360.0),
        "hue_shift_deg": (-90.0, 90.0),
        "chameleon_alpha": 0.7,
        "distractors": 30,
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
        distractor_count=int(row["distractors"]),
        difficulty=difficulty,
    )


def _placed_mask(obj: np.ndarray, x: int, y: int, shape: tuple[int, int], min_alpha: int) -> np.ndarray:
    """背景の大きさ（shape）の bool 配列で, (x, y) に置いた obj のアルファ値が min_alpha 以上の画素."""
    mask = np.zeros(shape, dtype=bool)
    h, w = obj.shape[:2]
    mask[y : y + h, x : x + w] = obj[:, :, 3] >= min_alpha
    return mask


def build_round(
    background: np.ndarray,
    object_name: str,
    obj: np.ndarray,
    params: TransformParams,
    rng: np.random.Generator,
    distractors: dict[str, np.ndarray] | None = None,
) -> Round:
    """1回分の問題を作る（DES-018. REQ-003, REQ-004, REQ-006, REQ-007, REQ-013, REQ-014, NFR-003）.

    処理順: 変形（DES-007）→ 背景に収まる大きさに縮小（DES-008）→ 位置の決定（DES-009）
    → 周辺の背景色（DES-010）→ カメレオン（DES-011. alpha > 0 のときだけ）→ 合成（DES-012）
    → 代表色（DES-021. 一番多い色. CR-001 で平均 DES-013 から変更）.

    引数の background と obj は書き換えない. 毎回元の背景に合成するので, 前の対象は残らない（AC-006-3）.
    imaging.py の ValueError はそのまま上に伝える.

    邪魔画像（CR-003. REQ-016）: distractors（対象以外の画像）から params.distractor_count 個を作る.
    約半分は対象の上の層に描き, 対象が隠れる割合が MAX_HIDDEN_RATIO を超えないように位置を選ぶ.
    合成の順は「下の層の邪魔画像 → 対象 → 上の層の邪魔画像」.
    visible_mask は対象の見えている画素, answer_mask はそれを ANSWER_TOLERANCE_PX 広げた正解の形（REQ-005）.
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

    shape = background.shape[:2]
    target_mask = _placed_mask(transformed, x, y, shape, min_alpha=1)
    max_hidden = MAX_HIDDEN_RATIO * np.count_nonzero(target_mask)
    covered = np.zeros(shape, dtype=bool)
    below: list[tuple[str, np.ndarray, int, int]] = []
    above: list[tuple[str, np.ndarray, int, int]] = []

    # 対象と同じ画像は使わない（AC-016-2）. 名前の順に並べて, 同じ種で同じ結果にする（AC-016-5）
    pool = {name: image for name, image in (distractors or {}).items() if name != object_name}
    names = sorted(pool)
    if names and params.distractor_count > 0:
        difficulty = params.difficulty or Difficulty.NORMAL
        for _ in range(params.distractor_count):
            name = names[int(rng.integers(len(names)))]
            dp = sample_params(difficulty, False, rng)
            piece = imaging.transform_object(pool[name], dp.scale, dp.angle_deg, dp.hue_shift_deg)
            piece = imaging.fit_to_background(piece, shape)
            put_above = bool(rng.random() < 0.5)
            dx, dy = imaging.choose_position(piece.shape[:2], shape, rng)
            if put_above:
                for _try in range(DISTRACTOR_TRIES):
                    cover = _placed_mask(piece, dx, dy, shape, min_alpha=COVER_ALPHA)
                    if np.count_nonzero((covered | cover) & target_mask) <= max_hidden:
                        covered |= cover
                        break
                    dx, dy = imaging.choose_position(piece.shape[:2], shape, rng)
                else:
                    put_above = False  # 隠しすぎるので下の層に置く（AC-016-3）
            (above if put_above else below).append((name, piece, dx, dy))

    search_image = background
    placed: list[tuple[str, Rect]] = []
    for name, piece, dx, dy in below:
        search_image, rect = imaging.composite(search_image, piece, dx, dy)
        placed.append((name, rect))
    search_image, answer_rect = imaging.composite(search_image, transformed, x, y)
    for name, piece, dx, dy in above:
        search_image, rect = imaging.composite(search_image, piece, dx, dy)
        placed.append((name, rect))

    visible_mask = target_mask & ~covered
    size = 2 * ANSWER_TOLERANCE_PX + 1
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
    answer_mask = cv2.dilate(visible_mask.astype(np.uint8), kernel) > 0
    return Round(
        object_name=object_name,
        sample=obj.copy(),
        search_image=search_image,
        answer_rect=answer_rect,
        params=params,
        target_color=imaging.dominant_color(transformed),
        visible_mask=visible_mask,
        answer_mask=answer_mask,
        distractors=tuple(placed),
    )


class Game:
    """ゲームの状態（現在のラウンドと記録）を持つ（DES-019）.

    生成した時点で reset() を1回呼んだ状態になる. 乱数は np.random.default_rng(seed) を
    1つだけ使うので, seed を指定すると対象の選択・位置・変形の値がすべて再現できる（NFR-003）.
    """

    def __init__(
        self,
        background: np.ndarray,
        objects: dict[str, np.ndarray],
        difficulty: Difficulty = Difficulty.NORMAL,
        chameleon: bool = False,
        seed: int | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if (
            not isinstance(background, np.ndarray)
            or background.ndim != 3
            or background.shape[2] != 3
            or background.dtype != np.uint8
        ):
            raise ValueError("背景画像は3チャネル（BGR）の uint8 でなければなりません")
        if not objects:
            raise ValueError("対象画像がありません")

        self._background = background.copy()
        # 名前の順に並べておくと, 同じ seed で同じ対象が選ばれる（辞書の順番に左右されない）
        self._objects = {name: objects[name].copy() for name in sorted(objects)}
        self._difficulty = difficulty
        self._chameleon = chameleon
        self._rng = np.random.default_rng(seed)
        self._clock = clock

        self._correct_count = 0
        self._hint_count = 0
        self._start_time = 0.0
        self._cleared_time: float | None = None  # クリアした時刻. 未クリアなら None
        self._round: Round | None = None
        self.reset()

    @property
    def current_round(self) -> Round:
        """現在のラウンド."""
        assert self._round is not None
        return self._round

    @property
    def is_cleared(self) -> bool:
        """クリアしたか（正解数が CLEAR_GOAL に達したか. REQ-015）."""
        return self._cleared_time is not None

    @property
    def stats(self) -> Stats:
        """現在の記録（REQ-010）. 経過時間は reset() からの秒数. クリア後はクリアした時点で止まる."""
        now = self._clock() if self._cleared_time is None else self._cleared_time
        return Stats(
            correct_count=self._correct_count,
            hint_count=self._hint_count,
            elapsed_seconds=now - self._start_time,
        )

    def reset(self) -> None:
        """記録を 0 にし, 時間の計測を始め直し, 新しいラウンドを作る（REQ-012 AC-012-1）."""
        self._correct_count = 0
        self._hint_count = 0
        self._start_time = self._clock()
        self._cleared_time = None
        self._new_round()

    def answer(self, x: int, y: int) -> bool:
        """元画像の画素座標 (x, y) で回答する（REQ-005, REQ-006）.

        正解の形（answer_mask. 対象の見えている画素を 6 px 広げた形. CR-003）の内側なら
        正解数を1増やし, 新しいラウンドに切り替えて True.
        外側なら何も変えずに False.
        正解数が CLEAR_GOAL に達したらクリアにし, 新しいラウンドは作らない（REQ-015 AC-015-1）.
        クリア後は何も変えずに False（AC-015-2）.
        """
        if self.is_cleared or not self._on_answer(x, y):
            return False
        self._correct_count += 1
        if self._correct_count >= CLEAR_GOAL:
            self._cleared_time = self._clock()
        else:
            self._new_round()
        return True

    def use_hint(self, kind: HintKind) -> np.ndarray:
        """ヒント使用回数を1増やし, ヒント画像（BGR）を返す（REQ-009 AC-009-1, AC-009-3）.

        COLOR は色ヒント（DES-015）, CONTOUR は輪郭ヒント（DES-016）.
        """
        if self.is_cleared:
            raise ValueError("クリアした後はヒントを使えません")
        r = self.current_round
        if kind is HintKind.COLOR:
            image = hints.color_hint(r.search_image, r.target_color)
        elif kind is HintKind.CONTOUR:
            image = hints.contour_hint(r.search_image, r.sample)
        else:
            raise ValueError(f"ヒントの種類が正しくありません: {kind!r}")
        self._hint_count += 1
        return image

    def set_difficulty(self, difficulty: Difficulty) -> None:
        """難易度を変える. 次に作るラウンドから反映する（今のラウンドは変えない）."""
        if not isinstance(difficulty, Difficulty):
            raise ValueError(f"難易度が正しくありません: {difficulty!r}")
        self._difficulty = difficulty

    def set_chameleon(self, enabled: bool) -> None:
        """カメレオンモードを切り替える. 次に作るラウンドから反映する（今のラウンドは変えない）."""
        self._chameleon = bool(enabled)

    def _on_answer(self, x: int, y: int) -> bool:
        """(x, y) が正解の形の内側か. 画像の外の座標は False."""
        mask = self.current_round.answer_mask
        height, width = mask.shape
        return 0 <= x < width and 0 <= y < height and bool(mask[y, x])

    def _choose_object_name(self) -> str:
        """ライブラリから対象をランダムに選ぶ. 2枚以上なら直前と別のもの（REQ-006 AC-006-2）."""
        names = list(self._objects)
        if self._round is not None and len(names) >= 2:
            names.remove(self._round.object_name)
        return names[int(self._rng.integers(len(names)))]

    def _new_round(self) -> None:
        name = self._choose_object_name()
        params = sample_params(self._difficulty, self._chameleon, self._rng)
        # 対象以外の画像を邪魔画像として渡す（REQ-016. CR-003）
        others = {other: image for other, image in self._objects.items() if other != name}
        self._round = build_round(
            self._background, name, self._objects[name], params, self._rng, distractors=others
        )
