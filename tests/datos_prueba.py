"""Respuestas falsas de la API para probar sin conexión a internet.

Simulan la forma real de las respuestas de Jolpica-F1, con valores
elegidos para que el resultado correcto se pueda calcular a mano.
"""

PILOTOS = {
    "A": ("Ana", "Alfa", "Rojo"),
    "B": ("Beto", "Beta", "Rojo"),
    "C": ("Caro", "Gama", "Azul"),
    "D": ("Dani", "Delta", "Azul"),
}


def resultado(codigo: str, puesto: int, largada: int, puntos: int,
              clasificado: bool = True) -> dict:
    """Arma un resultado individual con el formato de la API."""
    nombre, apellido, equipo = PILOTOS[codigo]
    return {
        "position": str(puesto),
        "positionText": str(puesto) if clasificado else "R",
        "points": str(puntos),
        "grid": str(largada),
        "status": "Finished" if clasificado else "Retired",
        "Driver": {"givenName": nombre, "familyName": apellido,
                   "code": codigo * 3},
        "Constructor": {"name": equipo},
    }


def respuesta(carreras: dict, clave: str = "Results") -> dict:
    """Envuelve las carreras {ronda: [resultados]} como lo hace la API."""
    races = [
        {"round": str(ronda), "raceName": f"GP {ronda}", "date": "2024-01-01",
         clave: resultados}
        for ronda, resultados in carreras.items()
    ]
    return {"paginas": [{"total": "0", "RaceTable": {"Races": races}}]}


# Ronda 1: C gana, D abandona. Ronda 2: A gana largando 3.º, D largó
# desde boxes (largada 0). Ronda 3: A gana, B segundo.
CARRERAS = {
    1: [resultado("C", 1, 2, 25), resultado("A", 2, 1, 18),
        resultado("B", 3, 3, 15), resultado("D", 4, 4, 0, False)],
    2: [resultado("A", 1, 3, 25), resultado("C", 2, 1, 18),
        resultado("D", 3, 0, 15), resultado("B", 4, 2, 12)],
    3: [resultado("A", 1, 1, 25), resultado("B", 2, 2, 18),
        resultado("C", 3, 3, 15), resultado("D", 4, 4, 12)],
}
SPRINTS = {2: [resultado("C", 1, 1, 8), resultado("A", 2, 2, 7)]}
