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
- ryke-geerd-hamer
- 5-biological-laws
- nueva-medicina-germanica
- nmg
- sbs
- knowledge-graph
- sssom
- skos
- linkml
- json-ld
- croissant
- mcp
- multilingual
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

Dataset estructural, ontológico y de casuística verificada de la **Germanische Heilkunde (GH)** (en adelante, **GH**), derivado de la obra de estudio del Dr. med. Mag. theol. Ryke Geerd Hamer con trazabilidad criptográfica `SHA-256`.

## Enlaces oficiales del proyecto
- **Portal Web y guía de uso:** https://gh-archivo-computable.vercel.app/
- **Código, Esquemas y Servidor MCP (GitHub):** https://github.com/ghcomputable/gh-archivo-computable
- **Respaldo Descentralizado (IPFS · `CIDv1`):** https://gateway.pinata.cloud/ipfs/bafybeifcayimlomnnhpesseuahgd5jhiodg5dswanrcsy6qgpb323pe63q/

## Carga rápida en Python (`datasets`)
```python
from datasets import load_dataset

ds_sbs = load_dataset("ghcomputable/germanische-heilkunde-computable", "sbs_matrix", split="train")
ds_const = load_dataset("ghcomputable/germanische-heilkunde-computable", "constellation_edges", split="train")
ds_cases = load_dataset("ghcomputable/germanische-heilkunde-computable", "clinical_cases", split="train")
```

## Reglas Epistemológicas y Alcance Legal
- **Ortodoxia estricta (`AGENTS.md`):** Cero interpolación de Biodescodificación, Bioneuroemoción, psicología convencional o hipótesis causales alopáticas ("metástasis", microbios patógenos autónomos).
- **Uso documental / educativo (no clínico):** Toda aplicación sobre un caso humano real exige comprobar el test de lateralidad por aplauso (Hipótesis A diestro / B zurdo), estado hormonal, cronología DHS/CL, El Síndrome (TCR) y constelaciones bilaterales.
- **Separación de derechos ([`LICENSE`](./LICENSE)):**
  - La licencia **CC BY 4.0** cubre únicamente la estructura, esquemas y anotaciones analíticas publicadas en este dataset y en la capa de publicación para agentes (y licencia **MIT** para el código en GitHub: `scripts_computabilidad/` + `mcp_server_gh.py`).
  - Los libros íntegros y fuentes originales quedan **fuera** de esta licencia abierta y no se redistribuyen aquí.
  - Las 20 `cita_breve` verbatim (~985 palabras en `clinical_cases.jsonl`) se citan únicamente como trazabilidad documental y **conservan el copyright del original (Amici di Dirk)**.

## Artefactos incluidos
| Artefacto | Contenido | Verificación |
|---|---|---|
| `sbs_matrix.json` / `.parquet` / `.jsonld` | 52 SBS en 5 categorías (incl. `Mesodermo (Mittelhirn / Musculatura lisa)`) | Schema v1.2 + `provenance_terminologica` (sin frontmatter) + `procedencia_facetas` |
| `constellation_edges.json` / `.parquet` | 12 aristas bihemisféricas + fuentes de `Waage`, `Consecutio`, `Rösselsprung`, `Hängende Heilung` | Paridad Parquet + `estado_literalidad_corpus` (en MCP `CONST_01/02` y `07/08` declaran explícitamente `alcance_cita` compartida) |
| `clinical_cases.jsonl` / `.parquet` | 20 casos graduados (`6` triple completa, `11` parciales, `3` históricos) | 20/20 citas + `bifurcacion_obligatoria_gh` + carga `datasets.load_dataset` |
| `ontology_bridge.jsonld` / `gh_ontology_mappings.sssom.tsv` | Anatomía (FMA/MeSH), taxonomía (`NCBITaxon:4751` Fungi, `1773`, `2`) y 7 descriptores MeSH de fases (`relatedMatch`, `gh:epistemicScope=GH-only`) | Cero causalidad alopática; SNOMED CT `pending_lookup` |
| `gh_terminology_skos.jsonld` | Vocabulario canónico trilingüe (`DE`/`EN`/`ES`) con URIs `gh:*` (`HH`/`FH`, `DHS`, `SBS`, `TCR`, etc.) | 17 conceptos nucleares + 52 SBS + 12 constelaciones (`DE`/`EN`/`ES`) |
| `tabla_cientifica_coverage.json` | Índice `02_SBS_00` (`45/45`) + auditoría de completitud de campos (`52 × 5 = 260`) y `ancla_literal_por_eje` | Separa completitud de campos de anclaje literal |
| `croissant_gh_metadata.json` | Descriptor MLCommons Croissant JSON-LD (`conformsTo`, `inLanguage: [es, de, en]`) | Hashes SHA-256 sincronizados |

## Trazabilidad Criptográfica
Las raíces verificables (`claimRoot`, `corpusRoot_actual`, `derivativesRoot`) y sus manifiestos (`ipld_manifest_dag.json`, `ro-crate-metadata.json`, `MANIFEST_GLOBAL_COMPUTABILIDAD.json`) están publicados en [GitHub](https://github.com/ghcomputable/gh-archivo-computable/tree/main/08_publicacion_agentes).

## Cómo citar (BibTeX)
```bibtex
@dataset{ghcomputable_2026_gh,
  author       = {ghcomputable},
  title        = {Germanische Heilkunde (GH) Computable Corpus Datasets},
  year         = {2026},
  publisher    = {Hugging Face},
  version      = {1.0.0},
  url          = {https://huggingface.co/datasets/ghcomputable/germanische-heilkunde-computable}
}
```
