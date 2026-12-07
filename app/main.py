"""Streamlit の画面（design.md DES-020）.

起動: リポジトリの一番上のフォルダで `streamlit run app/main.py`

画面の部品の番号①〜⑫は requirements.md 4章の表に対応する.
T-051: サイドバー（①〜④）, ゲームの開始, エラー表示（⑫）.
T-052: 見本画像（⑤）, 探索画像（⑥）, 記録（⑩）の表示.
T-053: 探索画像のクリックで回答し（D-05）, 判定メッセージ（⑦）を出す.
T-054: ヒントボタン（⑧）とヒント画像（⑨）.
T-055: 保存ボタン（⑪）, ゲーム中の難易度（②）・カメレオン（③）の変更の反映.
"""

from __future__ import annotations

import base64
from datetime import datetime
from functools import partial
from pathlib import Path

import cv2
import streamlit as st

import assets
import game

# data/ はリポジトリの一番上にある. 起動したフォルダに関係なく見つけられるよう, このファイルの位置から求める.
ROOT = Path(__file__).resolve().parent.parent
BACKGROUND_DIR = ROOT / "data" / "backgrounds"
OBJECT_DIR = ROOT / "data" / "objects"

DIFFICULTY_LABELS = {
    "かんたん": game.Difficulty.EASY,
    "ふつう": game.Difficulty.NORMAL,
    "むずかしい": game.Difficulty.HARD,
}

# st.session_state のキー
KEY_GAME = "game"  # game.Game
KEY_ERROR = "error"  # ⑫に出すエラーメッセージ（str）
KEY_WARNING = "warning"  # ⑫に出す警告（str）
KEY_BACKGROUND = "background_name"  # ①で選んだ背景のファイル名
KEY_DIFFICULTY = "difficulty_label"  # ②で選んだ難易度の表示名
KEY_CHAMELEON = "chameleon"  # ③の ON / OFF
KEY_RESULT = "result"  # ⑦に出す判定結果（True: 正解, False: ちがう, None: まだ回答していない）
KEY_BOARD_COUNT = "board_count"  # ⑥のグラフ部品を作り直した回数（キーに使う）
KEY_HINT = "hint"  # ⑨に出すヒント: (そのヒントを作ったラウンド, 種類の表示名, BGR 画像)

HINT_LABELS = {
    game.HintKind.COLOR: "色ヒント",
    game.HintKind.CONTOUR: "輪郭ヒント",
}


def start_game() -> None:
    """④ ゲーム開始 / リセット: 選択中の背景で Game を作り直す（REQ-001, REQ-002, REQ-012）.

    ボタンの on_click で呼ぶ（画面を描く前に実行されるので, 新しい状態がすぐ表示される）.
    失敗したときは Game を作らず, ⑫にメッセージを出す（NFR-004）.
    """
    st.session_state[KEY_ERROR] = None
    st.session_state[KEY_WARNING] = None
    st.session_state[KEY_RESULT] = None
    st.session_state[KEY_HINT] = None
    try:
        background = assets.load_background(BACKGROUND_DIR / st.session_state[KEY_BACKGROUND])
        objects, failed = assets.load_objects(OBJECT_DIR)
        new_game = game.Game(
            background,
            objects,
            difficulty=DIFFICULTY_LABELS[st.session_state[KEY_DIFFICULTY]],
            chameleon=st.session_state[KEY_CHAMELEON],
        )
    except assets.ImageLoadError as error:
        st.session_state.pop(KEY_GAME, None)
        st.session_state[KEY_ERROR] = f"背景画像を読み込めません: {error}"
        return
    except ValueError as error:
        st.session_state.pop(KEY_GAME, None)
        st.session_state[KEY_ERROR] = str(error)
        return
    if failed:
        st.session_state[KEY_WARNING] = "読み込めなかった対象画像があります: " + ", ".join(failed)
    st.session_state[KEY_GAME] = new_game


def on_difficulty_change() -> None:
    """② 難易度の変更: ゲーム中なら次のラウンドから反映する（REQ-008）."""
    current = st.session_state.get(KEY_GAME)
    if current is not None:
        current.set_difficulty(DIFFICULTY_LABELS[st.session_state[KEY_DIFFICULTY]])


def on_chameleon_change() -> None:
    """③ カメレオンモードの切り替え: ゲーム中なら次のラウンドから反映する（REQ-014）."""
    current = st.session_state.get(KEY_GAME)
    if current is not None:
        current.set_chameleon(st.session_state[KEY_CHAMELEON])


