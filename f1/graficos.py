"""Gráficos de una temporada con matplotlib.

Cada función recibe tablas ya analizadas y DEVUELVE una figura, sin
guardarla ni mostrarla. Así la misma figura sirve para la consola (que
la guarda como PNG con guardar_grafico) y para una futura interfaz web.

Se usa matplotlib.figure.Figure en lugar de pyplot: no necesita ventana
ni estado global, y cada figura es independiente.
"""

from pathlib import Path

import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

CARPETA_GRAFICOS = Path("graficos")
COLOR_PRINCIPAL = "#C2341A"
COLOR_SECUNDARIO = "#8A8F9C"
TAMANIO = (10, 6)


def grafico_evolucion_puntos(acumulados: pd.DataFrame, temporada: int,
                             cantidad: int = 5) -> Figure:
    """Líneas con los puntos acumulados de los primeros pilotos por ronda.

    El líder final va en el color principal y el resto en gris, con el
    nombre escrito al final de cada línea en lugar de una leyenda.
    """
    figura = Figure(figsize=TAMANIO)
    ejes = figura.subplots()
    pilotos = acumulados.columns[:cantidad]
    finales = [acumulados[piloto].iloc[-1] for piloto in pilotos]
    alturas = _separar_etiquetas(finales, max(finales) * 0.045)
    ultima_ronda = acumulados.index[-1]

    for posicion, piloto in enumerate(pilotos):
        color = COLOR_PRINCIPAL if posicion == 0 else COLOR_SECUNDARIO
        serie = acumulados[piloto]
        ejes.plot(serie.index, serie.values, color=color, linewidth=2.5)
        ejes.text(ultima_ronda + 0.4, alturas[posicion],
                  f"{piloto} ({finales[posicion]:.0f})",
                  va="center", fontsize=9, color=color)

    ejes.set_title(f"Puntos acumulados por ronda – {temporada}")
    ejes.xaxis.set_major_locator(MaxNLocator(integer=True))
    ejes.set_xlim(right=ultima_ronda * 1.22)
    ejes.set_xlabel("Ronda")
    ejes.set_ylabel("Puntos acumulados")
    ejes.grid(alpha=0.3)
    _quitar_bordes(ejes)
    figura.tight_layout()
    return figura


def grafico_duelos(duelos: pd.DataFrame, temporada: int) -> Figure:
    """Barras enfrentadas: carreras que terminó delante cada compañero.

    Cada fila es un par de compañeros; la barra izquierda es el primer
    piloto y la derecha, el segundo.
    """
    figura = Figure(figsize=(10, max(3, 0.6 * len(duelos) + 1.5)))
    ejes = figura.subplots()
    if duelos.empty:
        ejes.text(0.5, 0.5, "Sin duelos para mostrar", ha="center")
        ejes.set_axis_off()
        return figura
    posiciones = range(len(duelos))

    ejes.barh(posiciones, -duelos["delante_1"], color=COLOR_PRINCIPAL)
    ejes.barh(posiciones, duelos["delante_2"], color=COLOR_SECUNDARIO)
    ejes.set_yticks(list(posiciones))
    ejes.set_yticklabels(duelos["equipo"])

    for fila, duelo in zip(posiciones, duelos.itertuples()):
        ejes.text(-duelo.delante_1 - 0.3, fila,
                  f"{duelo.piloto_1} {duelo.delante_1}",
                  ha="right", va="center", fontsize=8)
        ejes.text(duelo.delante_2 + 0.3, fila,
                  f"{duelo.delante_2} {duelo.piloto_2}",
                  ha="left", va="center", fontsize=8)

    limite = max(duelos["delante_1"].max(), duelos["delante_2"].max()) + 8
    ejes.set_xlim(-limite, limite)
    ejes.axvline(0, color="black", linewidth=0.8)
    ejes.set_xticks([])
    ejes.invert_yaxis()
    ejes.set_title(f"Duelo entre compañeros – {temporada} "
                   "(carreras que ambos terminaron)")
    _quitar_bordes(ejes)
    figura.tight_layout()
    return figura


