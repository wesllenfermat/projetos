"""
Simulação de Previdência Privada (PGBL x VGBL).

Cobre:
  - Fase de acumulação com aportes mensais
  - Benefício fiscal do PGBL (dedução até 12 % da renda bruta)
  - Dois regimes tributários: regressivo e progressivo
  - Fase de renda (retiradas mensais)
"""

from __future__ import annotations
import numpy as np
import pandas as pd

from config import IR_PENSION_REGRESSIVE, IR_PROGRESSIVE


# ── Tabelas de IR ─────────────────────────────────────────────────────────────

def _ir_progressive(monthly_income: float) -> float:
    """IR progressivo sobre retirada mensal (tabela IRPF 2024)."""
    for limit, rate, deduction in IR_PROGRESSIVE:
        if monthly_income <= limit:
            return max(0.0, monthly_income * rate - deduction)
    return monthly_income * 0.275 - 896.00


def _marginal_rate(annual_income: float) -> float:
    """Alíquota marginal de IR para um dado rendimento anual."""
    monthly = annual_income / 12
    for limit, rate, _ in IR_PROGRESSIVE:
        if monthly <= limit:
            return rate
    return 0.275


def _ir_regressive_pension(value: float, years: int) -> float:
    """IR regressivo de previdência (% sobre o valor total, por prazo)."""
    for y_limit, rate in IR_PENSION_REGRESSIVE:
        if years <= y_limit:
            return value * rate
    return value * 0.10


# ── Simulação principal ───────────────────────────────────────────────────────

def simulate(
    gross_annual_income: float,
    monthly_contribution: float,
    annual_return: float,
    years: int,
    tax_regime: str = "regressivo",   # "regressivo" | "progressivo"
    admin_fee_annual: float = 1.0,
) -> dict:
    """
    Simula PGBL e VGBL em paralelo ao longo da fase de acumulação.

    Retorna dict com DataFrames mensais para cada produto e resumo final.
    """
    monthly_rate   = (1 + annual_return / 100) ** (1 / 12) - 1
    monthly_fee    = (1 + admin_fee_annual / 100) ** (1 / 12) - 1
    effective_rate = monthly_rate - monthly_fee

    # Benefício fiscal PGBL: dedução até 12 % da renda bruta
    annual_contrib  = monthly_contribution * 12
    max_deductible  = gross_annual_income * 0.12
    deductible      = min(annual_contrib, max_deductible)
    marginal        = _marginal_rate(gross_annual_income)
    annual_ir_saved = deductible * marginal          # economia anual de IR

    pgbl_bal = 0.0
    vgbl_bal = 0.0
    total_contrib = 0.0

    pgbl_rows, vgbl_rows = [], []

    for m in range(1, years * 12 + 1):
        pgbl_bal = (pgbl_bal + monthly_contribution) * (1 + effective_rate)
        vgbl_bal = (vgbl_bal + monthly_contribution) * (1 + effective_rate)
        total_contrib += monthly_contribution

        yr = (m - 1) // 12 + 1

        # ── PGBL: IR sobre o saldo total ──────────────────────────────────
        if tax_regime == "regressivo":
            pgbl_ir = _ir_regressive_pension(pgbl_bal, yr)
        else:
            # Progressivo: considera retirada mensal equivalente
            monthly_w = pgbl_bal / (yr * 12) if yr > 0 else 0
            pgbl_ir   = _ir_progressive(monthly_w) * yr * 12

        pgbl_ir_savings = annual_ir_saved * (m / 12)
        pgbl_net = pgbl_bal - pgbl_ir + pgbl_ir_savings

        # ── VGBL: IR somente sobre o ganho ───────────────────────────────
        vgbl_gain = vgbl_bal - total_contrib
        if tax_regime == "regressivo":
            vgbl_ir = _ir_regressive_pension(vgbl_gain, yr)
        else:
            monthly_gain = vgbl_gain / (yr * 12) if yr > 0 else 0
            vgbl_ir      = _ir_progressive(monthly_gain) * yr * 12

        vgbl_net = vgbl_bal - max(0.0, vgbl_ir)

        pgbl_rows.append({
            "mes": m, "ano": yr,
            "saldo_bruto":    round(pgbl_bal,        2),
            "ir":             round(pgbl_ir,          2),
            "economia_ir":    round(pgbl_ir_savings,  2),
            "saldo_liquido":  round(pgbl_net,         2),
            "total_aportado": round(total_contrib,    2),
        })
        vgbl_rows.append({
            "mes": m, "ano": yr,
            "saldo_bruto":    round(vgbl_bal,     2),
            "ir":             round(max(0,vgbl_ir),2),
            "saldo_liquido":  round(vgbl_net,     2),
            "total_aportado": round(total_contrib, 2),
        })

    return {
        "pgbl":              pd.DataFrame(pgbl_rows),
        "vgbl":              pd.DataFrame(vgbl_rows),
        "economia_ir_anual": round(annual_ir_saved,  2),
        "aliquota_marginal": round(marginal * 100,   1),
        "total_aportado":    round(total_contrib,    2),
    }


def simulate_withdrawal_phase(
    accumulated: float,
    annual_return: float,
    monthly_withdrawal: float,
    tax_regime: str = "regressivo",
    accumulation_years: int = 20,
    admin_fee_annual: float = 1.0,
) -> pd.DataFrame:
    """
    Simula a fase de renda (retirada mensal) após acumulação.
    """
    monthly_rate = (1 + annual_return / 100) ** (1 / 12) - 1
    monthly_fee  = (1 + admin_fee_annual / 100) ** (1 / 12) - 1
    effective    = monthly_rate - monthly_fee

    balance = accumulated
    records = []
    month   = 0

    while balance > 0 and month < 600:   # limite de 50 anos
        month += 1
        balance = balance * (1 + effective) - monthly_withdrawal

        if tax_regime == "regressivo":
            ir = _ir_regressive_pension(monthly_withdrawal, accumulation_years)
        else:
            ir = _ir_progressive(monthly_withdrawal)

        net_withdrawal = monthly_withdrawal - ir

        records.append({
            "mes":            month,
            "saldo":          round(max(0, balance),  2),
            "retirada_bruta": round(monthly_withdrawal, 2),
            "ir":             round(ir,                 2),
            "retirada_liq":   round(net_withdrawal,    2),
        })

        if balance <= 0:
            break

    return pd.DataFrame(records)
