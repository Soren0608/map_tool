"""
server_docs_empresa.py
Demo 2 -- MCP de documentacion empresarial (el ejemplo "de verdad")

Objetivo pedagogico: mismo esqueleto que server_clima.py, pero ahora
la "API externa" es el propio conocimiento interno de la empresa.
Repetimos exactamente la misma estructura para que la audiencia
reconozca el patron, no solo el ejemplo:

  1. Tool con @mcp.tool()               -> buscar_documentacion()
  2. Validacion de entrada               -> top_k razonable
  3. Llamada real a una "fuente de datos" -> busqueda TF-IDF sobre el corpus
  4. Manejo de error explicito           -> "no encontre eso" en vez de inventar

Nota de diseno importante para la charla:
Se evaluo usar embeddings neuronales (ChromaDB + modelo ONNX descargado
en caliente). Se descarto a proposito: depender de descargar un modelo
por internet justo en el momento de la demo es un riesgo real con wifi
de auditorio. TF-IDF + stemming en espanol da una busqueda "semantica
ligera" que entrena instantaneamente sobre tus propios documentos, sin
ninguna llamada de red. Es el trade-off correcto para un MVP interno o
una demo en vivo. En produccion real, esta misma interfaz de tool se
puede apuntar a embeddings (OpenAI, Voyage, sentence-transformers) sin
cambiar nada de lo que ve el LLM.

Uso:
    pip install mcp scikit-learn nltk
    python server_docs_empresa.py
"""

import re
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from nltk.stem.snowball import SnowballStemmer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

mcp = FastMCP("docs-empresa")

DOCS_DIR = Path(__file__).parent / "docs_empresa"

# Umbral de similitud: por debajo de esto, consideramos que el resultado
# NO es suficientemente relevante para responder.
# (similitud coseno: 1.0 = identico, 0.0 = nada que ver)
# Validado empiricamente: preguntas dentro del dominio dieron 0.35-0.60,
# preguntas fuera de dominio dieron 0.0-0.23. 0.3 separa limpio ambos grupos.
UMBRAL_SIMILITUD = 0.30

_stemmer = SnowballStemmer("spanish")

_STOPWORDS_RAW = [
    "de", "la", "el", "en", "y", "a", "los", "las", "del", "un", "una", "que",
    "es", "por", "para", "con", "se", "su", "al", "lo", "como", "mas", "o",
    "si", "tu", "este", "esta", "estos", "estas", "ya", "u", "e", "desde",
    "hasta", "sobre", "entre", "cual", "cuales", "cuanto", "cuantos",
    "cuanta", "cuantas", "tengo", "hago", "puedo", "debo", "necesito",
    "empresa", "tulutech", "politica",
]
_STOP_STEMMED = {_stemmer.stem(w) for w in _STOPWORDS_RAW}


def _analizador_stem(texto: str) -> list[str]:
    """Tokeniza, quita acentos vía regex simple y reduce cada palabra a su raíz
    (stem) en español, para que 'presencial' y 'presenciales' cuenten como la
    misma señal en la comparación. Sin esto, TF-IDF trata formas verbales o
    plurales distintos como palabras completamente distintas."""
    palabras = re.findall(r"[a-záéíóúñ]+", texto.lower())
    stems = [_stemmer.stem(w) for w in palabras]
    return [s for s in stems if s not in _STOP_STEMMED and len(s) > 2]


# --- Indexación al arrancar el servidor -------------------------------------
_fragmentos: list[str] = []
_fuentes: list[str] = []
_vectorizer: TfidfVectorizer | None = None
_matriz = None


def _cargar_documentos() -> None:
    """Parte cada archivo .md en fragmentos por sección (##) e indexa con TF-IDF."""
    global _vectorizer, _matriz

    for archivo in sorted(DOCS_DIR.glob("*.md")):
        contenido = archivo.read_text(encoding="utf-8")
        secciones = contenido.split("\n## ")
        for i, seccion in enumerate(secciones):
            texto = seccion if i == 0 else "## " + seccion
            texto = texto.strip()
            if len(texto) < 20:
                continue
            _fragmentos.append(texto)
            _fuentes.append(archivo.stem)

    if _fragmentos:
        _vectorizer = TfidfVectorizer(analyzer=_analizador_stem)
        _matriz = _vectorizer.fit_transform(_fragmentos)


_cargar_documentos()


@mcp.tool()
def listar_documentos() -> str:
    """Lista los documentos disponibles en la base de conocimiento interna."""
    archivos = sorted(p.stem for p in DOCS_DIR.glob("*.md"))
    if not archivos:
        return "No hay documentos indexados."
    return "Documentos disponibles:\n" + "\n".join(f"- {a}" for a in archivos)


@mcp.tool()
def buscar_documentacion(pregunta: str, top_k: int = 3) -> str:
    """Busca en la documentación interna de la empresa (RAG) para responder una pregunta.

    Args:
        pregunta: La pregunta o tema a buscar en la documentación.
        top_k: Cuántos fragmentos relevantes devolver (entre 1 y 5).
    """
    # 1. Validación -> igual que en server_clima.py
    if not (1 <= top_k <= 5):
        return "Error: top_k debe estar entre 1 y 5."

    if _vectorizer is None:
        return "No hay documentos indexados todavía."

    # 2. Búsqueda "semántica" real (la "llamada a la API" de este demo):
    #    vectorizamos la pregunta con el mismo vocabulario del corpus
    #    y medimos similitud coseno contra cada fragmento indexado.
    vector_pregunta = _vectorizer.transform([pregunta])
    similitudes = cosine_similarity(vector_pregunta, _matriz)[0]

    indices_ordenados = similitudes.argsort()[::-1][:top_k]
    mejor_similitud = similitudes[indices_ordenados[0]]

    # 3. Manejo de error explícito -> el corazón de la charla.
    # Si ni el fragmento más parecido supera el umbral, no inventamos nada.
    if mejor_similitud < UMBRAL_SIMILITUD:
        return (
            f"No encontré información sobre '{pregunta}' en la documentación "
            "disponible. Puede que no esté cubierto o que necesites reformular "
            "la pregunta."
        )

    # 4. Respuesta con fuente citada -> transparencia, no alucinación
    lineas = [f"Encontré {len(indices_ordenados)} fragmento(s) relevante(s):\n"]
    for idx in indices_ordenados:
        if similitudes[idx] < UMBRAL_SIMILITUD:
            continue
        lineas.append(f"[Fuente: {_fuentes[idx]}.md]\n{_fragmentos[idx]}\n")

    return "\n".join(lineas)


if __name__ == "__main__":
    mcp.run()
