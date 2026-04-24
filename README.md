# NBA Playoffs 2025-26 — Dashboard en vivo

Dashboard interactivo con estadísticas en tiempo real de los playoffs de la NBA 2025-26.

## Demo en vivo
[[Link de Streamlit Cloud acá](https://nba-playoffs2026-dashboard-c2ffyf4nstkryglpprmuke.streamlit.app)]

## Qué hace
- Muestra el top N de jugadores ordenado por puntos, rebotes, asistencias, robos, tapones o eficiencia
- Filtrá por equipo para ver solo los jugadores de tu franquicia
- Las cards muestran al líder de la categoría seleccionada con sus stats principales
- Compará dos jugadores lado a lado con sus fotos oficiales y stats coloreadas — verde para el mejor, rojo para el peor
- Radar chart para visualizar las fortalezas de cada jugador
- Datos actualizados cada hora via NBA API oficial

## Tecnologías
- Python, Pandas, Streamlit, Matplotlib, nba_api

## Cómo correrlo localmente
1. Clonar el repo
2. Crear entorno virtual: `python -m venv venv`
3. Activar: `venv\Scripts\activate`
4. Instalar dependencias: `pip install -r requirements.txt`
5. Correr: `streamlit run src/app.py`