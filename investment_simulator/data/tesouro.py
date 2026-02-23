"""
Fetcher para a API pública do Tesouro Direto (B3).

Sem necessidade de API key.
Endpoint: https://www.tesourodireto.com.br/json/...
"""

import requests
import pandas as pd
import streamlit as st

from config import TESOURO_URL


@st.cache_data(ttl=1_800)   # 30 minutos
def get_tesouro_products() -> pd.DataFrame:
    """Retorna DataFrame com todos os títulos disponíveis para compra."""
    try:
        headers = {"User-Agent": "Mozilla/5.0 (InvestmentSimulator/1.0)"}
        r = requests.get(TESOURO_URL, headers=headers, timeout=15)
        r.raise_for_status()
        data = r.json()

        rows = []
        for item in data.get("response", {}).get("TrsrBdTradgList", []):
            b = item.get("TrsrBd", {})
            rows.append({
                "nome":               b.get("nm", ""),
                "vencimento":         b.get("mtrtyDt", ""),
                "taxa_compra":        float(b.get("anulInvstmtRate", 0)),
                "taxa_venda":         float(b.get("anulRedRate", 0)),
                "preco_compra":       float(b.get("untrInvstmtVal", 0)),
                "preco_venda":        float(b.get("untrRedVal", 0)),
                "investimento_min":   float(b.get("minInvstmtAmt", 30.0)),
            })

        df = pd.DataFrame(rows)
        if not df.empty:
            df["vencimento"] = pd.to_datetime(df["vencimento"], errors="coerce")
            df["tipo"] = df["nome"].apply(_classify)
        return df
    except Exception:
        return pd.DataFrame()


def _classify(nome: str) -> str:
    n = nome.lower()
    if "selic"     in n:   return "Tesouro Selic"
    if "ipca"      in n:   return "Tesouro IPCA+"
    if "prefixado" in n:   return "Tesouro Prefixado"
    return "Outro"


def get_tesouro_by_type(tipo: str) -> pd.DataFrame:
    df = get_tesouro_products()
    if df.empty:
        return df
    return df[df["tipo"] == tipo].reset_index(drop=True)
