"""
Motor de simulação para Ações.

Inclui:
  - Estatísticas históricas (retorno, volatilidade, Sharpe, drawdown, VaR)
  - Backtesting com aportes mensais
  - Simulação Monte Carlo para projeção futura
"""

from __future__ import annotations
import numpy as np
import pandas as pd


# ── Estatísticas ──────────────────────────────────────────────────────────────

def returns(prices: pd.Series) -> pd.Series:
    return prices.pct_change().dropna()


def statistics(prices: pd.Series, risk_free_annual: float = 13.75) -> dict:
    """
    Estatísticas anualizadas a partir do histórico de preços diários.

    risk_free_annual : taxa livre de risco (% a.a.) – usada para Sharpe.
    """
    r = returns(prices)
    if r.empty:
        return {}

    ann = 252
    mean_d  = r.mean()
    std_d   = r.std()
    ret_ann = ((1 + mean_d) ** ann - 1) * 100
    vol_ann = std_d * np.sqrt(ann) * 100
    sharpe  = (ret_ann - risk_free_annual) / vol_ann if vol_ann else 0

    # Max drawdown
    cum    = (1 + r).cumprod()
    roll_m = cum.expanding().max()
    dd     = (cum - roll_m) / roll_m
    mdd    = dd.min() * 100

    # VaR histórico 95 %
    var_95 = np.percentile(r, 5) * 100

    return {
        "retorno_anual":    round(ret_ann,   2),
        "volatilidade_anual": round(vol_ann, 2),
        "sharpe":           round(sharpe,    2),
        "max_drawdown":     round(mdd,       2),
        "var_95_diario":    round(var_95,    2),
        "melhor_dia":       round(r.max() * 100, 2),
        "pior_dia":         round(r.min() * 100, 2),
        "total_pontos":     len(r),
    }


# ── Backtesting ───────────────────────────────────────────────────────────────

def backtest(
    prices: pd.Series,
    initial: float,
    monthly: float = 0.0,
) -> pd.DataFrame:
    """
    Simula investimento no histórico real do ativo.

    Retorna DataFrame com colunas:
      data, preco, cotas, valor_portfolio, total_investido, retorno_pct
    """
    if prices.empty:
        return pd.DataFrame()

    shares    = initial / prices.iloc[0]
    total_inv = initial
    last_mo   = prices.index[0].month
    records   = []

    for date, price in prices.items():
        if monthly and date.month != last_mo:
            shares    += monthly / price
            total_inv += monthly
            last_mo    = date.month

        val = shares * price
        records.append({
            "data":           date,
            "preco":          round(price,   4),
            "cotas":          round(shares,  6),
            "valor_portfolio": round(val,    2),
            "total_investido": round(total_inv, 2),
            "retorno_pct":    round((val / total_inv - 1) * 100, 2),
        })

    return pd.DataFrame(records)


# ── Monte Carlo ───────────────────────────────────────────────────────────────

def monte_carlo(
    ret_annual: float,
    vol_annual: float,
    years: int,
    initial: float,
    monthly: float = 0.0,
    n_sims: int = 500,
    seed: int = 42,
) -> tuple[np.ndarray, dict, dict]:
    """
    Simula N caminhos de preço via movimento browniano geométrico.

    Retorna
    -------
    paths      : array (n_sims, trading_days+1) em R$
    percentiles: dict com arrays p10/p25/p50/p75/p90 ao longo do tempo
    summary    : estatísticas dos valores finais
    """
    rng    = np.random.default_rng(seed)
    days   = years * 252
    mu_d   = ret_annual / 100 / 252
    sig_d  = vol_annual / 100 / np.sqrt(252)

    # Ponto de partida: R$ 1,00 de cota
    paths = np.zeros((n_sims, days + 1))
    paths[:, 0] = initial

    rand = rng.normal(mu_d, sig_d, (n_sims, days))

    for t in range(1, days + 1):
        paths[:, t] = paths[:, t - 1] * (1 + rand[:, t - 1])
        # Aporte mensal a cada ~21 dias úteis
        if monthly and t % 21 == 0:
            paths[:, t] += monthly

    pct = {
        "p10": np.percentile(paths, 10, axis=0),
        "p25": np.percentile(paths, 25, axis=0),
        "p50": np.percentile(paths, 50, axis=0),
        "p75": np.percentile(paths, 75, axis=0),
        "p90": np.percentile(paths, 90, axis=0),
    }

    finals  = paths[:, -1]
    invested = initial + monthly * years * 12
    summary = {
        "media":          round(float(finals.mean()),              2),
        "mediana":        round(float(np.median(finals)),          2),
        "p10":            round(float(np.percentile(finals, 10)),  2),
        "p90":            round(float(np.percentile(finals, 90)),  2),
        "prob_lucro":     round(float(np.mean(finals > invested)) * 100, 1),
        "pior_caso":      round(float(finals.min()),               2),
        "melhor_caso":    round(float(finals.max()),               2),
    }

    return paths, pct, summary
