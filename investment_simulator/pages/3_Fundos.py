"""
Página: Fundos de Investimento
===============================
Busca e análise de fundos via dados abertos da CVM.
Sem API key necessária.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from data.funds          import get_fund_registry, search_funds, get_fund_quotas
from simulators.funds_sim import analyze_quotas, simulate_fund, compare_funds
from utils.charts         import normalized_comparison, line_patrimony

st.set_page_config(page_title="Fundos", page_icon="💼", layout="wide")
st.title("💼 Fundos de Investimento")
st.caption("Dados oficiais via CVM (Comissão de Valores Mobiliários) · Sem API key")

# ── Carrega cadastro ──────────────────────────────────────────────────────────
@st.cache_resource
def load_registry():
    with st.spinner("Carregando cadastro de fundos da CVM (pode levar alguns segundos)…"):
        return get_fund_registry()

registry = load_registry()

if registry.empty:
    st.error(
        "Não foi possível carregar o cadastro de fundos da CVM. "
        "Verifique sua conexão e recarregue a página."
    )
    st.stop()

st.success(f"✅ {len(registry):,} fundos em funcionamento carregados.")

st.divider()

# ── Busca de fundo ────────────────────────────────────────────────────────────
st.subheader("🔍 Buscar Fundo")

col_search, col_months = st.columns([3, 1])
with col_search:
    query = st.text_input(
        "Nome do fundo (ex.: ITAÚ, BRASIL, VERDE, KADIMA)",
        placeholder="Digite parte do nome…",
    )
with col_months:
    months_hist = st.select_slider("Histórico (meses)", [3, 6, 12, 24, 36, 60], value=24)

results = search_funds(registry, query) if query else pd.DataFrame()

selected_cnpj = None
selected_name = None

if not results.empty:
    st.markdown(f"**{len(results)} fundo(s) encontrado(s):**")

    display_results = results.copy()
    display_results.columns = ["CNPJ", "Nome", "Tipo", "Classe"]
    st.dataframe(display_results, use_container_width=True, hide_index=True)

    fund_options = dict(zip(
        results["DENOM_SOCIAL"].tolist(),
        results["CNPJ_FUNDO"].tolist(),
    ))
    chosen = st.selectbox("Selecione o fundo para análise:", list(fund_options.keys()))
    selected_cnpj = fund_options[chosen]
    selected_name = chosen

elif query:
    st.info("Nenhum fundo encontrado. Tente outro termo.")

st.divider()

# ── Análise do fundo selecionado ──────────────────────────────────────────────
if selected_cnpj:
    st.subheader(f"📊 Análise — {selected_name}")
    st.caption(f"CNPJ: {selected_cnpj}")

    with st.spinner(f"Baixando cotas dos últimos {months_hist} meses…"):
        quota_df = get_fund_quotas(selected_cnpj, months_hist)

    if quota_df.empty:
        st.warning(
            "Não foi possível obter as cotas deste fundo para o período selecionado. "
            "Tente um período menor ou outro fundo."
        )
    else:
        analysis = analyze_quotas(quota_df)

        # Métricas principais
        perf = analysis.get("performance", {})
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Cota Atual",        f"R$ {analysis.get('cota_atual', 0):.6f}")
        c2.metric("Retorno 12 meses",  f"{perf.get('12m', 'N/D')}%" if "12m" in perf else "N/D")
        c3.metric("Retorno 24 meses",  f"{perf.get('24m', 'N/D')}%" if "24m" in perf else "N/D")
        c4.metric("Volatilidade Anual", f"{analysis.get('volatilidade_anual', 0):.2f}%")
        c5.metric("Max Drawdown",       f"{analysis.get('max_drawdown', 0):.2f}%")

        # Tabela de retornos por período
        st.subheader("📋 Retornos por Período")
        perf_rows = []
        labels_map = {
            "1m": "1 mês", "3m": "3 meses", "6m": "6 meses",
            "12m": "12 meses", "24m": "24 meses", "início": "Desde o início",
        }
        for key, label in labels_map.items():
            if key in perf:
                perf_rows.append({"Período": label, "Retorno (%)": f"{perf[key]:.2f}%"})
        if perf_rows:
            st.dataframe(pd.DataFrame(perf_rows), hide_index=True, use_container_width=False)

        st.caption(
            f"Dados de {analysis.get('data_inicio')} a {analysis.get('data_fim')} "
            f"({analysis.get('num_dias', 0)} dias úteis)"
        )

        # Gráfico de cota normalizada
        st.subheader("📈 Evolução da Cota (base 100)")
        quota_series = quota_df.set_index("DT_COMPTC")["VL_QUOTA"].sort_index()
        norm = quota_series / quota_series.iloc[0] * 100

        fig_norm = go.Figure(go.Scatter(
            x=norm.index, y=norm.values,
            mode="lines", line=dict(color="#1f77b4", width=2),
            name=selected_name[:40],
        ))
        fig_norm.add_hline(y=100, line_dash="dash", line_color="gray", annotation_text="Base 100")
        fig_norm.update_layout(
            title="Cota normalizada (base 100)",
            xaxis_title="Data", yaxis_title="Índice",
            template="plotly_white", height=400,
        )
        st.plotly_chart(fig_norm, use_container_width=True)

        st.divider()

        # ── Simulação de investimento no fundo ────────────────────────────────
        st.subheader("💰 Simular Investimento neste Fundo")

        col_a, col_b, col_c = st.columns(3)
        with col_a:
            sim_initial = st.number_input("Aporte inicial (R$)", 100.0, 1_000_000.0, 10_000.0, 500.0)
        with col_b:
            sim_monthly = st.number_input("Aporte mensal (R$)", 0.0, 100_000.0, 500.0, 100.0)
        with col_c:
            admin_fee = st.number_input("Taxa de Adm. anual (%)", 0.0, 5.0, 1.0, 0.1, format="%.2f")

        sim_df = simulate_fund(quota_series, sim_initial, sim_monthly, admin_fee)

        if not sim_df.empty:
            last_sim = sim_df.iloc[-1]
            invested_sim = last_sim["investido"]
            value_sim    = last_sim["valor"]
            ret_sim      = last_sim["retorno_pct"]

            m1, m2, m3 = st.columns(3)
            m1.metric("Valor Final",      f"R$ {value_sim:,.2f}")
            m2.metric("Total Investido",  f"R$ {invested_sim:,.2f}")
            m3.metric("Retorno Total",    f"{ret_sim:.2f}%",
                      delta=f"R$ {value_sim - invested_sim:,.2f}")

            fig_sim = go.Figure()
            fig_sim.add_trace(go.Scatter(
                x=sim_df["data"], y=sim_df["valor"],
                name="Portfólio", line=dict(color="#2ca02c", width=2),
            ))
            fig_sim.add_trace(go.Scatter(
                x=sim_df["data"], y=sim_df["investido"],
                name="Capital Investido", line=dict(color="#ff7f0e", width=1.8, dash="dash"),
            ))
            fig_sim.update_layout(
                title=f"Simulação — {selected_name[:40]}",
                xaxis_title="Data", yaxis_title="R$",
                template="plotly_white", height=400,
                yaxis_tickformat=",.0f",
            )
            st.plotly_chart(fig_sim, use_container_width=True)

# ── Dicas sobre tipos de fundos ───────────────────────────────────────────────
st.divider()
with st.expander("ℹ️ Tipos de Fundos de Investimento"):
    st.markdown("""
| Tipo | Descrição | Tributação IR |
|---|---|---|
| **Renda Fixa** | Investe em títulos de renda fixa | Tabela regressiva |
| **Multimercado** | Diversifica entre renda fixa, câmbio, ações | Tabela regressiva |
| **Ações** | Mínimo 67% em ações | 15% no resgate |
| **FII** | Fundos Imobiliários (negociados na B3) | 20% sobre ganho de capital |
| **Cambial** | Exposto à variação cambial | Tabela regressiva |

> Os dados de cotas são extraídos dos informes diários públicos da CVM.
> Taxas de administração e performance não estão incluídas nos dados brutos de cota —
> você pode ajustá-las manualmente na simulação acima.
    """)
