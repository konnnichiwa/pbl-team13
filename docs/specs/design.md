# 設計書: AIかくれんぼ

- バージョン: v0.4
- 対応する要求仕様書: docs/specs/requirements.md v1.3

## 1. 全体構成（モジュール構成図）
アプリを5つのモジュールに分ける. 矢印は「呼び出す（依存する）」向きを表す. 依存は一方向だけにし, 循環させない.

```
                ┌──────────────────────────┐
                │ app/main.py（画面）       │  担当:
                │ Streamlit の画面・入力    │
                └───┬───────────────┬──────┘
                    │               │
         ファイル読込 │               │ ゲーム操作（開始・回答・ヒント）
                    ▼               ▼
   ┌──────────────────────┐   ┌──────────────────────────┐
   │ app/assets.py         │   │ app/game.py（ゲーム進行） │  担当:
   │ 画像ファイルの入出力  │   │ 状態・難易度・判定・記録  │
   └──────────────────────┘   └───┬───────────────┬──────┘
          担当:                    │               │
                                   ▼               ▼
                   ┌────────────────────────┐ ┌──────────────────────┐
                   │ app/imaging.py          │ │ app/hints.py          │
                   │ 変形・カメレオン・合成  │ │ 色ヒント・輪郭ヒント  │
                   └────────────────────────┘ └──────────────────────┘
                          担当:                       担当:
```

データの流れ（1ラウンド分）:
1. main.py が assets.py で背景画像（BGR）と対象画像の一覧（BGRA）を読み込み, game.py の `Game` に渡す.
2. `Game` が難易度から変形の値（`TransformParams`）を決め, 対象を1枚選ぶ.
3. imaging.py で「変形 → 背景に収まる大きさに縮小 → 合成位置の決定 → 周辺の背景色の取得 → カメレオン処理 → 合成」を行い, 探索画像と正解範囲（`Rect`）を得る.
4. main.py が探索画像と見本画像を表示する. 利用者の位置の指定を, 元画像の画素座標 (x, y) に直して `Game.answer()` に渡す.
5. ヒントボタンが押されたら `Game.use_hint()` が hints.py でヒント画像を作り, main.py が表示する.

ファイルの読み書きは assets.py と main.py だけが行う. game.py, imaging.py, hints.py は NumPy 配列だけを受け取って返すので, 画面なしで自動テストできる.

## 2. モジュールと責務
| モジュール（ファイル） | 責務 | 担当者 | 依存してよいもの |
|------------------------|------|--------|------------------|
| app/assets.py | 背景画像・対象画像の一覧取得と読み込み, 形式の確認, PNG への変換（保存用） | 横山 | OpenCV, NumPy, 標準ライブラリ（pathlib） |
| app/imaging.py | 対象画像の変形（大きさ・回転・色相）, 周辺の背景色の取得, カメレオン処理, 背景への合成と正解範囲の計算 | 横山 | OpenCV, NumPy |
| app/hints.py | 色ヒント画像・輪郭ヒント画像の生成 | 笠松 | OpenCV, NumPy |
| app/game.py | ゲームの状態管理（現在のラウンド, 記録）, 難易度から変形の値を決める, 対象の選択, 正誤判定, リセット | 佐久間 | imaging.py, hints.py, NumPy, 標準ライブラリ（time, dataclasses, enum） |
| app/main.py | Streamlit の画面（部品①〜⑫）, 利用者の入力を座標に変換, エラーメッセージの表示, 保存用のダウンロード | 佐久間 | Streamlit, assets.py, game.py（imaging.py と hints.py は直接呼ばない） |

## 3. データ構造
### 画像の表現
| 種類 | 型 | 形 | チャネル順 | 値の範囲 |
|------|----|----|------------|----------|
| 背景画像・探索画像・ヒント画像 | `numpy.ndarray` | (H, W, 3) | BGR | uint8, 0〜255 |
| 対象画像・見本画像 | `numpy.ndarray` | (h, w, 4) | BGRA | uint8, 0〜255. A = 0 が透過 |

- 画像は OpenCV の標準に合わせて BGR とする. Streamlit で表示するときだけ main.py が `st.image(..., channels="BGR")` で表示する（RGB への変換は main.py の責任）.
- 公開関数は, 引数として受け取った配列を書き換えない（必ず新しい配列を返す）.
- 「透過でない画素」とは A > 0 の画素をいう.

### 座標系
- 原点は画像の左上. x は右向き, y は下向きで, 単位は画素（整数）.
- 位置は常に**元の探索画像の画素座標**で扱う. 画面で縮小表示した場合の変換は main.py が行う.

