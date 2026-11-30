"""Analizador de Temporadas de F1: programa principal por consola.

Muestra el menú, pide los datos al usuario y delega el trabajo en los
módulos del paquete f1. No contiene lógica de datos propia.
"""

import logging

from f1 import api

logging.basicConfig(
    filename="analizador_f1.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    encoding="utf-8",
)

OPCIONES_MENU = {
    "1": "Elegir temporada",
    "0": "Salir",
}


def mostrar_menu(temporada: int | None) -> None:
    """Muestra las opciones y la temporada elegida, si hay una."""
    elegida = temporada if temporada else "ninguna"
    print("\n========== ANALIZADOR DE TEMPORADAS DE F1 ==========")
    print(f"Temporada elegida: {elegida}")
    for numero, descripcion in OPCIONES_MENU.items():
        print(f"  {numero}. {descripcion}")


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
        else:
            print("[Error] Opción no válida.")
            logging.warning(f"Opción de menú inválida: {opcion!r}")


if __name__ == "__main__":
    main()
