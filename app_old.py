from __future__ import annotations
import base64, calendar, datetime, json
from pathlib import Path
from typing import List, Dict

import streamlit as st
from PIL import Image

# ==============================
# パス設定（このフォルダ基準）
# ==============================
APP_DIR = Path(__file__).resolve().parent
ASSETS = APP_DIR / "assets"
LUNA_ASSETS = ASSETS / "luna"
DATA = APP_DIR / "data" / "heal_room"
CFG_FILE = DATA / "config.json"
DIARY_DIR = DATA / "entries"
AFFIRM_DIR = DATA / "affirms"
GALLERY_DIR = LUNA_ASSETS / "gallery"

for p in [DATA, DIARY_DIR, AFFIRM_DIR]:
    p.mkdir(parents=True, exist_ok=True)

# ==============================
# 画面設定
# ==============================
st.set_page_config(page_title="ルナの癒しルーム β", page_icon="🌙", layout="centered")

# （あれば）外部CSS
CSS_PATH = ASSETS / "theme.css"
if CSS_PATH.exists():
    st.markdown(f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

# ==============================
# サウンド関連（最小構成）
# ==============================
def load_audio_bytes(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except Exception:
        return None


def sfx_click():
    """クリック音（任意）"""
    p = ASSETS / "sounds" / "sfx" / "click.mp3"
    if p.exists():
        st.audio(load_audio_bytes(p), format="audio/mp3", autoplay=True)


def voice_greet_auto() -> bytes | None:
    """時間帯に応じた挨拶ボイス（なければNone）"""
    h = datetime.datetime.now().hour
    name = (
        "greet_morning.wav" if 5 <= h < 11 else
        "greet_noon.wav"    if 11 <= h < 17 else
        "greet_evening.wav" if 17 <= h < 22 else
        "greet_night.wav"
    )
    p = ASSETS / "sounds" / "voices" / "luna" / name
    if p.exists():
        return load_audio_bytes(p)
    return None


# ==============================
# 共通ヘルパ
# ==============================
def now_iso() -> str:
    return datetime.datetime.now().isoformat(timespec="seconds")


def read_diary_entries() -> List[Dict]:
    """日記エントリを新しい順に読む"""
    rows = []
    for d in DIARY_DIR.glob("*"):
        meta = d / "meta.json"
        if meta.exists():
            try:
                m = json.loads(meta.read_text(encoding="utf-8"))
                rows.append({"path": d, **m})
            except Exception:
                pass
    rows.sort(key=lambda r: r.get("ts", ""), reverse=True)
    return rows


def today_has_diary() -> bool:
    t = datetime.date.today().isoformat()
    return any(r.get("ts", "").startswith(t) for r in read_diary_entries())


def today_has_affirm() -> bool:
    p = AFFIRM_DIR / "done.jsonl"
    if not p.exists():
        return False
    t = datetime.date.today().isoformat()
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            if json.loads(line).get("ts", "").startswith(t):
                return True
        except Exception:
            pass
    return False


def last_updated_date_str(kind: str) -> str:
    """サイドバー用の「最終更新日」表示"""
    if kind == "diary":
        ent = read_diary_entries()
        if ent:
            dt = datetime.datetime.fromisoformat(ent[0]["ts"]).date()
            return dt.strftime("%m/%d")
        return "—"
    if kind == "affirm":
        p = AFFIRM_DIR / "done.jsonl"
        if p.exists():
            last = json.loads(p.read_text(encoding="utf-8").splitlines()[-1])
            dt = datetime.datetime.fromisoformat(last["ts"]).date()
            return dt.strftime("%m/%d")
        return "—"
    return "—"


# ==============================
# 設定・テーマ
# ==============================
DEFAULT_CFG = {
    "font_scale": 3,
    "theme": "light",
    "character_name": "ルナ",
    "user_howto_call": "ご主人",
}


def load_cfg() -> dict:
    if CFG_FILE.exists():
        try:
            data = json.loads(CFG_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {**DEFAULT_CFG, **data}
        except Exception:
            pass
    return DEFAULT_CFG.copy()


def save_cfg(cfg: dict) -> dict:
    fs = int(cfg.get("font_scale", 3))
    fs = max(1, min(5, fs))
    theme = "dark" if cfg.get("theme") == "dark" else "light"

    safe_cfg = {
        "font_scale": fs,
        "theme": theme,
        "character_name": (cfg.get("character_name") or "ルナ").strip() or "ルナ",
        "user_howto_call": (cfg.get("user_howto_call") or "ご主人").strip() or "ご主人",
    }
    CFG_FILE.write_text(json.dumps(safe_cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    return safe_cfg


st.session_state.setdefault("cfg", load_cfg())


def get_query_params():
    try:
        return dict(st.query_params)  # 新API
    except Exception:
        try:
            return dict(st.experimental_get_query_params())
        except Exception:
            return {}


params = get_query_params()
# ?safe=1 で設定リセット
if params.get("safe") in (["1"], "1", "true", "True"):
    st.session_state["cfg"] = DEFAULT_CFG.copy()
    save_cfg(DEFAULT_CFG)


def inject_runtime_theme():
    cfg = st.session_state["cfg"]
    fs = int(cfg.get("font_scale", 3))
    fs = max(1, min(5, fs))
    scale = {1: 0.95, 2: 0.98, 3: 1.00, 4: 1.08, 5: 1.18}[fs]

    theme = cfg.get("theme", "light")
    if theme == "dark":
        st.markdown("""
        <style>
          .stApp { background:#0f172a !important; }
          body, .block-container { color:#e5e7eb !important; }
          .luna-title { color:#e5e7eb !important; }
        </style>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <style>
          .stApp { background:#ffffff !important; }
          body, .block-container { color:#111827 !important; }
          .luna-title { color:#111827 !important; }
        </style>
        """, unsafe_allow_html=True)

    st.markdown(
        f"<style> html, body {{ font-size:{scale}rem; }} </style>",
        unsafe_allow_html=True
    )


inject_runtime_theme()

# ==============================
# ナビ（ページ切り替え）
# ==============================
if "_nav_next" in st.session_state:
    st.session_state["nav_page"] = st.session_state.pop("_nav_next")
    st.rerun()

st.sidebar.markdown("### 📚 ナビ")
pages = {
    "home": "🏠 ホーム",
    "diary": f"📒 日記（{last_updated_date_str('diary')}）",
    "affirm": f"🗣️ アファ（{last_updated_date_str('affirm')}）",
    "calendar": "🗓️ カレンダー",
    "gallery": "🖼️ ギャラリー",
    "settings": "⚙️ 設定",
}

page_key = st.sidebar.radio(
    "ページ",
    list(pages.keys()),
    format_func=lambda k: pages[k],
    key="nav_page",
    label_visibility="collapsed",
)


# ==============================
# 共通コンポーネント
# ==============================
class Card:
    def __enter__(self):
        st.markdown('<div class="luna-card">', unsafe_allow_html=True)

    def __exit__(self, *a):
        st.markdown("</div>", unsafe_allow_html=True)


def hero_center():
    cfg = st.session_state["cfg"]
    call = cfg.get("user_howto_call", "ご主人")

    hero_png = LUNA_ASSETS / "hero.png"
    avatar_svg = LUNA_ASSETS / "avatar.svg"

    st.markdown('<div style="text-align:center;">', unsafe_allow_html=True)
    if hero_png.exists():
        st.image(str(hero_png), width=280)
    elif avatar_svg.exists():
        svg_b64 = base64.b64encode(avatar_svg.read_bytes()).decode()
        st.markdown(
            f"<img src='data:image/svg+xml;base64,{svg_b64}' width='280' "
            "style='border-radius:24px;box-shadow:0 10px 28px rgba(124,131,255,.18)'/>",
            unsafe_allow_html=True
        )
    else:
        st.markdown("<div style='font-size:64px;'>🌙</div>", unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    h = datetime.datetime.now().hour
    if 5 <= h < 11:
        msg = f"おはよう、{call}。今日も小さく整えていこ。"
    elif 11 <= h < 17:
        msg = f"お昼だね、{call}。深呼吸して肩の力を抜こっ。"
    elif 17 <= h < 22:
        msg = f"おつかれさま、{call}。少し自分をねぎらお？"
    else:
        msg = f"夜更かしさん？ 無理しないで休める準備しよ、{call}。"

    st.markdown(
        f"""
        <div style="display:flex;justify-content:center;">
          <div style="max-width:720px;">
            <div style="position:relative;background:#fff;border:1px solid #dfe3ff;
                border-radius:16px;padding:14px 16px;box-shadow:0 10px 28px rgba(124,131,255,.08);">
              <span style="color:#374151;">{msg}</span>
              <div style="position:absolute;left:30px;top:-12px;width:0;height:0;
                   border:12px solid透明;border-bottom-color:#fff;"></div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True
    )


# ==============================
# ページ：ホーム
# ==============================
if page_key == "home":
    st.markdown("## ルナの癒しルーム β")
    hero_center()

    with st.expander("🔊 音声チェック（最初に押すと安定）"):
        if st.button("再生テスト"):
            sfx_click()
            vb = voice_greet_auto()
            if vb:
                st.audio(vb, autoplay=True)
            else:
                st.info("音源ファイルが見つかりませんでした。assets/sounds を確認してね。")

    st.markdown("---")
    st.write(f"**今日のチェック**：日記 {'✅' if today_has_diary() else '□'} / アファ {'✅' if today_has_affirm() else '□'}")

    c1, c2 = st.columns(2)
    if c1.button("📒 日記をつける"):
        st.session_state["_nav_next"] = "diary"
        st.rerun()
    if c2.button("🗣️ アファをやる"):
        st.session_state["_nav_next"] = "affirm"
        st.rerun()

    st.caption("※β版です。今後、自然音/ボイス/表情差分などを追加予定。")


# ==============================
# ページ：日記
# ==============================
elif page_key == "diary":
    st.markdown("## 📒 日記をつける")

    col_a, col_b = st.columns([3, 2])
    with col_a:
        emoji = st.selectbox("今日の気分", ["🙂", "😃", "😌", "😴", "😕", "😢", "😠", "😭", "🤗", "😇"])
        mood = st.slider("今日の点数（0〜10）", 0, 10, 6)
        tags_str = st.text_input("タグ（例：ルナ, 休息）", "")
        text = st.text_area("いまの気持ち", height=140, placeholder="自由に書いてね…")

    with col_b:
        imgs = st.file_uploader("画像（任意・複数可）", type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True)
        if imgs:
            st.caption("プレビュー（最大3枚）")
            for f in imgs[:3]:
                st.image(f, use_container_width=True)

    if st.button("💾 保存する"):
        ts = now_iso()
        entry_dir = DIARY_DIR / ts.replace(":", "-")
        entry_dir.mkdir(parents=True, exist_ok=True)
        meta = {
            "ts": ts,
            "mood": mood,
            "tags": [t.strip() for t in tags_str.split(",") if t.strip()],
            "text": text,
            "emoji": emoji,
        }
        (entry_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

        if imgs:
            for i, f in enumerate(imgs, start=1):
                ext = Path(f.name).suffix.lower()
                out = entry_dir / f"img_{i}{ext}"
                try:
                    Image.open(f).save(out)
                except Exception:
                    out.write_bytes(f.getbuffer())

        st.success("保存しました！")
        st.rerun()

    st.markdown("---")
    st.markdown("### 今日の記録")
    today = datetime.date.today().isoformat()
    todays = [e for e in read_diary_entries() if e["ts"].startswith(today)]
    if not todays:
        st.caption("※ 今日の記録はまだありません。上で保存してね。")
    else:
        for e in todays:
            with st.expander(f"{e['ts']}｜{e['emoji']}｜気分:{e['mood']}"):
                st.write(e["text"])


# ==============================
# ページ：アファメーション
# ==============================
elif page_key == "affirm":
    st.markdown("## 🗣️ アファメーション")

    topic = st.text_input("テーマ（例：仕事/健康/自信）", "")
    if st.button("短い例を表示"):
        st.session_state["last_affirm"] = f"私は{topic or '前向き'}に一歩進んでいく。"

    aff = st.text_input("アファ文", st.session_state.get("last_affirm", "私は今日、自分を整える。"))
    if st.button("実行した！"):
        (AFFIRM_DIR / "done.jsonl").open("a", encoding="utf-8").write(
            json.dumps({"ts": now_iso(), "text": aff}, ensure_ascii=False) + "\n"
        )
        st.success("記録しました。")


# ==============================
# ページ：カレンダー
# ==============================
elif page_key == "calendar":
    import pandas as pd

    st.markdown("## 🗓️ カレンダー")

    today = datetime.date.today()
    year, month = today.year, today.month

    diary_days = set()
    for e in read_diary_entries():
        try:
            diary_days.add(datetime.datetime.fromisoformat(e["ts"]).date())
        except Exception:
            pass

    affirm_days = set()
    p = AFFIRM_DIR / "done.jsonl"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                affirm_days.add(datetime.datetime.fromisoformat(json.loads(line)["ts"]).date())
            except Exception:
                pass

    cal = calendar.Calendar(firstweekday=6)  # 日曜始まり
    weeks = cal.monthdatescalendar(year, month)
    df = pd.DataFrame([[d for d in w] for w in weeks], columns=["日", "月", "火", "水", "木", "金", "土"])

    def cell(d: datetime.date) -> str:
        if d.month != month:
            return ""
        mark = "🌸" if (d in diary_days and d in affirm_days) else \
               "📒" if d in diary_days else \
               "🗣️" if d in affirm_days else ""
        return f"{d.day} {mark}"

    show = df.applymap(cell)
    st.dataframe(show, hide_index=True, use_container_width=True)
    st.caption("📒=日記 / 🗣️=アファ / 🌸=両方")


# ==============================
# ページ：ギャラリー
# ==============================
elif page_key == "gallery":
    st.markdown("## 🖼️ ギャラリー")
    imgs = sorted(GALLERY_DIR.glob("*.png"))
    if not imgs:
        st.info("まだギャラリー画像がありません。assets/luna/gallery にPNGを入れると表示されます。")
    else:
        cols = st.columns(3)
        for i, p in enumerate(imgs):
            with cols[i % 3]:
                st.image(str(p), caption=p.stem, use_column_width=True)


# ==============================
# ページ：設定
# ==============================
elif page_key == "settings":
    st.markdown("## ⚙️ 設定")
    cfg = st.session_state["cfg"]

    cfg["font_scale"] = st.slider("文字の大きさ（1=小 / 5=大）", 1, 5, int(cfg.get("font_scale", 3)))
    cfg["theme"] = st.radio(
        "背景（テーマ）", ["light", "dark"], horizontal=True,
        index=0 if cfg.get("theme", "light") == "light" else 1
    )
    cfg["character_name"] = st.text_input("キャラクター名", cfg.get("character_name", "ルナ"))

    call_choices = ["君", "あなた", "ご主人", "直呼び"]
    current_call = cfg.get("user_howto_call", "ご主人")
    if current_call not in call_choices:
        current_call = "ご主人"
    cfg["user_howto_call"] = st.selectbox("使用者の呼び方", call_choices, index=call_choices.index(current_call))

    st.info("保存すると即反映＆次回起動時も保持。表示が崩れたらURL末尾に ?safe=1 を付けると復旧できます。")

    c1, c2 = st.columns(2)
    if c1.button("保存"):
        st.session_state["cfg"] = save_cfg(cfg)
        st.success("保存しました。")
        st.rerun()

    if c2.button("元に戻す"):
        st.session_state["cfg"] = load_cfg()
        st.rerun()