### 共通のデータ型
| 名前 | 定義する場所 | 内容 |
|------|--------------|------|
| `Rect` | imaging.py | `dataclass(frozen=True)`. `x: int, y: int, w: int, h: int`. 左上 (x, y), 幅 w, 高さ h. 内側とは `x <= px <= x+w-1` かつ `y <= py <= y+h-1`. メソッド `contains(px: int, py: int) -> bool` |
| `Difficulty` | game.py | `Enum`. `EASY = "easy"`, `NORMAL = "normal"`, `HARD = "hard"` |
| `TransformParams` | game.py | `dataclass(frozen=True)`. `scale: float, angle_deg: float, hue_shift_deg: float, chameleon_alpha: float`. `distractor_count: int = 0`（邪魔画像の数）, `difficulty: Difficulty | None = None`（値を選んだ難易度. 邪魔画像の変形に使う）. この2つは v0.4 で追加 |
| `Round` | game.py | `dataclass`. 1回分の問題. `object_name: str`（対象画像のファイル名）, `sample: ndarray BGRA`（変形前の対象画像）, `search_image: ndarray BGR`, `answer_rect: Rect`, `params: TransformParams`, `target_color: tuple[int, int, int]`（合成後の対象の代表色. BGR）. v0.4 で追加: `visible_mask: ndarray bool (H, W)`（対象の見えている画素）, `answer_mask: ndarray bool (H, W)`（正解の形 = visible_mask を ANSWER_TOLERANCE_PX 広げたもの）, `distractors: tuple[tuple[str, Rect], ...]`（合成した邪魔画像の名前と, その透過でない画素を囲む長方形. 描いた順） |
| `Stats` | game.py | `dataclass`. `correct_count: int`, `hint_count: int`, `elapsed_seconds: float` |
| `HintKind` | game.py | `Enum`. `COLOR = "color"`, `CONTOUR = "contour"` |

## 4. 公開インタフェース
### assets.py
### DES-001: `ImageLoadError`
- シグネチャ: `class ImageLoadError(Exception)`
- 入力 / 出力: メッセージに「どのファイルが」「なぜ」読めないかを含める.
- 事前条件 / 事後条件: なし
- 例外: なし（これ自体が例外クラス）
- 担当者: 横山
- 対応REQ: REQ-001, NFR-004

### DES-002: `list_backgrounds`
- シグネチャ: `list_backgrounds(directory: str | Path = "data/backgrounds") -> list[Path]`
- 入力 / 出力: フォルダ内の拡張子 .png / .jpg / .jpeg（大文字小文字を区別しない）のファイルのパスを, ファイル名の昇順で返す.
- 事前条件 / 事後条件: フォルダがない, または画像がないときは空のリストを返す（例外にしない. 空のときのメッセージは main.py が出す）.
- 例外: なし
- 担当者: 横山
- 対応REQ: REQ-001（AC-001-1, AC-001-3）

### DES-003: `load_background`
- シグネチャ: `load_background(path: str | Path) -> np.ndarray`
- 入力 / 出力: 画像ファイルのパス → BGR, uint8, (H, W, 3). グレースケールの画像は3チャネルに変換し, 透過つきの画像はアルファを捨てて返す.
- 事前条件 / 事後条件: Windows の日本語を含むパスでも読めるよう, `cv2.imread` ではなく `np.fromfile` と `cv2.imdecode` で読む.
- 例外: ファイルがない, 画像として読めないときは `ImageLoadError`.
- 担当者: 横山
- 対応REQ: REQ-001（AC-001-2）, NFR-001, NFR-004

### DES-004: `load_objects`
- シグネチャ: `load_objects(directory: str | Path = "data/objects") -> tuple[dict[str, np.ndarray], list[str]]`
- 入力 / 出力: フォルダ内の .png を読み込み, (`{ファイル名: BGRA 画像}`, `読み込めなかったファイル名のリスト`) を返す. 4チャネルでない PNG と読めない PNG は辞書に入れず, 2つ目のリストに入れる.
- 事前条件 / 事後条件: フォルダがない, または使える画像がないときは空の辞書を返す.
- 例外: なし
- 担当者: 横山
- 対応REQ: REQ-002（AC-002-2）, NFR-004

### DES-005: `encode_png`
- シグネチャ: `encode_png(image: np.ndarray) -> bytes`
- 入力 / 出力: BGR, uint8, (H, W, 3) の画像 → PNG 形式のバイト列（`st.download_button` に渡す）.
- 事前条件 / 事後条件: 画素値・大きさを変えずに符号化する（PNG は可逆）.
- 例外: 形・型が違うときは `ValueError`.
- 担当者: 横山
- 対応REQ: REQ-011（AC-011-1）

### imaging.py
### DES-006: `Rect`
- シグネチャ: `@dataclass(frozen=True) class Rect: x: int; y: int; w: int; h: int` と `Rect.contains(px: int, py: int) -> bool`
- 入力 / 出力: 座標 (px, py) が長方形の内側（境界を含む）なら True.
- 事前条件 / 事後条件: w >= 1, h >= 1.
- 例外: なし
- 担当者: 横山
- 対応REQ: REQ-003（AC-003-3）, REQ-005（AC-005-1, AC-005-2）

