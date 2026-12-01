# AIかくれんぼ（PBL チーム13）

背景画像に切り抜いた人物・物体を合成し, それを探す探索ゲームです. 仕様は docs/specs/ を見てください.

## 必要なもの
- Python 3.10 以上（Windows / macOS）
- ライブラリ: OpenCV, NumPy, Streamlit（AGENTS.md で許可されたもののみ）と, テスト用の pytest

```
python -m pip install opencv-python numpy streamlit pytest
```

## 起動方法
リポジトリの一番上のフォルダ（この README があるフォルダ）で実行します. 画像は `data/backgrounds/` と `data/objects/` から読み込むため, 別のフォルダから起動すると画像が見つかりません.

```
streamlit run app/main.py
```

ブラウザが自動で開きます. 開かない場合は, 表示された URL（例: http://localhost:8501）を開いてください.

## テストの実行方法
リポジトリの一番上のフォルダで実行します.

```
python -m pytest
```

- テストは `tests/` に置きます. `pytest.ini` で `pythonpath = app` を設定しているので, テストからは `import imaging` のように, `app.` を付けずに読み込みます.
- テスト画像は `data/test_images/` に置きます.

## フォルダ構成
| フォルダ | 内容 |
|----------|------|
| app/ | アプリ本体（assets.py, imaging.py, hints.py, game.py, main.py） |
| tests/ | 自動テスト |
| data/backgrounds/ | 本番用の背景画像 |
| data/objects/ | 本番用の対象画像（透過 PNG） |
| data/test_images/ | テスト用の画像 |
| docs/specs/ | 要求仕様書・設計書・タスクリスト |
