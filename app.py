"""Analizador de Temporadas de F1: versión web con Streamlit.

Es otra forma de usar el mismo paquete f1: en lugar del menú por
consola, muestra los datos en el navegador con tablas, métricas y
gráficos. No contiene lógica de datos propia.

Uso:
    streamlit run app.py
"""

from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

from f1 import analisis, api, graficos, procesamiento

INICIO_CAMPEONATO_CONSTRUCTORES = 1958
PILOTOS_EN_EVOLUCION = 5
ALTO_FILA_TABLA = 35  # píxeles por fila en st.dataframe


@st.cache_data(show_spinner="Descargando datos de la temporada...")
def cargar_temporada(temporada: int) -> dict:
    """Descarga y procesa todas las tablas de una temporada.

    Streamlit guarda el resultado en memoria: si se vuelve a elegir la
    misma temporada, no se repite la descarga ni el procesamiento.
    """
    resultados = procesamiento.tabla_resultados(
        api.obtener_resultados(temporada))
    sprints = procesamiento.tabla_sprints(api.obtener_sprints(temporada))
    pilotos = procesamiento.tabla_campeonato_pilotos(
        api.obtener_campeonato_pilotos(temporada))
    constructores = pd.DataFrame()
    if temporada >= INICIO_CAMPEONATO_CONSTRUCTORES:
        constructores = procesamiento.tabla_campeonato_constructores(
            api.obtener_campeonato_constructores(temporada))
    return {
        "resultados": resultados,
        "sprints": sprints,
        "pilotos": pilotos,
        "constructores": constructores,
    }


def analizar_temporada(datos: dict) -> dict:
    """Calcula las métricas de la temporada (las mismas que el reporte)."""
    resultados = datos["resultados"]
    return {
        "acumulados": analisis.puntos_acumulados(
            resultados, datos["sprints"]),
        "duelos": analisis.duelos_companeros(resultados),
        "posiciones": analisis.posiciones_ganadas(resultados),
        "correlacion": analisis.correlacion_largada_llegada(resultados),
    }


def elegir_temporada() -> int:
    """Muestra en la barra lateral el selector de temporada."""
    st.sidebar.title("🏎️ Analizador F1")
    anio_actual = date.today().year
    # Una lista cerrada impide elegir un año fuera de rango.
    temporadas = list(range(anio_actual, api.PRIMERA_TEMPORADA - 1, -1))
    temporada = st.sidebar.selectbox("Temporada", temporadas, index=1)
    st.sidebar.caption(
        "Datos: API Jolpica-F1. La primera consulta de cada temporada "
        "descarga los datos; las siguientes usan la caché local."
    )
    return int(temporada)


def mostrar_tabla(tabla: pd.DataFrame, contenedor=st) -> None:
    """Muestra una tabla completa, con el alto justo para sus filas.

    Así la página se desplaza normalmente y la tabla no tiene una barra
    de desplazamiento propia.
    """
    alto = ALTO_FILA_TABLA * (len(tabla) + 1) + 3
    contenedor.dataframe(tabla, hide_index=True, height=alto,
                         width="stretch")


def mostrar_resumen(temporada: int, datos: dict, analizado: dict) -> None:
    """Pestaña Resumen: métricas principales y conclusiones."""
    pilotos = datos["pilotos"]
    lider = pilotos.iloc[0]
    segundo = pilotos.iloc[1] if len(pilotos) > 1 else None
    en_curso = temporada == date.today().year

    columnas = st.columns(4)
    columnas[0].metric("Líder" if en_curso else "Campeón", lider["piloto"])
    columnas[1].metric(
        "Puntos", f"{lider['puntos']:.0f}",
        delta=(f"+{lider['puntos'] - segundo['puntos']:.0f} sobre el 2.º"
               if segundo is not None else None),
    )
    columnas[2].metric("Victorias", int(lider["victorias"]))
    columnas[3].metric("Carreras", datos["resultados"]["ronda"].nunique())

    st.subheader("Conclusiones")
    for conclusion in analisis.conclusiones_temporada(
            temporada, pilotos, analizado):
        st.markdown(f"- {conclusion}")


def mostrar_campeonatos(temporada: int, datos: dict) -> None:
    """Pestaña Campeonatos: pilotos y constructores lado a lado."""
    izquierda, derecha = st.columns(2)
    izquierda.subheader("Pilotos")
    mostrar_tabla(datos["pilotos"], izquierda)

    derecha.subheader("Constructores")
    if datos["constructores"].empty:
        derecha.info(
            "No hubo campeonato de constructores (empezó en "
            f"{INICIO_CAMPEONATO_CONSTRUCTORES}).")
    else:
        mostrar_tabla(datos["constructores"], derecha)


def mostrar_carrera(datos: dict) -> None:
    """Pestaña Carreras: resultados de la carrera que elija el usuario."""
    resultados = datos["resultados"]
    carreras = resultados[["ronda", "carrera"]].drop_duplicates()
    nombres = [f"{fila.ronda}. {fila.carrera}"
               for fila in carreras.itertuples()]
    elegida = st.selectbox("Carrera", nombres)
    ronda = int(elegida.split(".")[0])

    carrera = resultados[resultados["ronda"] == ronda]
    st.caption(f"Fecha: {carrera['fecha'].iloc[0]}")
    columnas = ["llegada", "piloto", "equipo", "largada", "puntos",
                "estado"]
    mostrar_tabla(carrera[columnas])


