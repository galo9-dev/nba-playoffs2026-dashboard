# src/data/games.py
import time
import streamlit as st
import pandas as pd
from datetime import datetime, timezone
from nba_api.stats.endpoints import scoreboardv2, boxscoretraditionalv2


# ── helpers ──────────────────────────────────────────────────────────────────

TEAM_ID_MAP = {
    "ATL": 1610612737, "BOS": 1610612738, "BKN": 1610612751,
    "CHA": 1610612766, "CHI": 1610612741, "CLE": 1610612739,
    "DAL": 1610612742, "DEN": 1610612743, "DET": 1610612765,
    "GSW": 1610612744, "HOU": 1610612745, "IND": 1610612754,
    "LAC": 1610612746, "LAL": 1610612747, "MEM": 1610612763,
    "MIA": 1610612748, "MIL": 1610612749, "MIN": 1610612750,
    "NOP": 1610612740, "NYK": 1610612752, "OKC": 1610612760,
    "ORL": 1610612753, "PHI": 1610612755, "PHX": 1610612756,
    "POR": 1610612757, "SAC": 1610612758, "SAS": 1610612759,
    "TOR": 1610612761, "UTA": 1610612762, "WAS": 1610612764,
}

STATUS_MAP = {
    1: "scheduled",
    2: "live",
    3: "final",
}

TEAM_ABBREV = {
    "Atlanta Hawks": "ATL", "Boston Celtics": "BOS", "Brooklyn Nets": "BKN",
    "Charlotte Hornets": "CHA", "Chicago Bulls": "CHI", "Cleveland Cavaliers": "CLE",
    "Dallas Mavericks": "DAL", "Denver Nuggets": "DEN", "Detroit Pistons": "DET",
    "Golden State Warriors": "GSW", "Houston Rockets": "HOU", "Indiana Pacers": "IND",
    "LA Clippers": "LAC", "Los Angeles Lakers": "LAL", "Memphis Grizzlies": "MEM",
    "Miami Heat": "MIA", "Milwaukee Bucks": "MIL", "Minnesota Timberwolves": "MIN",
    "New Orleans Pelicans": "NOP", "New York Knicks": "NYK", "Oklahoma City Thunder": "OKC",
    "Orlando Magic": "ORL", "Philadelphia 76ers": "PHI", "Phoenix Suns": "PHX",
    "Portland Trail Blazers": "POR", "Sacramento Kings": "SAC", "San Antonio Spurs": "SAS",
    "Toronto Raptors": "TOR", "Utah Jazz": "UTA", "Washington Wizards": "WAS",
    "Minnesota Timberwolves": "MIN",
}

def logo_url(team_id: int) -> str:
    return f"https://cdn.nba.com/logos/nba/{team_id}/global/L/logo.svg"

def headshot_url(player_id: int) -> str:
    return f"https://cdn.nba.com/headshots/nba/latest/1040x760/{player_id}.png"


# ── datos de partidos ─────────────────────────────────────────────────────────

@st.cache_data(ttl=30)   # refresca cada 30 segundos
def cargar_scoreboard() -> list[dict]:
    """
    Retorna lista de partidos del día con toda la info necesaria para el scoreboard.
    TTL de 30s para datos live; Streamlit reusa el cache si no venció.
    """
    try:
        time.sleep(0.6)  # rate-limit precaución
        sb = scoreboardv2.ScoreboardV2()
        frames = sb.get_data_frames()

        # frame 0 = GameHeader, frame 1 = LineScore
        games_df = frames[0]
        linescore_df = frames[1]

        partidos = []
        for _, row in games_df.iterrows():
            game_id = row["GAME_ID"]

            # filtramos las dos filas del linescore para este partido
            ls = linescore_df[linescore_df["GAME_ID"] == game_id]
            if len(ls) < 2:
                continue

            home = ls[ls["TEAM_ID"] == row["HOME_TEAM_ID"]].iloc[0]
            away = ls[ls["TEAM_ID"] == row["VISITOR_TEAM_ID"]].iloc[0]

            status_num = int(row.get("GAME_STATUS_ID", 1))
            status_text = row.get("GAME_STATUS_TEXT", "").strip()

            # determinamos etiqueta legible del estado
            if status_num == 1:
                estado = "scheduled"
            elif status_num == 3:
                estado = "final"
            elif "Halftime" in status_text:
                estado = "halftime"
            else:
                estado = "live"

            partidos.append({
                "game_id": game_id,
                "estado": estado,
                "status_text": status_text,
                "hora": row.get("GAME_STATUS_TEXT", ""),
                "arena": row.get("ARENA_NAME", ""),
                "ciudad": row.get("ARENA_CITY", ""),
                # home
                "home_id": int(row["HOME_TEAM_ID"]),
                "home_abbrev": home["TEAM_ABBREVIATION"],
                "home_city": home["TEAM_CITY_NAME"],
                "home_name": home["TEAM_NAME"],
                "home_score": int(home["PTS"]) if pd.notna(home["PTS"]) else 0,
                "home_logo": logo_url(int(row["HOME_TEAM_ID"])),
                # away
                "away_id": int(row["VISITOR_TEAM_ID"]),
                "away_abbrev": away["TEAM_ABBREVIATION"],
                "away_city": away["TEAM_CITY_NAME"],
                "away_name": away["TEAM_NAME"],
                "away_score": int(away["PTS"]) if pd.notna(away["PTS"]) else 0,
                "away_logo": logo_url(int(row["VISITOR_TEAM_ID"])),
            })

        return partidos

    except Exception as e:
        # nunca crashea el dashboard principal
        st.warning(f"No se pudieron cargar los partidos del día: {e}")
        return []


