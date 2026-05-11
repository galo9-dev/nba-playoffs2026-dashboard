# src/app.py  — versión mejorada
# CAMBIOS respecto al original:
#   1. Agregado st.set_page_config (layout wide)
#   2. cargar_datos() ahora viene de data.players (sin cambiar lógica)
#   3. render_scoreboard() se llama ANTES del contenido existente
#   4. render_autorefresh() se llama al FINAL
#   Todo lo demás es idéntico al original.

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# ── nuevos imports ────────────────────────────────────────────────────────────
from data.players import cargar_datos
from components.scoreboard import render_scoreboard, render_schedule
from components.autorefresh import render_autorefresh



# ── configuración de página (NUEVO — va primero siempre en Streamlit) ─────────
st.set_page_config(
    page_title="NBA Playoffs 2025-26",
    page_icon="🏀",
    layout="wide",           # necesario para que el scoreboard se vea bien
    initial_sidebar_state="collapsed",
)

# ── datos de jugadores (igual que antes, ahora desde módulo) ──────────────────
df = cargar_datos()

# ── SECCIÓN NUEVA: partidos del día ───────────────────────────────────────────
render_scoreboard()
render_schedule()
# ── todo lo que sigue es IDÉNTICO al app.py original ─────────────────────────

st.title("NBA Playoffs 2025-26 — Stats en vivo")
st.caption("Datos actualizados cada hora via NBA API oficial.")

# --- Filtros ---
equipos = ["Todos"] + sorted(df["TEAM"].unique().tolist())
equipo_filtro = st.selectbox("Filtrar por equipo", equipos)

if equipo_filtro != "Todos":
    df_filtrado = df[df["TEAM"] == equipo_filtro]
else:
    df_filtrado = df

categorias = {
    "Puntos por partido": "PTS_PG",
    "Rebotes por partido": "REB_PG",
    "Asistencias por partido": "AST_PG",
    "Robos por partido": "STL_PG",
    "Tapones por partido": "BLK_PG",
    "Eficiencia (EFF)": "EFF"
}

categoria = st.selectbox("Ordenar por", list(categorias.keys()))
col_orden = categorias[categoria]
n = st.slider("Top N jugadores", 5, 20, 10)

top = df_filtrado.sort_values(col_orden, ascending=False).head(n)

# --- Cards del top 1 ---
lider = top.iloc[0]
st.subheader(f"Lider en {categoria}: {lider['PLAYER']} — {lider['TEAM']}")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Puntos/partido", lider["PTS_PG"])
c2.metric("Rebotes/partido", lider["REB_PG"])
c3.metric("Asistencias/partido", lider["AST_PG"])
c4.metric("Eficiencia", lider["EFF"])

st.divider()

# --- Tabla ---
st.subheader(f"Top {n} — {categoria}")
st.dataframe(
    top[["PLAYER", "TEAM", "GP", "PTS_PG", "REB_PG", "AST_PG", "STL_PG", "BLK_PG", "EFF", "PLUS_MINUS"]],
    use_container_width=True,
    hide_index=True
)

# --- Grafico de barras ---
fig, ax = plt.subplots(figsize=(10, 5))
ax.barh(top["PLAYER"][::-1], top[col_orden][::-1], color="steelblue")
ax.set_xlabel(categoria)
ax.set_title(f"Top {n} — {categoria} | Playoffs 2025-26")
plt.tight_layout()
st.pyplot(fig)

st.divider()

# --- Top 5 líderes totales de playoffs ---
st.subheader("👑 Líderes totales — Playoffs 2025-26")

lid_col1, lid_col2, lid_col3 = st.columns(3)

categorias_totales = [
    (lid_col1, "PTS", "🏀 Puntos totales"),
    (lid_col2, "REB", "💪 Rebotes totales"),
    (lid_col3, "AST", "🎯 Asistencias totales"),
]