### DES-007: `transform_object`
- シグネチャ: `transform_object(obj: np.ndarray, scale: float, angle_deg: float, hue_shift_deg: float) -> np.ndarray`
- 入力 / 出力: BGRA 画像 → 拡大縮小・回転・色相変更をした BGRA 画像. 処理順は「色相 → 大きさ → 回転」. 回転は反時計回りを正とし, 切れないようにキャンバスを広げる. 最後に透過でない画素を囲む最小の長方形で切り抜いて返す.
- 事前条件 / 事後条件: `scale > 0`. 色相は HSV 色空間で変える（OpenCV の H は 0〜179 で1が2度なので, 度を2で割って丸める）. アルファチャネルには色相変更を行わない. `hue_shift_deg = 0` のとき色は変わらない.
- 例外: 4チャネルの uint8 でない, または `scale <= 0` のとき `ValueError`.
- 担当者: 横山
- 対応REQ: REQ-007（AC-007-1〜4）

### DES-008: `fit_to_background`
- シグネチャ: `fit_to_background(obj: np.ndarray, bg_shape: tuple[int, int]) -> np.ndarray`
- 入力 / 出力: BGRA 画像と背景の (H, W) → 背景に収まる BGRA 画像. 幅か高さが背景を超えるときだけ, 縦横比を保って縮小する. 収まるときは同じ内容のコピーを返す.
- 事前条件 / 事後条件: 戻り値の幅 <= W かつ高さ <= H.
- 例外: 形が違うとき `ValueError`.
- 担当者: 横山
- 対応REQ: REQ-003（AC-003-4）

### DES-009: `choose_position`
- シグネチャ: `choose_position(obj_shape: tuple[int, int], bg_shape: tuple[int, int], rng: np.random.Generator) -> tuple[int, int]`
- 入力 / 出力: 対象の (h, w) と背景の (H, W) → 対象の左上の座標 (x, y). 範囲は `0 <= x <= W-w`, `0 <= y <= H-h` から一様に選ぶ.
- 事前条件 / 事後条件: 対象が背景に収まっていること（DES-008 の後に呼ぶ）.
- 例外: 収まらないとき `ValueError`.
- 担当者: 横山
- 対応REQ: REQ-003（AC-003-1）, NFR-003

### DES-010: `surrounding_color`
- シグネチャ: `surrounding_color(background: np.ndarray, rect: Rect, margin: int = 20) -> tuple[int, int, int]`
- 入力 / 出力: **合成前の**背景画像（BGR）と合成予定の範囲 → 周辺の帯状領域（rect を上下左右に margin 広げた長方形から rect を除き, 画像外を除いた部分）の各チャネルの中央値（BGR）.
- 事前条件 / 事後条件: 合成前の背景を使うので, 対象の画素は計算に入らない. 帯状領域が空のとき（rect が画像全体のとき）は rect 内の背景の中央値を返す.
- 例外: 形が違うとき `ValueError`.
- 担当者: 横山
- 対応REQ: REQ-013（AC-013-1, AC-013-2）

### DES-011: `apply_chameleon`
- シグネチャ: `apply_chameleon(obj: np.ndarray, bg_color: tuple[int, int, int], alpha: float) -> np.ndarray`
- 入力 / 出力: BGRA 画像 → 各画素の BGR を `(1 - alpha) * 元の色 + alpha * bg_color` にした BGRA 画像（四捨五入して uint8 に戻す）. アルファチャネルは変えない.
- 事前条件 / 事後条件: `0 <= alpha <= 1`. alpha = 0 なら入力と同じ画素値.
- 例外: alpha が範囲外, または形が違うとき `ValueError`.
- 担当者: 横山
- 対応REQ: REQ-014（AC-014-2〜4）

### DES-012: `composite`
- シグネチャ: `composite(background: np.ndarray, obj: np.ndarray, x: int, y: int) -> tuple[np.ndarray, Rect]`
- 入力 / 出力: BGR 背景, BGRA 対象, 左上の座標 → (合成した BGR 画像, 正解範囲 `Rect`). アルファ値で重み付けして混ぜる（`A/255 * 対象 + (1 - A/255) * 背景`）. 正解範囲は, 合成後の座標での透過でない画素を囲む最小の長方形.
- 事前条件 / 事後条件: 対象が背景の内側に収まること. A = 0 の画素では背景の値が変わらない. 背景の配列は書き換えない.
- 例外: はみ出すとき, 透過でない画素が1つもないとき, 形が違うとき `ValueError`.
- 担当者: 横山
- 対応REQ: REQ-003（AC-003-1〜3）

### DES-013: `mean_color`
- シグネチャ: `mean_color(obj: np.ndarray) -> tuple[int, int, int]`
- 入力 / 出力: BGRA 画像 → 透過でない画素の BGR の平均（整数に丸める）.
- 事前条件 / 事後条件: カメレオンのテスト（AC-014-3）で使う. 色ヒントの代表色には DES-021 を使う（CR-001）.
- 例外: 透過でない画素がないとき `ValueError`.
- 担当者: 横山
- 対応REQ: REQ-009, REQ-014（AC-014-3）

