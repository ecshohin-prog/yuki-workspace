"""
ECモール価格CSV出力ツール
品番・商品名・販売価格・在庫数を入力CSVから読み込み、
楽天市場 / Yahoo!ショッピング / au PAY マーケット / Qoo10 向けCSVをダウンロードできる。
"""
import io
import zipfile
import pandas as pd
import streamlit as st

from converters import CONVERTERS, ENCODINGS, validate_input, convert_to_csv_bytes

st.set_page_config(page_title="ECモール価格CSV出力ツール", page_icon="🛒", layout="wide")

st.title("🛒 ECモール価格CSV出力ツール")
st.caption("品番・商品名・販売価格・在庫数を入力して、各ECモール向けCSVをダウンロードできます。")

# ─── テンプレートダウンロード ───────────────────────────────────────────────
with st.expander("📥 入力テンプレートCSVをダウンロード"):
    template_df = pd.DataFrame(
        {
            "品番": ["ABC-001", "ABC-002"],
            "商品名": ["サンプル商品A", "サンプル商品B"],
            "販売価格": [1980, 3300],
            "在庫数": [100, 50],
        }
    )
    st.dataframe(template_df, use_container_width=True)
    template_csv = template_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
    st.download_button(
        label="テンプレートCSVをダウンロード",
        data=template_csv,
        file_name="template_input.csv",
        mime="text/csv",
    )

st.divider()

# ─── CSVアップロード ──────────────────────────────────────────────────────
st.subheader("① 入力CSVをアップロード")
uploaded = st.file_uploader(
    "品番・商品名・販売価格・在庫数を含むCSVファイルを選択してください",
    type=["csv"],
    help="文字コードは UTF-8 または Shift_JIS に対応しています。",
)

df = None
if uploaded is not None:
    try:
        raw = uploaded.read()
        try:
            df = pd.read_csv(io.BytesIO(raw), encoding="utf-8-sig", dtype=str)
        except UnicodeDecodeError:
            df = pd.read_csv(io.BytesIO(raw), encoding="shift_jis", dtype=str)

        df = df.fillna("").apply(lambda col: col.str.strip() if col.dtype == object else col)

        errors = validate_input(df)
        if errors:
            for e in errors:
                st.error(f"⚠️ {e}")
            df = None
        else:
            st.success(f"✅ {len(df)} 件の商品を読み込みました")
            st.dataframe(df, use_container_width=True)
    except Exception as ex:
        st.error(f"CSVの読み込みに失敗しました: {ex}")

# ─── モール選択 ───────────────────────────────────────────────────────────
st.subheader("② 出力するECモールを選択")
all_malls = list(CONVERTERS.keys())
selected_malls = st.multiselect(
    "出力先モール",
    options=all_malls,
    default=all_malls,
    help="複数選択可。ZIPで一括ダウンロードできます。",
)

# ─── 変換・ダウンロード ───────────────────────────────────────────────────
st.subheader("③ CSVを生成・ダウンロード")

if df is None:
    st.info("CSVをアップロードしてください。")
elif not selected_malls:
    st.warning("出力先モールを1つ以上選択してください。")
else:
    # 個別ダウンロードボタン
    cols = st.columns(len(selected_malls))
    for col, mall in zip(cols, selected_malls):
        csv_bytes = convert_to_csv_bytes(df, mall)
        encoding = ENCODINGS[mall]
        filename = f"{mall}_商品データ.csv"
        col.download_button(
            label=f"⬇ {mall}",
            data=csv_bytes,
            file_name=filename,
            mime="text/csv",
            use_container_width=True,
        )

    st.divider()

    # ZIP一括ダウンロード
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for mall in selected_malls:
            csv_bytes = convert_to_csv_bytes(df, mall)
            zf.writestr(f"{mall}_商品データ.csv", csv_bytes)
    zip_buf.seek(0)

    st.download_button(
        label="📦 選択したモールのCSVをまとめてZIPダウンロード",
        data=zip_buf.getvalue(),
        file_name="ecmall_csv_export.zip",
        mime="application/zip",
        type="primary",
        use_container_width=True,
    )

    # プレビュー
    st.subheader("④ 変換後プレビュー")
    preview_mall = st.selectbox("プレビューするモール", selected_malls)
    from converters import CONVERTERS as _C
    preview_df = _C[preview_mall](df)
    st.dataframe(preview_df, use_container_width=True)
