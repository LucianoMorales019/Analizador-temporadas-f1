"""Análisis de una temporada a partir de las tablas de resultados.

Recibe tablas ya procesadas (no se conecta a internet) y devuelve nuevas
tablas o resúmenes: puntos acumulados, duelos entre compañeros de equipo,
posiciones ganadas en carrera y estadísticas descriptivas por piloto.
"""

from datetime import date

import pandas as pd

MINIMO_CARRERAS = 5
ULTIMA_TEMPORADA_CON_DESCARTES = 1990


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


def ronda_liderazgo_definitivo(acumulados: pd.DataFrame,
                               lider_final: str | None = None) -> int:
    """Devuelve desde qué ronda el líder final ya no perdió la punta.

    Recibe la tabla de puntos_acumulados(). Si no se indica el líder, se
    toma la primera columna (el piloto con más puntos al final). Un
    empate en la punta cuenta como liderazgo.
    """
    if lider_final not in acumulados.columns:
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


def correlacion_largada_llegada(resultados: pd.DataFrame) -> float:
    """Mide cuánto se parece el orden de largada al orden de llegada.

    Usa la correlación de Spearman: se reemplaza cada valor por su
    posición en el ranking y se calcula la correlación de Pearson entre
    esos rankings. Va de -1 a 1; cerca de 1 significa que quien larga
    adelante suele terminar adelante. Usa las mismas carreras válidas
    que posiciones_ganadas().
    """
    validas = resultados[
        resultados["clasificado"] & (resultados["largada"] > 0)
    ]
    rango_largada = validas["largada"].rank()
    rango_llegada = validas["llegada"].rank()
    return round(float(rango_largada.corr(rango_llegada)), 2)


def interpretar_correlacion(valor: float) -> str:
    """Explica en palabras qué significa el coeficiente de correlación."""
    if valor >= 0.7:
        fuerza = "fuerte"
        lectura = ("la clasificación del sábado define casi siempre el "
                   "resultado del domingo")
    elif valor >= 0.4:
        fuerza = "moderada"
        lectura = ("en general quien larga adelante termina adelante, pero "
                   "hay bastantes remontadas y caídas")
    else:
        fuerza = "débil"
        lectura = ("la largada pesa poco: el resultado se decide en "
                   "carrera")
    return (f"La correlación entre el puesto de largada y el de llegada fue "
            f"de {_decimal(valor)} ({fuerza}). Un 1 significaría que todos "
            f"terminan en el mismo orden en que largan y un 0, que no hay "
            f"relación; con este valor, {lectura}.")


def duelo_mas_desparejo(duelos: pd.DataFrame,
                        minimo_carreras: int = MINIMO_CARRERAS) -> dict | None:
    """Busca el par de compañeros donde uno dominó más al otro.

    Compara la proporción de carreras ganadas por el que más ganó, entre
    los pares con al menos minimo_carreras juntos (así un 2 a 0 no le
    gana a un 15 a 0).
    """
    candidatos = duelos[duelos["carreras"] >= minimo_carreras]
    if candidatos.empty:
        return None
    mejor = candidatos[["delante_1", "delante_2"]].max(axis=1)
    duelo = candidatos.loc[(mejor / candidatos["carreras"]).idxmax()]
    gana_el_1 = duelo["delante_1"] >= duelo["delante_2"]
    return {
        "equipo": duelo["equipo"],
        "ganador": duelo["piloto_1"] if gana_el_1 else duelo["piloto_2"],
        "perdedor": duelo["piloto_2"] if gana_el_1 else duelo["piloto_1"],
        "a_favor": int(max(duelo["delante_1"], duelo["delante_2"])),
        "carreras": int(duelo["carreras"]),
    }


def mayor_remontada(posiciones: pd.DataFrame,
                    minimo_carreras: int = MINIMO_CARRERAS) -> dict | None:
    """Devuelve el piloto que más puestos ganó en promedio por carrera."""
    candidatos = posiciones[posiciones["carreras"] >= minimo_carreras]
    if candidatos.empty:
        return None
    fila = candidatos.loc[candidatos["promedio"].idxmax()]
    return {"piloto": fila["piloto"], "promedio": float(fila["promedio"]),
            "mejor": int(fila["mejor"])}


def conclusiones_temporada(temporada: int, pilotos: pd.DataFrame,
                           analizado: dict) -> list:
    """Redacta las conclusiones principales de la temporada con sus datos.

    Args:
        temporada: año analizado.
        pilotos: campeonato oficial de pilotos, ordenado por posición.
        analizado: diccionario con "acumulados", "duelos", "posiciones"
            y "correlacion", ya calculados.
    """
    conclusiones = [_conclusion_campeon(temporada, pilotos,
                                        analizado["acumulados"])]
    duelos = analizado["duelos"]
    posiciones = analizado["posiciones"]
    correlacion = analizado["correlacion"]

    duelo = duelo_mas_desparejo(duelos)
    if duelo:
        conclusiones.append(
            f"El duelo más desparejo fue el de {duelo['equipo']}: "
            f"{duelo['ganador']} terminó delante de {duelo['perdedor']} en "
            f"{duelo['a_favor']} de las {duelo['carreras']} carreras que "
            f"ambos terminaron.")

    remontada = mayor_remontada(posiciones)
    if remontada:
        conclusiones.append(
            f"{remontada['piloto']} fue quien más puestos ganó por carrera: "
            f"{_decimal(remontada['promedio'])} en promedio, con una "
            f"remontada máxima de {remontada['mejor']} puestos.")

    conclusiones.append(interpretar_correlacion(correlacion))
    return conclusiones


def _conclusion_campeon(temporada: int, pilotos: pd.DataFrame,
                        acumulados: pd.DataFrame) -> str:
    """Redacta la conclusión sobre el campeón con los puntos oficiales.

    Usa el campeonato oficial y no la suma de resultados, porque hasta
    1990 no contaban todos los resultados y el que más sumó no siempre
    fue campeón. Si la temporada está en curso, habla del líder.
    """
    lider, segundo = pilotos.iloc[0], pilotos.iloc[1]
    verbo = "lidera" if temporada == date.today().year else "ganó"
    frase = (f"{lider['piloto']} {verbo} el campeonato con "
             f"{lider['puntos']:g} puntos, "
             f"{lider['puntos'] - segundo['puntos']:g} más que "
             f"{segundo['piloto']}")
    if temporada > ULTIMA_TEMPORADA_CON_DESCARTES:
        ronda = ronda_liderazgo_definitivo(acumulados, lider["piloto"])
        frase += (f", y estuvo al frente sin interrupción desde la ronda "
                  f"{ronda} de {len(acumulados)}")
    return frase + "."


def _decimal(numero: float) -> str:
    """Escribe un número con dos decimales y coma, como en castellano."""
    return f"{numero:.2f}".replace(".", ",")
