#!/usr/bin/env python3
"""
Fase P1B + P2A — Exportación de mapeos ontológicos en formato estándar SSSOM
(`07_datasets_estructurados/gh_ontology_mappings.sssom.tsv`) y esquema maestro
LinkML (`07_datasets_estructurados/schemas/gh_schema.yaml`) con validación cruzada.
"""

from __future__ import annotations

import csv
import io
import json
import pathlib
from datetime import date
from typing import Any, Dict, List

import jsonschema
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "07_datasets_estructurados"
SCHEMA_DIR = DATA_DIR / "schemas"

FUNCTIONAL_CONSTELLATION_IDS = {
    "SBS_ENDO_CONST_TRONCO",
    "SBS_MESO_ANT_CONST_CEREBELO",
    "SBS_ECTO_CONST_TERRITORIAL",
    "SBS_ECTO_BULIMIA_CONST",
    "SBS_ECTO_ASMA_BRONQUIAL",
}


def build_sssom(bridge: Dict[str, Any]) -> str:
    today = date.today().isoformat()
    header_meta = {
        "mapping_set_id": "https://gh-corpus.local/mappings/gh_ontology_mappings.sssom.tsv",
        "mapping_set_title": "Puente Ontológico Auditado de la Germanische Heilkunde (GH)",
        "mapping_set_description": (
            "Mapeos exclusivamente anatómicos y taxonómicos (FMA, MeSH, NCBITaxon) desde sbs_matrix. "
            "Cero importación de hipótesis causales alopáticas; SNOMED CT queda explícitamente pending_lookup."
        ),
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "mapping_date": today,
        "curie_map": {
            "gh": "https://gh-corpus.local/vocab#",
            "FMA": "http://purl.obolibrary.org/obo/FMA_",
            "MESH": "http://id.nlm.nih.gov/mesh/",
            "NCBITaxon": "http://purl.obolibrary.org/obo/NCBITaxon_",
            "SNOMEDCT": "http://snomed.info/id/",
            "skos": "http://www.w3.org/2004/02/skos/core#",
            "semapv": "https://w3id.org/semapv/vocab/",
        },
    }

    yaml_header = "\n".join(f"# {line}" for line in yaml.safe_dump(header_meta, allow_unicode=True, sort_keys=False).splitlines())

    buf = io.StringIO()
    cols = [
        "subject_id",
        "subject_label",
        "predicate_id",
        "object_id",
        "object_label",
        "mapping_justification",
        "mapping_tool",
        "mapping_date",
        "confidence",
        "comment",
    ]
    writer = csv.DictWriter(buf, fieldnames=cols, delimiter="\t", lineterminator="\n")
    writer.writeheader()

    for node in bridge.get("@graph", []):
        sid = node["sbs_id"]
        subj_id = f"gh:{sid}"
        subj_lbl = node["organo_gh"]
        is_func = sid in FUNCTIONAL_CONSTELLATION_IDS
        m = node["mappings"]

        # FMA
        if m["fma"]["id"]:
            fma_curie = "FMA:" + str(m["fma"]["id"]).lower().replace("fma", "")
            fma_exact = bool(m["fma"].get("exact_label_match", False))
            if is_func:
                pred = "skos:relatedMatch"
                conf = 0.75
                cmt = "Región cerebral de estado funcional bilateral; no tejido único."
            elif fma_exact:
                pred = "skos:exactMatch"
                conf = 0.95
                cmt = "Entidad anatómica exacta (OLS4); causalidad exclusiva GH."
            else:
                pred = "skos:relatedMatch"
                conf = 0.65
                cmt = "Etiqueta FMA aproximada/no exacta en OLS4; degradado a relatedMatch; causalidad exclusiva GH."
            writer.writerow({
                "subject_id": subj_id,
                "subject_label": subj_lbl,
                "predicate_id": pred,
                "object_id": fma_curie,
                "object_label": m["fma"]["label"],
                "mapping_justification": "semapv:LexicalMatching",
                "mapping_tool": "EBI_OLS4_FMA_API",
                "mapping_date": today,
                "confidence": conf,
                "comment": cmt,
            })

        # MeSH
        if m["mesh"]["id"]:
            writer.writerow({
                "subject_id": subj_id,
                "subject_label": subj_lbl,
                "predicate_id": "skos:relatedMatch" if is_func else "skos:closeMatch",
                "object_id": f"MESH:{m['mesh']['id']}",
                "object_label": m["mesh"]["label"],
                "mapping_justification": "semapv:LexicalMatching",
                "mapping_tool": "NLM_MeSH_Exact_API_Antipathology",
                "mapping_date": today,
                "confidence": 0.75 if is_func else 0.90,
                "comment": "Descriptor anatómico filtrado (antipatología); causalidad exclusiva GH.",
            })

        # NCBITaxon (4ª Ley)
        tax = m["ncbi_taxonomy"]
        if tax["id"]:
            writer.writerow({
                "subject_id": subj_id,
                "subject_label": subj_lbl,
                "predicate_id": "skos:relatedMatch",
                "object_id": str(tax["id"]),
                "object_label": tax["label"],
                "mapping_justification": "semapv:UnspecifiedMatching",
                "mapping_tool": "EBI_OLS4_NCBITaxon_LayerTemplate",
                "mapping_date": today,
                "confidence": 0.65,
                "comment": "gh:epistemicScope=GH-only; microorganismo simbionte cooperante en pcl-Phase (4ª Ley GH).",
            })
        for ftax in m.get("ncbi_taxonomy_fungi", []):
            if ftax.get("id"):
                writer.writerow({
                    "subject_id": subj_id,
                    "subject_label": subj_lbl,
                    "predicate_id": "skos:relatedMatch",
                    "object_id": str(ftax["id"]),
                    "object_label": ftax["label"],
                    "mapping_justification": "semapv:UnspecifiedMatching",
                    "mapping_tool": "EBI_OLS4_NCBITaxon_FungiTemplate",
                    "mapping_date": today,
                    "confidence": 0.65,
                    "comment": "gh:epistemicScope=GH-only; hongos cooperantes en Endodermo (pcl-Phase, 4ª Ley GH).",
                })

        # SNOMED CT explícitamente pending_lookup por licencia UMLS
        writer.writerow({
            "subject_id": subj_id,
            "subject_label": subj_lbl,
            "predicate_id": "semapv:Unmapped",
            "object_id": "SNOMEDCT:pending_lookup",
            "object_label": "Pending licensed UMLS/SNOMED lookup",
            "mapping_justification": "semapv:UnspecifiedMatching",
            "mapping_tool": "ZeroTrust_NoLLMGuess",
            "mapping_date": today,
            "confidence": 0.0,
            "comment": "SNOMED CT no generado de memoria; requiere consulta con licencia UMLS activa.",
        })

    # Procesos fisiológicos y fases de GH -> MeSH (Capa 2, aislamiento explícito GH-only)
    for ph in bridge.get("procesos_fisiologicos_mesh", []):
        if ph.get("mesh_id"):
            writer.writerow({
                "subject_id": ph["@id"],
                "subject_label": ph["descripcion_gh"],
                "predicate_id": "skos:relatedMatch",
                "object_id": f"MESH:{ph['mesh_id']}",
                "object_label": ph["mesh_label"],
                "mapping_justification": "semapv:ManualMappingCuration",
                "mapping_tool": "NLM_MeSH_Phase_API",
                "mapping_date": today,
                "confidence": 0.65,
                "comment": ph["aislamiento_epistemologico"],
            })

    return yaml_header + "\n" + buf.getvalue()


