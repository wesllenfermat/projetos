"""
Helpers de gráficos Plotly reutilizáveis.
"""

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np

from config import COLORS


# ── Paleta de cores sequenciais ───────────────────────────────────────────────
PALETTE = [
    COLORS["primary"], COLORS["success"], COLORS["warning"],
    COLORS["danger"],  COLORS["purple"],  COLORS["teal"],
]


def _base_layout(title: str = "", height: int = 420) -> dict:
    return dict(
        title=title,
        height=height,
        template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=40, r=20, t=50, b=40),
    )


# ── Linha de evolução do patrimônio ──────────────────────────────────────────

def line_patrimony(
    df: pd.DataFrame,
    x_col: str,
    y_cols: list[str],
    labels: list[str] | None = None,
    title: str = "Evolução do Patrimônio",
    x_label: str = "Mês",
    y_label: str = "R$",
) -> go.Figure:
    labels = labels or y_cols
    fig = go.Figure()
    for col, label, color in zip(y_cols, labels, PALETTE):
        fig.add_trace(go.Scatter(
            x=df[x_col], y=df[col],
            name=label, line=dict(color=color, width=2.5),
            mode="lines",
        ))
    fig.update_layout(
        **_base_layout(title),
        xaxis_title=x_label,
        yaxis_title=y_label,
        yaxis_tickformat=",.0f",
    )
    return fig


# ── Gráfico de barras comparativo ─────────────────────────────────────────────

def bar_compare(
    categories: list[str],
    values: list[float],
    title: str = "",
    y_label: str = "R$",
    color: str | None = None,
) -> go.Figure:
    fig = go.Figure(go.Bar(
        x=categories, y=values,
        marker_color=color or COLORS["primary"],
        text=[f"R$ {v:,.2f}" for v in values],
        textposition="outside",
    ))
    fig.update_layout(**_base_layout(title), yaxis_title=y_label)
    return fig


# ── Gráfico de pizza / donut ──────────────────────────────────────────────────

def donut(
    labels: list[str],
    values: list[float],
    title: str = "",
) -> go.Figure:
    fig = go.Figure(go.Pie(
        labels=labels, values=values,
        hole=0.45,
        marker_colors=PALETTE,
    ))
    fig.update_layout(**_base_layout(title, height=380))
    return fig


# ── Monte Carlo fan chart ─────────────────────────────────────────────────────

def monte_carlo_fan(
    percentiles: dict,
    years: int,
    title: str = "Simulação Monte Carlo",
) -> go.Figure:
    days = years * 252
    x    = list(range(days + 1))

    fig = go.Figure()

    # Banda p10–p90
    fig.add_trace(go.Scatter(
        x=x + x[::-1],
        y=list(percentiles["p90"]) + list(percentiles["p10"])[::-1],
        fill="toself",
        fillcolor="rgba(31,119,180,0.12)",
        line=dict(color="rgba(255,255,255,0)"),
        name="P10–P90",
        showlegend=True,
    ))
    # Banda p25–p75
    fig.add_trace(go.Scatter(
        x=x + x[::-1],
        y=list(percentiles["p75"]) + list(percentiles["p25"])[::-1],
        fill="toself",
        fillcolor="rgba(31,119,180,0.25)",
        line=dict(color="rgba(255,255,255,0)"),
        name="P25–P75",
        showlegend=True,
    ))
    # Mediana
    fig.add_trace(go.Scatter(
        x=x, y=percentiles["p50"],
        line=dict(color=COLORS["primary"], width=2.5),
        name="Mediana (P50)",
    ))

    fig.update_layout(
        **_base_layout(title, height=460),
        xaxis_title="Dias úteis",
        yaxis_title="R$",
        yaxis_tickformat=",.0f",
    )
    return fig


# ── Histograma de retornos ────────────────────────────────────────────────────

def histogram_returns(
    returns: pd.Series,
    title: str = "Distribuição de Retornos Diários",
) -> go.Figure:
    fig = px.histogram(
        returns * 100, nbins=80,
        labels={"value": "Retorno (%)"},
        color_discrete_sequence=[COLORS["primary"]],
        title=title,
    )
    fig.update_layout(**_base_layout(title))
    fig.update_xaxes(ticksuffix="%")
    return fig


# ── Linha comparativa de múltiplos produtos (base 100) ───────────────────────

def normalized_comparison(
    series_dict: dict[str, pd.Series],
    title: str = "Rentabilidade Comparada (base 100)",
) -> go.Figure:
    fig = go.Figure()
    for (name, s), color in zip(series_dict.items(), PALETTE):
        if s.empty:
            continue
        norm = s / s.iloc[0] * 100
        fig.add_trace(go.Scatter(
            x=norm.index, y=norm.values,
            name=name, line=dict(color=color, width=2),
            mode="lines",
        ))
    fig.update_layout(
        **_base_layout(title, height=440),
        xaxis_title="Data",
        yaxis_title="Índice (base 100)",
    )
    return fig


# ── Waterfall (decomposição do saldo final) ───────────────────────────────────

def waterfall_breakdown(
    invested: float,
    gross_return: float,
    ir: float,
    iof: float,
    title: str = "Composição do Resultado Final",
) -> go.Figure:
    net = gross_return - ir - iof
    fig = go.Figure(go.Waterfall(
        name="",
        orientation="v",
        measure=["absolute", "relative", "relative", "relative", "total"],
        x=["Aportado", "Rendimento bruto", "IR", "IOF", "Saldo líquido"],
        y=[invested, gross_return, -ir, -iof, 0],
        connector=dict(line=dict(color="rgb(63,63,63)")),
        decreasing=dict(marker_color=COLORS["danger"]),
        increasing=dict(marker_color=COLORS["success"]),
        totals=dict(marker_color=COLORS["primary"]),
    ))
    fig.update_layout(**_base_layout(title), yaxis_tickformat=",.0f")
    return fig
