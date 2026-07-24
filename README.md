# Taller MCP — Python Tuluá
De la teoría al ejemplo de juguete (clima) al ejemplo real (documentación empresarial).

## Contenido
- `guion_taller_mcp.md` — guion completo del taller, con timing y teoría mapeada a código.
- `server_clima.py` — Demo 1: servidor MCP que consulta el clima (Open-Meteo).
- `server_docs_empresa.py` — Demo 2: servidor MCP con RAG (TF-IDF + stemming en español) sobre documentación ficticia de empresa.
- `docs_empresa/` — corpus de 5 documentos ficticios (onboarding, vacaciones, incidentes, FAQ IT, remoto).
- `requirements.txt` — dependencias.

## Instalación (hacer ANTES del evento, no en vivo)

```bash
pip install -r requirements.txt --break-system-packages
```

Prueba rápida de que todo funciona:

```bash
python3 -c "import server_docs_empresa as s; print(s.buscar_documentacion('cuántos días de vacaciones tengo', 2))"
```

## Conectar ambos servidores a Claude Desktop

Agrega esto a tu `claude_desktop_config.json` (ajusta las rutas absolutas):

```json
{
  "mcpServers": {
    "clima-colombia": {
      "command": "python3",
      "args": ["/ruta/absoluta/a/server_clima.py"]
    },
    "docs-empresa": {
      "command": "python3",
      "args": ["/ruta/absoluta/a/server_docs_empresa.py"]
    }
  }
}
```

Reinicia Claude Desktop por completo después de guardar el archivo.

## Preguntas de demo

**Demo 1 — clima:**
```
¿Cómo va a estar el clima en Tuluá esta semana?
Compara el clima de Cali y Medellín para mañana.
¿Cómo está el clima en Narnia?
```

**Demo 2 — documentación de empresa (deben responderse bien):**
```
¿Cuántos días de vacaciones tengo al año?
Perdí mi laptop de la empresa, ¿qué hago?
¿Cuál es el proceso ante un incidente SEV1?
¿Cuántos días debo ir presencial a la oficina?
```

**Demo 2 — casos "no lo sé" (deben responder honestamente que no encontraron nada):**
```
¿Cuál es la política de mascotas en la oficina?
¿Cómo pido un préstamo hipotecario con la empresa?
```

## Nota de diseño: ¿por qué TF-IDF y no embeddings neuronales?

Se evaluó ChromaDB con su modelo de embeddings por defecto, pero requiere
descargar un modelo desde internet la primera vez que corre — un riesgo
real con wifi de auditorio en vivo. Se optó por TF-IDF con stemming en
español: entrena instantáneamente sobre el corpus propio, sin ninguna
dependencia de red. El umbral de similitud (`0.30`) fue validado
empíricamente contra 10 preguntas dentro de dominio (similitud 0.35–0.60)
y 7 preguntas fuera de dominio (similitud 0.0–0.23).

## Adaptar a tu propia empresa
Reemplaza los archivos de `docs_empresa/` por documentación real de tu
organización (markdown plano funciona mejor) y reinicia el servidor.
