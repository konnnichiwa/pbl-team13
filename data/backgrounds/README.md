# 背景画像（data/backgrounds/）

探索ゲームの舞台になる背景画像を置くフォルダです（requirements.md 5章, T-003）.

## 今入っている画像（仮）
| ファイル | 大きさ | 内容 |
|----------|--------|------|
| autumn_leaves.jpg | 1600×900 | 落ち葉の地面 |
| beach.jpg | 1600×900 | 砂浜と海（貝がら） |
| bricks.jpg | 1600×900 | れんがの壁 |
| confetti.jpg | 1280×720 | 紙吹雪 |
| grass.jpg | 1920×1080 | 草原 |
| mosaic.jpg | 1600×900 | モザイクのタイル |
| night_city.jpg | 1920×1080 | 夜のビル街 |
| paint.jpg | 1280×720 | 絵の具のにじみ |
| pebbles.jpg | 1600×900 | 小石の地面 |
| toy_blocks.jpg | 1600×900 | 散らばった積み木（三角・四角・丸） |
| underwater.jpg | 1920×1080 | 海の中（海藻と泡） |
| wood_floor.jpg | 1600×900 | 木の床 |

- 形式: JPEG（画質 92）, 3チャネル. 幅・高さは要求仕様の 640〜1920 px の範囲内
- **出典: 自作.** AI アシスタント（Claude）が, OpenCV と NumPy の図形描画とノイズだけで描いたもの. 外部の画像・素材は使っていない
- 対象画像（data/objects/）と同じ種類の物（りんご, 星, 魚, 家, 車, 人など）は描いていない（D-04）. 夜のビル街のビルは屋根のない長方形で, 対象の「家」とは形が違う
- **仮の画像です.** 要求仕様 D-03 では「画像生成 AI で作る」と決めているため, 画像生成 AI で作った背景ができたら差し替える（差し替えるまで T-003 は完了にしない）

## 画像生成 AI で作り直すときの指示文（プロンプト）
D-04 のため, **どの指示文にも下の「除外の指示」を必ず付ける**. 対象画像を増やしたら, 除外の一覧にもその名前を足す.

### 除外の指示（必ず付ける）
```
Do NOT include any of these objects anywhere in the image:
apple, balloon, bell, book, bottle, car, cat, clock, crown, fish, glasses, hat, heart,
house, key, mug, mushroom, pencil, person, people, human, rocket, star shape, teapot, umbrella.
No text, no letters, no logos.
```

### 共通の指示
```
A wide landscape image, 16:9, highly detailed and busy with many small elements
spread evenly over the whole picture, bright natural colors, top-down or frontal view,
no single large object in the center.
```

### 場面ごとの指示（例）
| ファイル名の例 | 場面の指示 |
|----------------|------------|
| forest_floor.jpg | `A forest floor covered with fallen leaves, twigs, moss and pebbles.` |
| flower_field.jpg | `A dense meadow full of colorful wildflowers and grass.` |
| toy_room.jpg | `A messy playroom floor with scattered building blocks, puzzle pieces and crayons.` |
| market.jpg | `A crowded vegetable market stall seen from above, with many baskets.` |
| beach.jpg | `A sandy beach seen from above with many seashells, pebbles and seaweed.` |
| library.jpg | `Shelves seen from the front filled with colorful boxes and folders.`（book を除外したので本は描かせない） |
| garden.jpg | `A garden with bushes, stepping stones, and small plants.` |
| candy.jpg | `A pile of colorful wrapped candies seen from above.` |

### 生成後の確認と保存
1. 除外した物が写っていないか, 3人で目で確認する（写っていたら作り直す）
2. 幅・高さが 640〜1920 px になるよう縮小する（16:9 なら 1600×900 か 1920×1080）
3. JPEG（画質 90 前後）か PNG で保存し, 上の表に追記する
4. 使った AI サービスの名前と利用規約（教育利用の可否）を, この README の「出典」に書く
