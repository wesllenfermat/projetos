"""
Motor de simulação para Renda Fixa.

Suporta: Tesouro Selic, Tesouro IPCA+, Tesouro Prefixado,
         CDB, LCI, LCA (com e sem IR).
"""

import numpy as np
import pandas as pd

from utils.tax import ir_on_profit, iof_on_profit


def simulate(
    initial: float,
    monthly: float,
    annual_rate: float,
    months: int,
    ir_exempt: bool = False,
    inflation_annual: float | None = None,
) -> pd.DataFrame:
    """
    Simula investimento em renda fixa mês a mês.

    Parâmetros
    ----------
    initial          : aporte inicial (R$)
    monthly          : aporte mensal (R$)
    annual_rate      : taxa bruta anual (% nominal)
    months           : prazo em meses
    ir_exempt        : True para LCI/LCA (isentos de IR pessoa física)
    inflation_annual : IPCA anual (%) para cálculo do valor real

    Retorna DataFrame com colunas:
      mes, saldo_bruto, total_investido, rendimento_bruto,
      ir, iof, saldo_liquido, saldo_real
    """
    monthly_rate = (1 + annual_rate / 100) ** (1 / 12) - 1
    infl_monthly = (
        (1 + inflation_annual / 100) ** (1 / 12) - 1
        if inflation_annual else None
    )

    balance      = initial
    total_inv    = initial
    total_gross  = 0.0
    records      = []

    for m in range(1, months + 1):
        gross_return  = balance * monthly_rate
        balance      += gross_return + monthly
        total_inv    += monthly
        total_gross  += gross_return

        days        = m * 30
        gross_profit = balance - total_inv

        ir  = 0.0 if ir_exempt else ir_on_profit(gross_profit, days)
        iof = iof_on_profit(gross_profit, days)
        net = balance - ir - iof

        real = net / ((1 + infl_monthly) ** m) if infl_monthly else net

        records.append({
            "mes":             m,
            "saldo_bruto":     round(balance,     2),
            "total_investido": round(total_inv,   2),
            "rendimento_bruto":round(total_gross, 2),
            "ir":              round(ir,           2),
            "iof":             round(iof,          2),
            "saldo_liquido":   round(net,          2),
            "saldo_real":      round(real,         2),
        })

    return pd.DataFrame(records)


def simulate_tesouro_ipca(
    initial: float,
    monthly: float,
    ipca_annual: float,
    spread_annual: float,
    months: int,
) -> pd.DataFrame:
    """
    Tesouro IPCA+ = taxa real composta com IPCA.
    spread_annual é o 'X' em IPCA+X%.
    """
    nominal = ((1 + ipca_annual / 100) * (1 + spread_annual / 100) - 1) * 100
    return simulate(
        initial=initial,
        monthly=monthly,
        annual_rate=nominal,
        months=months,
        ir_exempt=False,
        inflation_annual=ipca_annual,
    )


def compare_products(
    initial: float,
    monthly: float,
    months: int,
    products: list[dict],
) -> dict[str, pd.DataFrame]:
    """
    Compara múltiplos produtos.

    products: lista de dicts com chaves:
      name, annual_rate, ir_exempt, inflation_annual (opcional)
    """
    return {
        p["name"]: simulate(
            initial=initial,
            monthly=monthly,
            annual_rate=p["annual_rate"],
            months=months,
            ir_exempt=p.get("ir_exempt", False),
            inflation_annual=p.get("inflation_annual"),
        )
        for p in products
    }


def final_summary(df: pd.DataFrame, ir_exempt: bool = False) -> dict:
    """Extrai métricas finais de um DataFrame de simulação."""
    last = df.iloc[-1]
    months = int(last["mes"])
    days   = months * 30
    total_inv   = last["total_investido"]
    saldo_bruto = last["saldo_bruto"]
    gross_profit = saldo_bruto - total_inv

    ir  = 0.0 if ir_exempt else ir_on_profit(gross_profit, days)
    iof = iof_on_profit(gross_profit, days)
    net = saldo_bruto - ir - iof

    return {
        "total_investido":  total_inv,
        "saldo_bruto":      saldo_bruto,
        "rendimento_bruto": gross_profit,
        "ir":               ir,
        "iof":              iof,
        "saldo_liquido":    net,
        "rentabilidade_liq": (net / total_inv - 1) * 100,
    }
