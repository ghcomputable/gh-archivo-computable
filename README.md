# Germanische Heilkunde (GH) — Archivo Computable y Verificable

[![Portal Web](https://img.shields.io/badge/Portal_Web-Vercel-13293d?style=flat-square)](https://gh-archivo-computable.vercel.app/)
[![Hugging Face Datasets](https://img.shields.io/badge/Hugging_Face-Datasets-ffd21e?style=flat-square)](https://huggingface.co/datasets/ghcomputable/germanische-heilkunde-computable)
[![Licencia Datos](https://img.shields.io/badge/Datos-CC_BY_4.0-186340?style=flat-square)](./LICENSE)
[![Licencia Código](https://img.shields.io/badge/Código-MIT-1b4d89?style=flat-square)](./LICENSE)

Base de datos abierta, estructurada, multilingüe (`de`/`en`/`es`) y determinista sobre las **5 Leyes Biológicas de la Naturaleza** descubiertas por el Dr. med. Mag. theol. Ryke Geerd Hamer (**Germanische Heilkunde (GH)**; en adelante, **GH**), bajo las reglas estrictas de ortodoxia de [AGENTS.md](./AGENTS.md).

## Puntos de acceso públicos oficiales
- **Portal Web explicativo y guía práctica:** https://gh-archivo-computable.vercel.app/
- **Datasets Parquet / Croissant (Hugging Face):** https://huggingface.co/datasets/ghcomputable/germanische-heilkunde-computable
- **Archivo para agentes web (`llms.txt`):** https://gh-archivo-computable.vercel.app/llms.txt
- **Respaldo descentralizado resistente a caídas o censura (IPFS · `CIDv1`):** https://gateway.pinata.cloud/ipfs/bafybeifcayimlomnnhpesseuahgd5jhiodg5dswanrcsy6qgpb323pe63q/

---

## Cómo usar este repositorio (Python y Agentes MCP)

### 1. Cargar los datasets directamente desde Hugging Face
```python
from datasets import load_dataset

ds_sbs = load_dataset("ghcomputable/germanische-heilkunde-computable", "sbs_matrix", split="train")
ds_const = load_dataset("ghcomputable/germanische-heilkunde-computable", "constellation_edges", split="train")
ds_cases = load_dataset("ghcomputable/germanische-heilkunde-computable", "clinical_cases", split="train")
```

### 2. Conectar el servidor MCP a Antigravity, OpenCode, VS Code, Cursor, Claude Code o Hermes
```bash
git clone https://github.com/ghcomputable/gh-archivo-computable.git
cd gh-archivo-computable
pip install mcp
```

Añade el servidor determinista de solo lectura en la configuración `mcpServers` de tu agente:
```json
{
  "mcpServers": {
    "gh-corpus-server": {
      "command": "python",
      "args": [
        "/ruta/a/gh-archivo-computable/08_publicacion_agentes/mcp_server_gh.py"
      ]
    }
  }
}
```
Herramientas disponibles en `mcp_server_gh.py`: `consultar_sbs`, `listar_por_hoja_embrionaria`, `consultar_puente_ontologico`, `consultar_casos_clinicos`, `consultar_constelaciones` y `obtener_cita_literal`.

---

## Qué incluye este repositorio público (y qué queda excluido)
- **`07_datasets_estructurados/` (`CC BY 4.0`):**
  - `sbs_matrix.parquet` / `.json` / `.jsonld` (`52` Programas Biológicos Especiales en `5` categorías embriológico-cerebrales, incluida `Mesodermo (Mittelhirn / Musculatura lisa)` en miometrio).
  - `constellation_edges.parquet` / `.json` (`12` aristas de constelaciones cerebrales bihemisféricas).
  - `clinical_cases.parquet` / `.jsonl` (`20` casos clínicos anónimos graduados con bifurcación obligatoria Hipótesis A diestro / Hipótesis B zurdo).
  - `gh_ontology_mappings.sssom.tsv` (`197` mapeos anatómicos/taxonómicos/fisiológicos con `gh:epistemicScope="GH-only"`), `gh_terminology_skos.jsonld` (vocabulario SKOS trilingüe `de`/`en`/`es`), esquemas LinkML / JSON Schema, `sql/duckpgq_constellations.sql` y `croissant_gh_metadata.json`.
- **`08_publicacion_agentes/` (`CC BY 4.0` / `MIT`):** `llms.txt`, `llms-full.txt`, `mcp_server_gh.py`, `ro-crate-metadata.json`, `ipld_manifest_dag.json` y `MANIFEST_GLOBAL_COMPUTABILIDAD.json`.
- **`scripts_computabilidad/` (`MIT`):** scripts `00..09` + orquestador `run_all.py` con batería de verificación E2E.
- **`docs/`:** web estática pública publicada en Vercel (`index.html`, `llms.txt`, `robots.txt`, `sitemap.xml` y recursos gráficos).
- **Exclusiones obligatorias por copyright:** los textos completos originales de las obras del Dr. Hamer conservan sus derechos de autor (*Amici di Dirk*) y **no** se incluyen en este repositorio abierto. Las 20 `cita_breve` de `clinical_cases` se incluyen únicamente como trazabilidad documental breve.

## Advertencia ética y uso responsable
Este repositorio es una herramienta **exclusivamente de estudio, investigación documental y desarrollo técnico responsable**. No sustituye la lectura directa de la obra original del Dr. Hamer ni el acompañamiento humano competente. Toda interpretación de un caso humano exige verificar lateralidad biológica por aplauso, estado hormonal, cronología DHS/CL, El Síndrome (TCR) y posibles constelaciones cerebrales.
