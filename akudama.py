import streamlit as st
import math

# --- 0. 翻訳対策 & ページ設定 ---
st.set_page_config(page_title="Lアクダマドライブ 算出エンジン Pro", layout="centered")

st.components.v1.html(
    """<script>window.parent.document.documentElement.setAttribute('lang', 'ja');
    window.parent.document.documentElement.setAttribute('class', 'notranslate');</script>""",
    height=0,
)

# --- 1. パスワード認証システム ---
CORRECT_PASSWORD = "198339"  # ← ここに実際のパスワードを書く

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

auth_placeholder = st.empty()

if not st.session_state.authenticated:
    with auth_placeholder.container():
        st.title("🔑 有料会員専用ページ")
        # type="password" にすることで入力文字が隠れます
        password_input = st.text_input("パスワードを入力", type="password") 
        if st.button("認証"):
            if password_input == CORRECT_PASSWORD:
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("パスワードが違います")
    st.stop()
# --- 2. 認証後のメインコンテンツ ---

# ★ここ！サイドバーの前に変数定義を一番上に持ってくる
machine_select = "Lアクダマドライブ"

machine_name = "Lアクダマドライブ"
st.title(f"🛡️ {machine_name}")

with st.sidebar:
    st.header("🎰 機種・ホール設定")
        
    akudama_full_data = {
        "1": {"hit": "1/321.2", "at": "1/555.5", "rate": "97.4%",  "at_val": 555.5, "hit_val": 321.2},
        "2": {"hit": "1/319.3", "at": "1/550.7", "rate": "98.2%",  "at_val": 550.7, "hit_val": 319.3},
        "3": {"hit": "1/315.8", "at": "1/543.6", "rate": "100.1%", "at_val": 543.6, "hit_val": 315.8},
        "4": {"hit": "1/307.0", "at": "1/517.8", "rate": "104.1%", "at_val": 517.8, "hit_val": 307.0},
        "5": {"hit": "1/296.9", "at": "1/487.7", "rate": "107.3%", "at_val": 487.7, "hit_val": 296.9},
        "6": {"hit": "1/291.1", "at": "1/472.0", "rate": "112.0%", "at_val": 472.0, "hit_val": 291.1}
    }

    selected_setting = st.radio("設定選択", ["1", "2", "3", "4", "5", "6"], horizontal=True)
    d = akudama_full_data[selected_setting]
    
    st.markdown(f"**設定 {selected_setting}**")
    st.markdown(f"ボーナス初当り {d['hit']}")
    st.markdown(f"AT初当り {d['at']}")
    st.markdown(f"機械割 {d['rate']}")
    
    st.divider()
    kashidashi_mai = st.selectbox("貸出枚数 (1kあたり)", [50, 47, 46], index=2)
    koukan_rate = st.number_input("交換率 (1kあたりの枚数)", value=5.2, step=0.1)



# --- TY・天井の基本定義 ---
st_break_rate = 0.50
at_avg_ty = 850.0
bonus_only_ty = 90.0
ceiling_ty = (at_avg_ty * st_break_rate) + (bonus_only_ty * (1 - st_break_rate))

# --- 2. 滞在モード選択の定義修正 ---
mode_option = st.selectbox("現在の滞在モード", 
    ["通常時 (非短縮)", "設定変更 (リセット)", "前回745G以上ハマり (短縮天井)"])

if mode_option == "通常時 (非短縮)":
    d_target_g, d_ty = 967, ceiling_ty
elif mode_option == "設定変更 (リセット)":
    # リセット時は天井短縮（589G）があるため、G数のみ変更
    d_target_g, d_ty = 589, ceiling_ty
elif mode_option == "前回745G以上ハマり (短縮天井)":
    # 短縮天井時も恩恵は通常と同じボーナス
    d_target_g, d_ty = 967, ceiling_ty

st.divider()

# --- 3. メイン入力 ---
st.subheader("📍 現在の状況入力")
col1, col2 = st.columns(2)
with col1:
    current_g = st.number_input("現在のハマりG数", value=0, min_value=0)
    current_diff_mai = st.number_input("累計差枚数（2400枚区切りバフ用）", value=0)
    target_g = st.number_input("最大天井G数", value=int(d_target_g))