def build_linkml_schema() -> Dict[str, Any]:
    """Esquema maestro LinkML compatible con JSON Schema v1.2 (flexibilizando grupo_de_lujo)."""
    return {
        "id": "https://gh-corpus.local/schema/gh_schema",
        "name": "germanische_heilkunde_computable_schema",
        "title": "Esquema Maestro LinkML — Germanische Heilkunde (GH)",
        "version": "1.2.0",
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "prefixes": {
            "gh": "https://gh-corpus.local/vocab#",
            "linkml": "https://w3id.org/linkml/",
            "skos": "http://www.w3.org/2004/02/skos/core#",
            "FMA": "http://purl.obolibrary.org/obo/FMA_",
            "MESH": "http://id.nlm.nih.gov/mesh/",
            "NCBITaxon": "http://purl.obolibrary.org/obo/NCBITaxon_",
        },
        "default_prefix": "gh",
        "imports": ["linkml:types"],
        "enums": {
            "HojaEmbrionariaEnum": {
                "permissible_values": {
                    "Endodermo": {"description": "Tronco Cerebral; proliferación en ca-Phase, caseificación Tbc en pcl."},
                    "Mesodermo Antiguo": {"description": "Cerebelo; protección adenoide en ca-Phase, cruce lateralidad."},
                    "Mesodermo Nuevo": {"description": "Sustancia Blanca; necrosis/osteólisis en ca-Phase, Grupo de Lujo en pcl-B."},
                    "Mesodermo (Mittelhirn / Musculatura lisa)": {"description": "Mesencéfalo (Tronco Cerebral); crecimiento muscular liso (p. ej. mioma) en ca-Phase, sin cruce lateral."},
                    "Ectodermo": {"description": "Corteza Cerebral; ulceración/alteración funcional en ca-Phase, hormonas/territorio."},
                }
            },
            "NivelCompletitudCasoEnum": {
                "permissible_values": {
                    "evidencia_triple_completa": {"description": "DHS + cronología + TAC/FH localizado + órgano/histología verificados."},
                    "caso_parcial": {"description": "Relato o resumen clínico con faltantes de cronología completa o TAC detallado."},
                    "referencia_historica": {"description": "Registro documental de verificaciones o anales históricos."},
                }
            },
        },
        "classes": {
            "SBSProgram": {
                "class_uri": "gh:SBSProgram",
                "description": "Programa Biológico Especial con Sentido (5 Leyes Biológicas GH).",
                "attributes": {
                    "sbs_id": {"identifier": True, "range": "string", "required": True},
                    "denominacion_paradigma": {"range": "string", "required": True, "equals_string": "Germanische Heilkunde (GH)"},
                    "hoja_embrionaria": {"range": "HojaEmbrionariaEnum", "required": True},
                    "centro_cerebral": {"range": "string", "required": True},
                    "grupo_de_lujo_opcional": {
                        "range": "string",
                        "required": False,
                        "description": "Flexibilizado para v1.2: obligatorio semánticamente solo en Mesodermo Nuevo.",
                    },
                    "sha256_literal": {"range": "string", "required": True, "pattern": "^[a-f0-9]{64}$"},
                },
            },
            "ConstellationEdge": {
                "class_uri": "gh:ConstellationEdge",
                "description": "Arista combinatoria de constelación cerebral bihemisférica.",
                "attributes": {
                    "constellation_id": {"identifier": True, "range": "string", "required": True},
                    "sbs_id_a": {"range": "SBSProgram", "required": True},
                    "sbs_id_b": {"range": "SBSProgram", "required": True},
                    "sentido_biologico_ubersinn": {"range": "string", "required": True},
                },
            },
            "ClinicalCase": {
                "class_uri": "gh:ClinicalCase",
                "description": "Caso clínico o referencia histórica anonimizada y graduada.",
                "attributes": {
                    "case_id": {"identifier": True, "range": "string", "required": True},
                    "nivel_completitud": {"range": "NivelCompletitudCasoEnum", "required": True},
                    "anonimizado": {"range": "boolean", "required": True},
                },
            },
        },
    }


