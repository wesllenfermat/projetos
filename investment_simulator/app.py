"""
Simulador de Investimentos Brasileiro
======================================
Página inicial com indicadores de mercado em tempo real.

Execute com:  streamlit run app.py
"""

import streamlit as st
from data.bcb import get_current_rates
from data.tesouro import get_tesouro_products

st.set_page_config(
    page_title="Simulador de Investimentos",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS global ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Cards métricas personalizados */
[data-testid="metric-container"] {
    background: #f7f9fc;
    border: 1px solid #e0e4ea;
    border-radius: 10px;
    padding: 14px 18px;
}
/* Rodapé */
footer { visibility: hidden; }
.disclaimer {
    font-size: 0.82rem;
    color: #888;
    border-top: 1px solid #e0e4ea;
    margin-top: 1.5rem;
    padding-top: 0.8rem;
}
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
st.title("📈 Simulador de Investimentos Brasileiro")
st.markdown(
    "Dados em **tempo real** via Banco Central · Tesouro Direto · B3 · CVM"
)
st.divider()

# ── Indicadores do mercado ────────────────────────────────────────────────────
st.subheader("📊 Indicadores do Mercado")

with st.spinner("Buscando indicadores…"):
    rates = get_current_rates()

if rates:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("CDI (a.a.)",         f"{rates.get('cdi_annual', 0):.2f}%",
              help="CDI anualizado (base 252 dias úteis)")
    c2.metric("Selic (a.a.)",       f"{rates.get('selic_annual', 0):.2f}%",
              help="Taxa Selic anualizada")
    c3.metric("IPCA (12 meses)",    f"{rates.get('ipca_12m', 0):.2f}%",
              help="Inflação acumulada nos últimos 12 meses")
    c4.metric("IGP-M (12 meses)",   f"{rates.get('igpm_12m', 0):.2f}%",
              help="IGP-M acumulado nos últimos 12 meses")
else:
    st.warning("Não foi possível carregar os indicadores. Verifique a conexão.")

st.divider()

# ── Tesouro Direto em destaque ────────────────────────────────────────────────
st.subheader("🏛️ Tesouro Direto — Taxas Atuais")

with st.spinner("Buscando títulos do Tesouro Direto…"):
    td = get_tesouro_products()

if not td.empty:
    display = td[["nome", "tipo", "taxa_compra", "taxa_venda",
                  "preco_compra", "investimento_min", "vencimento"]].copy()
    display.columns = [
        "Título", "Tipo", "Taxa Compra (% a.a.)",
        "Taxa Venda (% a.a.)", "Preço Compra (R$)",
        "Invest. Mínimo (R$)", "Vencimento",
    ]
    display["Vencimento"] = display["Vencimento"].dt.strftime("%d/%m/%Y")
    st.dataframe(display, use_container_width=True, hide_index=True)
else:
    st.info("Dados do Tesouro Direto indisponíveis no momento.")

st.divider()

# ── Cards de navegação ────────────────────────────────────────────────────────
st.subheader("Escolha a simulação")

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.markdown("""
    #### 🏦 Renda Fixa
    Tesouro Selic, IPCA+, Prefixado,
    CDB, LCI e LCA.
    Cálculo preciso de **IR e IOF**.

    *→ Renda Fixa (menu lateral)*
    """)

with col2:
    st.markdown("""
    #### 📊 Ações
    Backtesting com dados históricos reais.
    Projeção via **Monte Carlo** com
    volatilidade histórica.

    *→ Ações (menu lateral)*
    """)

with col3:
    st.markdown("""
    #### 💼 Fundos
    Busca de fundos via **CVM**.
    Análise de cotas, retorno histórico
    e taxa de administração.

    *→ Fundos (menu lateral)*
    """)

with col4:
    st.markdown("""
    #### 🛡️ Previdência
    Comparativo **PGBL vs VGBL**.
    Regimes regressivo e progressivo.
    Fase de acumulação e renda.

    *→ Previdência (menu lateral)*
    """)

with col5:
    st.markdown("""
    #### ⚖️ Comparador
    Compare todos os investimentos
    **lado a lado** num único gráfico.
    Retorno real descontando inflação.

    *→ Comparador (menu lateral)*
    """)

st.divider()

# ── Disclaimer ────────────────────────────────────────────────────────────────
st.markdown("""
<div class="disclaimer">
<b>Fontes de dados:</b>
Banco Central do Brasil (SGS) · Tesouro Nacional / B3 · Yahoo Finance · CVM (dados abertos)<br>
<b>⚠️ Aviso:</b> Este simulador tem caráter exclusivamente <b>educacional</b>.
Projeções não garantem rentabilidade futura.
Consulte um profissional certificado (CFP/CEA/CGA) antes de investir.
</div>
""", unsafe_allow_html=True)
