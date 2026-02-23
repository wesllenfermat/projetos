"""
Página: Previdência Privada
============================
Compara PGBL vs VGBL com regimes tributários regressivo e progressivo.
Inclui fase de acumulação e fase de renda.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from simulators.pension import simulate, simulate_withdrawal_phase
from utils.charts       import line_patrimony, waterfall_breakdown

st.set_page_config(page_title="Previdência", page_icon="🛡️", layout="wide")
st.title("🛡️ Simulador de Previdência Privada")
st.caption("PGBL vs VGBL · Regime Regressivo vs Progressivo · Acumulação e Renda")

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Parâmetros")

    gross_income = st.number_input(
        "Renda bruta anual (R$)", 20_000.0, 2_000_000.0, 120_000.0, 5_000.0,
        format="%.2f",
        help="Usada para calcular o benefício fiscal do PGBL (dedução de até 12% no IR)",
    )
    monthly_contrib = st.number_input(
        "Aporte mensal (R$)", 100.0, 100_000.0, 1_000.0, 100.0, format="%.2f",
    )
    acc_years = st.slider("Prazo de acumulação (anos)", 5, 40, 20)

    st.divider()
    annual_return = st.number_input(
        "Rentabilidade anual do plano (% a.a.)", 5.0, 20.0, 10.0, 0.25, format="%.2f",
    )
    admin_fee = st.number_input(
        "Taxa de administração (% a.a.)", 0.0, 5.0, 1.0, 0.1, format="%.2f",
    )
    tax_regime = st.radio(
        "Regime tributário", ["regressivo", "progressivo"],
        captions=[
            "Alíquota cai com o tempo (mín. 10% após 10 anos)",
            "Tabela IRPF padrão sobre os saques",
        ],
    )

    st.divider()
    st.subheader("Fase de Renda")
    withdrawal_monthly = st.number_input(
        "Retirada mensal (R$)", 500.0, 100_000.0, 3_000.0, 200.0, format="%.2f",
    )

# ── Simulação ─────────────────────────────────────────────────────────────────
result = simulate(
    gross_annual_income=gross_income,
    monthly_contribution=monthly_contrib,
    annual_return=annual_return,
    years=acc_years,
    tax_regime=tax_regime,
    admin_fee_annual=admin_fee,
)

pgbl_df = result["pgbl"]
vgbl_df = result["vgbl"]
eco_ir  = result["economia_ir_anual"]
aliq    = result["aliquota_marginal"]
total_c = result["total_aportado"]

# ── Benefício fiscal ──────────────────────────────────────────────────────────
st.subheader("💡 Benefício Fiscal do PGBL")

annual_contrib  = monthly_contrib * 12
max_deductible  = gross_income * 0.12
deductible      = min(annual_contrib, max_deductible)

col_info = st.columns(4)
col_info[0].metric("Renda bruta anual",  f"R$ {gross_income:,.0f}")
col_info[1].metric("Limite de dedução (12%)", f"R$ {max_deductible:,.0f}")
col_info[2].metric("Dedutível efetivo",  f"R$ {deductible:,.0f}")
col_info[3].metric(
    "Economia de IR anual",
    f"R$ {eco_ir:,.2f}",
    help=f"Alíquota marginal: {aliq:.1f}%",
)

if annual_contrib > max_deductible:
    st.warning(
        f"⚠️ Seus aportes anuais (R$ {annual_contrib:,.0f}) superam o limite dedutível "
        f"(R$ {max_deductible:,.0f}). O excedente não tem benefício fiscal no PGBL. "
        f"Considere aplicar o excesso em VGBL."
    )

st.divider()

# ── Comparativo de saldo líquido ──────────────────────────────────────────────
st.subheader("📊 PGBL vs VGBL — Saldo Líquido na Retirada Total")

compare_df = pd.DataFrame({
    "mes":   pgbl_df["mes"],
    "PGBL":  pgbl_df["saldo_liquido"],
    "VGBL":  vgbl_df["saldo_liquido"],
    "Aportado": pgbl_df["total_aportado"],
})

fig_compare = line_patrimony(
    compare_df, "mes",
    ["PGBL", "VGBL", "Aportado"],
    title=f"Acumulação — {acc_years} anos | Regime {tax_regime.capitalize()} | "
          f"Rentabilidade {annual_return:.1f}% a.a. | Taxa adm. {admin_fee:.1f}% a.a.",
    x_label="Mês",
    y_label="R$ (saldo líquido se resgatado)",
)
st.plotly_chart(fig_compare, use_container_width=True)

# ── Tabela final ──────────────────────────────────────────────────────────────
st.subheader("📋 Resultado Final após Acumulação")

pgbl_last = pgbl_df.iloc[-1]
vgbl_last = vgbl_df.iloc[-1]
eco_total = eco_ir * acc_years

rows = [
    {"":                     "PGBL",
     "Saldo Bruto":          f"R$ {pgbl_last['saldo_bruto']:,.2f}",
     "IR Estimado":          f"R$ {pgbl_last['ir']:,.2f}",
     "Economia de IR Acum.": f"R$ {eco_total:,.2f}",
     "Saldo Líquido Final":  f"R$ {pgbl_last['saldo_liquido']:,.2f}"},
    {"":                     "VGBL",
     "Saldo Bruto":          f"R$ {vgbl_last['saldo_bruto']:,.2f}",
     "IR Estimado":          f"R$ {vgbl_last['ir']:,.2f}",
     "Economia de IR Acum.": "—",
     "Saldo Líquido Final":  f"R$ {vgbl_last['saldo_liquido']:,.2f}"},
]
st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)

melhor = "PGBL" if pgbl_last["saldo_liquido"] > vgbl_last["saldo_liquido"] else "VGBL"
diff   = abs(pgbl_last["saldo_liquido"] - vgbl_last["saldo_liquido"])
st.success(
    f"✅ Para este cenário, o **{melhor}** se mostra mais vantajoso, "
    f"com diferença de **R$ {diff:,.2f}** no saldo líquido final."
)

st.divider()

# ── Fase de renda ─────────────────────────────────────────────────────────────
st.subheader("💸 Fase de Renda — Simulação de Retiradas")
st.markdown(
    f"Simulando retiradas mensais de **R$ {withdrawal_monthly:,.0f}** "
    f"sobre o saldo acumulado em cada plano (regime **{tax_regime}**)."
)

col_pgbl, col_vgbl = st.columns(2)

for col, label, balance in [
    (col_pgbl, "PGBL", pgbl_last["saldo_bruto"]),
    (col_vgbl, "VGBL", vgbl_last["saldo_bruto"]),
]:
    with col:
        wd_df = simulate_withdrawal_phase(
            accumulated=balance,
            annual_return=annual_return,
            monthly_withdrawal=withdrawal_monthly,
            tax_regime=tax_regime,
            accumulation_years=acc_years,
            admin_fee_annual=admin_fee,
        )
        duracao = len(wd_df)
        ultimo_net = wd_df["retirada_liq"].iloc[-1] if not wd_df.empty else 0

        st.markdown(f"**{label}**")
        st.metric("Duração do patrimônio", f"{duracao // 12} anos e {duracao % 12} meses")
        st.metric("Retirada líquida mensal (IR descontado)", f"R$ {ultimo_net:,.2f}")

        if not wd_df.empty:
            fig_wd = go.Figure(go.Scatter(
                x=wd_df["mes"], y=wd_df["saldo"],
                mode="lines", line=dict(width=2),
                fill="tozeroy", name="Saldo",
            ))
            fig_wd.update_layout(
                title=f"Evolução do Saldo — {label}",
                xaxis_title="Mês de renda",
                yaxis_title="R$",
                template="plotly_white", height=320,
                yaxis_tickformat=",.0f",
            )
            st.plotly_chart(fig_wd, use_container_width=True)

st.divider()

# ── Tabela regressiva de previdência ──────────────────────────────────────────
with st.expander("📑 Tabela Regressiva — Previdência Privada"):
    st.markdown("""
| Tempo de acumulação | Alíquota IR |
|---|---|
| Até 2 anos          | 35% |
| 2 a 4 anos          | 30% |
| 4 a 6 anos          | 25% |
| 6 a 8 anos          | 20% |
| 8 a 10 anos         | 15% |
| Acima de 10 anos    | **10%** (menor alíquota) |

> Para o regime **progressivo**, aplica-se a tabela IRPF padrão sobre cada saque mensal.
> O PGBL permite dedução de até **12% da renda bruta tributável** anual na declaração IR.
    """)