@st.cache_data(ttl=60)   # box score refresca cada 60 segundos
def cargar_boxscore(game_id: str) -> dict:
    """
    Retorna dict con:
      - 'players': DataFrame con stats de todos los jugadores
      - 'leaders': dict con líder en pts, reb, ast
    """
    try:
        time.sleep(0.6)
        bs = boxscoretraditionalv2.BoxScoreTraditionalV2(game_id=game_id)
        df = bs.get_data_frames()[0]  # PlayerStats

        # limpieza de columnas numéricas
        numeric_cols = ["MIN", "PTS", "REB", "AST", "FGM", "FGA", "FG_PCT",
                        "FG3M", "FG3A", "FG3_PCT", "PLUS_MINUS"]
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        # filtramos jugadores que jugaron (tienen minutos)
        df_jugados = df[df["MIN"].notna()].copy()

        leaders = {}
        if not df_jugados.empty:
            for stat, key in [("PTS", "pts"), ("REB", "reb"), ("AST", "ast")]:
                if stat in df_jugados.columns:
                    idx = df_jugados[stat].idxmax()
                    row = df_jugados.loc[idx]
                    leaders[key] = {
                        "nombre": row["PLAYER_NAME"],
                        "equipo": row["TEAM_ABBREVIATION"],
                        "valor": int(row[stat]) if pd.notna(row[stat]) else 0,
                        "foto": headshot_url(int(row["PLAYER_ID"])),
                    }

        return {"players": df_jugados, "leaders": leaders}

    except Exception as e:
        return {"players": pd.DataFrame(), "leaders": {}}
    

@st.cache_data(ttl=3600)
def cargar_schedule_playoffs() -> list[dict]:
    from nba_api.stats.endpoints import leaguegamefinder
    from datetime import date

    try:
        time.sleep(0.6)
        finder = leaguegamefinder.LeagueGameFinder(
            season_nullable="2025-26",
            season_type_nullable="Playoffs",
            league_id_nullable="00"
        )
        df = finder.get_data_frames()[0]
        df = df.drop_duplicates(subset=["GAME_DATE", "MATCHUP"])
        df = df[df["MATCHUP"].str.contains("@")].reset_index(drop=True)
        df["GAME_DATE"] = pd.to_datetime(df["GAME_DATE"])
        hoy = pd.Timestamp(date.today())

        # solo hoy en adelante
        #df_futuros = df[df["GAME_DATE"] >= hoy].sort_values("GAME_DATE")
        df_futuros = df[df["GAME_DATE"] >= hoy].sort_values("GAME_DATE")

        partidos = []
        for _, row in df_futuros.iterrows():
            # extraemos los dos team IDs del GAME_ID no es confiable,
            # usamos TEAM_ID del row y derivamos el rival del MATCHUP
            matchup = str(row["MATCHUP"])
            separador = " vs. " if " vs. " in matchup else " @ "
            partes = matchup.split(separador)
            away = partes[0].strip() if "@" not in separador else partes[0].strip()
            home = partes[1].strip()

            partidos.append({
                "game_id":    row["GAME_ID"],
                "fecha":      row["GAME_DATE"].strftime("%A %d de %B"),
                "fecha_raw":  row["GAME_DATE"],
                "away":       away,
                "home":       home,
                "away_tid":   int(row["TEAM_ID"]),  # el equipo del row
            })

        return partidos

    except Exception as e:
        st.warning(f"⚠️ No se pudo cargar el schedule: {e}")
        return []