# Germanische Heilkunde (GH) — Repositorio del Corpus Computable

Este espacio de trabajo preserva y estructura el corpus original de la **Germanische Heilkunde (GH)** del Dr. med. Mag. theol. Ryke Geerd Hamer bajo las reglas de ortodoxia de [AGENTS.md](file:///c:/Antigravity/GH/AGENTS.md).

## Mapa de carpetas (`01_` .. `08_`)
- `01_fuentes_originales_backup/` — Respaldo crudo inicial (`.txt` y `.json`). Inmutable.
- `02_corpus_hamer_reestructurado/` — Corpus maestro reestructurado (`211` `.md` + `MANIFEST_REESTRUCTURADO.json`). **Fuente de verdad inmutable** (paridad 1:1 con NotebookLM `379a2207`).
- *(Hueco `03_`)* — `03_casos_estudio/` fue eliminada explícitamente del proyecto.
- `04_proyectos_ludicos/` — Prototipos lúdicos familiares e imágenes.
- `05_juego_oca_trivial_5lb/` — Juego de la Oca / Trivial de las 5 Leyes Biológicas (`web/`).
- `06_corpus_limpio_multilingue/` — Limpieza determinista de libros (`143`) y fichas SBS (`27`) sin pérdida de terminología de GH.
- `07_datasets_estructurados/` — Datasets computables (`sbs_matrix`, `constellation_edges`, `clinical_cases.jsonl`, SSSOM, LinkML, JSON-LD, Parquet, DuckPGQ SQL, `croissant_gh_metadata.json`).
  - **Hojas embrionarias (`5` categorías):** además de las 4 hojas clásicas, incluye `Mesodermo (Mittelhirn / Musculatura lisa)` (`SBS_MESO_TRONCO_MIOMETRIO`, regido por Mesencéfalo/Tronco Cerebral en `02_SBS_18`).
  - **Procedencia:** `procedencia_facetas` en `sbs_matrix.json` indica que las facetas clínicas son canon curado contra la monografía; solo `provenance_terminologica` lleva ancla automática `archivo:línea` (siempre sobre el cuerpo literal, nunca frontmatter).
- `08_publicacion_agentes/` — Artefactos para agentes e integridad (`llms.txt`, `llms-full.txt`, `mcp_server_gh.py`, `ro-crate-metadata.json`, `ipld_manifest_dag.json`, `MANIFEST_GLOBAL_COMPUTABILIDAD.json`).
  - Fórmula verificable en `ipld_manifest_dag.json`: `derivativesRoot = sha256("\n".join(sorted(f"{relative_path}:{sha256}")))` sobre `06_+07_+08_` (excluyendo `ipld_manifest_dag.json`, `MANIFEST_GLOBAL_COMPUTABILIDAD.json`, `ro-crate-metadata.json` y `*.pyc`). `corpusRoot_actual` verifica las `210` fuentes `.md` actuales de `02_` (y `00_INDICE_GENERAL_HAMER.md` va anclado aparte en `indice_general_sha256`).
- `scripts_computabilidad/` — Scripts `00..09` + `run_all.py` que construyen `06_`, `07_` y `08_`.
- [LICENSE](file:///c:/Antigravity/GH/LICENSE) y [07_datasets_estructurados/README.md](file:///c:/Antigravity/GH/07_datasets_estructurados/README.md) — Licencia `CC-BY-4.0` y Dataset Card para Hugging Face (exclusivamente sobre los artefactos derivados `07_`/`08_`, excluyendo los textos originales con copyright).
- `cerebro/` — Memoria operativa (`ESTADO_ACTUAL.md`, `NOTEBOOK_CONFIG.json`, `computabilidad_gh/`).
- `_legacy/etl_inicial/` — Scripts `.py` históricos de la etapa `01_ → 02_` (archivados, no ejecutar).
- [00_INDICE_GENERAL_HAMER.md](file:///c:/Antigravity/GH/00_INDICE_GENERAL_HAMER.md) — Índice maestro del corpus `02_` (inmutable; nota: su enlace a `05_DOCTRINA_05_MICROBIOS_METASTASIS_Y_MARCADORES.md` remite a las partes `_P01.md` / `_P02.md`).
