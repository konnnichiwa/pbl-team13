# 対象画像（data/objects/）

背景を透過にした探索対象の画像を置くフォルダです（requirements.md 5章, T-004）.

## 今入っている画像（仮）
- 23枚: apple, balloon, bell, book, bottle, car, cat, clock, crown, fish, glasses, hat, heart, house, key, mug, mushroom, pencil, person, rocket, star, teapot, umbrella
- 形式: PNG, 4チャネル（BGRA. 透過あり）, 256×256 px
- **出典: 自作.** AI アシスタント（Claude）が, OpenCV と NumPy の図形描画（円・多角形・線）だけで描いたもの. 外部の画像・素材は使っていないので, ライセンスの問題はない
- **仮の画像です.** 要求仕様 D-03 では「画像生成 AI で作る」と決めているため, 画像生成 AI で作った画像ができたら差し替える（差し替えるまで T-004 は完了にしない）

## 画像生成 AI で作り直すときの手順
1. 下の指示文で, 白い無地の背景に対象を1つだけ描かせる
2. 画像編集ソフト（背景の除去機能）で白い背景を透過にし, PNG で保存する
3. 対象が収まる大きさで切り抜き, 幅・高さを 64〜512 px にする（256 px 前後がおすすめ）
4. ファイル名は英小文字で, 対象の名前にする（例: `apple.png`）
5. このファイルの「出典」に, 使った AI サービスの名前と利用規約（商用・教育利用の可否）を書く

### 指示文（例）
共通の指示（どの対象にも付ける）:

```
A single {対象}, centered, isolated on a plain pure white background,
flat cartoon illustration, mostly ONE main color, thin outlines or no outlines,
bright saturated colors, no shadow, no text, no other objects, full object visible, square image.
```

「主な色を1つにする」「太い輪郭線を付けない」のは, 色ヒント（REQ-009）のため.
色ヒントは対象の色の平均を使うので, 色が多い対象や黒い輪郭線が太い対象では, 平均がどの部分とも違う色になり, ヒントに対象がほとんど残らない（T-002 で確認. 時計・車・鍵で 3〜5%）.

{対象} に入れる例: a red apple / a yellow star / a golden key / an orange fish / a wall clock / a red toy car /
a blue coffee mug / a red umbrella / a cartoon cat face / a person standing / a purple balloon / a golden crown /
a small rocket / a teapot / a top hat / a green glass bottle / a red mushroom with white spots / a pencil /
a blue book / a golden bell / a small house / round glasses / a pink heart

## 注意
- 背景画像（data/backgrounds/）に同じ種類の物が写っていないこと（D-04）. 対象を増やしたら, 背景にも同じ種類の物がないか確認する
- 4チャネルでない PNG は読み込まれない（画面の⑫に警告が出る）
