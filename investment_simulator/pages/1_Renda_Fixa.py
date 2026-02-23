"""
Página: Renda Fixa
==================
Simula Tesouro Selic, Tesouro IPCA+, Tesouro Prefixado, CDB, LCI e LCA.
Usa taxas reais do BCB e Tesouro Direto.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import pandas as pd

from data.bcb      import get_current_rates
from data.tesouro  import get_tesouro_products
from simulators.fixed_income import simulate, simulate_tesouro_ipca, final_summary
from utils.charts  import line_patrimony, waterfall_breakdown, bar_compare
from utils.tax     import ir_rate_label

st.set_page_config(page_title="Renda Fixa", page_icon="🏦", layout="wide")
st.title("🏦 Simulador de Renda Fixa")
st.caption("Tesouro Direto · CDB · LCI · LCA — com cálculo de IR e IOF")

# ── Indicadores atuais ────────────────────────────────────────────────────────
with st.spinner("Carregando taxas do mercado…"):
    rates = get_current_rates()
    td    = get_tesouro_products()

cdi   = rates.get("cdi_annual",  14.0)
selic = rates.get("selic_annual", 14.0)
ipca  = rates.get("ipca_12m",     5.0)

c1, c2, c3 = st.columns(3)
c1.metric("CDI (a.a.)",       f"{cdi:.2f}%")
c2.metric("Selic (a.a.)",     f"{selic:.2f}%")
c3.metric("IPCA (12 m)",      f"{ipca:.2f}%")

st.divider()

# ── Sidebar: parâmetros ───────────────────────────────────────────────────────
with st.sidebar:
    st.header("Parâmetros")

    initial = st.number_input("Aporte inicial (R$)", 100.0, 10_000_000.0, 10_000.0, 500.0,
                               format="%.2f")
    monthly = st.number_input("Aporte mensal (R$)",  0.0,   1_000_000.0,  500.0,   100.0,
                               format="%.2f")
    years   = st.slider("Prazo (anos)", 1, 30, 5)
    months  = years * 12

    st.divider()
    st.subheader("Produtos")

    # Tesouro Selic
    with st.expander("🏛️ Tesouro Selic", expanded=True):
        use_selic = st.checkbox("Incluir Tesouro Selic", True)
        rate_selic = st.number_input(
            "Taxa Tesouro Selic (% a.a.)",
            value=round(selic, 2), step=0.05, format="%.2f",
            key="selic_rate",
        )

    # Tesouro IPCA+
    with st.expander("📈 Tesouro IPCA+"):
        use_ipca = st.checkbox("Incluir Tesouro IPCA+", True)

        # pré-seleciona o título IPCA+ com menor vencimento
        spread_default = 6.0
        if not td.empty:
            ipca_titles = td[td["tipo"] == "Tesouro IPCA+"]
            if not ipca_titles.empty:
                spread_default = float(ipca_titles["taxa_compra"].iloc[0])

        spread_ipca = st.number_input(
            "Spread sobre IPCA (% a.a.)",
            value=round(spread_default, 2), step=0.05, format="%.2f",
            key="ipca_spread",
        )
        ipca_ref = st.number_input(
            "IPCA projetado (% a.a.)",
            value=round(ipca, 2), step=0.1, format="%.2f",
            key="ipca_proj",
        )

    # Tesouro Prefixado
    with st.expander("📉 Tesouro Prefixado"):
        use_pre = st.checkbox("Incluir Tesouro Prefixado", True)
        pre_default = 13.0
        if not td.empty:
            pre_titles = td[td["tipo"] == "Tesouro Prefixado"]
            if not pre_titles.empty:
                pre_default = float(pre_titles["taxa_compra"].iloc[0])
        rate_pre = st.number_input(
            "Taxa Prefixado (% a.a.)",
            value=round(pre_default, 2), step=0.05, format="%.2f",
        )

    # CDB
    with st.expander("🏦 CDB"):
        use_cdb = st.checkbox("Incluir CDB", True)
        cdb_pct_cdi = st.slider("CDB (% do CDI)", 80, 140, 110)
        rate_cdb    = cdi * cdb_pct_cdi / 100

    # LCI / LCA (isentos de IR)
    with st.expander("🌿 LCI / LCA (isento IR)"):
        use_lci = st.checkbox("Incluir LCI / LCA", True)
        lci_pct_cdi = st.slider("LCI/LCA (% do CDI)", 70, 100, 88)
        rate_lci    = cdi * lci_pct_cdi / 100

# ── Simulações ────────────────────────────────────────────────────────────────
products = []
if use_selic:
    products.append(("Tesouro Selic",       simulate(initial, monthly, rate_selic, months),       False))
if use_ipca:
    products.append(("Tesouro IPCA+",        simulate_tesouro_ipca(initial, monthly, ipca_ref, spread_ipca, months), False))
if use_pre:
    products.append(("Tesouro Prefixado",    simulate(initial, monthly, rate_pre,   months),       False))
if use_cdb:
    products.append(("CDB " + str(cdb_pct_cdi) + "% CDI", simulate(initial, monthly, rate_cdb, months), False))
if use_lci:
    products.append(("LCI/LCA " + str(lci_pct_cdi) + "% CDI", simulate(initial, monthly, rate_lci, months, ir_exempt=True), True))

if not products:
    st.warning("Selecione pelo menos um produto na barra lateral.")
    st.stop()

# ── Gráfico comparativo ───────────────────────────────────────────────────────
st.subheader("📊 Evolução do Patrimônio (saldo líquido)")

# Monta DataFrame de todos os saldos líquidos
compare_df = pd.DataFrame({"mes": products[0][1]["mes"]})
for name, df, _ in products:
    compare_df[name] = df["saldo_liquido"]

fig = line_patrimony(
    compare_df, "mes",
    [n for n, _, _ in products],
    title=f"Prazo: {years} ano(s) | Aporte inicial: R$ {initial:,.0f} | Aporte mensal: R$ {monthly:,.0f}",
    x_label="Mês",
    y_label="R$ (saldo líquido)",
)
st.plotly_chart(fig, use_container_width=True)

# Gráfico valor real vs nominal (primeiro produto selecionado)
if use_selic or use_ipca:
    first_with_inflation = next(
        ((n, df) for n, df, _ in products if "saldo_real" in df.columns
         and df["saldo_real"].iloc[-1] != df["saldo_liquido"].iloc[-1]),
        None,
    )
    if first_with_inflation:
        fname, fdf = first_with_inflation
        st.subheader(f"💰 Valor Real vs Nominal — {fname}")
        fig2 = line_patrimony(
            fdf, "mes",
            ["saldo_liquido", "saldo_real", "total_investido"],
            labels=["Saldo nominal", "Saldo real (poder de compra)", "Total investido"],
            title="Impacto da inflação no patrimônio",
        )
        st.plotly_chart(fig2, use_container_width=True)

st.divider()

# ── Tabela resumo final ───────────────────────────────────────────────────────
st.subheader("📋 Resumo Final")

rows = []
for name, df, ir_exempt in products:
    s = final_summary(df, ir_exempt)
    rows.append({
        "Produto":              name,
        "Total Investido":      f"R$ {s['total_investido']:,.2f}",
        "Saldo Bruto":          f"R$ {s['saldo_bruto']:,.2f}",
        "Rendimento Bruto":     f"R$ {s['rendimento_bruto']:,.2f}",
        "IR":                   f"R$ {s['ir']:,.2f}",
        "IOF":                  f"R$ {s['iof']:,.2f}",
        "Saldo Líquido":        f"R$ {s['saldo_liquido']:,.2f}",
        "Rentab. Líquida Total": f"{s['rentabilidade_liq']:.2f}%",
    })

st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

# ── Waterfall do primeiro produto ─────────────────────────────────────────────
st.subheader("🧱 Composição do Resultado — " + products[0][0])
s0 = final_summary(products[0][1], products[0][2])
fig3 = waterfall_breakdown(
    s0["total_investido"],
    s0["rendimento_bruto"],
    s0["ir"],
    s0["iof"],
)
st.plotly_chart(fig3, use_container_width=True)

# ── Tabela IR por prazo ───────────────────────────────────────────────────────
st.divider()
st.subheader("📑 Alíquotas de IR por Prazo (tabela regressiva)")
ir_info = pd.DataFrame([
    {"Prazo":            "Até 180 dias",        "Alíquota IR": "22,5%"},
    {"Prazo":            "181 a 360 dias",       "Alíquota IR": "20,0%"},
    {"Prazo":            "361 a 720 dias",       "Alíquota IR": "17,5%"},
    {"Prazo":            "Acima de 720 dias",    "Alíquota IR": "15,0%"},
    {"Prazo":            "LCI / LCA (qualquer)", "Alíquota IR": "Isento"},
])
st.dataframe(ir_info, hide_index=True, use_container_width=False)

aliquota_simulada = ir_rate_label(months * 30)
st.info(f"Para o prazo de **{years} ano(s)** ({months*30} dias): **{aliquota_simulada}**")
