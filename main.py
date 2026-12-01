"""Analizador de Temporadas de F1: programa principal por consola.

Muestra el menú, pide los datos al usuario y delega el trabajo en los
módulos del paquete f1. No contiene lógica de datos propia.
"""

import logging

from tabulate import tabulate

from f1 import analisis, api, graficos, procesamiento, reportes

logging.basicConfig(
    filename="analizador_f1.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    encoding="utf-8",
)

INICIO_CAMPEONATO_CONSTRUCTORES = 1958
PILOTOS_EN_EVOLUCION = 5
PILOTOS_EN_RANKING = 10

OPCIONES_MENU = {
    "1": "Elegir temporada",
    "2": "Campeonato de pilotos",
    "3": "Campeonato de constructores",
    "4": "Resultados de una carrera",
    "5": "Evolución de puntos",
    "6": "Duelo entre compañeros",
    "7": "Posiciones ganadas en carrera",
    "8": "Estadísticas de un piloto",
    "9": "Generar gráficos (PNG)",
    "10": "Generar reporte de temporada (Markdown)",
    "0": "Salir",
}


def mostrar_menu(temporada: int | None) -> None:
    """Muestra las opciones y la temporada elegida, si hay una."""
    elegida = temporada if temporada else "ninguna"
    print("\n========== ANALIZADOR DE TEMPORADAS DE F1 ==========")
    print(f"Temporada elegida: {elegida}")
    for numero, descripcion in OPCIONES_MENU.items():
        print(f"  {numero}. {descripcion}")


def mostrar_tabla(tabla, titulo: str, encabezados="keys") -> None:
    """Imprime una tabla (DataFrame o lista de filas) con bordes."""
    print(f"\n--- {titulo} ---")
    print(tabulate(tabla, headers=encabezados, tablefmt="rounded_outline",
                   showindex=False))


def pedir_temporada() -> int | None:
    """Pide un año al usuario y lo valida.

    Returns:
        El año elegido, o None si el valor no es válido.
    """
    texto = input("Ingrese la temporada (ej.: 2024): ").strip()
    try:
        temporada = int(texto)
        api.validar_temporada(temporada)
    except ValueError as error:
        mensaje = error if texto.isdigit() else "Debe ingresar un año."
        print(f"[Error] {mensaje}")
        logging.warning(f"Temporada inválida ingresada: {texto!r}")
        return None
    return temporada


def cargar_resultados(temporada: int):
    """Descarga y procesa los resultados de carrera de la temporada."""
    return procesamiento.tabla_resultados(api.obtener_resultados(temporada))


def ver_campeonato_pilotos(temporada: int) -> None:
    """Descarga y muestra la clasificación de pilotos."""
    datos = api.obtener_campeonato_pilotos(temporada)
    tabla = procesamiento.tabla_campeonato_pilotos(datos)
    if tabla.empty:
        print("[Aviso] La temporada todavía no tiene carreras.")
        return
    mostrar_tabla(tabla, f"Campeonato de pilotos {temporada}")


def ver_campeonato_constructores(temporada: int) -> None:
    """Descarga y muestra la clasificación de constructores."""
    datos = api.obtener_campeonato_constructores(temporada)
    tabla = procesamiento.tabla_campeonato_constructores(datos)
    if tabla.empty:
        if temporada < INICIO_CAMPEONATO_CONSTRUCTORES:
            print("[Aviso] El campeonato de constructores empezó en 1958.")
        else:
            print("[Aviso] La temporada todavía no tiene carreras.")
        return
    mostrar_tabla(tabla, f"Campeonato de constructores {temporada}")


def ver_resultados_carrera(temporada: int) -> None:
    """Lista las carreras de la temporada y muestra la que elija el usuario."""
    resultados = cargar_resultados(temporada)
    if resultados.empty:
        print("[Aviso] La temporada todavía no tiene resultados.")
        return

    carreras = resultados[["ronda", "carrera"]].drop_duplicates()
    mostrar_tabla(carreras, f"Carreras {temporada}")

    texto = input("Ingrese el número de ronda: ").strip()
    if not texto.isdigit() or int(texto) not in carreras["ronda"].values:
        print("[Error] Ronda inexistente.")
        return

    carrera = resultados[resultados["ronda"] == int(texto)]
    columnas = ["llegada", "piloto", "equipo", "largada", "puntos", "estado"]
    mostrar_tabla(carrera[columnas], carrera["carrera"].iloc[0])