with col2:
    current_mochi_mai = st.number_input("現在の持ち枚数（投資計算用）", value=0, min_value=0)
    threw_count = st.number_input("現在のスルー回数", value=0, min_value=0, max_value=7)
    final_base = st.number_input("50枚あたりの回転数(G)", value=31.0, step=0.1)

st.divider()
col4, col5 = st.columns(2)
with col4:
    final_exp_out = st.number_input("期待獲得枚数(TY)", value=float(d_ty), step=10.0)
with col5:
    st.caption("※TYは上位AT期待値(3086枚)を加味した加重平均値です。")

# --- 4. 計算ロジック（スルー回数バフの精密化） ---

# 解析に基づくスルー天井の振り分け（2回, 4回, 6回がほぼ均等と仮定）
# ここでは「次に当たるボーナスがAT直行（天井）である確率」を算出します

if threw_count >= 6:
    # 6スルー後（7回目）は100%AT
    at_direct_prob = 1.0
elif threw_count >= 4:
    # 4スルー以上：4回目と6回目の振り分けが残っているうちの4回目
    # (33.3 / (33.3 + 33.3)) = 約50%
    at_direct_prob = 0.50
elif threw_count >= 2:
    # 2スルー以上：2回, 4回, 6回の振り分けが残っているうちの2回目
    # (33.3 / (33.3 + 33.3 + 33.3)) = 約33.3%
    at_direct_prob = 0.333
else:
    # 0-1スルー：天井の可能性は極めて低い（0%として計算）
    at_direct_prob = 0.0

# 期待枚数(real_ty)を動的に計算
# 「AT直行時の期待値(850枚)」と「通常時の按分期待値(final_exp_out)」を確率で加重平均
real_ty = (at_avg_ty * at_direct_prob) + (final_exp_out * (1 - at_direct_prob))

# 残りG数と当選確率の計算
limit_rem_g = max(1, target_g - current_g)
base_prob = 1 / d['hit_val']

# 天井付近の当選率ブースト（20G前から期待度アップ）
boost = 20.0 if current_g > (target_g - 20) else 1.0
p = base_prob * boost

# 期待収支計算
avg_rem_g = (1/p) * (1 - math.pow(1 - p, limit_rem_g)) if p > 0 else limit_rem_g
avg_inv_mai = (avg_rem_g + 20) * (50 / final_base) # 確定画面等の20Gを加算

# 収支算出
avg_real_inv_mai = max(0, avg_inv_mai - current_mochi_mai)
expected_profit = (real_ty * (100 / koukan_rate)) - ((avg_real_inv_mai / kashidashi_mai) * 1000)

# --- 5. 結果表示 ---
st.divider()
if expected_profit >= 0:
    st.success(f"期待収支: ＋{math.floor(expected_profit):,} 円")
else:
    st.error(f"期待収支: {math.floor(expected_profit):,} 円")

res1, res2, res3 = st.columns(3)
with res1: 
    st.metric("天井まで残り", f"{limit_rem_g} G")

with res2: 
    st.metric("平均投資枚数", f"{math.ceil(avg_inv_mai)} 枚")
    # ここに注釈を追加
    st.caption(f"※初当り({d['hit']})までの平均投資(ベース{final_base}G)に天井考慮を加算")

with res3: 
    max_inv_money = math.ceil(max(0, (limit_rem_g+20)*(50/final_base)-current_mochi_mai)/kashidashi_mai)*1000
    st.metric("最大追加投資額", f"{max_inv_money:,} 円")

st.subheader("📝 立ち回り・解析備考")

st.info("""
**【現在の解析・立ち回り指針】**
* **天井期待値の捉え方**: 本ツールの期待値は「天井＝ボーナス」かつ「ST突破率50%」を基準とした非常にシビアな数値です。巷の「天井＝AT濃厚」という甘い情報に惑わされないよう注意してください。
* **ヤメ時**: ボーナス/AT終了後、即ヤメが基本。ただし、終了画面やモード示唆演出（液晶左右のUI等）に高モードや天国濃厚のパターンがある場合は続行を検討してください。
* **有利区間**: 差枚数が大幅にプラス（2,000枚超え等）で終了した後は、エンディング経由の上位ATループを狙えるため、期待枚数を手動で調整して押し引きを判断してください。
""")

# 管理用メモ（後からここを編集してnoteに反映できます）
st.caption("※解析情報の更新に合わせて、この備考欄の内容は随時変更・追記が可能です。")