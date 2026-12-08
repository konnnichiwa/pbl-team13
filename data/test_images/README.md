# テスト用の画像（data/test_images/）

自動テスト（T-060 など）で使う画像です（design.md 7章, T-002）. 本番の画像（data/backgrounds/, data/objects/）とは別に置き, テストの結果が本番の画像の差し替えに左右されないようにします.

## 構成
| 場所 | 中身 |
|------|------|
| backgrounds/ | 背景 4枚（PNG, 3チャネル, 640×360）: test_grass, test_pebbles, test_toy_blocks, test_wood_floor |
| objects/ | 対象 6枚（PNG, 4チャネルの透過, 128×128）: test_apple, test_car, test_clock, test_fish, test_key, test_star |
| pairs.csv | AC-005-3 と AC-009-2 で使う20組 |

- 出典: 自作. AI アシスタント（Claude）が OpenCV と NumPy の図形描画だけで描いたもの（外部素材なし）
- テストを速くするため, 本番より小さい画像にしている

## pairs.csv の形式
1行目は見出し. 2行目から20行.

| 列 | 内容 |
|----|------|
| background | backgrounds/ の中のファイル名 |
| object | objects/ の中のファイル名 |
| seed | 乱数の種（`np.random.default_rng(seed)` に渡す整数） |

背景4枚 × 対象6枚を順番に組み合わせ, 種は 100〜119.