def render_sidebar(background_names: list[str]) -> None:
    """サイドバーの①〜④."""
    with st.sidebar:
        st.header("設定")
        st.selectbox("① 背景画像", background_names, key=KEY_BACKGROUND)
        st.radio(
            "② 難易度",
            list(DIFFICULTY_LABELS),
            index=1,
            key=KEY_DIFFICULTY,
            on_change=on_difficulty_change,
        )
        st.checkbox("③ カメレオンモード", key=KEY_CHAMELEON, on_change=on_chameleon_change)
        st.caption("②③ の変更は, ゲーム中は次の問題から反映されます.")
        label = "④ リセット" if KEY_GAME in st.session_state else "④ ゲーム開始"
        st.button(
            label,
            on_click=start_game,
            disabled=not background_names,
            type="primary",
            width="stretch",
        )


def render_messages(no_background: bool) -> None:
    """⑫ エラー・警告."""
    if no_background:
        st.error("背景画像がありません. data/backgrounds/ に PNG か JPEG の画像を置いてください.")
    if st.session_state.get(KEY_ERROR):
        st.error(st.session_state[KEY_ERROR])
    if st.session_state.get(KEY_WARNING):
        st.warning(st.session_state[KEY_WARNING])


SAMPLE_WIDTH = 160  # ⑤ 見本画像の表示幅（px）


def render_sample_and_stats(current: game.Game) -> None:
    """⑤ 見本画像（変形前の対象. REQ-004）と ⑩ 記録（REQ-010）."""
    sample_col, stats_col = st.columns([1, 2])
    with sample_col:
        st.caption("⑤ この対象をさがそう")
        # 見本は BGRA. 透過を残して表示するため RGBA に直す
        sample_rgba = cv2.cvtColor(current.current_round.sample, cv2.COLOR_BGRA2RGBA)
        st.image(sample_rgba, width=SAMPLE_WIDTH)
    with stats_col:
        stats = current.stats
        time_col, correct_col, hint_col = st.columns(3)
        # 探索時間は操作のたびに更新する（AC-010-1）
        time_col.metric("⑩ 探索時間", f"{int(stats.elapsed_seconds)} 秒")
        correct_col.metric("正解数", stats.correct_count)
        hint_col.metric("ヒント使用回数", stats.hint_count)


# ⑥ 探索画像のクリック（requirements.md D-05）
BOARD_MAX_WIDTH = 800  # 表示幅の上限（px）. これより大きい画像は縮小して表示する
BOARD_STEP = 4  # クリック位置を拾う見えない点の間隔（表示上の px）


@st.cache_data(show_spinner=False)
def _grid_points(width: int, height: int) -> list[dict[str, int]]:
    """表示上 BOARD_STEP px 間隔の点（クリック位置に最も近い点を選ぶために使う）."""
    return [
        {"dx": dx, "dy": dy}
        for dy in range(0, height, BOARD_STEP)
        for dx in range(0, width, BOARD_STEP)
    ]


def _board_spec(image_bgr, width: int, height: int) -> dict:
    """探索画像を敷き, その上に見えない点を並べた Vega-Lite の図の定義."""
    small = cv2.resize(image_bgr, (width, height), interpolation=cv2.INTER_AREA)
    ok, png = cv2.imencode(".png", small)
    if not ok:
        raise ValueError("探索画像を表示用に変換できませんでした")
    url = "data:image/png;base64," + base64.b64encode(png.tobytes()).decode("ascii")
    x_scale = {"domain": [0, width], "nice": False, "zero": False}
    y_scale = {"domain": [0, height], "nice": False, "zero": False, "reverse": True}
    return {
        "width": width,
        "height": height,
        "autosize": {"type": "none"},
        "padding": 0,
        "view": {"stroke": None},
        "layer": [
            {
                "data": {"values": [{"url": url}]},
                "mark": {
                    "type": "image",
                    "width": width,
                    "height": height,
                    "align": "left",
                    "baseline": "top",
                    "tooltip": None,
                },
                "encoding": {
                    "x": {"datum": 0, "type": "quantitative", "scale": x_scale, "axis": None},
                    "y": {"datum": 0, "type": "quantitative", "scale": y_scale, "axis": None},
                    "url": {"field": "url", "type": "nominal"},
                },
            },
            {
                "data": {"values": _grid_points(width, height)},
                "mark": {"type": "point", "opacity": 0, "size": BOARD_STEP * BOARD_STEP, "tooltip": None},
                "params": [
                    {
                        "name": "pick",
                        "select": {"type": "point", "on": "click", "nearest": True, "encodings": ["x", "y"]},
                    }
                ],
                "encoding": {
                    "x": {"field": "dx", "type": "quantitative", "scale": x_scale, "axis": None},
                    "y": {"field": "dy", "type": "quantitative", "scale": y_scale, "axis": None},
                },
            },
        ],
    }


