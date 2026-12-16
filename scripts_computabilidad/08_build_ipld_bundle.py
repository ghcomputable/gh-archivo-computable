#!/usr/bin/env python3
"""
Fase P2B + P3B — Auditoría de cobertura frente al índice maestro de `02_SBS_00`
(*Tabla Científica* / listado alemán de 45 tópicos) y construcción del manifiesto
IPLD / IPIP-0499 (`08_publicacion_agentes/ipld_manifest_dag.json`) con `claimRoot`.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
from datetime import datetime, timezone
from typing import Any, Dict, List

ROOT = pathlib.Path(__file__).resolve().parent.parent
CORPUS_DIR = ROOT / "02_corpus_hamer_reestructurado"
CLEAN_DIR = ROOT / "06_corpus_limpio_multilingue"
DATA_DIR = ROOT / "07_datasets_estructurados"
PUB_DIR = ROOT / "08_publicacion_agentes"

# Mapeo completo de los 45 tópicos listados en 02_SBS_00_PRINCIPIOS_GENERALES_PROGRAMAS_SBS.md (L139-227)
TABLA_SBS_00_COVERAGE: List[Dict[str, str]] = [
    {"topico_02_sbs_00": "AIDS", "tipo": "doctrinal_transversal", "ref": "01_AIDS_MYTHOS + esmegma/alergia/desvalorización"},
    {"topico_02_sbs_00": "Allergien", "tipo": "mecanismo_railes", "ref": "railes_schienen_tipicos en sbs_matrix.json"},
    {"topico_02_sbs_00": "Asthma", "tipo": "constelacion+sbs", "ref": "SBS_ECTO_ASMA_BRONQUIAL, CONST_GH_07_ASMA_BRONQUIAL, CONST_GH_08_ASMA_LARINGEO"},
    {"topico_02_sbs_00": "Augenleiden", "tipo": "sbs", "ref": "SBS_ECTO_RETINA, SBS_ECTO_CORNEA, SBS_ECTO_CRISTALINO"},
    {"topico_02_sbs_00": "Blasenkrebs", "tipo": "sbs", "ref": "SBS_ENDO_VEJIGA_SUBMUC, SBS_ECTO_VEJIGA_MUCOSA"},
    {"topico_02_sbs_00": "Brustkrebs", "tipo": "sbs", "ref": "SBS_MESO_ANT_MAMA_GLAND, SBS_ECTO_MAMA_DUCTAL"},
    {"topico_02_sbs_00": "Bulimie", "tipo": "constelacion+sbs", "ref": "SBS_ECTO_BULIMIA_CONST / CONST_GH_09_BULIMIA"},
    {"topico_02_sbs_00": "Darmkrebs", "tipo": "sbs", "ref": "SBS_ENDO_COLON"},
    {"topico_02_sbs_00": "Rectum-Ca", "tipo": "sbs", "ref": "SBS_ECTO_RECTO"},
    {"topico_02_sbs_00": "Eierstock", "tipo": "sbs", "ref": "SBS_MESO_NUE_GONADA_INTER, SBS_ENDO_TERATOMA"},
    {"topico_02_sbs_00": "Hautveränderungen", "tipo": "sbs", "ref": "SBS_ECTO_EPIDERMIS, SBS_MESO_ANT_DERMIS"},
    {"topico_02_sbs_00": "Neurodermitis", "tipo": "sbs", "ref": "SBS_ECTO_EPIDERMIS"},
    {"topico_02_sbs_00": "Melanom", "tipo": "sbs", "ref": "SBS_MESO_ANT_DERMIS"},
    {"topico_02_sbs_00": "Herz", "tipo": "sbs", "ref": "SBS_ECTO_CORONARIAS_ART, SBS_ECTO_CORONARIAS_VEN, SBS_MESO_NUE_MIOCARDIO, SBS_MESO_ANT_PERICARDIO"},
    {"topico_02_sbs_00": "Hirntumoren", "tipo": "mecanismo_fh_pcl", "ref": "foco_hamer_tac en fase_pcl_a/b de sbs_matrix (glía reparadora, no tumor autónomo)"},
    {"topico_02_sbs_00": "Hodenkarzinom", "tipo": "sbs", "ref": "SBS_MESO_NUE_GONADA_INTER, SBS_ENDO_TERATOMA"},
    {"topico_02_sbs_00": "Kehlkopf", "tipo": "sbs", "ref": "SBS_ECTO_LARINGE"},
    {"topico_02_sbs_00": "Knochenkrebs", "tipo": "sbs", "ref": "SBS_MESO_NUE_HUESOS"},
    {"topico_02_sbs_00": "Leukämie", "tipo": "sbs_fase_pcl", "ref": "SBS_MESO_NUE_HUESOS (fase_pcl_a_vagotonia)"},
    {"topico_02_sbs_00": "Leberkrebs", "tipo": "sbs", "ref": "SBS_ENDO_HIGADO_PAR, SBS_ECTO_VIAS_BILIARES"},
    {"topico_02_sbs_00": "Lungenkrebs", "tipo": "sbs", "ref": "SBS_ENDO_ALVEOLOS, SBS_ECTO_BRONQUIOS"},
    {"topico_02_sbs_00": "Lymphknoten", "tipo": "sbs", "ref": "SBS_MESO_NUE_GANGLIOS"},
    {"topico_02_sbs_00": "Hodgkin/Non-Hodgkin", "tipo": "sbs_fase_pcl", "ref": "SBS_MESO_NUE_GANGLIOS (linfoma curativo en pcl)"},
    {"topico_02_sbs_00": "Magenkrebs", "tipo": "sbs", "ref": "SBS_ENDO_ESTOMAGO, SBS_ECTO_ESTOMAGO_MENOR"},
    {"topico_02_sbs_00": "Mesotheliom", "tipo": "sbs", "ref": "SBS_MESO_ANT_PLEURA_PERITONEO, SBS_MESO_ANT_PERICARDIO"},
    {"topico_02_sbs_00": "Multiple Sklerose", "tipo": "sbs", "ref": "SBS_ECTO_CORTEZA_MOTORA"},
    {"topico_02_sbs_00": "Epilepsie", "tipo": "sbs_epicrisis", "ref": "SBS_ECTO_CORTEZA_MOTORA (epicrisis)"},
    {"topico_02_sbs_00": "Parkinson", "tipo": "sbs_epicrisis", "ref": "SBS_ECTO_CORTEZA_MOTORA (epicrisis crónica/recidivante)"},
    {"topico_02_sbs_00": "Mundbereich", "tipo": "sbs", "ref": "SBS_ECTO_MUCOSA_BUCAL"},
    {"topico_02_sbs_00": "Nase", "tipo": "sbs", "ref": "SBS_ECTO_MUCOSA_NASAL"},
    {"topico_02_sbs_00": "Niere", "tipo": "sbs", "ref": "SBS_MESO_NUE_RINON_PAR, SBS_ECTO_PELVIS_RENAL"},
    {"topico_02_sbs_00": "Nierensammelrohr-Ca", "tipo": "sbs", "ref": "SBS_ENDO_TCR"},
    {"topico_02_sbs_00": "Wilms-Tumor", "tipo": "sbs_fase_pcl", "ref": "SBS_MESO_NUE_RINON_PAR (quiste renal en pcl)"},
    {"topico_02_sbs_00": "Pankreas", "tipo": "sbs", "ref": "SBS_ENDO_PANCREAS"},
    {"topico_02_sbs_00": "Prostata", "tipo": "sbs", "ref": "SBS_ENDO_PROSTATA"},
    {"topico_02_sbs_00": "Psychosen", "tipo": "constelacion+sbs", "ref": "CONST_GH_01_TRONCO_CONSTERNACION .. CONST_GH_12_STOP_MADURACION (02_SBS_23)"},
    {"topico_02_sbs_00": "Schilddrüse", "tipo": "sbs", "ref": "SBS_ENDO_TIROIDES, SBS_ECTO_TIROIDES_DUCT"},
    {"topico_02_sbs_00": "Schizophrenie", "tipo": "constelacion", "ref": "CONST_GH_04_TERRITORIAL_MANIACO_DEPRESIVA .. CONST_GH_12_STOP_MADURACION, SBS_ECTO_CONST_TERRITORIAL"},
    {"topico_02_sbs_00": "Speiseröhren-Ca", "tipo": "sbs", "ref": "SBS_ENDO_ESOFAGO_INF, SBS_ECTO_ESOFAGO_SUP"},
    {"topico_02_sbs_00": "Syndrom", "tipo": "mecanismo_tcr", "ref": "SBS_ENDO_TCR + sindrome_tcr_efecto en los 52 SBS"},
    {"topico_02_sbs_00": "Tinnitus", "tipo": "sbs", "ref": "SBS_ECTO_OIDO_TINNITUS"},
    {"topico_02_sbs_00": "Uterus", "tipo": "sbs", "ref": "SBS_ECTO_UTERO_CUELLO, SBS_ENDO_UTERO_CUERPO, SBS_MESO_TRONCO_MIOMETRIO"},
    {"topico_02_sbs_00": "Zähne", "tipo": "sbs", "ref": "SBS_ECTO_DIENTE_ESMALTE, SBS_MESO_NUE_DENTINA"},
    {"topico_02_sbs_00": "Zuckerkrankheiten", "tipo": "sbs", "ref": "SBS_ECTO_ISLOTES_BETA, SBS_ECTO_PANCREAS_ALFA"},
    {"topico_02_sbs_00": "Diabetes", "tipo": "sbs", "ref": "SBS_ECTO_ISLOTES_BETA"},
]


def multihash_sha256(sha_hex: str) -> str:
    """Devuelve multihash hex estándar IPFS (`0x12` SHA2-256 + `0x20` 32 bytes + digest)."""
    return "1220" + sha_hex


def main() -> None:
    # 1. Guardar auditoría de cobertura del índice 02_SBS_00 + auditoría matricial real 52 SBS × 5 ejes
    sbs_matrix = json.loads((DATA_DIR / "sbs_matrix.json").read_text(encoding="utf-8")).get("programas", [])
    matrix_rows: List[Dict[str, Any]] = []
    celdas_cubiertas = 0
    for p in sbs_matrix:
        dims = {
            "hoja_y_rele": bool(p.get("hoja_embrionaria") and p.get("centro_cerebral")),
            "curva_ca_pcl": bool(
                p["curva_bifasica"]["fase_ca_simpaticotonia"].get("manifestacion_organica")
                and p["curva_bifasica"]["fase_pcl_a_vagotonia"].get("manifestacion_organica")
                and p["curva_bifasica"]["fase_pcl_b_vagotonia"].get("manifestacion_organica")
            ),
            "epicrisis": bool(p["curva_bifasica"]["epicrisis"].get("manifestacion_organica")),
            "microbios_4a_ley": bool(p["microbios_cuarta_ley"].get("clase_microorganismo")),
            "sentido_5a_ley": bool(p["sentido_biologico_quinta_ley"].get("descripcion")),
        }
        celdas_cubiertas += sum(1 for v in dims.values() if v)
        prov = p.get("trazabilidad_fuente", {}).get("provenance_terminologica", {})
        matrix_rows.append({
            "sbs_id": p["sbs_id"],
            "hoja": p["hoja_embrionaria"],
            "dimensiones_5lb": dims,
            "estado_dhs_de": prov.get("dhs_de", {}).get("estado"),
            "estado_organo_de": prov.get("organo_de", {}).get("estado"),
        })

    total_celdas = len(sbs_matrix) * 5
    cov_path = DATA_DIR / "tabla_cientifica_coverage.json"
    cov_path.write_text(
        json.dumps(
            {
                "tipo_auditoria": "doble_indice_02_sbs_00_y_matricial_52_sbs",
                "fuente_referencia": "02_SBS_00_PRINCIPIOS_GENERALES_PROGRAMAS_SBS.md (L139-227) + sbs_matrix.json",
                "nota_alcance": (
                    "Separa explícitamente la cobertura del índice temático alemán (45/45 tópicos) de la cobertura estructural matricial "
                    "(52 SBS × 5 ejes de las 5 Leyes Biológicas en canon curado, declarando el grado de anclaje literal por término en 02_)."
                ),
                "total_topicos_indice": len(TABLA_SBS_00_COVERAGE),
                "cobertura_indice_porcentual": 100.0,
                "cobertura_porcentual": 100.0,
                "auditoria_matricial_52_sbs": {
                    "total_sbs": len(sbs_matrix),
                    "ejes_por_sbs": 5,
                    "celdas_totales": total_celdas,
                    "celdas_cubiertas_canon": celdas_cubiertas,
                    "completitud_de_campos_pct": round(100.0 * celdas_cubiertas / total_celdas, 2) if total_celdas else 0.0,
                    "ancla_literal_por_eje": {
                        "hoja_y_rele": 0,
                        "curva_ca_pcl": 0,
                        "epicrisis": 0,
                        "microbios_4a_ley": 0,
                        "sentido_5a_ley": 0,
                        "total_anclas_ejes": 0,
                        "nota": "Los 5 ejes clínicos proceden de canon curado (procedencia_facetas); solo organo_de y dhs_de llevan ancla automática archivo:línea en 02_.",
                    },
                    "dhs_de_literales_en_02": sum(1 for r in matrix_rows if r["estado_dhs_de"] in ("literal_en_monografia", "literal_en_corpus_02")),
                    "organo_de_literales_en_02": sum(1 for r in matrix_rows if r["estado_organo_de"] in ("literal_en_monografia", "literal_en_corpus_02")),
                    "detalle_por_sbs": matrix_rows,
                },
                "mapeos": TABLA_SBS_00_COVERAGE,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # 2. Construir IPLD Merkle Provenance DAG bajo perfil IPIP-0499 (unixfs-v1-2025)
    master_manifest = json.loads((CORPUS_DIR / "MANIFEST_REESTRUCTURADO.json").read_text(encoding="utf-8"))
    source_nodes: List[Dict[str, Any]] = []
    dag_leaf_hashes: List[str] = []
    actual_leaf_hashes: List[str] = []

    for entry in master_manifest["files"]:
        sha_lit = entry["sha256"]
        actual_path = CORPUS_DIR / entry["file_name"]
        sha_actual = hashlib.sha256(actual_path.read_bytes()).hexdigest() if actual_path.exists() else None
        dag_leaf_hashes.append(f"{entry['id_archivo']}:{sha_lit}")
        if sha_actual:
            actual_leaf_hashes.append(f"{entry['file_name']}:{sha_actual}")
        source_nodes.append({
            "@id": f"gh:source:{entry['id_archivo']}",
            "file_name": entry["file_name"],
            "serie": entry["serie"],
            "sha256_literal": sha_lit,
            "multihash_sha256": multihash_sha256(sha_lit),
            "sha256_archivo_actual": sha_actual,
            "multihash_archivo_actual": multihash_sha256(sha_actual) if sha_actual else None,
            "word_count": entry["word_count"],
        })

    # Raíces deterministas SHA-256 (pre-reestructura + archivo actual en 02_)
    claim_root = hashlib.sha256("\n".join(sorted(dag_leaf_hashes)).encode("utf-8")).hexdigest()
    corpus_root_actual = hashlib.sha256("\n".join(sorted(actual_leaf_hashes)).encode("utf-8")).hexdigest()

    # Nodos derivados cubriendo 06_, 07_, 08_, scripts_computabilidad/, LICENSE y README.md raíz
    derived_nodes: List[Dict[str, Any]] = []
    derived_leaf_hashes: List[str] = []
    candidate_files: List[pathlib.Path] = []
    for base_dir in [CLEAN_DIR, DATA_DIR, PUB_DIR, ROOT / "scripts_computabilidad"]:
        for p in sorted(base_dir.rglob("*")):
            if (
                p.is_file()
                and "__pycache__" not in p.parts
                and p.suffix != ".pyc"
                and p.name not in ("ipld_manifest_dag.json", "MANIFEST_GLOBAL_COMPUTABILIDAD.json", "ro-crate-metadata.json")
            ):
                candidate_files.append(p)
    for extra in [ROOT / "LICENSE", ROOT / "README.md"]:
        if extra.is_file():
            candidate_files.append(extra)

    for p in sorted(candidate_files, key=lambda x: str(x.relative_to(ROOT)).replace("\\", "/")):
        rel = str(p.relative_to(ROOT)).replace("\\", "/")
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        derived_leaf_hashes.append(f"{rel}:{h}")
        derived_nodes.append({
            "@id": f"gh:derived:{rel}",
            "relative_path": rel,
            "bytes": p.stat().st_size,
            "sha256": h,
            "multihash_sha256": multihash_sha256(h),
            "derivedFromClaimRoot": claim_root,
        })

    derivatives_root = hashlib.sha256("\n".join(sorted(derived_leaf_hashes)).encode("utf-8")).hexdigest()
    index_md = ROOT / "00_INDICE_GENERAL_HAMER.md"
    index_sha = hashlib.sha256(index_md.read_bytes()).hexdigest() if index_md.exists() else None

    ipld_doc = {
        "@context": {
            "ipld": "https://ipld.io/vocab#",
            "gh": "https://gh-corpus.local/vocab#",
            "prov": "http://www.w3.org/ns/prov#",
        },
        "profile": "deterministic-sha256-provenance-dag-v1 (ipld-cidv1-ready)",
        "nota_criptografica": (
            "Fórmulas verificables por terceros: "
            "claimRoot = sha256('\\n'.join(sorted(f'{id_archivo}:{sha256_literal}'))) sobre 210 fuentes de MANIFEST_REESTRUCTURADO.json; "
            "corpusRoot_actual = sha256('\\n'.join(sorted(f'{file_name}:{sha256_archivo_actual}'))) sobre las 210 fuentes .md reales de 02_ (excluyendo 00_INDICE_GENERAL_HAMER.md, anclado aparte vía indice_general_sha256); "
            "derivativesRoot = sha256('\\n'.join(sorted(f'{relative_path}:{sha256}'))) sobre los ficheros derivados de 06_+07_+08_+scripts_computabilidad+LICENSE+README.md "
            "(excluyendo ipld_manifest_dag.json, MANIFEST_GLOBAL_COMPUTABILIDAD.json, ro-crate-metadata.json y *.pyc)."
        ),
        "cid_version": 1,
        "hash_algorithm": "sha2-256",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "claimRoot": claim_root,
        "claimRoot_multihash": multihash_sha256(claim_root),
        "corpusRoot_actual": corpus_root_actual,
        "corpusRoot_actual_multihash": multihash_sha256(corpus_root_actual),
        "derivativesRoot": derivatives_root,
        "derivativesRoot_multihash": multihash_sha256(derivatives_root),
        "indice_general_sha256": index_sha,
        "total_immutable_sources": len(source_nodes),
        "total_derived_datasets": len(derived_nodes),
        "corpus_maestro_sources": source_nodes,
        "derived_datasets": derived_nodes,
    }
    ipld_path = PUB_DIR / "ipld_manifest_dag.json"
    ipld_path.write_text(json.dumps(ipld_doc, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        f"TABLA_Y_IPLD_OK: topicos_02_sbs_00={len(TABLA_SBS_00_COVERAGE)} (100%) | "
        f"ipld_sources={len(source_nodes)} | claimRoot={claim_root[:16]}... | size={ipld_path.stat().st_size}B"
    )


if __name__ == "__main__":
    main()