### DES-021: `dominant_color`（CR-001 で追加）
- シグネチャ: `dominant_color(obj: np.ndarray, bin_size: int = 32, min_alpha: int = 128) -> tuple[int, int, int]`
- 入力 / 出力: BGRA 画像 → アルファ値が `min_alpha` 以上の画素の色を, B・G・R それぞれ `bin_size` 刻みの箱に分けて数え, 一番画素が多い箱に入る画素の BGR の平均（整数に丸める）.
- 事前条件 / 事後条件: 1色だけの対象では, その色（各チャネル ±1）を返す. 数が同じ箱が複数あるときは, 箱の番号（B, G, R の順に比べる）が小さい方を選ぶ（結果を決まった値にするため）.
- 例外: 4チャネルの uint8 でないとき, アルファ値が `min_alpha` 以上の画素がないとき `ValueError`.
- 担当者: 横山
- 対応REQ: REQ-009（AC-009-2）

### hints.py
### DES-014: `HINT_COLOR_TOLERANCE`（定数）
- シグネチャ: `HINT_COLOR_TOLERANCE: float = 70.0`
- 入力 / 出力: 色ヒントで「近い色」とみなす Lab 色空間での距離の上限. T-002 の 20 組で AC-009-2 を満たす値として 70 にした（CR-001. 66 以上で全難易度が基準を満たす）.
- 事前条件 / 事後条件: なし
- 例外: なし
- 担当者: 笠松
- 対応REQ: REQ-009（AC-009-2）

### DES-015: `color_hint`
- シグネチャ: `color_hint(search_image: np.ndarray, target_color: tuple[int, int, int], tolerance: float = HINT_COLOR_TOLERANCE) -> np.ndarray`
- 入力 / 出力: BGR 探索画像と対象の代表色（BGR）→ 代表色との Lab 距離が tolerance 以下の画素だけ元の色を残し, それ以外を黒 (0, 0, 0) にした BGR 画像（同じ大きさ）.
- 事前条件 / 事後条件: 正解範囲を示す枠や印は描かない.
- 例外: 形が違うとき `ValueError`.
- 担当者: 笠松
- 対応REQ: REQ-009（AC-009-1, AC-009-2, AC-009-4）

### DES-016: `contour_hint`
- シグネチャ: `contour_hint(search_image: np.ndarray, sample: np.ndarray) -> np.ndarray`
- 入力 / 出力: BGR 探索画像と BGRA 見本画像 → 左に探索画像のエッジ画像（Canny. 黒地に白線）, 右に見本画像の輪郭（アルファから求めた外形線. 黒地に白線, **縦横比を保ったまま**探索画像と同じ高さに拡大縮小. CR-001）を並べた BGR 画像.
- 事前条件 / 事後条件: 正解範囲を示す枠や印は描かない. 高さは探索画像と同じ, 幅は探索画像の幅 + 見本部分の幅. 見本部分の幅は `round(見本の幅 × 探索画像の高さ / 見本の高さ)`（1 以上）.
- 例外: 形が違うとき `ValueError`.
- 担当者: 笠松
- 対応REQ: REQ-009（AC-009-3, AC-009-4）

### game.py
### DES-017: `DIFFICULTY_TABLE` と `sample_params`
- シグネチャ: `DIFFICULTY_TABLE: dict[Difficulty, dict[str, tuple[float, float] | float]]`, `sample_params(difficulty: Difficulty, chameleon: bool, rng: np.random.Generator) -> TransformParams`
- 入力 / 出力: requirements.md REQ-008 の表をそのまま定数にする. `sample_params` は表の範囲から一様に値を選び `TransformParams` を返す. `chameleon` が False のとき `chameleon_alpha = 0.0`, True のとき表の同化率. 邪魔画像の数（キー `distractors`, 整数）も表に入れ, `TransformParams.distractor_count` にそのまま入れる. `TransformParams.difficulty` には引数の難易度を入れる（v0.4）.
- 事前条件 / 事後条件: 戻り値の各値は表の範囲内. 表の数値を変えるとき（TBD-02）は, この定数だけを直せばよい.
- 例外: なし
- 担当者: 佐久間
- 対応REQ: REQ-008（AC-008-1）, REQ-014（AC-014-1）, REQ-016

### DES-018: `build_round`
- シグネチャ: `build_round(background: np.ndarray, object_name: str, obj: np.ndarray, params: TransformParams, rng: np.random.Generator, distractors: dict[str, np.ndarray] | None = None) -> Round`（`distractors` は v0.4 で追加）
- 入力 / 出力: 1回分の問題を作る. 処理順は DES-007 → DES-008 → DES-009 → DES-010 → DES-011（alpha > 0 のときだけ）→ DES-012 → DES-021（`target_color`. CR-001 で DES-013 から変更）. `sample` には変形前の `obj` のコピーを入れる.
  - 邪魔画像（v0.4. REQ-016）: `distractors`（対象以外の画像. 名前 → BGRA）が空でなければ, `params.distractor_count` 個を作る. 1個ごとに, 名前順に並べた中から乱数で1枚選び, `sample_params(同じ難易度の値の範囲, カメレオンなし)` 相当の変形（DES-007, DES-008）をし, DES-009 で位置を決め, 乱数で上の層か下の層かを半々に決める. 上の層のものは, 対象の透過でない画素が隠れる割合（アルファ ≥ 128 で隠れたとみなす. 上の層全体の合計）が `MAX_HIDDEN_RATIO` を超えるなら位置を選び直し, `DISTRACTOR_TRIES` 回で収まらなければ下の層にする.
  - `distractors` に対象と同じ名前があっても, それは使わない（AC-016-2）.
  - 合成の順: 下の層の邪魔画像 → 対象 → 上の層の邪魔画像（すべて DES-012）. 邪魔画像の変形の値は, `sample_params(params.difficulty, False, rng)` で対象とは別に選ぶ（`params.difficulty` が None のときは NORMAL）.
  - `visible_mask`: 対象の透過でない画素のうち, 上の層の邪魔画像に隠れていない画素. `answer_mask`: `visible_mask` を半径 `ANSWER_TOLERANCE_PX` の円で広げた（膨張. `cv2.dilate`）もの.
