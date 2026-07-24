"""
server_clima.py
Demo 1 — MCP del clima (calentamiento)

Objetivo pedagógico: mostrar la anatomía mínima de un servidor MCP:
  1. Un tool expuesto con @mcp.tool()
  2. Validación de entrada (el LLM puede mandar cualquier cosa)
  3. Una llamada real a una API externa
  4. Manejo de error explícito -> "no sé" en vez de inventar

Uso:
    pip install mcp httpx
    python server_clima.py
"""

from mcp.server.fastmcp import FastMCP
import httpx

mcp = FastMCP("clima-colombia")

CODIGOS_CLIMA = {
    0: "despejado", 1: "mayormente despejado", 2: "parcialmente nublado",
    3: "nublado", 45: "niebla", 48: "niebla con escarcha",
    51: "llovizna ligera", 61: "lluvia ligera", 63: "lluvia moderada",
    65: "lluvia fuerte", 80: "chubascos", 95: "tormenta eléctrica",
}


def descripcion_clima(codigo: int) -> str:
    return CODIGOS_CLIMA.get(codigo, "condición desconocida")


@mcp.tool()
async def consultar_clima(ciudad: str, dias: int = 3) -> str:
    """Consulta el pronóstico del clima para una ciudad de Colombia.

    Args:
        ciudad: Nombre de la ciudad (ej. "Tuluá", "Cali", "Bogotá").
        dias: Número de días a consultar (entre 1 y 16).
    """
    # 1. Validación -> el LLM manda lo que quiera, nosotros protegemos la tool
    if not (1 <= dias <= 16):
        return "Error: el número de días debe estar entre 1 y 16."

    async with httpx.AsyncClient() as client:
        # 2. Geocoding: convertir nombre de ciudad -> lat/lon
        geo = await client.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": ciudad, "count": 1, "language": "es"},
        )
        geo.raise_for_status()
        resultados = geo.json().get("results")

        # 3. Manejo de error explícito -> honestidad en vez de alucinación
        if not resultados:
            return f"No encontré la ciudad '{ciudad}'. Verifica el nombre."

        lugar = resultados[0]
        lat, lon = lugar["latitude"], lugar["longitude"]

        # 4. Llamada real a la API del clima
        clima = await client.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,weathercode",
                "timezone": "America/Bogota",
                "forecast_days": dias,
            },
        )
        clima.raise_for_status()
        datos = clima.json()["daily"]

    lineas = [f"Pronóstico para {lugar['name']} ({dias} día(s)):"]
    for i, fecha in enumerate(datos["time"]):
        cond = descripcion_clima(datos["weathercode"][i])
        lineas.append(
            f"- {fecha}: {cond}, "
            f"max {datos['temperature_2m_max'][i]}°C / min {datos['temperature_2m_min'][i]}°C, "
            f"lluvia {datos['precipitation_sum'][i]}mm"
        )

    return "\n".join(lineas)


if __name__ == "__main__":
    mcp.run()
