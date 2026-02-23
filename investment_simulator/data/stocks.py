"""
Fetcher de ações via yfinance (Yahoo Finance).

Sem necessidade de API key.
Tickers brasileiros: PETR4.SA, VALE3.SA, BOVA11.SA …
"""

import yfinance as yf
import pandas as pd
import streamlit as st


def _fmt(ticker: str) -> str:
    """Garante sufixo .SA para tickers brasileiros."""
    ticker = ticker.upper().strip()
    if not ticker.endswith(".SA") and "." not in ticker:
        ticker += ".SA"
    return ticker


@st.cache_data(ttl=3_600)
def get_history(ticker: str, period: str = "5y") -> pd.DataFrame:
    """Histórico de preços OHLCV."""
    try:
        df = yf.Ticker(_fmt(ticker)).history(period=period)
        return df
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=3_600)
def get_info(ticker: str) -> dict:
    """Metadados do ativo (nome, setor, P/L, DY…)."""
    try:
        info = yf.Ticker(_fmt(ticker)).info
        return {
            "nome":          info.get("longName", ticker),
            "setor":         info.get("sector", "—"),
            "moeda":         info.get("currency", "BRL"),
            "dy":            (info.get("dividendYield") or 0) * 100,
            "pl":            info.get("trailingPE") or 0,
            "max_52s":       info.get("fiftyTwoWeekHigh") or 0,
            "min_52s":       info.get("fiftyTwoWeekLow") or 0,
            "market_cap":    info.get("marketCap") or 0,
        }
    except Exception:
        return {}


@st.cache_data(ttl=3_600)
def get_multiple_close(tickers: list[str], period: str = "5y") -> pd.DataFrame:
    """
    Preços de fechamento de vários ativos em um único DataFrame.
    Colunas: ticker sem sufixo .SA.
    """
    try:
        formatted = [_fmt(t) for t in tickers]
        raw = yf.download(formatted, period=period, progress=False, auto_adjust=True)

        # yfinance pode retornar MultiIndex ou Index simples
        if isinstance(raw.columns, pd.MultiIndex):
            close = raw["Close"]
        else:
            close = raw[["Close"]] if "Close" in raw.columns else raw

        close.columns = [c.replace(".SA", "") for c in close.columns]
        return close.dropna(how="all")
    except Exception:
        return pd.DataFrame()
