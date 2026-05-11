# src/components/autorefresh.py
import time
import streamlit as st


def render_autorefresh(intervalo_segundos: int = 60):
    """
    Agrega un contador regresivo visible y recarga los datos cuando vence.
    Usa st.session_state para no recargar en cada interacción del usuario.
    
    Poner al final de app.py (después de todo el contenido).
    """
    ahora = time.time()

    if "ultimo_refresh" not in st.session_state:
        st.session_state.ultimo_refresh = ahora

    tiempo_transcurrido = ahora - st.session_state.ultimo_refresh
    tiempo_restante = max(0, intervalo_segundos - int(tiempo_transcurrido))

    # barra de progreso en sidebar
    with st.sidebar:
        st.caption("⏱ Auto-refresh")
        progreso = tiempo_transcurrido / intervalo_segundos
        st.progress(min(progreso, 1.0))
        st.caption(f"Próxima actualización en {tiempo_restante}s")

        if st.button("🔄 Actualizar ahora"):
            st.session_state.ultimo_refresh = ahora
            st.cache_data.clear()
            st.rerun()

    # cuando vence el timer, limpia cache y recarga
    if tiempo_transcurrido >= intervalo_segundos:
        st.session_state.ultimo_refresh = ahora
        st.cache_data.clear()
        st.rerun()