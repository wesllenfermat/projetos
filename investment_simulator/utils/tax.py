"""
Cálculos de impostos sobre investimentos financeiros.

IR  – tabela regressiva (renda fixa, fundos)
IOF – tabela dos 30 primeiros dias
"""

from config import IR_TABLE, IOF_TABLE


def ir_rate(days: int) -> float:
    """Alíquota de IR (0‒1) para o prazo em dias corridos."""
    for max_days, rate in IR_TABLE:
        if days <= max_days:
            return rate
    return 0.15


def ir_on_profit(profit: float, days: int) -> float:
    """IR a pagar sobre o lucro bruto."""
    if profit <= 0:
        return 0.0
    return profit * ir_rate(days)


def iof_rate(days: int) -> float:
    """Alíquota de IOF (0‒1). Zero a partir do 31.º dia."""
    if days >= 30:
        return 0.0
    return IOF_TABLE.get(max(1, min(days, 30)), 0.0)


def iof_on_profit(profit: float, days: int) -> float:
    """IOF a pagar sobre o lucro bruto (primeiros 30 dias)."""
    if profit <= 0 or days >= 30:
        return 0.0
    return profit * iof_rate(days)


def net_profit(gross_profit: float, days: int, ir_exempt: bool = False) -> float:
    """Lucro líquido após IR e IOF."""
    iof = iof_on_profit(gross_profit, days)
    ir  = 0.0 if ir_exempt else ir_on_profit(gross_profit - iof, days)
    return gross_profit - iof - ir


def ir_rate_label(days: int) -> str:
    """Texto amigável da alíquota de IR."""
    rate = ir_rate(days) * 100
    bracket = ""
    if days <= 180:
        bracket = "até 180 dias"
    elif days <= 360:
        bracket = "181–360 dias"
    elif days <= 720:
        bracket = "361–720 dias"
    else:
        bracket = "acima de 720 dias"
    return f"{rate:.1f}% ({bracket})"