def ver_evolucion_puntos(temporada: int) -> None:
    """Muestra los puntos acumulados por ronda de los primeros pilotos."""
    resultados = cargar_resultados(temporada)
    if resultados.empty:
        print("[Aviso] La temporada todavía no tiene resultados.")
        return

    sprints = procesamiento.tabla_sprints(api.obtener_sprints(temporada))
    acumulados = analisis.puntos_acumulados(resultados, sprints)

    # Se muestran códigos (VER, NOR...) para que la tabla entre en pantalla.
    codigos = dict(zip(resultados["piloto"], resultados["codigo"]))
    primeros = acumulados.iloc[:, :PILOTOS_EN_EVOLUCION].rename(
        columns=codigos
    )
    mostrar_tabla(primeros.reset_index(), f"Puntos acumulados {temporada}")

    ronda = analisis.ronda_liderazgo_definitivo(acumulados)
    print(f"{acumulados.columns[0]} lideró sin interrupción desde la "
          f"ronda {ronda}.")
    if temporada <= analisis.ULTIMA_TEMPORADA_CON_DESCARTES:
        print("[Aviso] Hasta 1990 no se sumaban todos los resultados: "
              "los totales pueden superar los oficiales.")


def ver_duelos(temporada: int) -> None:
    """Muestra quién terminó delante en cada par de compañeros."""
    resultados = cargar_resultados(temporada)
    if resultados.empty:
        print("[Aviso] La temporada todavía no tiene resultados.")
        return
    duelos = analisis.duelos_companeros(resultados)
    mostrar_tabla(duelos, f"Duelos entre compañeros {temporada} "
                          "(carreras que ambos terminaron)")


def ver_posiciones_ganadas(temporada: int) -> None:
    """Muestra los pilotos que más posiciones ganaron en carrera."""
    resultados = cargar_resultados(temporada)
    if resultados.empty:
        print("[Aviso] La temporada todavía no tiene resultados.")
        return
    tabla = analisis.posiciones_ganadas(resultados)
    mostrar_tabla(tabla.head(PILOTOS_EN_RANKING),
                  f"Posiciones ganadas {temporada} (largada - llegada)")


def ver_estadisticas_piloto(temporada: int) -> None:
    """Pide un piloto de la lista y muestra su resumen estadístico."""
    resultados = cargar_resultados(temporada)
    if resultados.empty:
        print("[Aviso] La temporada todavía no tiene resultados.")
        return

    pilotos = resultados.drop_duplicates("piloto")[["piloto", "equipo"]]
    pilotos.insert(0, "numero", range(1, len(pilotos) + 1))
    mostrar_tabla(pilotos, f"Pilotos {temporada}")

    texto = input("Ingrese el número del piloto: ").strip()
    if not texto.isdigit() or not 1 <= int(texto) <= len(pilotos):
        print("[Error] Número de piloto inexistente.")
        return

    piloto = pilotos["piloto"].iloc[int(texto) - 1]
    resumen = analisis.estadisticas_piloto(resultados, piloto)
    mostrar_tabla(list(resumen.items()), f"{piloto} en {temporada}",
                  encabezados=["Medida", "Valor"])


def analizar_temporada(temporada: int, resultados) -> dict:
    """Calcula las métricas que usan los gráficos y el reporte."""
    sprints = procesamiento.tabla_sprints(api.obtener_sprints(temporada))
    return {
        "acumulados": analisis.puntos_acumulados(resultados, sprints),
        "duelos": analisis.duelos_companeros(resultados),
        "posiciones": analisis.posiciones_ganadas(resultados),
        "correlacion": analisis.correlacion_largada_llegada(resultados),
    }