for col, stat, titulo in categorias_totales:
    with col:
        st.markdown(f"**{titulo}**")
        top5 = df.nlargest(5, stat)[["PLAYER", "TEAM", stat]].reset_index(drop=True)
        top5.index += 1  # ranking desde 1
        top5.columns = ["Jugador", "Equipo", titulo.split()[-1]]
        st.dataframe(top5, use_container_width=True)

st.divider()

# --- Comparador de jugadores ---
st.subheader("Comparador de jugadores")
col_a, col_b = st.columns(2)

jugadores = df["PLAYER"].sort_values().tolist()

with col_a:
    jugador1 = st.selectbox("Jugador 1", jugadores, index=0)
with col_b:
    jugador2 = st.selectbox("Jugador 2", jugadores, index=1)

j1 = df[df["PLAYER"] == jugador1].iloc[0]
j2 = df[df["PLAYER"] == jugador2].iloc[0]

stats = ["PTS_PG", "REB_PG", "AST_PG", "STL_PG", "BLK_PG", "EFF", "PLUS_MINUS"]
labels = ["Puntos", "Rebotes", "Asistencias", "Robos", "Tapones", "Eficiencia", "+/-"]

col1, col2 = st.columns(2)

def color_metric(label, val1, val2, invertido=False):
    if val1 > val2:
        color1, color2 = "green", "red"
    elif val1 < val2:
        color1, color2 = "red", "green"
    else:
        color1, color2 = "white", "white"
    if invertido:
        color1, color2 = color2, color1
    return color1, color2

with col1:
    st.markdown(f"### {jugador1}")
    st.markdown(f"**{j1['TEAM']}**")
    foto1_url = f"https://cdn.nba.com/headshots/nba/latest/1040x760/{int(j1['PLAYER_ID'])}.png"
    try:
        st.image(foto1_url, width=200)
    except:
        st.caption("No hay foto disponible de este jugador")
    for stat, label in zip(stats, labels):
        c1, c2 = color_metric(label, j1[stat], j2[stat])
        st.markdown(f"<p style='color:{c1}'><b>{label}:</b> {j1[stat]}</p>", unsafe_allow_html=True)

with col2:
    st.markdown(f"### {jugador2}")
    st.markdown(f"**{j2['TEAM']}**")
    foto2_url = f"https://cdn.nba.com/headshots/nba/latest/1040x760/{int(j2['PLAYER_ID'])}.png"
    try:
        st.image(foto2_url, width=200)
    except:
        st.caption("No hay foto disponible de este jugador")
    for stat, label in zip(stats, labels):
        c1, c2 = color_metric(label, j1[stat], j2[stat])
        st.markdown(f"<p style='color:{c2}'><b>{label}:</b> {j2[stat]}</p>", unsafe_allow_html=True)

# --- Radar chart ---
st.subheader("Radar Chart")

valores1 = [j1[s] for s in stats]
valores2 = [j2[s] for s in stats]

max_vals = [max(df[s].max(), 1) for s in stats]
valores1_norm = [v/m for v, m in zip(valores1, max_vals)]
valores2_norm = [v/m for v, m in zip(valores2, max_vals)]

angulos = np.linspace(0, 2*np.pi, len(stats), endpoint=False).tolist()
valores1_norm += valores1_norm[:1]
valores2_norm += valores2_norm[:1]
angulos += angulos[:1]

fig2, ax2 = plt.subplots(figsize=(6, 6), subplot_kw=dict(polar=True))
ax2.plot(angulos, valores1_norm, "b-", linewidth=2, label=jugador1)
ax2.fill(angulos, valores1_norm, alpha=0.25, color="blue")
ax2.plot(angulos, valores2_norm, "r-", linewidth=2, label=jugador2)
ax2.fill(angulos, valores2_norm, alpha=0.25, color="red")
ax2.set_xticks(angulos[:-1])
ax2.set_xticklabels(labels)
ax2.legend(loc="upper right")
ax2.set_title("Comparación de jugadores")
plt.tight_layout()
st.pyplot(fig2)

# ── NUEVO: auto-refresh al final (no interfiere con nada) ─────────────────────
render_autorefresh(intervalo_segundos=60)