def mostrar_evolucion(temporada: int, datos: dict,
                      analizado: dict) -> None:
    """Pestaña Evolución: puntos acumulados en un gráfico interactivo."""
    acumulados = analizado["acumulados"]
    elegidos = st.multiselect(
        "Pilotos", list(acumulados.columns),
        default=list(acumulados.columns[:PILOTOS_EN_EVOLUCION]),
    )
    if not elegidos:
        st.info("Elija al menos un piloto.")
        return
    st.altair_chart(grafico_evolucion(acumulados[elegidos]),
                    width="stretch")

    # Hasta 1990 había puntos descartados: la suma no define al campeón.
    if temporada > analisis.ULTIMA_TEMPORADA_CON_DESCARTES:
        lider = datos["pilotos"]["piloto"].iloc[0]
        ronda = analisis.ronda_liderazgo_definitivo(acumulados, lider)
        st.caption(
            f"{lider} estuvo al frente sin interrupción desde la ronda "
            f"{ronda} de {acumulados.index[-1]}."
        )


def grafico_evolucion(acumulados: pd.DataFrame) -> alt.Chart:
    """Arma el gráfico de líneas de puntos acumulados con Altair.

    El eje de rondas va de 0 a la última ronda de la temporada y solo
    muestra números enteros. Se agrega la ronda 0 con 0 puntos para que
    todas las líneas partan del origen.
    """
    ultima_ronda = int(acumulados.index.max())
    con_inicio = pd.concat([
        pd.DataFrame(0, index=[0], columns=acumulados.columns),
        acumulados,
    ])
    # Altair necesita formato largo: una fila por ronda y piloto.
    largo = con_inicio.rename_axis("ronda").reset_index().melt(
        id_vars="ronda", var_name="piloto", value_name="puntos")

    eje_rondas = alt.X(
        "ronda:Q", title="Ronda",
        scale=alt.Scale(domain=[0, ultima_ronda], nice=False),
        axis=alt.Axis(tickMinStep=1, format="d"),
    )
    return alt.Chart(largo).mark_line(strokeWidth=2.5).encode(
        x=eje_rondas,
        y=alt.Y("puntos:Q", title="Puntos acumulados"),
        color=alt.Color("piloto:N", title="Piloto",
                        sort=list(acumulados.columns)),
        tooltip=["piloto", "ronda", "puntos"],
    ).properties(height=420)


def mostrar_duelos(temporada: int, analizado: dict) -> None:
    """Pestaña Duelos: compañeros de equipo, tabla y gráfico."""
    duelos = analizado["duelos"]
    if duelos.empty:
        st.info("No hay carreras en las que dos compañeros terminaran.")
        return
    st.pyplot(graficos.grafico_duelos(duelos, temporada))
    mostrar_tabla(duelos)


def mostrar_posiciones(temporada: int, datos: dict,
                       analizado: dict) -> None:
    """Pestaña Posiciones: remontadas y largada contra llegada."""
    acumulados = analizado["acumulados"]
    destacado = st.selectbox("Piloto destacado en el gráfico",
                             list(acumulados.columns))
    st.pyplot(graficos.grafico_largada_llegada(
        datos["resultados"], temporada, analizado["correlacion"],
        destacado=destacado,
    ))
    st.info(analisis.interpretar_correlacion(analizado["correlacion"]))
    st.subheader("Posiciones ganadas por piloto")
    mostrar_tabla(analizado["posiciones"])


def mostrar_piloto(datos: dict) -> None:
    """Pestaña Piloto: estadísticas del piloto que elija el usuario."""
    piloto = st.selectbox("Piloto", list(datos["pilotos"]["piloto"]))
    resumen = analisis.estadisticas_piloto(datos["resultados"], piloto)

    principales = ["carreras", "victorias", "podios", "abandonos"]
    columnas = st.columns(len(principales))
    for columna, medida in zip(columnas, principales):
        columna.metric(medida.capitalize(), resumen[medida])

    tabla = pd.DataFrame(
        [(medida, valor) for medida, valor in resumen.items()
         if medida not in principales],
        columns=["Medida", "Valor"],
    )
    mostrar_tabla(tabla)


def main() -> None:
    """Arma la página: elige la temporada y muestra cada pestaña."""
    st.set_page_config(page_title="Analizador F1", page_icon="🏎️",
                       layout="wide")
    temporada = elegir_temporada()
    st.title(f"Temporada {temporada} de Fórmula 1")

    try:
        datos = cargar_temporada(temporada)
    except api.ErrorAPI as error:
        st.error(f"No se pudieron obtener los datos: {error}")
        return

    if datos["resultados"].empty or datos["pilotos"].empty:
        st.warning("La temporada todavía no tiene resultados.")
        return

    analizado = analizar_temporada(datos)
    pestanias = st.tabs(["Resumen", "Campeonatos", "Carreras", "Evolución",
                         "Duelos", "Posiciones", "Piloto"])
    with pestanias[0]:
        mostrar_resumen(temporada, datos, analizado)
    with pestanias[1]:
        mostrar_campeonatos(temporada, datos)
    with pestanias[2]:
        mostrar_carrera(datos)
    with pestanias[3]:
        mostrar_evolucion(temporada, datos, analizado)
    with pestanias[4]:
        mostrar_duelos(temporada, analizado)
    with pestanias[5]:
        mostrar_posiciones(temporada, datos, analizado)
    with pestanias[6]:
        mostrar_piloto(datos)


if __name__ == "__main__":
    main()