- 事前条件 / 事後条件: 同じ引数・同じ乱数の状態なら同じ `Round` になる. 引数の背景は書き換えない（毎回元の背景に合成するので, 前の対象は残らない）.
- 例外: imaging.py の `ValueError` をそのまま上に伝える.
- 担当者: 佐久間
- 対応REQ: REQ-003, REQ-004, REQ-005, REQ-006（AC-006-3）, REQ-007, REQ-013, REQ-014, REQ-016, NFR-003

### DES-019: `Game`（クラス）
- シグネチャ:
  - `Game(background: np.ndarray, objects: dict[str, np.ndarray], difficulty: Difficulty = Difficulty.NORMAL, chameleon: bool = False, seed: int | None = None, clock: Callable[[], float] = time.monotonic)`
  - `Game.reset() -> None`
  - `Game.answer(x: int, y: int) -> bool`
  - `Game.use_hint(kind: HintKind) -> np.ndarray`
  - `Game.set_difficulty(difficulty: Difficulty) -> None`
  - `Game.set_chameleon(enabled: bool) -> None`
  - プロパティ `Game.current_round -> Round`, `Game.stats -> Stats`, `Game.is_cleared -> bool`（v0.3 で追加）
- 入力 / 出力:
  - 生成した時点で `reset()` を1回呼んだ状態になる.
  - `reset()`: 正解数・ヒント使用回数を 0 にし, 時間の計測を始め直し, 新しいラウンドを作る.
  - `answer(x, y)`: 元画像の画素座標で回答する. `current_round.answer_mask[y, x]` が True なら（v0.4 で長方形から形に変更. REQ-005）正解数を1増やし, 新しいラウンドに切り替えて True を返す. False なら何も変えずに False を返す.
  - `use_hint(kind)`: ヒント使用回数を1増やし, `COLOR` なら DES-015, `CONTOUR` なら DES-016 で作った BGR 画像を返す.
  - `set_difficulty` / `set_chameleon`: 次に作るラウンドから反映する（今のラウンドは変えない）.
  - `stats.elapsed_seconds` は `reset()` からの経過秒数（`clock` で計る）. クリアした後は, クリアした時点の秒数で止まる.
  - クリア（v0.3 で追加. REQ-015）: `answer()` で正解し, 正解数が `CLEAR_GOAL`（DES-022）に達したら `is_cleared` を True にし, 新しいラウンドは作らない（`current_round` は最後のラウンドのまま）. クリア後の `answer()` は何も変えずに False を返し, `use_hint()` は `ValueError` を投げる. `reset()` で `is_cleared` は False に戻る.
- 事前条件 / 事後条件:
  - 新しい対象は `objects` からランダムに選ぶ. `objects` が2枚以上なら直前と別のものを選ぶ.
  - `seed` を指定すると, 対象の選択・位置・変形の値がすべて再現できる（`np.random.default_rng(seed)` を1つだけ使う）. 画面からは `seed=None` で作る.
  - `clock` はテストで時間を差し替えるための引数. 画面からは指定しない.
- 例外: `objects` が空のとき `ValueError("対象画像がありません")`. 背景が3チャネルの uint8 でないとき `ValueError`.
- 担当者: 佐久間
- 対応REQ: REQ-002, REQ-005, REQ-006, REQ-008（AC-008-2）, REQ-009（AC-009-1, AC-009-3）, REQ-010, REQ-012, REQ-014（AC-014-1）, REQ-015, NFR-003
- 邪魔画像（v0.4）: 新しいラウンドを作るとき, `objects` から対象を除いた辞書を `build_round` の `distractors` に渡す.

### DES-022: `CLEAR_GOAL`（定数. v0.3 で追加）
- シグネチャ: `CLEAR_GOAL: int = 10`（game.py）
- 入力 / 出力: クリアに必要な正解数（REQ-015）. 変えるときはこの定数だけを直す.
- 事前条件 / 事後条件: 1 以上.
- 例外: なし
- 担当者: 佐久間
- 対応REQ: REQ-015

