"""Analizador de Temporadas de F1: programa principal por consola.

Muestra el menú, pide los datos al usuario y delega el trabajo en los
módulos del paquete f1. No contiene lógica de datos propia.
"""

import logging

from tabulate import tabulate

from f1 import api, procesamiento

logging.basicConfig(
    filename="analizador_f1.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    encoding="utf-8",
)

INICIO_CAMPEONATO_CONSTRUCTORES = 1958

OPCIONES_MENU = {
    "1": "Elegir temporada",
    "2": "Campeonato de pilotos",
    "3": "Campeonato de constructores",
    "4": "Resultados de una carrera",
    "0": "Salir",
}


def mostrar_menu(temporada: int | None) -> None:
    """Muestra las opciones y la temporada elegida, si hay una."""
    elegida = temporada if temporada else "ninguna"
    print("\n========== ANALIZADOR DE TEMPORADAS DE F1 ==========")
    print(f"Temporada elegida: {elegida}")
    for numero, descripcion in OPCIONES_MENU.items():
        print(f"  {numero}. {descripcion}")


def mostrar_tabla(tabla, titulo: str) -> None:
    """Imprime un DataFrame como tabla con bordes."""
    print(f"\n--- {titulo} ---")
    print(tabulate(tabla, headers="keys", tablefmt="rounded_outline",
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
    resultados = procesamiento.tabla_resultados(
        api.obtener_resultados(temporada)
    )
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


def ejecutar_opcion(opcion: str, temporada: int) -> None:
    """Ejecuta una opción de consulta, manejando los errores de la API."""
    acciones = {
        "2": ver_campeonato_pilotos,
        "3": ver_campeonato_constructores,
        "4": ver_resultados_carrera,
    }
    try:
        acciones[opcion](temporada)
    except api.ErrorAPI as error:
        print(f"[Error] {error}")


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
        elif opcion in ("2", "3", "4"):
            if temporada is None:
                print("[Error] Primero elija una temporada (opción 1).")
                continue
            ejecutar_opcion(opcion, temporada)
        else:
            print("[Error] Opción no válida.")
            logging.warning(f"Opción de menú inválida: {opcion!r}")


if __name__ == "__main__":
    main()
