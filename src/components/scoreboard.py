# src/components/scoreboard.py
import streamlit as st
from data.games import cargar_scoreboard, cargar_boxscore


# paleta de colores por estado — respeta el tema Streamlit default
_ESTADO_COLOR = {
    "live":      "#FF4444",
    "halftime":  "#FF8C00",
    "final":     "#888888",
    "scheduled": "#4A90E2",
}

_ESTADO_LABEL = {
    "live":      "🔴 EN VIVO",
    "halftime":  "⏸ ENTRETIEMPO",
    "final":     "✅ FINAL",
    "scheduled": "🕐 PROGRAMADO",
}


def _badge(estado: str) -> str:
    color = _ESTADO_COLOR.get(estado, "#888")
    label = _ESTADO_LABEL.get(estado, estado.upper())
    return (
        f"<span style='background:{color};color:white;padding:2px 8px;"
        f"border-radius:4px;font-size:0.75rem;font-weight:bold'>{label}</span>"
    )


def render_scoreboard():
    """
    Renderiza la sección completa de partidos del día.
    Llamar desde app.py ANTES del contenido existente.
    """
    st.subheader("🏀 Partidos del día")

    partidos = cargar_scoreboard()

    if not partidos:
        st.info("No hay partidos NBA programados para hoy.")
        st.divider()
        return

    # agrupamos: primero live/halftime, luego scheduled, luego final
    orden = {"live": 0, "halftime": 1, "scheduled": 2, "final": 3}
    partidos_sorted = sorted(partidos, key=lambda p: orden.get(p["estado"], 99))

    # mostramos en grilla de 2 columnas
    cols = st.columns(2)
    for i, partido in enumerate(partidos_sorted):
        with cols[i % 2]:
            _render_game_card(partido)

    st.divider()


def _render_game_card(partido: dict):
    """Renderiza la card de un partido individual con box score expandible."""
    estado = partido["estado"]

    with st.container(border=True):
        # badge de estado
        st.markdown(_badge(estado), unsafe_allow_html=True)

        # arena y hora
        arena_info = partido.get("arena", "")
        ciudad_info = partido.get("ciudad", "")
        if arena_info:
            st.caption(f"📍 {arena_info}, {ciudad_info}")

        # fila principal: away @ home con scores
        col_away, col_vs, col_home = st.columns([4, 1, 4])

        with col_away:
            try:
                st.image(partido["away_logo"], width=50)
            except Exception:
                pass
            st.markdown(f"**{partido['away_abbrev']}**")
            st.markdown(f"<span style='font-size:0.8rem;color:#aaa'>{partido['away_city']}</span>",
                        unsafe_allow_html=True)

        with col_vs:
            if estado in ("live", "halftime", "final"):
                st.markdown(
                    f"<div style='text-align:center;padding-top:10px'>"
                    f"<span style='font-size:1.6rem;font-weight:bold'>"
                    f"{partido['away_score']}</span><br>"
                    f"<span style='color:#aaa'>—</span><br>"
                    f"<span style='font-size:1.6rem;font-weight:bold'>"
                    f"{partido['home_score']}</span></div>",
                    unsafe_allow_html=True
                )
            else:
                # partido no iniciado: mostrar hora
                st.markdown(
                    f"<div style='text-align:center;padding-top:18px'>"
                    f"<span style='font-size:1rem;color:#aaa'>"
                    f"{partido.get('hora','')}</span></div>",
                    unsafe_allow_html=True
                )

        with col_home:
            try:
                st.image(partido["home_logo"], width=50)
            except Exception:
                pass
            st.markdown(f"**{partido['home_abbrev']}**")
            st.markdown(f"<span style='font-size:0.8rem;color:#aaa'>{partido['home_city']}</span>",
                        unsafe_allow_html=True)

        # status text (ej: "Q3 4:32" en partidos live)
        if estado in ("live", "halftime"):
            st.markdown(
                f"<div style='text-align:center;color:{_ESTADO_COLOR[estado]};font-weight:bold'>"
                f"{partido.get('status_text','')}</div>",
                unsafe_allow_html=True
            )

        # box score expandible (solo para partidos en curso o finalizados)
        if estado in ("live", "halftime", "final"):
            with st.expander("📊 Ver líderes y box score"):
                _render_boxscore_panel(partido["game_id"])


