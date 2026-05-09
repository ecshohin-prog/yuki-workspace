"""
各ECモール向けCSV変換ロジック
入力: 品番, 商品名, 販売価格, 在庫数
"""
import pandas as pd
import io


REQUIRED_COLUMNS = {"品番", "商品名", "販売価格", "在庫数"}


def validate_input(df: pd.DataFrame) -> list[str]:
    """入力CSVのバリデーション。エラーメッセージのリストを返す。"""
    errors = []
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        errors.append(f"必須列が不足しています: {', '.join(sorted(missing))}")
        return errors

    if df["販売価格"].dtype == object:
        non_numeric = df[~df["販売価格"].astype(str).str.match(r"^\d+$")]["品番"]
        if not non_numeric.empty:
            errors.append(f"販売価格に数値以外の値があります: {non_numeric.tolist()}")

    if df["在庫数"].dtype == object:
        non_numeric = df[~df["在庫数"].astype(str).str.match(r"^\d+$")]["品番"]
        if not non_numeric.empty:
            errors.append(f"在庫数に数値以外の値があります: {non_numeric.tolist()}")

    if df["品番"].duplicated().any():
        dupes = df[df["品番"].duplicated()]["品番"].tolist()
        errors.append(f"品番が重複しています: {dupes}")

    return errors


def to_rakuten(df: pd.DataFrame) -> pd.DataFrame:
    """
    楽天市場 商品一括登録CSV形式に変換。
    主要フィールドのみ。実際の運用では楽天RMS仕様書に合わせて拡張してください。
    """
    out = pd.DataFrame()
    out["商品管理番号"] = df["品番"]
    out["商品番号"] = df["品番"]
    out["商品名"] = df["商品名"]
    out["販売価格"] = df["販売価格"].astype(int)
    out["在庫数"] = df["在庫数"].astype(int)
    out["在庫タイプ"] = 1          # 1=通常在庫
    out["表示期間(開始日時)"] = ""
    out["表示期間(終了日時)"] = ""
    out["税率区分"] = 10           # 標準税率10%
    out["送料設定"] = 0            # 0=ショップ設定に従う
    out["あす楽フラグ"] = 0
    return out


def to_yahoo(df: pd.DataFrame) -> pd.DataFrame:
    """
    Yahoo!ショッピング 商品データCSV形式に変換。
    """
    out = pd.DataFrame()
    out["コード"] = df["品番"]
    out["表示用商品名"] = df["商品名"]
    out["(税込)販売価格"] = df["販売価格"].astype(int)
    out["在庫数"] = df["在庫数"].astype(int)
    out["在庫管理フラグ"] = 1      # 1=在庫数管理
    out["販売数量上限"] = ""
    out["複数購入割引タイプ"] = 0
    out["ポイント倍率"] = 1
    out["消費税"] = "10%"
    out["送料区分"] = "shop"       # shopの送料設定を使用
    return out


def to_aupay(df: pd.DataFrame) -> pd.DataFrame:
    """
    au PAY マーケット 商品一括登録CSV形式に変換。
    """
    out = pd.DataFrame()
    out["品番"] = df["品番"]
    out["商品名"] = df["商品名"]
    out["販売価格（税込）"] = df["販売価格"].astype(int)
    out["在庫数"] = df["在庫数"].astype(int)
    out["在庫管理"] = 1            # 1=管理する
    out["消費税率"] = 10
    out["送料設定"] = "ショップ設定"
    out["表示フラグ"] = 1          # 1=表示
    out["販売フラグ"] = 1          # 1=販売中
    return out


def to_qoo10(df: pd.DataFrame) -> pd.DataFrame:
    """
    Qoo10 商品一括登録CSV形式に変換。
    """
    out = pd.DataFrame()
    out["Seller Item Code"] = df["品番"]
    out["Item Title"] = df["商品名"]
    out["Price"] = df["販売価格"].astype(int)
    out["Qty"] = df["在庫数"].astype(int)
    out["Item Status"] = "S2"      # S2=販売中
    out["Tax Rate"] = 10
    out["Shipping Fee Type"] = "SHOP"
    out["Weight(KG)"] = ""
    return out


CONVERTERS = {
    "楽天市場": to_rakuten,
    "Yahoo!ショッピング": to_yahoo,
    "au PAY マーケット": to_aupay,
    "Qoo10": to_qoo10,
}

ENCODINGS = {
    "楽天市場": "utf-8-sig",
    "Yahoo!ショッピング": "utf-8-sig",
    "au PAY マーケット": "shift_jis",
    "Qoo10": "utf-8-sig",
}


def convert_to_csv_bytes(df: pd.DataFrame, mall: str) -> bytes:
    """指定モール向けCSVをバイト列で返す。"""
    converted = CONVERTERS[mall](df)
    encoding = ENCODINGS[mall]
    buf = io.BytesIO()
    converted.to_csv(buf, index=False, encoding=encoding)
    return buf.getvalue()
