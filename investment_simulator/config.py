"""
Constantes e configurações do Simulador de Investimentos.
"""

# ── Séries do SGS (Banco Central do Brasil) ──────────────────────────────────
BCB_SERIES = {
    "selic_daily":   11,    # Selic – % ao dia
    "cdi_daily":     12,    # CDI – % ao dia
    "ipca_monthly":  433,   # IPCA – % ao mês
    "igpm_monthly":  189,   # IGP-M – % ao mês
    "usd_brl":       1,     # Dólar PTAX venda
}

# ── Tabela regressiva de IR (dias corridos → alíquota) ───────────────────────
IR_TABLE = [
    (180,         0.225),   # até 180 dias  → 22,5 %
    (360,         0.200),   # até 360 dias  → 20,0 %
    (720,         0.175),   # até 720 dias  → 17,5 %
    (float("inf"), 0.150),  # acima de 720  → 15,0 %
]

# ── Tabela de IOF (dias 1-30; 0 % a partir do dia 31) ────────────────────────
IOF_TABLE = {
    1: 0.96, 2: 0.93, 3: 0.90, 4: 0.86, 5: 0.83,
    6: 0.80, 7: 0.76, 8: 0.73, 9: 0.70, 10: 0.66,
    11: 0.63, 12: 0.60, 13: 0.56, 14: 0.53, 15: 0.50,
    16: 0.46, 17: 0.43, 18: 0.40, 19: 0.36, 20: 0.33,
    21: 0.30, 22: 0.26, 23: 0.23, 24: 0.20, 25: 0.16,
    26: 0.13, 27: 0.10, 28: 0.06, 29: 0.03, 30: 0.00,
}

# ── Tabela progressiva IR – previdência na fase de renda ─────────────────────
# (limite_mensal, alíquota, parcela_dedutível)
IR_PROGRESSIVE = [
    (2259.20,       0.000,   0.00),
    (2826.65,       0.075, 169.44),
    (3751.05,       0.150, 381.44),
    (4664.68,       0.225, 662.77),
    (float("inf"), 0.275, 896.00),
]

# ── Tabela regressiva previdência (anos de acumulação → alíquota) ─────────────
IR_PENSION_REGRESSIVE = [
    (2,             0.35),
    (4,             0.30),
    (6,             0.25),
    (8,             0.20),
    (10,            0.15),
    (float("inf"), 0.10),
]

# ── Tickers mais usados na B3 ─────────────────────────────────────────────────
COMMON_TICKERS = {
    "PETR4": "Petrobras PN",
    "VALE3": "Vale ON",
    "ITUB4": "Itaú Unibanco PN",
    "BBDC4": "Bradesco PN",
    "ABEV3": "Ambev ON",
    "WEGE3": "WEG ON",
    "RENT3": "Localiza ON",
    "BOVA11": "ETF Ibovespa",
    "SMAL11": "ETF Small Cap",
    "IVVB11": "ETF S&P 500 (BRL)",
    "KNRI11": "FII Kinea Renda Imobiliária",
    "MXRF11": "FII Maxi Renda",
}

# ── Cores do app ──────────────────────────────────────────────────────────────
COLORS = {
    "primary":  "#1f77b4",
    "success":  "#2ca02c",
    "warning":  "#ff7f0e",
    "danger":   "#d62728",
    "purple":   "#9467bd",
    "teal":     "#17becf",
    "gray":     "#7f7f7f",
}

# URL Tesouro Direto
TESOURO_URL = (
    "https://www.tesourodireto.com.br/json/br/com/b3/tesourodireto"
    "/service/api/ProductList.json"
)

# URL CVM
CVM_DAILY_BASE = "https://dados.cvm.gov.br/dados/FI/doc/inf_diario/DADOS/"
CVM_REGISTRY   = "https://dados.cvm.gov.br/dados/FI/cad/DADOS/cad_fi.csv"
