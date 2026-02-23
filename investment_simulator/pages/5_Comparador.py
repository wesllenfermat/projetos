"""
Página: Comparador Geral
=========================
Compara todos os tipos de investimento (renda fixa, ações, fundos, previdência)
num único painel com dados reais e projeções padronizadas.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np

from data.bcb           import get_current_rates
from data.stocks        import get_history
from simulators.fixed_income import simulate
from simulators.stocks_sim   import statistics, backtest
from utils.charts       import line_patrimony, bar_compare, normalized_comparison
from config             import COLORS

st.set_page_config(page_title="Comparador", page_icon="⚖️", layout="wide")
st.title("⚖️ Comparador Geral de Investimentos")
st.caption("Comparativo padronizado de renda fixa, ações, fundos e previdência")

# ── Sidebar: parâmetros comuns ────────────────────────────────────────────────
with st.sidebar:
    st.header("Parâmetros Comuns")
    initial  = st.number_input("Aporte inicial (R$)", 500.0, 10_000_000.0, 10_000.0, 500.0)
    monthly  = st.number_input("Aporte mensal (R$)",  0.0,   1_000_000.0,   500.0,   100.0)
    years    = st.slider("Prazo (anos)", 1, 30, 10)
    months   = years * 12
    ipca_ref = st.number_input("IPCA projetado (% a.a.)", 2.0, 15.0, 4.5, 0.1, format="%.2f")

    st.divider()
    st.subheader("Renda Fixa")
    with st.spinner(""):
        rates    = get_current_rates()
    cdi       = rates.get("cdi_annual",  14.0)
    selic     = rates.get("selic_annual", 14.0)
    cdb_pct   = st.slider("CDB (% CDI)", 80, 140, 110)
    lci_pct   = st.slider("LCI/LCA (% CDI)", 70, 100, 88)
    ipca_spr  = st.number_input("IPCA+ spread (% a.a.)", 3.0, 12.0, 6.0, 0.1, format="%.2f")
    pre_rate  = st.number_input("Prefixado (% a.a.)",    8.0, 20.0, 12.5, 0.1, format="%.2f")

    st.divider()
    st.subheader("Ações")
    stock_ticker  = st.text_input("Ticker 1 (ex.: BOVA11)", "BOVA11").upper().strip()
    stock_ticker2 = st.text_input("Ticker 2 (ex.: PETR4)",  "PETR4").upper().strip()
    show_stocks = st.checkbox("Incluir ações no comparador", True)

    st.divider()
    st.subheader("Previdência (Ref.)")
    prev_return  = st.number_input("Rentabilidade previdência (% a.a.)", 5.0, 20.0, 9.0, 0.25)
    prev_fee     = st.number_input("Taxa adm. previdência (% a.a.)", 0.0, 5.0, 1.5, 0.1, format="%.2f")

# ── Produtos de Renda Fixa ────────────────────────────────────────────────────
fi_products = [
    {"label": "Tesouro Selic",                "rate": selic,                   "exempt": False},
    {"label": f"CDB {cdb_pct}% CDI",          "rate": cdi * cdb_pct / 100,    "exempt": False},
    {"label": f"LCI/LCA {lci_pct}% CDI",      "rate": cdi * lci_pct / 100,    "exempt": True },
    {"label": f"Tesouro IPCA+{ipca_spr:.1f}%","rate": ((1+ipca_ref/100)*(1+ipca_spr/100)-1)*100, "exempt": False},
    {"label": f"Prefixado {pre_rate:.1f}%",   "rate": pre_rate,               "exempt": False},
]

fi_finals = {}
fi_dfs    = {}
for p in fi_products:
    df = simulate(initial, monthly, p["rate"], months, ir_exempt=p["exempt"])
    fi_finals[p["label"]] = df["saldo_liquido"].iloc[-1]
    fi_dfs[p["label"]]    = df

# ── Previdência ───────────────────────────────────────────────────────────────
eff_prev = (1 + prev_return / 100) ** (1 / 12) - 1 - (1 + prev_fee / 100) ** (1 / 12) + 1
prev_rate_net = (((1 + eff_prev) ** 12) - 1) * 100
prev_df = simulate(initial, monthly, prev_rate_net, months)
prev_df["saldo_liquido"] = prev_df["saldo_bruto"] * 0.85  # aprox. IR 15% regressivo (>10 anos)
fi_finals["Previdência (VGBL ref.)"] = prev_df["saldo_liquido"].iloc[-1]
fi_dfs["Previdência (VGBL ref.)"]    = prev_df

# ── Ações (backtesting) ───────────────────────────────────────────────────────
stock_data = {}
stock_finals = {}

if show_stocks:
    for ticker in [stock_ticker, stock_ticker2]:
        if not ticker:
            continue
        with st.spinner(f"Baixando dados de {ticker}…"):
            hist = get_history(ticker, f"{years}y")
        if not hist.empty:
            prices   = hist["Close"]
            bt_df    = backtest(prices, initial, monthly)
            if not bt_df.empty:
                final_val = bt_df["valor_portfolio"].iloc[-1]
                stock_data[ticker]  = bt_df
                stock_finals[ticker] = final_val

# ── Layout principal ──────────────────────────────────────────────────────────
st.subheader(f"📊 Resultado Final — {years} ano(s)")
st.caption(
    f"Aporte inicial: R$ {initial:,.0f} | Mensal: R$ {monthly:,.0f} | "
    f"IPCA projetado: {ipca_ref:.1f}% a.a."
)

# Monta todos os finais
all_finals = dict(fi_finals)
all_finals.update(stock_finals)

total_invested = initial + monthly * months

# Métricas de destaque
cols = st.columns(min(4, len(all_finals)))
sorted_finals = sorted(all_finals.items(), key=lambda x: x[1], reverse=True)
for i, (name, val) in enumerate(sorted_finals[:4]):
    cols[i].metric(
        name[:28],
        f"R$ {val:,.0f}",
        delta=f"+R$ {val - total_invested:,.0f} ({(val/total_invested - 1)*100:.1f}%)",
    )

# ── Gráfico de barras: ranking ────────────────────────────────────────────────
st.subheader("🏆 Ranking — Saldo Final Líquido")
cats   = [n for n, _ in sorted_finals]
vals   = [v for _, v in sorted_finals]
colors = [COLORS["success"] if v >= total_invested else COLORS["danger"] for v in vals]

fig_bar = go.Figure(go.Bar(
    x=cats, y=vals,
    marker_color=colors,
    text=[f"R$ {v:,.0f}" for v in vals],
    textposition="outside",
))
fig_bar.add_hline(
    y=total_invested,
    line_dash="dash", line_color="gray",
    annotation_text=f"Capital investido: R$ {total_invested:,.0f}",
    annotation_position="right",
)
fig_bar.update_layout(
    title="Comparativo de Saldo Final Líquido",
    yaxis_title="R$",
    template="plotly_white",
    height=420,
    yaxis_tickformat=",.0f",
)
st.plotly_chart(fig_bar, use_container_width=True)

st.divider()

# ── Evolução temporal ─────────────────────────────────────────────────────────
st.subheader("📈 Evolução Mensal — Renda Fixa e Previdência")

evo_df = pd.DataFrame({"mes": fi_dfs[list(fi_dfs.keys())[0]]["mes"]})
for name, df in fi_dfs.items():
    evo_df[name] = df["saldo_liquido"]

fig_line = go.Figure()
palette = list(COLORS.values())
for i, col in enumerate([c for c in evo_df.columns if c != "mes"]):
    fig_line.add_trace(go.Scatter(
        x=evo_df["mes"], y=evo_df[col],
        name=col[:35], mode="lines",
        line=dict(width=2, color=palette[i % len(palette)]),
    ))
fig_line.update_layout(
    title="Evolução do Saldo Líquido — Renda Fixa",
    xaxis_title="Mês", yaxis_title="R$",
    template="plotly_white", height=440,
    legend=dict(orientation="h", y=-0.25),
    yaxis_tickformat=",.0f",
)
st.plotly_chart(fig_line, use_container_width=True)

# ── Ações: evolução normalizada ────────────────────────────────────────────────
if stock_data:
    st.subheader("📊 Evolução das Ações — Portfólio Real")

    fig_stocks = go.Figure()
    stock_colors = [COLORS["danger"], COLORS["purple"]]
    for i, (ticker, bt_df) in enumerate(stock_data.items()):
        fig_stocks.add_trace(go.Scatter(
            x=bt_df["data"], y=bt_df["valor_portfolio"],
            name=ticker, mode="lines",
            line=dict(width=2, color=stock_colors[i % len(stock_colors)]),
        ))
    fig_stocks.add_trace(go.Scatter(
        x=list(stock_data.values())[0]["data"],
        y=list(stock_data.values())[0]["total_investido"],
        name="Capital Investido", mode="lines",
        line=dict(width=1.5, dash="dash", color="gray"),
    ))
    fig_stocks.update_layout(
        title="Portfólio de Ações vs Capital Investido (dados históricos reais)",
        xaxis_title="Data", yaxis_title="R$",
        template="plotly_white", height=420,
        yaxis_tickformat=",.0f",
    )
    st.plotly_chart(fig_stocks, use_container_width=True)

st.divider()

# ── Valor real (descontando inflação) ─────────────────────────────────────────
st.subheader("💰 Saldo Real (descontando IPCA projetado)")

infl_monthly = (1 + ipca_ref / 100) ** (1 / 12) - 1
infl_factor  = (1 + infl_monthly) ** months

real_vals = {name: val / infl_factor for name, val in all_finals.items()}
sorted_real = sorted(real_vals.items(), key=lambda x: x[1], reverse=True)

real_df = pd.DataFrame(sorted_real, columns=["Produto", "Saldo Real (R$)"])
real_df["Saldo Nominal (R$)"]  = [all_finals[n] for n, _ in sorted_real]
real_df["Perda de Poder (R$)"] = real_df["Saldo Nominal (R$)"] - real_df["Saldo Real (R$)"]
real_df["Saldo Real (R$)"]     = real_df["Saldo Real (R$)"].map(lambda v: f"R$ {v:,.0f}")
real_df["Saldo Nominal (R$)"]  = real_df["Saldo Nominal (R$)"].map(lambda v: f"R$ {v:,.0f}")
real_df["Perda de Poder (R$)"] = real_df["Perda de Poder (R$)"].map(lambda v: f"R$ {v:,.0f}")

st.dataframe(real_df, hide_index=True, use_container_width=True)
st.caption(
    f"Saldo real = saldo nominal deflacionado por IPCA de {ipca_ref:.1f}% a.a. "
    f"ao longo de {years} anos. "
    f"Fator de inflação acumulada: {infl_factor:.2f}x"
)

st.divider()
st.markdown("""
<small>
⚠️ <b>Atenção:</b> Dados históricos de ações usam o período disponível mais recente.
Para fundos, os retornos não incluem taxa de administração (salvo na página Fundos).
Projeções são estimativas — rentabilidade passada não garante retorno futuro.
</small>
""", unsafe_allow_html=True)
