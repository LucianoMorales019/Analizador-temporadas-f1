"""Análisis de una temporada a partir de las tablas de resultados.

Recibe tablas ya procesadas (no se conecta a internet) y devuelve nuevas
tablas o resúmenes: puntos acumulados, duelos entre compañeros de equipo,
posiciones ganadas en carrera y estadísticas descriptivas por piloto.
"""

import pandas as pd


def puntos_acumulados(resultados: pd.DataFrame,
                      sprints: pd.DataFrame) -> pd.DataFrame:
    """Calcula los puntos acumulados de cada piloto después de cada ronda.

    Suma carreras y sprints. Devuelve una fila por ronda y una columna
    por piloto, ordenadas de mayor a menor según los puntos finales.
    """
    if sprints.empty:
        todos = resultados
    else:
        todos = pd.concat([resultados, sprints], ignore_index=True)

    por_ronda = todos.pivot_table(
        index="ronda", columns="piloto", values="puntos",
        aggfunc="sum", fill_value=0,
    )
    acumulados = por_ronda.cumsum()
    orden = acumulados.iloc[-1].sort_values(ascending=False).index
    return acumulados[orden]


def ronda_liderazgo_definitivo(acumulados: pd.DataFrame) -> int:
    """Devuelve desde qué ronda el líder final ya no perdió la punta.

    Recibe la tabla de puntos_acumulados(), cuya primera columna es el
    piloto con más puntos al final. Un empate en la punta cuenta como
    liderazgo.
    """
    lider_final = acumulados.columns[0]
    lider_por_ronda = acumulados.idxmax(axis=1)
    rondas_sin_liderar = lider_por_ronda[lider_por_ronda != lider_final].index

    if rondas_sin_liderar.empty:
        return int(acumulados.index[0])
    rondas_siguientes = acumulados.index[
        acumulados.index > rondas_sin_liderar.max()
    ]
    return int(rondas_siguientes[0])


def duelos_companeros(resultados: pd.DataFrame) -> pd.DataFrame:
    """Cuenta, para cada par de compañeros, quién terminó delante.

    Solo compara las carreras en las que los dos terminaron clasificados,
    para que una rotura no cuente como derrota del piloto.
    """
    terminaron = resultados[resultados["clasificado"]]

    # Se une la tabla consigo misma: cada fila queda junto a la de su
    # compañero de equipo en la misma carrera.
    pares = terminaron.merge(
        terminaron, on=["ronda", "equipo"], suffixes=("_1", "_2")
    )
    # Cada par aparece dos veces (A-B y B-A): se deja una sola.
    pares = pares[pares["piloto_1"] < pares["piloto_2"]].copy()
    pares["gana_1"] = pares["llegada_1"] < pares["llegada_2"]

    duelos = pares.groupby(["equipo", "piloto_1", "piloto_2"]).agg(
        carreras=("ronda", "count"), delante_1=("gana_1", "sum")
    ).reset_index()
    duelos["delante_2"] = duelos["carreras"] - duelos["delante_1"]
    columnas = ["equipo", "piloto_1", "delante_1", "delante_2", "piloto_2",
                "carreras"]
    return duelos[columnas].sort_values("carreras", ascending=False)


def posiciones_ganadas(resultados: pd.DataFrame) -> pd.DataFrame:
    """Calcula cuántos puestos ganó cada piloto entre largada y llegada.

    Solo cuenta carreras terminadas y descarta las largadas desde boxes,
    que la API informa como largada 0.
    """
    validas = resultados[
        resultados["clasificado"] & (resultados["largada"] > 0)
    ].copy()
    validas["ganadas"] = validas["largada"] - validas["llegada"]

    tabla = validas.groupby("piloto").agg(
        carreras=("ronda", "count"),
        total=("ganadas", "sum"),
        promedio=("ganadas", "mean"),
        mejor=("ganadas", "max"),
    ).reset_index()
    tabla["promedio"] = tabla["promedio"].round(2)
    return tabla.sort_values("total", ascending=False)


def estadisticas_piloto(resultados: pd.DataFrame, piloto: str) -> dict:
    """Resume la temporada de un piloto con estadística descriptiva.

    Los puntos son solo de carreras (sin sprints). Las medidas sobre el
    puesto de llegada usan solo las carreras que terminó.
    """
    carreras = resultados[resultados["piloto"] == piloto]
    llegadas = carreras.loc[carreras["clasificado"], "llegada"]

    resumen = {
        "carreras": len(carreras),
        "victorias": int((carreras["llegada"] == 1).sum()),
        "podios": int((carreras["llegada"] <= 3).sum()),
        "abandonos": int((~carreras["clasificado"]).sum()),
        "puntos por carrera": round(float(carreras["puntos"].mean()), 2),
    }
    if not llegadas.empty:
        resumen["llegada mediana"] = float(llegadas.median())
        resumen["llegada promedio"] = round(float(llegadas.mean()), 2)
        desvio = float(llegadas.std()) if len(llegadas) > 1 else 0.0
        resumen["desvío de llegada"] = round(desvio, 2)
        resumen["mejor llegada"] = int(llegadas.min())
        resumen["peor llegada"] = int(llegadas.max())
    return resumen