def grafico_largada_llegada(resultados: pd.DataFrame, temporada: int,
                            correlacion: float,
                            destacado: str | None = None) -> Figure:
    """Dispersión del puesto de largada contra el puesto de llegada.

    Cada punto es un piloto en una carrera. Los puntos sobre la diagonal
    terminaron donde largaron; como el eje de llegada va invertido (el 1
    arriba), los que están por encima ganaron posiciones. Si se indica un
    piloto destacado, sus carreras van en color y el resto en gris.
    """
    validas = resultados[
        resultados["clasificado"] & (resultados["largada"] > 0)
    ]
    del_destacado = validas["piloto"] == destacado
    figura = Figure(figsize=TAMANIO)
    ejes = figura.subplots()

    ejes.scatter(validas.loc[~del_destacado, "largada"],
                 validas.loc[~del_destacado, "llegada"],
                 color=COLOR_SECUNDARIO, alpha=0.35, s=40,
                 label="Resto de los pilotos")
    if del_destacado.any():
        _dibujar_destacado(ejes, validas[del_destacado], destacado)
    maximo = int(max(validas["largada"].max(), validas["llegada"].max()))
    ejes.plot([1, maximo], [1, maximo], color="black", linewidth=1,
              linestyle="--", label="Terminó donde largó")

    ejes.set_title(f"Largada vs. llegada – {temporada} "
                   f"(correlación de Spearman: {correlacion})\n"
                   "Arriba de la línea: ganó puestos · abajo: perdió puestos",
                   fontsize=11)
    ejes.set_xlabel("Puesto de largada")
    ejes.set_ylabel("Puesto de llegada")
    ejes.invert_yaxis()
    ejes.xaxis.set_major_locator(MaxNLocator(integer=True))
    ejes.yaxis.set_major_locator(MaxNLocator(integer=True))
    leyenda = ejes.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12),
                          ncol=3, frameon=False)
    for simbolo in leyenda.legend_handles:
        if hasattr(simbolo, "set_sizes"):
            simbolo.set_sizes([60])
    ejes.grid(alpha=0.3)
    _quitar_bordes(ejes)
    figura.tight_layout()
    return figura


def _dibujar_destacado(ejes, carreras: pd.DataFrame, piloto: str) -> None:
    """Dibuja las carreras de un piloto: el tamaño indica cuántas coinciden.

    Varias carreras con la misma largada y llegada (por ejemplo, largar
    primero y ganar) caerían en el mismo punto; por eso se agrupan y se
    escribe la cantidad dentro del círculo.
    """
    grupos = carreras.groupby(["largada", "llegada"]).size().reset_index(
        name="cantidad")
    ejes.scatter(grupos["largada"], grupos["llegada"],
                 s=70 + 45 * (grupos["cantidad"] - 1),
                 color=COLOR_PRINCIPAL, alpha=0.9, zorder=3,
                 label=f"{piloto} ({len(carreras)} carreras)")
    for grupo in grupos[grupos["cantidad"] > 1].itertuples():
        ejes.text(grupo.largada, grupo.llegada, str(grupo.cantidad),
                  color="white", fontsize=8, fontweight="bold",
                  ha="center", va="center", zorder=4)


def guardar_grafico(figura: Figure, nombre_archivo: str) -> Path:
    """Guarda la figura como PNG en la carpeta de gráficos y la devuelve."""
    CARPETA_GRAFICOS.mkdir(exist_ok=True)
    ruta = CARPETA_GRAFICOS / nombre_archivo
    figura.savefig(ruta, dpi=150)
    return ruta


def _separar_etiquetas(valores: list, separacion: float) -> list:
    """Corre hacia abajo las etiquetas que quedarían encimadas.

    Recibe los valores ordenados de mayor a menor y devuelve alturas
    separadas al menos por la distancia indicada.
    """
    alturas = []
    for valor in valores:
        if alturas and alturas[-1] - valor < separacion:
            valor = alturas[-1] - separacion
        alturas.append(valor)
    return alturas


def _quitar_bordes(ejes) -> None:
    """Quita los bordes superior y derecho para un gráfico más limpio."""
    ejes.spines["top"].set_visible(False)
    ejes.spines["right"].set_visible(False)