def _render_boxscore_panel(game_id: str):
    """Renderiza líderes + tabla de box score dentro del expander."""
    data = cargar_boxscore(game_id)
    leaders = data.get("leaders", {})
    df_players = data.get("players", None)

    # líderes del partido
    if leaders:
        st.markdown("**Líderes del partido**")
        lc1, lc2, lc3 = st.columns(3)
        _stat_items = [
            (lc1, "pts", "🏀 Puntos"),
            (lc2, "reb", "💪 Rebotes"),
            (lc3, "ast", "🎯 Asistencias"),
        ]
        for col, key, titulo in _stat_items:
            with col:
                if key in leaders:
                    l = leaders[key]
                    try:
                        st.image(l["foto"], width=60)
                    except Exception:
                        pass
                    st.markdown(f"**{titulo}**")
                    st.markdown(f"{l['nombre']} ({l['equipo']})")
                    st.metric("", l["valor"])

        st.divider()

    # box score tabla
    if df_players is not None and not df_players.empty:
        st.markdown("**Box Score**")
        cols_mostrar = ["PLAYER_NAME", "TEAM_ABBREVIATION", "MIN",
                        "PTS", "REB", "AST", "FG_PCT", "FG3_PCT", "PLUS_MINUS"]
        cols_disponibles = [c for c in cols_mostrar if c in df_players.columns]

        rename_map = {
            "PLAYER_NAME": "Jugador", "TEAM_ABBREVIATION": "Equipo",
            "MIN": "MIN", "PTS": "PTS", "REB": "REB", "AST": "AST",
            "FG_PCT": "FG%", "FG3_PCT": "3PT%", "PLUS_MINUS": "+/-"
        }

        df_display = (
            df_players[cols_disponibles]
            .rename(columns=rename_map)
            .sort_values("PTS", ascending=False)
        )
        st.dataframe(df_display, use_container_width=True, hide_index=True)
    else:
        st.caption("Box score no disponible aún.")


def render_schedule():
    from data.games import cargar_schedule_playoffs, TEAM_ID_MAP, logo_url
    from datetime import date
    from itertools import groupby

    st.subheader("📅 Próximos partidos — Ronda actual")

    partidos = cargar_schedule_playoffs()

    if not partidos:
        st.info("No se encontraron próximos partidos.")
        st.divider()
        return

    hoy = date.today()

    for fecha_raw, grupo in groupby(partidos, key=lambda p: p["fecha_raw"]):
        grupo = list(grupo)
        es_hoy = fecha_raw.date() == hoy

        label = f"{'🔴 HOY — ' if es_hoy else ''}{grupo[0]['fecha']}"
        st.markdown(f"**{label}**")

        cols = st.columns(min(len(grupo), 4))
        for i, partido in enumerate(grupo):
            away = partido["away"]
            home = partido["home"]
            away_id = TEAM_ID_MAP.get(away)
            home_id = TEAM_ID_MAP.get(home)

            with cols[i % 4]:
                with st.container(border=True):
                    col_a, col_vs, col_h = st.columns([2, 1, 2])

                    with col_a:
                        if away_id:
                            st.image(logo_url(away_id), width=50)
                        st.markdown(f"**{away}**")

                    with col_vs:
                        st.markdown(
                            "<div style='text-align:center;padding-top:14px;"
                            "color:#9CA3AF;font-size:0.85rem'>vs</div>",
                            unsafe_allow_html=True
                        )

                    with col_h:
                        if home_id:
                            st.image(logo_url(home_id), width=50)
                        st.markdown(f"**{home}**")

        st.markdown("<div style='margin-bottom:12px'></div>", unsafe_allow_html=True)

    st.divider()