### DES-023: 邪魔画像と判定の定数（v0.4 で追加）
- シグネチャ: `MAX_HIDDEN_RATIO: float = 0.3`, `ANSWER_TOLERANCE_PX: int = 6`, `DISTRACTOR_TRIES: int = 10`（game.py）
- 入力 / 出力: 対象が邪魔画像に隠れてよい割合の上限（AC-016-3）, 正解の形を広げる幅（REQ-005）, 邪魔画像の位置を選び直す回数.
- 事前条件 / 事後条件: なし
- 例外: なし
- 担当者: 佐久間
- 対応REQ: REQ-005, REQ-016

### main.py
### DES-020: `main`（画面）
- シグネチャ: `main() -> None`（`streamlit run app/main.py` で起動する. 画面の内部関数は main.py の中で自由に分けてよい）
- 入力 / 出力: 部品①〜⑮を表示する. `Game` は `st.session_state["game"]` に1つだけ保持し, 画面の再実行をまたいで使う.
  - ①は DES-002, 開始時の読み込みは DES-003 と DES-004 を使う.
  - ⑤は `current_round.sample`, ⑥は `current_round.search_image` を表示する（透過部分は白や市松模様で表示してよい）.
  - ⑥での位置の指定方法は TBD-01 で決まる. どの方法でも, 最後は**元画像の画素座標 (x, y) の整数**に直して `Game.answer()` に渡す. 縮小表示しているときは表示倍率で割って戻す.
  - ⑦は直前の `answer()` の結果, ⑨は直前の `use_hint()` の結果を表示する. ラウンドが変わったら⑨を消す.
  - ⑩は `Game.stats` を表示する. 1秒ごとに表示し直す（`st.fragment(run_every=1)` で, ⑩の部分だけを再実行する. v0.3）. 正解数は「正解数 / CLEAR_GOAL」の形.
  - ⑥（v0.3. D-06）: グラフ部品の軸は元画像の画素座標（x: 0〜幅, y: 0〜高さ）. 見えない点は元画像の座標で, 横に約 250 個になる間隔で置く. 選ばれた点の座標をそのまま `Game.answer(x, y)` に渡す（表示倍率で割らない）. 表示幅は⑭のスライダーの値. 吹き出しは図全体の設定（`config.mark.tooltip = false`）で消す. 全画面表示などの操作ボタンは CSS で隠す.
  - ⑬は遊び方の説明, ③と⑨には説明文を付ける.
  - ⑮（v0.3）: `Game.is_cleared` が True のとき, ⑥〜⑨と⑪の代わりにクリア画面を表示する. 「もう一度遊ぶ」は④と同じ処理.
  - ⑪は `st.download_button` に DES-005 の結果を渡す（ファイル名は `kakurenbo_YYYYMMDD_HHMMSS.png`）.
- 事前条件 / 事後条件: imaging.py と hints.py を直接呼ばない（必ず `Game` を通す）.
- 例外: `ImageLoadError` と `ValueError` は main.py ですべて受け止め, ⑫に表示する. 画面は異常終了させない.
- 担当者: 佐久間
- 対応REQ: REQ-001, REQ-002（AC-002-2）, REQ-004, REQ-005（AC-005-1, AC-005-2 の表示）, REQ-008, REQ-009, REQ-010, REQ-011, REQ-012, REQ-014, NFR-001, NFR-004

## 5. 画面の状態遷移
Streamlit は操作のたびにスクリプトを最初から実行し直すので, 状態は `st.session_state` に保存する. `"game"` がないときを「未開始」とする.

| 現在の状態 | イベント | 次の状態 | 備考 |
|------------|----------|----------|------|
| 未開始 | アプリ起動 | 未開始 | ①に背景一覧を表示. 一覧が空なら⑫に「背景画像がありません」を表示し, ④を押せなくする |
| 未開始 | ④ ゲーム開始 | 探索中 | 背景と対象を読み込み `Game` を作る. 記録は 0 |
| 未開始 | ④ ゲーム開始（読み込み失敗 / 対象が0枚） | 未開始 | ⑫にエラーを表示 |
| 探索中 | ⑥で位置を指定（正解） | 探索中（新ラウンド） | ⑦に「正解!」. 正解数 +1. ⑤⑥が新しい画像に変わり, ⑨を消す |
| 探索中 | ⑥で位置を指定（不正解） | 探索中 | ⑦に「ちがいます」. 画像はそのまま |
| 探索中 | ⑧ ヒント | 探索中 | ⑨にヒント画像. ヒント使用回数 +1 |
| 探索中 | ② 難易度の変更 / ③ カメレオンの切り替え | 探索中 | 次のラウンドから反映（`set_difficulty` / `set_chameleon`） |
| 探索中 | ① 背景の変更 | 探索中 | 次に④を押したときに反映 |
| 探索中 | ④ リセット | 探索中（新ラウンド） | 選択中の背景で `Game` を作り直す. 記録は 0 |
| 探索中 | ⑪ 保存 | 探索中 | 探索画像の PNG をダウンロード |

