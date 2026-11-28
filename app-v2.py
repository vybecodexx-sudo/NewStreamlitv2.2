"""
Dashboard Streamlit – Modos de cantonamento da rede ferroviária francesa (SNCF)
Executar com:  streamlit run app.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

NOME_CSV = "cantonamento_ferroviario_pt_leve.csv"
RAIZ = Path(__file__).parent
# Procura o CSV na raiz do repositório e, se não achar, na pasta dados_sncf_sprint3/
CSV = next((c for c in (RAIZ / NOME_CSV, RAIZ / "dados_sncf_sprint3" / NOME_CSV) if c.exists()),
           RAIZ / NOME_CSV)

st.set_page_config(page_title="Cantonamento ferroviário – SNCF", layout="wide")

plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": .25, "font.size": 10})


@st.cache_data
def carregar_dados():
    df = pd.read_csv(CSV, sep=";")
    # 2 trechos sem extensão são descartados nas análises em km
    d = df.dropna(subset=["extensao_km"]).copy()
    return df, d


df, d = carregar_dados()
km_total = d.extensao_km.sum()

# ------------------------------------------------------------------ Cabeçalho
st.title("Modos de cantonamento da rede ferroviária francesa")
st.caption("Análise exploratória dos dados da SNCF. A unidade de observação é o **trecho**, "
           "não a linha férrea: uma linha pode ter vários trechos com tecnologias diferentes.")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Trechos", f"{len(df):,}".replace(",", "."))
c2.metric("Linhas férreas", f"{df.codigo_linha.nunique():,}".replace(",", "."))
c3.metric("Extensão mapeada", f"{km_total:,.0f} km".replace(",", "."))
c4.metric("Modos de cantonamento", df.modo_cantonamento.nunique())

st.sidebar.header("Opções")
n_top = st.sidebar.slider("Quantidade de itens nos rankings", 5, 20, 10)
st.sidebar.markdown("Os valores em km ignoram os 2 trechos sem extensão informada.")

aba1, aba2, aba3, aba4, aba5 = st.tabs([
    "Famílias tecnológicas",
    "Modos de cantonamento",
    "Linhas",
    "Nível de automação",
    "Fragmentação por linha",
])

# ------------------------------------------------------------------ Gráfico 02
with aba1:
    fam = d.groupby("familia_tecnologica").agg(trechos=("id_trecho", "size"), km=("extensao_km", "sum"))
    fam["pct_trechos"] = fam.trechos / fam.trechos.sum() * 100
    fam["pct_km"] = fam.km / fam.km.sum() * 100
    fam = fam.sort_values("km", ascending=False)

    fig, ax = plt.subplots(figsize=(9, 4.5))
    y = np.arange(len(fam))
    ax.barh(y - .2, fam.pct_trechos, .4, label="% dos trechos", color="#8ecae6")
    ax.barh(y + .2, fam.pct_km, .4, label="% da quilometragem", color="#023047")
    ax.set_yticks(y, fam.index)
    ax.invert_yaxis()
    ax.set(xlabel="%", title="Famílias tecnológicas: contagem de trechos ≠ quilometragem")
    ax.legend()
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    st.markdown("Contar trechos e somar quilômetros dão retratos diferentes. O bloco manual, por exemplo, "
                "tem poucos trechos, mas eles são longos, então pesa mais na quilometragem.")
    with st.expander("Ver tabela"):
        st.dataframe(fam.round(1).rename(columns={"trechos": "Trechos", "km": "km",
                                                  "pct_trechos": "% trechos", "pct_km": "% km"}))

# ------------------------------------------------------------------ Gráfico 03
with aba2:
    modo = d.groupby("modo_cantonamento").agg(trechos=("id_trecho", "size"), km=("extensao_km", "sum"))
    modo["pct_km"] = modo.km / km_total * 100
    modo = modo.sort_values("km", ascending=False)

    top = modo.head(n_top).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 0.45 * n_top + 1.5))
    ax.barh(top.index.str.slice(0, 60), top.km, color="#219ebc")
    for i, (k, p) in enumerate(zip(top.km, top.pct_km)):
        ax.text(k, i, f" {k:,.0f} km ({p:.1f}%)", va="center", fontsize=8)
    ax.set(xlabel="km", title=f"Top {n_top} modos por quilometragem")
    ax.set_xlim(0, top.km.max() * 1.25)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    with st.expander("Ver tabela completa (todos os modos)"):
        st.dataframe(modo.round(1).rename(columns={"trechos": "Trechos", "km": "km", "pct_km": "% km"}))

# ------------------------------------------------------------------ Gráfico 05
with aba3:
    lin = d.groupby(["codigo_linha", "nome_linha"]).agg(trechos=("id_trecho", "size"),
                                                        km=("extensao_km", "sum")).reset_index()
    lin = lin.sort_values("km", ascending=False)

    top_l = lin.head(n_top).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 0.45 * n_top + 1.5))
    ax.barh(top_l.nome_linha.str.slice(0, 45), top_l.km, color="#fb8500")
    ax.set(xlabel="km", title=f"{n_top} maiores linhas por quilometragem mapeada")
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    with st.expander("Ver tabela"):
        st.dataframe(lin.head(n_top).round(1).rename(columns={"codigo_linha": "Código", "nome_linha": "Linha",
                                                              "trechos": "Trechos", "km": "km"}),
                     hide_index=True)

# ------------------------------------------------------------------ Gráfico 06 (Pizza – Nível de automação)
with aba4:
    d_auto = d.copy()
    d_auto["nivel_rotulo"] = d_auto["nivel_automacao_rotulo"].fillna("Não especificado")
    auto = d_auto.groupby("nivel_rotulo").agg(
        trechos=("id_trecho", "size"),
        km=("extensao_km", "sum"),
        mediana_km=("extensao_km", "median"),
    )
    auto["pct_km"] = auto.km / km_total * 100
    auto = auto.sort_index()

    cores = ["#d62828", "#f77f00", "#fcbf49", "#219ebc", "#023047", "#adb5bd"]
    fig, ax = plt.subplots(figsize=(8.5, 5))
    wedges, texts, autotexts = ax.pie(
        auto.km,
        autopct=lambda p: f"{p:.1f}%" if p >= 3.5 else "",
        startangle=140,
        colors=cores[:len(auto)],
        pctdistance=0.72,
        wedgeprops={"edgecolor": "white", "linewidth": 1.5},
    )
    for t in autotexts:
        t.set_color("white")
        t.set_fontweight("bold")
        t.set_fontsize(9)

    legend_labels = [
        f"{idx} — {row.km:,.0f} km ({row.pct_km:.1f}%)".replace(",", ".")
        for idx, row in auto.iterrows()
    ]
    ax.legend(
        wedges,
        legend_labels,
        title="Nível de automação",
        loc="center left",
        bbox_to_anchor=(1.0, 0.5),
        frameon=False,
    )
    ax.set_title("Participação na quilometragem por nível de automação (0 a 4)")
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    st.markdown(
        "Quase um quarto da malha (**24,5%**, somando níveis 0, 1 e 2) ainda opera sem automação de sinalização, "
        "enquanto o nível **3 (Automático lateral)** responde por **58,5%** da extensão e o nível **4 (Cabine)** "
        "concentra **8,7%** nos corredores de alta velocidade."
    )
    with st.expander("Ver tabela"):
        st.dataframe(auto.round(1).rename(columns={
            "trechos": "Trechos",
            "km": "km",
            "mediana_km": "Mediana (km)",
            "pct_km": "% km",
        }))

# ------------------------------------------------------------------ Gráfico 07 (Scatter – Fragmentação por linha)
with aba5:
    frag = d.groupby(["codigo_linha", "nome_linha"]).agg(
        trechos=("id_trecho", "size"),
        modos=("modo_cantonamento", "nunique"),
        km=("extensao_km", "sum"),
    ).reset_index()
    frag = frag.sort_values(["modos", "trechos"], ascending=False)

    fig, ax = plt.subplots(figsize=(9.5, 5))
    sc = ax.scatter(
        frag.km,
        frag.trechos,
        c=frag.modos,
        s=frag.modos * 28 + 20,
        cmap="viridis",
        alpha=0.8,
        edgecolors="black",
        linewidth=0.5,
    )
    cbar = fig.colorbar(sc, ax=ax)
    cbar.set_label("Modos de cantonamento distintos")

    # Destaca os 3 casos extremos no gráfico
    destaques = pd.concat([frag.head(2), frag.sort_values("km", ascending=False).head(1)]).drop_duplicates()
    for _, row in destaques.iterrows():
        nome_curto = row.nome_linha.replace("Linha de ", "").replace("Linha das ", "")[:28]
        ax.annotate(
            f"{nome_curto} ({row.modos} modos)",
            (row.km, row.trechos),
            xytext=(6, 4),
            textcoords="offset points",
            fontsize=8,
            fontweight="bold",
        )

    ax.set(
        xlabel="Extensão total da linha (km)",
        ylabel="Quantidade de trechos na linha",
        title="Fragmentação das linhas: extensão × trechos × modos distintos",
    )
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    st.markdown(
        "Cada ponto representa uma linha férrea: quanto mais alto e maior/mais claro o círculo, mais fragmentada "
        "é a operação. A **Linha de Chartres a Bordeaux-St-Jean** lidera com **9 modos distintos** em **23 trechos**, "
        "contrastando com a **Paris-Lyon a Marseille** (**862 km** em **1 único trecho**)."
    )
    with st.expander("Ver tabela"):
        st.dataframe(frag.head(n_top).round(1).rename(columns={
            "codigo_linha": "Código",
            "nome_linha": "Linha",
            "trechos": "Trechos",
            "modos": "Modos distintos",
            "km": "km",
        }), hide_index=True)