def guardar_graficos(temporada: int, resultados, analizado: dict) -> dict:
    """Crea los tres gráficos, los guarda como PNG y devuelve sus rutas."""
    figuras = {
        "evolucion": graficos.grafico_evolucion_puntos(
            analizado["acumulados"], temporada),
        "duelos": graficos.grafico_duelos(analizado["duelos"], temporada),
        "largada_llegada": graficos.grafico_largada_llegada(
            resultados, temporada, analizado["correlacion"],
            destacado=analizado["acumulados"].columns[0]),
    }
    rutas = {}
    for nombre, figura in figuras.items():
        rutas[nombre] = graficos.guardar_grafico(
            figura, f"{temporada}_{nombre}.png")
        logging.info(f"Gráfico guardado: {rutas[nombre]}")
    return rutas


def ver_graficos(temporada: int) -> None:
    """Genera los gráficos de la temporada y muestra dónde quedaron."""
    resultados = cargar_resultados(temporada)
    if resultados.empty:
        print("[Aviso] La temporada todavía no tiene resultados.")
        return
    analizado = analizar_temporada(temporada, resultados)
    rutas = guardar_graficos(temporada, resultados, analizado)
    print("\n[Éxito] Gráficos guardados:")
    for ruta in rutas.values():
        print(f"  - {ruta}")
    print(analisis.interpretar_correlacion(analizado["correlacion"]))


def ver_reporte(temporada: int) -> None:
    """Genera el reporte Markdown completo de la temporada."""
    resultados = cargar_resultados(temporada)
    pilotos = procesamiento.tabla_campeonato_pilotos(
        api.obtener_campeonato_pilotos(temporada))
    if resultados.empty or pilotos.empty:
        print("[Aviso] La temporada todavía no tiene resultados.")
        return

    analizado = analizar_temporada(temporada, resultados)
    datos = {
        "pilotos": pilotos,
        "constructores": procesamiento.tabla_campeonato_constructores(
            api.obtener_campeonato_constructores(temporada)),
        "duelos": analizado["duelos"],
        "posiciones": analizado["posiciones"],
        "conclusiones": analisis.conclusiones_temporada(
            temporada, pilotos, analizado),
        "graficos": guardar_graficos(temporada, resultados, analizado),
    }
    ruta = reportes.guardar_reporte(
        reportes.armar_reporte(temporada, datos), temporada)
    logging.info(f"Reporte guardado: {ruta}")
    print(f"\n[Éxito] Reporte guardado en {ruta}")


ACCIONES = {
    "2": ver_campeonato_pilotos,
    "3": ver_campeonato_constructores,
    "4": ver_resultados_carrera,
    "5": ver_evolucion_puntos,
    "6": ver_duelos,
    "7": ver_posiciones_ganadas,
    "8": ver_estadisticas_piloto,
    "9": ver_graficos,
    "10": ver_reporte,
}


def ejecutar_opcion(opcion: str, temporada: int) -> None:
    """Ejecuta una opción de consulta, manejando los errores previsibles.

    Los errores de la API y los de archivos (por ejemplo, un PNG abierto
    en otro programa que no se puede reemplazar) muestran un mensaje y
    el programa vuelve al menú.
    """
    try:
        ACCIONES[opcion](temporada)
    except api.ErrorAPI as error:
        print(f"[Error] {error}")
    except OSError as error:
        logging.error(f"Error de archivo: {error}")
        print(f"[Error] No se pudo leer o guardar un archivo: {error}")


def main() -> None:
    """Repite el menú hasta que el usuario elige salir."""
    temporada = None
    logging.info("Programa iniciado.")

    while True:
        mostrar_menu(temporada)
        opcion = input("Seleccione una opción: ").strip()

        if opcion == "0":
            print("¡Hasta la próxima!")
            logging.info("Programa finalizado por el usuario.")
            break
        if opcion == "1":
            nueva_temporada = pedir_temporada()
            if nueva_temporada is not None:
                temporada = nueva_temporada
        elif opcion in ACCIONES:
            if temporada is None:
                print("[Error] Primero elija una temporada (opción 1).")
                continue
            ejecutar_opcion(opcion, temporada)
        else:
            print("[Error] Opción no válida.")
            logging.warning(f"Opción de menú inválida: {opcion!r}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nPrograma interrumpido. ¡Hasta la próxima!")