def on_board_click(board_key: str, display_scale: float) -> None:
    """⑥ がクリックされたとき: 元画像の画素座標に直して回答する（REQ-005, REQ-006）.

    グラフ部品の on_select で呼ぶ（画面を描く前に実行されるので, ⑤⑥⑦⑩ がすぐ新しくなる）.
    1回答えるたびにグラフ部品を作り直す（同じ点をもう一度クリックしても反応させるため）.
    """
    current = st.session_state.get(KEY_GAME)
    event = st.session_state.get(board_key)
    if current is None or event is None:
        return
    picked = event.selection.get("pick") or []
    if not picked:
        return
    height, width = current.current_round.search_image.shape[:2]
    x = min(width - 1, max(0, round(picked[0]["dx"] / display_scale)))
    y = min(height - 1, max(0, round(picked[0]["dy"] / display_scale)))
    st.session_state[KEY_RESULT] = current.answer(x, y)
    st.session_state[KEY_BOARD_COUNT] = st.session_state.get(KEY_BOARD_COUNT, 0) + 1


def render_search_image(current: game.Game) -> None:
    """⑥ 探索画像（クリックで回答. D-05）."""
    image = current.current_round.search_image
    height, width = image.shape[:2]
    display_scale = min(1.0, BOARD_MAX_WIDTH / width)
    display_width = max(1, round(width * display_scale))
    display_height = max(1, round(height * display_scale))
    board_key = f"board_{st.session_state.get(KEY_BOARD_COUNT, 0)}"
    st.caption("⑥ 対象だと思う場所をクリックしてください")
    st.vega_lite_chart(
        _board_spec(image, display_width, display_height),
        on_select=partial(on_board_click, board_key, display_scale),
        selection_mode="pick",
        key=board_key,
        width=display_width,
        theme=None,
    )


def render_result() -> None:
    """⑦ 判定メッセージ（REQ-005）."""
    result = st.session_state.get(KEY_RESULT)
    if result is True:
        st.success("⑦ 正解!")
    elif result is False:
        st.error("⑦ ちがいます")


def on_hint(kind: game.HintKind) -> None:
    """⑧ ヒントボタン: ヒント画像を作り, ヒント使用回数を1増やす（REQ-009 AC-009-1, AC-009-3）.

    ボタンの on_click で呼ぶ（⑩のヒント使用回数がすぐ新しくなる）.
    """
    current = st.session_state.get(KEY_GAME)
    if current is None:
        return
    image = current.use_hint(kind)
    st.session_state[KEY_HINT] = (current.current_round, HINT_LABELS[kind], image)


def render_save_button(current: game.Game) -> None:
    """⑪ 探索画像を PNG で保存（ダウンロード）する（REQ-011）.

    保存するのは探索画像そのもので, ヒントや正解位置の印は含めない（AC-011-2）.
    """
    file_name = datetime.now().strftime("kakurenbo_%Y%m%d_%H%M%S.png")
    st.download_button(
        "⑪ 探索画像を保存",
        data=assets.encode_png(current.current_round.search_image),
        file_name=file_name,
        mime="image/png",
        on_click="ignore",
        width="stretch",
    )


def render_hints(current: game.Game) -> None:
    """⑧ ヒントボタン, ⑪ 保存ボタンと ⑨ ヒント画像. ラウンドが変わったら⑨は出さない."""
    columns = st.columns(len(HINT_LABELS) + 1)
    for column, (kind, label) in zip(columns, HINT_LABELS.items()):
        column.button(f"⑧ {label}", on_click=on_hint, args=(kind,), width="stretch")
    with columns[-1]:
        render_save_button(current)

    hint = st.session_state.get(KEY_HINT)
    if hint is not None and hint[0] is current.current_round:
        _, label, image = hint
        st.caption(f"⑨ {label}")
        st.image(image, channels="BGR")


def render_game(current: game.Game) -> None:
    """ゲーム中の画面（⑤〜⑪）."""
    render_sample_and_stats(current)
    render_search_image(current)
    render_result()
    render_hints(current)


def main() -> None:
    st.set_page_config(page_title="AIかくれんぼ", layout="wide")
    st.title("AIかくれんぼ")
    message_area = st.container()  # ⑫ は画面の上部に出す
    try:
        background_names = [path.name for path in assets.list_backgrounds(BACKGROUND_DIR)]
        render_sidebar(background_names)
        with message_area:
            render_messages(no_background=not background_names)
        current = st.session_state.get(KEY_GAME)
        if current is None:
            st.info("サイドバーで背景画像と難易度を選び, 「④ ゲーム開始」を押してください.")
        else:
            render_game(current)
    except Exception as error:  # 画面は異常終了させない（NFR-004）
        with message_area:
            st.error(f"予期しないエラーが発生しました: {error}")


main()
