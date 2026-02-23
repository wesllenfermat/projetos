"""
Fetcher de fundos de investimento via CVM (dados abertos).

Sem necessidade de API key.
  Cadastro: https://dados.cvm.gov.br/dados/FI/cad/DADOS/cad_fi.csv
  Cotas:    https://dados.cvm.gov.br/dados/FI/doc/inf_diario/DADOS/inf_diario_fi_YYYYMM.csv
"""

import io
import requests
import pandas as pd
import streamlit as st
from datetime import datetime

from config import CVM_DAILY_BASE, CVM_REGISTRY


@st.cache_data(ttl=86_400)  # 24 h
def get_fund_registry() -> pd.DataFrame:
    """Cadastro geral de fundos da CVM (somente em funcionamento)."""
    try:
        r = requests.get(CVM_REGISTRY, timeout=30)
        r.raise_for_status()
        df = pd.read_csv(
            io.StringIO(r.content.decode("latin-1")),
            sep=";", dtype=str, low_memory=False,
        )
        if "SIT" in df.columns:
            df = df[df["SIT"] == "EM FUNCIONAMENTO NORMAL"]
        return df.reset_index(drop=True)
    except Exception:
        return pd.DataFrame()


def search_funds(registry: pd.DataFrame, query: str) -> pd.DataFrame:
    """Busca fundos pelo nome (coluna DENOM_SOCIAL)."""
    if registry.empty or not query:
        return pd.DataFrame()
    col = "DENOM_SOCIAL"
    if col not in registry.columns:
        return pd.DataFrame()
    mask = registry[col].str.contains(query.upper(), na=False)
    return registry[mask][["CNPJ_FUNDO", col, "TP_FUNDO", "CLASSE"]].head(30)


@st.cache_data(ttl=3_600)
def get_fund_quotas(cnpj: str, months: int = 24) -> pd.DataFrame:
    """
    Cotas diárias de um fundo específico nos últimos N meses.
    Retorna DataFrame com colunas [DT_COMPTC, VL_QUOTA, VL_PATRIM_LIQ, NR_COTST].
    """
    cnpj_clean = cnpj.replace(".", "").replace("/", "").replace("-", "")
    frames = []
    now = datetime.now()

    for i in range(months):
        year  = now.year
        month = now.month - i
        while month <= 0:
            month += 12
            year  -= 1

        url = f"{CVM_DAILY_BASE}inf_diario_fi_{year}{month:02d}.csv"
        try:
            r = requests.get(url, timeout=20)
            if r.status_code != 200:
                continue
            df = pd.read_csv(
                io.StringIO(r.content.decode("latin-1")),
                sep=";", dtype=str, low_memory=False,
            )
            cnpj_col = "CNPJ_FUNDO"
            if cnpj_col not in df.columns:
                continue
            df[cnpj_col] = df[cnpj_col].str.replace(r"[./-]", "", regex=True)
            chunk = df[df[cnpj_col] == cnpj_clean]
            if not chunk.empty:
                frames.append(chunk)
        except Exception:
            continue

    if not frames:
        return pd.DataFrame()

    result = pd.concat(frames, ignore_index=True)
    result["DT_COMPTC"] = pd.to_datetime(result["DT_COMPTC"], errors="coerce")
    for col in ["VL_QUOTA", "VL_PATRIM_LIQ"]:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col].str.replace(",", "."), errors="coerce")
    if "NR_COTST" in result.columns:
        result["NR_COTST"] = pd.to_numeric(result["NR_COTST"], errors="coerce")
    result = result.dropna(subset=["DT_COMPTC", "VL_QUOTA"])
    result = result.sort_values("DT_COMPTC").reset_index(drop=True)
    return result
