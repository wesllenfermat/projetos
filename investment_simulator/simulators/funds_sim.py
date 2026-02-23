"""
Análise e simulação de Fundos de Investimento.

Dados reais de cotas via CVM (dados abertos).
"""

from __future__ import annotations
import numpy as np
import pandas as pd


def analyze_quotas(df: pd.DataFrame) -> dict:
    """
    Analisa histórico de cotas de um fundo (DataFrame vindo da CVM).

    Espera colunas: DT_COMPTC, VL_QUOTA
    """
    if df.empty or "VL_QUOTA" not in df.columns:
        return {}

    df = df.set_index("DT_COMPTC")["VL_QUOTA"].sort_index().dropna()
    if len(df) < 2:
        return {}

    daily_ret = df.pct_change().dropna()
    ann_vol   = daily_ret.std() * np.sqrt(252) * 100

    # Retornos por período
    now  = df.index[-1]
    perf = {}
    for label, days in [("1m",21),("3m",63),("6m",126),("12m",252),("24m",504),("início",len(df))]:
        if len(df) >= days:
            sub = df.iloc[-days:]
            perf[label] = round((sub.iloc[-1] / sub.iloc[0] - 1) * 100, 2)

    # Max drawdown
    cum  = (1 + daily_ret).cumprod()
    roll = cum.expanding().max()
    mdd  = ((cum - roll) / roll).min() * 100

    return {
        "cota_atual":        round(float(df.iloc[-1]), 6),
        "performance":       perf,
        "volatilidade_anual": round(float(ann_vol),   2),
        "max_drawdown":      round(float(mdd),         2),
        "data_inicio":       df.index[0].strftime("%d/%m/%Y"),
        "data_fim":          df.index[-1].strftime("%d/%m/%Y"),
        "num_dias":          len(df),
    }


def simulate_fund(
    quota_series: pd.Series,
    initial: float,
    monthly: float = 0.0,
    admin_fee_annual: float = 1.0,
) -> pd.DataFrame:
    """
    Simula investimento em um fundo com aportes mensais.

    quota_series : pd.Series indexada por data, valores = cota
    admin_fee_annual : taxa de administração anual (%)
    """
    if quota_series.empty:
        return pd.DataFrame()

    monthly_fee = (1 + admin_fee_annual / 100) ** (1 / 12) - 1
    shares    = initial / quota_series.iloc[0]
    total_inv = initial
    last_mo   = quota_series.index[0].month
    records   = []

    for date, quota in quota_series.items():
        # Aporte mensal
        if monthly and date.month != last_mo:
            shares    += monthly / quota
            total_inv += monthly
            last_mo    = date.month

        # Desconta taxa de adm mensalmente sobre as cotas
        shares *= (1 - monthly_fee)

        val = shares * quota
        records.append({
            "data":     date,
            "cota":     round(quota, 6),
            "cotas":    round(shares, 6),
            "valor":    round(val,    2),
            "investido": round(total_inv, 2),
            "retorno_pct": round((val / total_inv - 1) * 100, 2),
        })

    return pd.DataFrame(records)


def compare_funds(
    funds_dict: dict[str, pd.Series],
    initial: float = 10_000,
    monthly: float = 0.0,
) -> pd.DataFrame:
    """
    Compara retorno normalizado de múltiplos fundos (base 100).

    funds_dict : {nome_fundo: pd.Series_de_cotas}
    """
    frames = {}
    for name, series in funds_dict.items():
        if series.empty:
            continue
        norm = series / series.iloc[0] * 100
        frames[name] = norm

    return pd.DataFrame(frames).dropna(how="all")