## 6. エラー処理の方針
- **ファイルの問題**（ない, 読めない, 形式が違う）は assets.py で検出し, `ImageLoadError` を投げる. ただし「一覧が空」「一部の対象画像が使えない」は例外にせず, 空のリストや「読めなかったファイル名のリスト」で返す.
- **引数の問題**（形・型が違う, 範囲外の値）は imaging.py, hints.py, game.py で `ValueError` を投げる. 関数の先頭で確かめる.
- **画面**（main.py）は `ImageLoadError` と `ValueError` をすべて受け止め, ⑫に利用者向けのメッセージを表示する. それ以外の例外も受け止めて「予期しないエラーが発生しました」と表示し, 異常終了させない（NFR-004）.
- 一部の対象画像が読めなかったときは, 使える画像だけでゲームを続け, ⑫に読めなかったファイル名を警告として表示する.
- `print` は使わない. エラーの内容は例外のメッセージで伝える.

## 7. テスト方針
### 単体テスト（`python -m pytest`）
- テストファイルはモジュールごとに `tests/test_assets.py`, `tests/test_imaging.py`, `tests/test_hints.py`, `tests/test_game.py` とする. main.py は自動テストの対象外（手動テスト）.
- テスト関数名に REQ の ID を含める（例: `test_req_005_click_inside_rect_is_correct`）.
- 画素値の細かい確認（AC-003-2, AC-007-*, AC-013-1, AC-014-*）は, テストの中で NumPy で作った単純な画像（単色の背景, 単色の正方形の対象など）を使う. こうすると正解の値を計算で決められる.
- ランダムな部分は `Game(seed=...)` または `np.random.default_rng(固定値)` で再現できるようにする（NFR-003）.
- 時間（AC-010-1）は `Game(clock=...)` に偽の時計を渡して確かめる.

### テスト画像
- 置き場所は `data/test_images/` とし, 次の構成にする.
  - `data/test_images/backgrounds/`: テスト用の背景（本番の背景から数枚をコピー）
  - `data/test_images/objects/`: テスト用の対象画像（透過 PNG）
  - `data/test_images/pairs.csv`: AC-005-3 と AC-009-2 で使う「背景ファイル名, 対象ファイル名, 乱数の種」の 20 組
- 正解の決め方: 本アプリは合成した位置が分かっているので, `build_round` が返す `answer_rect` を正解とする. AC-005-3 は「その中心は正解」「その外側 10 px 以上は不正解」を 20 組で確かめる.

### 手動で確認すること（tasks.md の手動テスト項目にする）
- 画面の各部品①〜⑫の表示と操作（REQ-001, REQ-004, REQ-010, REQ-011, REQ-012）
- 位置の指定から判定までの一連の操作（REQ-005, REQ-006）
- 壊れた画像・空のフォルダでも異常終了しないこと（NFR-004）
- Windows と macOS の両方での起動（NFR-001）
- 1920×1080 の背景での処理時間を10回計る（NFR-002）
- 難易度ごとの遊びやすさ（TBD-02 の調整）

## 8. 要求との対応表
| REQ / NFR | DES | 備考 |
|-----------|-----|------|
| REQ-001 背景画像の選択 | DES-001, DES-002, DES-003, DES-020 | 一覧と空のときの表示は DES-020 |
| REQ-002 探索対象の自動選択 | DES-004, DES-019, DES-020 | ランダムな選択は DES-019 |
| REQ-003 探索対象の合成 | DES-006, DES-008, DES-009, DES-012, DES-018 | AC-003-4 は DES-008 |
| REQ-004 見本画像の表示 | DES-018, DES-020 | `Round.sample` を⑤に表示 |
| REQ-005 位置の指定と正誤判定 | DES-006, DES-019, DES-020, DES-018, DES-023 | 判定は answer_mask（対象の形. CR-003）. 位置の指定方法は D-05, D-06 |
| REQ-006 正解後の探索対象の変更 | DES-018, DES-019 | 直前と別の対象を選ぶのは DES-019 |
| REQ-007 探索対象の変形 | DES-007, DES-018 | |
| REQ-008 難易度の設定 | DES-017, DES-019, DES-020 | 表の数値は DES-017 の定数だけで変える |
| REQ-009 ヒントの表示 | DES-014, DES-015, DES-016, DES-019, DES-020, DES-021 | 代表色は DES-021（CR-001） |
| REQ-010 記録の表示 | DES-019, DES-020 | |
| REQ-011 探索画像の保存 | DES-005, DES-020 | |
| REQ-012 リセット | DES-019, DES-020 | |
| REQ-013 周辺の背景色の取得 | DES-010, DES-018 | |
| REQ-014 カメレオンモード | DES-011, DES-013, DES-017, DES-018, DES-019, DES-020 | |
| REQ-015 ゲームのクリア | DES-019, DES-020, DES-022 | CR-002 |
| REQ-016 邪魔画像 | DES-017, DES-018, DES-019, DES-023 | CR-003 |
| NFR-001 対応環境 | DES-003, DES-020 | 日本語パス対策は DES-003. 全モジュールで許可ライブラリのみ使用 |
| NFR-002 処理速度 | DES-007〜DES-016 | 手動で計測 |
| NFR-003 テストでの再現性 | DES-009, DES-018, DES-019 | 乱数は `Game` の `rng` 1つに集約 |
| NFR-004 異常時の振る舞い | DES-001, DES-003, DES-004, DES-020 | 6章の方針 |

