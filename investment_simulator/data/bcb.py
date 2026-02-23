"""
Fetcher para a API SGS do Banco Central do Brasil (BCB).

Séries utilizadas (sem necessidade de API key):
  11  – Selic diária (% ao dia)
  12  – CDI diária  (% ao dia)
  433 – IPCA mensal (%)
  189 – IGP-M mensal (%)
"""

import requests
import pandas as pd
import streamlit as st
from datetime import datetime, timedelta

from config import BCB_SERIES

_BASE = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados"


@st.cache_data(ttl=3_600)   # 1 hora
def get_series(
    serie_code: int,
    start_date: str | None = None,
    end_date: str | None = None,
) -> pd.DataFrame:
    """Retorna um DataFrame com colunas [data, valor] para a série informada."""
    if end_date is None:
        end_date = datetime.now().strftime("%d/%m/%Y")
    if start_date is None:
        start_date = (datetime.now() - timedelta(days=365 * 10)).strftime("%d/%m/%Y")

    url = _BASE.format(serie=serie_code)
    params = {"formato": "json", "dataInicial": start_date, "dataFinal": end_date}

    try:
        r = requests.get(url, params=params, timeout=15)
        r.raise_for_status()
        df = pd.DataFrame(r.json())
        df["data"] = pd.to_datetime(df["data"], format="%d/%m/%Y")
        df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
        df = df.dropna().set_index("data").sort_index()
        return df
    except Exception:
        return pd.DataFrame(columns=["valor"])


@st.cache_data(ttl=3_600)
def get_current_rates() -> dict:
    """Retorna CDI, Selic, IPCA e IGP-M atuais em formato resumido."""
    rates: dict = {}
    thirty_days_ago = (datetime.now() - timedelta(days=60)).strftime("%d/%m/%Y")
    one_year_ago    = (datetime.now() - timedelta(days=400)).strftime("%d/%m/%Y")

    # CDI anualizado
    cdi = get_series(BCB_SERIES["cdi_daily"], start_date=thirty_days_ago)
    if not cdi.empty:
        daily = cdi["valor"].iloc[-1] / 100
        rates["cdi_annual"] = round(((1 + daily) ** 252 - 1) * 100, 2)
        rates["cdi_date"]   = cdi.index[-1].strftime("%d/%m/%Y")

    # Selic anualizada
    selic = get_series(BCB_SERIES["selic_daily"], start_date=thirty_days_ago)
    if not selic.empty:
        daily = selic["valor"].iloc[-1] / 100
        rates["selic_annual"] = round(((1 + daily) ** 252 - 1) * 100, 2)

    # IPCA acumulado 12 meses
    ipca = get_series(BCB_SERIES["ipca_monthly"], start_date=one_year_ago)
    if not ipca.empty:
        last12 = ipca["valor"].tail(12) / 100
        rates["ipca_12m"]     = round(((1 + last12).prod() - 1) * 100, 2)
        rates["ipca_monthly"] = round(ipca["valor"].iloc[-1], 2)

    # IGP-M acumulado 12 meses
    igpm = get_series(BCB_SERIES["igpm_monthly"], start_date=one_year_ago)
    if not igpm.empty:
        last12 = igpm["valor"].tail(12) / 100
        rates["igpm_12m"] = round(((1 + last12).prod() - 1) * 100, 2)

    return rates


def accumulate_monthly(df_daily: pd.DataFrame) -> pd.DataFrame:
    """Acumula série diária em retornos mensais."""
    df = df_daily.copy()
    df["valor_fator"] = 1 + df["valor"] / 100
    monthly = df["valor_fator"].resample("ME").prod() - 1
    return monthly.rename("retorno_mensal").to_frame()
