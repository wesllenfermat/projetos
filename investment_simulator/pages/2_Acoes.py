"""
Página: Ações
=============
Backtesting histórico real + Simulação Monte Carlo.
Dados via yfinance (Yahoo Finance) — sem API key.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from data.stocks       import get_history, get_info
from simulators.stocks_sim import statistics, backtest, monte_carlo
from utils.charts       import (
    line_patrimony, monte_carlo_fan,
    histogram_returns, normalized_comparison,
)
from config import COMMON_TICKERS

st.set_page_config(page_title="Ações", page_icon="📊", layout="wide")
st.title("📊 Simulador de Ações")
st.caption("Dados históricos reais via Yahoo Finance (B3) · Backtesting · Monte Carlo")

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Parâmetros")

    # Seleção de ticker
    ticker_options = list(COMMON_TICKERS.keys()) + ["Outro…"]
    selected_preset = st.selectbox("Ativo pré-definido", ticker_options)

    if selected_preset == "Outro…":
        ticker = st.text_input("Digite o ticker (ex.: MGLU3, BOVA11)").upper().strip()
    else:
        ticker = selected_preset

    period_label = st.selectbox(
        "Período histórico",
        ["1 ano", "2 anos", "3 anos", "5 anos", "10 anos", "Máximo"],
        index=3,
    )
    period_map = {
        "1 ano": "1y", "2 anos": "2y", "3 anos": "3y",
        "5 anos": "5y", "10 anos": "10y", "Máximo": "max",
    }
    period = period_map[period_label]

    st.divider()
    st.subheader("Backtest")
    bt_initial = st.number_input("Aporte inicial (R$)", 500.0, 10_000_000.0, 10_000.0, 500.0)
    bt_monthly = st.number_input("Aporte mensal (R$)",  0.0,   1_000_000.0,  500.0,   100.0)

    st.divider()
    st.subheader("Monte Carlo")
    mc_years   = st.slider("Horizonte (anos)", 1, 30, 10)
    mc_initial = st.number_input("Capital inicial MC (R$)", 500.0, 10_000_000.0, 10_000.0, 500.0,
                                  key="mc_init")
    mc_monthly = st.number_input("Aporte mensal MC (R$)",   0.0,   1_000_000.0,  500.0,   100.0,
                                  key="mc_monthly")
    mc_sims    = st.select_slider("Simulações",  [200, 500, 1000, 2000], value=500)
    risk_free  = st.number_input("Taxa livre de risco (% a.a.)", 0.0, 30.0, 13.75, 0.25)

if not ticker:
    st.info("Selecione ou digite um ticker na barra lateral.")
    st.stop()

# ── Carrega dados ─────────────────────────────────────────────────────────────
with st.spinner(f"Buscando dados de {ticker}…"):
    hist = get_history(ticker, period)
    info = get_info(ticker)

if hist.empty:
    st.error(f"Não foi possível obter dados para **{ticker}**. Verifique o ticker e tente novamente.")
    st.stop()

prices = hist["Close"]

# ── Info do ativo ──────────────────────────────────────────────────────────────
st.subheader(f"🔎 {info.get('nome', ticker)}")
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Setor",        info.get("setor", "—"))
c2.metric("DY (a.a.)",    f"{info.get('dy', 0):.2f}%")
c3.metric("P/L",          f"{info.get('pl', 0):.1f}")
c4.metric("Máx. 52 sem.", f"R$ {info.get('max_52s', 0):,.2f}")
c5.metric("Mín. 52 sem.", f"R$ {info.get('min_52s', 0):,.2f}")

st.divider()

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["📈 Histórico & Estatísticas", "🔄 Backtest", "🎲 Monte Carlo"])

# ─ TAB 1: Histórico ────────────────────────────────────────────────────────────
with tab1:
    # Gráfico de preço
    fig_price = go.Figure()
    fig_price.add_trace(go.Scatter(
        x=prices.index, y=prices.values,
        mode="lines", name="Preço de Fechamento",
        line=dict(color="#1f77b4", width=1.8),
    ))
    fig_price.update_layout(
        title=f"{ticker} — Preço de Fechamento",
        xaxis_title="Data", yaxis_title="R$",
        template="plotly_white", height=400,
        yaxis_tickformat=",.2f",
    )
    st.plotly_chart(fig_price, use_container_width=True)

    # Estatísticas
    st.subheader("📐 Estatísticas Históricas")
    stats = statistics(prices, risk_free_annual=risk_free)
    if stats:
        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Retorno Anual",     f"{stats['retorno_anual']:.2f}%")
        s2.metric("Volatilidade Anual",f"{stats['volatilidade_anual']:.2f}%")
        s3.metric("Sharpe Ratio",      f"{stats['sharpe']:.2f}")
        s4.metric("Max Drawdown",      f"{stats['max_drawdown']:.2f}%")

        s5, s6, s7, s8 = st.columns(4)
        s5.metric("VaR 95% (diário)",  f"{stats['var_95_diario']:.2f}%")
        s6.metric("Melhor Dia",        f"{stats['melhor_dia']:.2f}%")
        s7.metric("Pior Dia",          f"{stats['pior_dia']:.2f}%")
        s8.metric("Dias de Pregão",    f"{stats['total_pontos']:,}")

    # Distribuição de retornos
    st.subheader("📊 Distribuição de Retornos Diários")
    daily_ret = prices.pct_change().dropna()
    fig_hist = histogram_returns(daily_ret, title=f"Retornos Diários — {ticker}")
    st.plotly_chart(fig_hist, use_container_width=True)

# ─ TAB 2: Backtest ─────────────────────────────────────────────────────────────
with tab2:
    st.subheader("🔄 Backtest — Investimento Histórico")
    st.markdown(
        f"_O que teria acontecido se você tivesse investido **R$ {bt_initial:,.0f}** "
        f"em **{ticker}** no início do período, com aportes mensais de R$ {bt_monthly:,.0f}?_"
    )

    bt_df = backtest(prices, bt_initial, bt_monthly)

    if not bt_df.empty:
        last = bt_df.iloc[-1]
        b1, b2, b3, b4 = st.columns(4)
        b1.metric("Valor Atual do Portfólio", f"R$ {last['valor_portfolio']:,.2f}")
        b2.metric("Total Investido",           f"R$ {last['total_investido']:,.2f}")
        b3.metric("Retorno Total",             f"{last['retorno_pct']:.2f}%")
        lucro = last["valor_portfolio"] - last["total_investido"]
        b4.metric("Lucro / Prejuízo",          f"R$ {lucro:,.2f}",
                  delta=f"{last['retorno_pct']:.1f}%")

        # Gráfico portfólio vs investido
        fig_bt = go.Figure()
        fig_bt.add_trace(go.Scatter(
            x=bt_df["data"], y=bt_df["valor_portfolio"],
            name="Portfólio", line=dict(color="#2ca02c", width=2),
        ))
        fig_bt.add_trace(go.Scatter(
            x=bt_df["data"], y=bt_df["total_investido"],
            name="Total Investido", line=dict(color="#ff7f0e", width=1.8, dash="dash"),
        ))
        fig_bt.update_layout(
            title="Portfólio vs Capital Investido",
            xaxis_title="Data", yaxis_title="R$",
            template="plotly_white", height=420,
            yaxis_tickformat=",.0f",
        )
        st.plotly_chart(fig_bt, use_container_width=True)

        # Retorno percentual ao longo do tempo
        fig_ret = go.Figure(go.Scatter(
            x=bt_df["data"], y=bt_df["retorno_pct"],
            mode="lines", fill="tozeroy",
            line=dict(color="#1f77b4", width=1.5),
            name="Retorno %",
        ))
        fig_ret.add_hline(y=0, line_dash="dash", line_color="gray")
        fig_ret.update_layout(
            title="Retorno Percentual ao Longo do Tempo",
            xaxis_title="Data", yaxis_title="%",
            template="plotly_white", height=320,
            yaxis_ticksuffix="%",
        )
        st.plotly_chart(fig_ret, use_container_width=True)

# ─ TAB 3: Monte Carlo ──────────────────────────────────────────────────────────
with tab3:
    st.subheader("🎲 Projeção Monte Carlo")
    st.markdown(
        "Simulação de cenários futuros com base na **volatilidade e retorno histórico** do ativo. "
        "Não é previsão — é análise probabilística de possibilidades."
    )

    stats = statistics(prices, risk_free_annual=risk_free)
    if not stats:
        st.warning("Estatísticas insuficientes para Monte Carlo.")
    else:
        ret_ann = stats["retorno_anual"]
        vol_ann = stats["volatilidade_anual"]

        # Permite ajuste manual
        with st.expander("⚙️ Ajustar premissas do Monte Carlo"):
            ret_ann = st.number_input("Retorno anual esperado (% a.a.)",
                                       value=ret_ann, step=0.5, format="%.2f")
            vol_ann = st.number_input("Volatilidade anual (% a.a.)",
                                       value=vol_ann, step=0.5, format="%.2f")

        with st.spinner(f"Rodando {mc_sims} simulações…"):
            paths, pct, summary = monte_carlo(
                ret_annual=ret_ann, vol_annual=vol_ann,
                years=mc_years, initial=mc_initial,
                monthly=mc_monthly, n_sims=mc_sims,
            )

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Mediana (P50)",  f"R$ {summary['mediana']:,.0f}")
        m2.metric("Pessimista (P10)", f"R$ {summary['p10']:,.0f}")
        m3.metric("Otimista (P90)", f"R$ {summary['p90']:,.0f}")
        m4.metric("Prob. de lucro", f"{summary['prob_lucro']:.0f}%")

        fig_mc = monte_carlo_fan(
            pct, mc_years,
            title=f"Monte Carlo — {ticker} — {mc_years} anos ({mc_sims} simulações)",
        )
        st.plotly_chart(fig_mc, use_container_width=True)

        st.caption(
            f"Premissas: retorno histórico {ret_ann:.1f}% a.a. | "
            f"volatilidade {vol_ann:.1f}% a.a. | "
            f"Capital inicial R$ {mc_initial:,.0f} | "
            f"Aportes mensais R$ {mc_monthly:,.0f}"
        )
