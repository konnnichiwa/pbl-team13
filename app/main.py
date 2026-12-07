"""Streamlit の画面（design.md DES-020）.

起動: リポジトリの一番上のフォルダで `streamlit run app/main.py`

画面の部品の番号①〜⑫は requirements.md 4章の表に対応する.
T-051: サイドバー（①〜④）, ゲームの開始, エラー表示（⑫）.
T-052: 見本画像（⑤）, 探索画像（⑥）, 記録（⑩）の表示.
"""

from __future__ import annotations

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


def start_game() -> None:
    """④ ゲーム開始 / リセット: 選択中の背景で Game を作り直す（REQ-001, REQ-002, REQ-012）.

    ボタンの on_click で呼ぶ（画面を描く前に実行されるので, 新しい状態がすぐ表示される）.
    失敗したときは Game を作らず, ⑫にメッセージを出す（NFR-004）.
    """
    st.session_state[KEY_ERROR] = None
    st.session_state[KEY_WARNING] = None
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


def render_sidebar(background_names: list[str]) -> None:
    """サイドバーの①〜④."""
    with st.sidebar:
        st.header("設定")
        st.selectbox("① 背景画像", background_names, key=KEY_BACKGROUND)
        st.radio("② 難易度", list(DIFFICULTY_LABELS), index=1, key=KEY_DIFFICULTY)
        st.checkbox("③ カメレオンモード", key=KEY_CHAMELEON)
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


def render_search_image(current: game.Game) -> None:
    """⑥ 探索画像."""
    st.image(current.current_round.search_image, channels="BGR")


def render_game(current: game.Game) -> None:
    """ゲーム中の画面（⑦⑧⑨⑪は T-053〜T-055 で作る）."""
    render_sample_and_stats(current)
    render_search_image(current)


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
