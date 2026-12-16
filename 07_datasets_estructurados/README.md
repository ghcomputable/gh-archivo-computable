---
license: cc-by-4.0
language:
- es
- de
- en
task_categories:
- tabular-classification
- graph-ml
- question-answering
tags:
- germanische-heilkunde
- knowledge-graph
- sssom
- linkml
- json-ld
pretty_name: Germanische Heilkunde (GH) Computable Corpus Datasets
configs:
- config_name: sbs_matrix
  data_files:
  - split: train
    path: sbs_matrix.parquet
- config_name: constellation_edges
  data_files:
  - split: train
    path: constellation_edges.parquet
- config_name: clinical_cases
  data_files:
  - split: train
    path: clinical_cases.parquet
---

# Germanische Heilkunde (GH) — Datasets Computables Auditados

Dataset estructural, ontológico y de casuística verificada de la **Germanische Heilkunde (GH)** (en adelante, **GH**), derivado del corpus de estudio del Dr. med. Mag. theol. Ryke Geerd Hamer con trazabilidad criptográfica `SHA-256` hacia [02_corpus_hamer_reestructurado](../02_corpus_hamer_reestructurado).

## Reglas Epistemológicas y Alcance Legal
- **Ortodoxia estricta (`AGENTS.md`):** Cero interpolación de Biodescodificación, Bioneuroemoción, psicología convencional o hipótesis causales alopáticas ("metástasis", microbios patógenos autónomos).
- **Uso documental / no clínico:** Toda aplicación sobre un caso real exige el test de lateralidad por aplauso (Hipótesis A diestro / B zurdo), estado hormonal, cronología DHS/CL, El Síndrome (TCR) y constelaciones bilaterales.
- **Separación de derechos (`../LICENSE`):**
  - La licencia **CC BY 4.0** cubre únicamente la estructura, esquemas y anotaciones analíticas de `07_datasets_estructurados/` y `08_publicacion_agentes/` (y licencia **MIT** para `scripts_computabilidad/` + `mcp_server_gh.py`).
  - Los libros íntegros (`01_`, `02_`, `06_`), `00_INDICE_GENERAL_HAMER.md`, `04_proyectos_ludicos/` y `05_juego_oca_trivial_5lb/` quedan **fuera** de esta licencia abierta.
  - Las 20 `cita_breve` verbatim (~985 palabras en `clinical_cases.jsonl`) se citan únicamente como trazabilidad documental y **conservan el copyright del original (Amici di Dirk)**.

## Artefactos incluidos (`07_datasets_estructurados/`)
| Artefacto | Contenido | Verificación |
|---|---|---|
| `sbs_matrix.json` / `.parquet` / `.jsonld` | 52 SBS en 5 categorías (incl. `Mesodermo (Mittelhirn / Musculatura lisa)`) | Schema v1.2 + `provenance_terminologica` (sin frontmatter) + `procedencia_facetas` |
| `constellation_edges.json` / `.parquet` | 12 aristas bihemisféricas + fuentes de `Waage`, `Consecutio`, `Rösselsprung`, `Hängende Heilung` | Paridad Parquet + `estado_literalidad_corpus` (nota: en MCP `CONST_01/02` y `07/08` declaran explícitamente `alcance_cita` compartida) |
| `clinical_cases.jsonl` / `.parquet` | 20 casos graduados (`6` triple completa, `11` parciales, `3` históricos) | 20/20 citas + `bifurcacion_obligatoria_gh` + carga `datasets.load_dataset` |
| `ontology_bridge.jsonld` / `gh_ontology_mappings.sssom.tsv` | Anatomía (FMA/MeSH), taxonomía (`NCBITaxon:4751` Fungi, `1773`, `2`) y 7 descriptores MeSH de fases (`relatedMatch`, `gh:epistemicScope=GH-only`) | Cero causalidad alopática; SNOMED CT `pending_lookup` |
| `gh_terminology_skos.jsonld` | Vocabulario canónico trilingüe (`DE`/`EN`/`ES`) con URIs `gh:*` (`HH`/`FH`, `DHS`, `SBS`, `TCR`, etc.) | 17 conceptos nucleares + 52 SBS + 12 constelaciones (`DE`/`EN`/`ES`) |
| `tabla_cientifica_coverage.json` | Índice `02_SBS_00` (`45/45`) + auditoría de completitud de campos (`52 × 5 = 260`) y `ancla_literal_por_eje` | Separa completitud de campos de anclaje literal |
| `croissant_gh_metadata.json` | Descriptor MLCommons Croissant JSON-LD (`conformsTo`, `inLanguage: [es, de, en]`) | Hashes SHA-256 sincronizados |

## Trazabilidad Criptográfica (`../08_publicacion_agentes/ipld_manifest_dag.json`)
- **`claimRoot`**: raíz SHA-256 de los 210 hashes literales en `MANIFEST_REESTRUCTURADO.json`.
- **`corpusRoot_actual`**: raíz SHA-256 sobre las 210 fuentes `.md` actuales de `02_` (`00_INDICE_GENERAL_HAMER.md` aparte vía `indice_general_sha256`).
- **`derivativesRoot`**: raíz SHA-256 de los artefactos derivados (`06_+07_+08_`, más `LICENSE`, `README.md` y `scripts_computabilidad/`).

## Limitaciones / Roadmap P1–P2
- `gh_terminology_skos.jsonld` es vocabulario canónico plano (las relaciones jerárquicas `broader/narrower` y URIs resolubles vía `w3id`/Pages quedan en roadmap).
- Los 210 textos completos de `06_` son limpieza DE/ES y no incluyen traducción automática párrafo a párrafo al inglés.
- Empaquetado IPFS real (`dag-cbor`/CAR/CIDv1) pendiente de publicación por el titular.
