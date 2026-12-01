# Analizador de Temporadas de F1

Programa de consola en Python que descarga datos reales de Fórmula 1 y
analiza una temporada completa: campeonatos, resultados por carrera y
(en desarrollo) evolución de puntos, duelos entre compañeros de equipo
y gráficos.

Trabajo Final de **Programación 1** – Ciencia de Datos (ISTEA), 2026.

## Funcionalidades

| Opción | Qué hace | Estado |
|---|---|---|
| Elegir temporada | Cualquier año desde 1950 hasta el actual | ✅ |
| Campeonato de pilotos | Posición, puntos, victorias y equipo de cada piloto | ✅ |
| Campeonato de constructores | Posición, puntos y victorias de cada equipo | ✅ |
| Resultados de una carrera | Llegada, largada, puntos y estado de cada piloto | ✅ |
| Evolución de puntos | Puntos acumulados carrera a carrera (gráfico) | 🔜 |
| Duelo de compañeros | Quién terminó delante más veces en cada equipo | 🔜 |
| Ganancia de posiciones | Diferencia entre largada y llegada | 🔜 |
| Reporte de temporada | Resumen exportado a archivo | 🔜 |

## Instalación

Requiere Python 3.10 o superior.

```bash
git clone https://github.com/LucianoMorales019/analizador-temporadas-f1.git
cd analizador-temporadas-f1

# Crear y activar el entorno virtual
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Linux / macOS

# Instalar dependencias
pip install -r requirements.txt
```

## Uso

```bash
python main.py
```

Primero se elige una temporada (opción 1) y después la consulta. La
primera consulta de una temporada descarga los datos de internet; las
siguientes los leen de la caché local y son instantáneas.

## Estructura del proyecto

```
analizador-temporadas-f1/
├── main.py              # Menú: pide datos y delega en el paquete f1
├── f1/                  # Paquete propio
│   ├── api.py           # Consultas a la API, paginación y caché
│   └── procesamiento.py # Respuestas JSON → tablas de pandas
├── data/cache/          # Respuestas guardadas (se generan solas)
├── graficos/            # Gráficos PNG generados
├── reportes/            # Reportes generados
└── requirements.txt
```

## Fuente de datos

[Jolpica-F1](https://github.com/jolpica/jolpica-f1): API abierta y
gratuita, sucesora de Ergast, con datos desde 1950. No requiere clave.
Se respetan sus [términos de uso](https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md):
User-Agent propio, pausa entre consultas y caché local.

## Decisiones técnicas

- **Caché en disco:** los datos de una temporada terminada no cambian,
  así que se descargan una sola vez. La temporada en curso se renueva
  cada 12 horas.
- **Una sola puerta a internet:** solo `f1/api.py` se conecta a la red,
  así que el resto del programa se puede probar sin conexión.
- **Errores controlados:** sin conexión, límite de consultas, temporada
  fuera de rango u opción inválida muestran un mensaje y vuelven al menú.

## Librerías externas

| Librería | Uso |
|---|---|
| requests | Consultas HTTP a la API |
| pandas | Tablas, filtros y cálculos |
| tabulate | Tablas legibles en la terminal |

## Autor

Luciano Morales
