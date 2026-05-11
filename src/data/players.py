# src/data/players.py
import pandas as pd
import streamlit as st
from nba_api.stats.endpoints import leagueleaders, leaguedashplayerstats


@st.cache_data(ttl=3600)  # fix: estaba duplicado en app.py original
def cargar_datos():
    leaders = leagueleaders.LeagueLeaders(
        season="2025-26",
        season_type_all_star="Playoffs"
    )
    df = leaders.get_data_frames()[0]

    df["PTS_PG"] = (df["PTS"] / df["GP"]).round(1)
    df["REB_PG"] = (df["REB"] / df["GP"]).round(1)
    df["AST_PG"] = (df["AST"] / df["GP"]).round(1)
    df["STL_PG"] = (df["STL"] / df["GP"]).round(1)
    df["BLK_PG"] = (df["BLK"] / df["GP"]).round(1)

    df_avanzado = leaguedashplayerstats.LeagueDashPlayerStats(
        season="2025-26",
        season_type_all_star="Playoffs"
    ).get_data_frames()[0][["PLAYER_ID", "PLUS_MINUS"]]

    df = df.merge(df_avanzado, on="PLAYER_ID", how="left")
    df["PLUS_MINUS"] = pd.to_numeric(df["PLUS_MINUS"], errors="coerce")

    return df