## 9. 設計判断の記録
| 論点 | 採用案 | 却下案 | 理由 |
|------|--------|--------|------|
| モジュールの分け方 | 画面・ゲーム進行・画像処理・ヒント・ファイル入出力の5つ | 画面と処理の2つに分ける / 機能（US）ごとに分ける | 3人で並行して作れ, 画面以外は画面なしで自動テストできるため |
| 画像の色の順番 | BGR（OpenCV の標準） | RGB | OpenCV の関数をそのまま使え, 変換忘れのバグを減らせる. RGB が必要なのは Streamlit の表示だけ |
| 位置の指定方法（TBD-01）の扱い | main.py の中に閉じ込め, `Game.answer(x, y)` は元画像の画素座標だけを受け取る | 指定方法ごとに `Game` のインタフェースを変える | TBD-01 がどう決まっても main.py 以外を変えずに済む |
| 正解範囲の形（TBD-03） | 長方形（`Rect`） | 対象の形（マスク） | requirements.md v1.0 の仮決定に合わせる. 変える場合は `Rect.contains` の中身だけを直せばよい |
| 周辺の背景色の求め方 | 合成**前**の背景から, 各チャネルの中央値 | 合成後の画像から平均値 | 対象の画素が混ざらない（AC-013-2）. 中央値は周辺に別の色の物が少しあっても影響を受けにくい |
| 処理の順番 | 変形 → 縮小 → 位置 → 周辺色 → カメレオン → 合成 | カメレオン → 変形 | 周辺色は合成する位置が決まらないと求められないため |
| 乱数の扱い | `Game` が `np.random.Generator` を1つ持ち, 関数に引数で渡す | 各関数で `random` を直接使う | 種を1つ決めればテストで結果を再現できる（NFR-003） |
| ゲームの状態の置き場所 | `Game` クラスに集め, 画面は `st.session_state` に `Game` を1つだけ持つ | `st.session_state` に値をばらばらに持つ | 状態の変化を画面なしでテストできる |
| ⑥の座標（CR-002） | 元画像の画素座標を軸にし, 選んだ点の座標をそのまま使う | 表示上の座標を表示倍率で割る（v0.2 まで） | 全画面表示で縦横の比率が変わると誤判定になった. 元画像の座標なら表示の大きさに左右されない |
| 正誤判定の形（CR-003） | 対象の見えている画素を 6 px 広げた形（answer_mask） | 長方形のまま（TBD-03 の (a)） | 邪魔画像が対象の近くにあると, 長方形では邪魔画像を押しても正解になる. 6 px はクリック位置の誤差（D-05）を見込んだ幅 |
| 邪魔画像の処理の置き場所（CR-003） | game.py の build_round の中で imaging.py の関数を組み合わせる | imaging.py に新しい関数を作る | imaging.py（横山）の公開インタフェースを変えずに済み, 1人の担当で作れる |
| 探索時間の更新（CR-002） | `st.fragment(run_every=1)` で⑩だけを1秒ごとに再実行 | 画面全体を1秒ごとに再実行 | 画面全体だと探索画像を毎秒作り直して重く, クリック中の操作も邪魔される |
| 画像の読み込み | `np.fromfile` + `cv2.imdecode` | `cv2.imread` | `cv2.imread` は Windows で日本語を含むパスを読めないため（NFR-001） |
| 色ヒントの代表色（CR-001） | 一番多い色（DES-021）, 許容範囲 70 | 色の平均（DES-013）のまま許容範囲だけ広げる / テスト画像を1色の対象に限る | 平均は色が複数ある対象で中間色になり対象が消える. 一番多い色は対象が残り, 同じ許容範囲なら背景も残りにくい. テスト画像を選び直して基準を通すのはテストの意味がなくなる |

## 10. 変更履歴
| バージョン | 日付 | 変更内容 |
|------------|------|----------|
| v0.1 | 2026-12-01 | 初版. 5モジュール構成, 公開インタフェース DES-001〜020, 要求との対応表を作成 |
| v0.2 | 2026-12-08 | CR-001: DES-021 `dominant_color` を追加. DES-014 の許容範囲を 70 に, DES-016 を縦横比を保つように, DES-018 の代表色を DES-021 に変更. 4章の各 DES の担当者を記入（2章の担当に合わせた） |
| v0.3 | 2026-12-14 | CR-002: DES-019 にクリア（`is_cleared`）を追加, DES-022 `CLEAR_GOAL` を追加, DES-020 に⑬〜⑮, 1秒ごとの⑩, ⑥の座標の扱い（D-06）を追加 |
| v0.4 | 2026-12-14 | CR-003: 邪魔画像. TransformParams に distractor_count と difficulty, Round に visible_mask と answer_mask を追加. DES-017, DES-018, DES-019 を変更. DES-023 を追加. 判定を形に変更 |