def main() -> None:
    bridge = json.loads((DATA_DIR / "ontology_bridge.jsonld").read_text(encoding="utf-8"))
    sssom_tsv = build_sssom(bridge)
    sssom_path = DATA_DIR / "gh_ontology_mappings.sssom.tsv"
    sssom_path.write_text(sssom_tsv, encoding="utf-8")

    # Contar filas exactas SSSOM excluyendo comentarios YAML
    data_lines = [l for l in sssom_tsv.splitlines() if l and not l.startswith("#")]
    row_count = len(data_lines) - 1  # sin cabecera

    # Generar esquema maestro LinkML YAML y flexibilizar grupo_de_lujo en sbs_matrix.schema.json (v1.2)
    linkml_doc = build_linkml_schema()
    linkml_path = SCHEMA_DIR / "gh_schema.yaml"
    linkml_path.write_text(yaml.safe_dump(linkml_doc, allow_unicode=True, sort_keys=False), encoding="utf-8")

    sbs_schema_path = SCHEMA_DIR / "sbs_matrix.schema.json"
    sbs_schema = json.loads(sbs_schema_path.read_text(encoding="utf-8"))
    pcl_b_props = sbs_schema["properties"]["curva_bifasica"]["properties"]["fase_pcl_b_vagotonia"]
    pcl_b_props["required"] = ["manifestacion_organica"]
    pcl_b_props["properties"]["grupo_de_lujo"] = {"type": ["string", "null"]}
    sbs_schema_path.write_text(json.dumps(sbs_schema, ensure_ascii=False, indent=2), encoding="utf-8")
    jsonschema.Draft202012Validator.check_schema(sbs_schema)

    print(
        f"SSSOM_AND_LINKML_OK: sssom_rows={row_count} ({sssom_path.stat().st_size}B) | "
        f"linkml={linkml_path.stat().st_size}B | sbs_schema_v1.2_valid=True"
    )


if __name__ == "__main__":
    main()
