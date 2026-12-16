#!/usr/bin/env python3
"""
Orquestador reproducible y suite de verificación E2E del corpus computable
de la Germanische Heilkunde (GH).

Orden acíclico fijo:
  1. 00_clean_sbs_sources.py (si --with-clean) y 07_clean_books_ocr_diff.py
  2. 01_extract_sbs_matrix.py (matriz SBS + provenance literal contra 02_)
  3. 02_map_medical_ontologies.py (si no --skip-ontology-api; en otro caso preserva mapeos o usa API)
  4. 06_build_sssom_mappings.py (SSSOM + LinkML + schema v1.2)
  5. 05_build_constellation_graph.py (grafo de constelaciones + Parquet + DuckPGQ SQL)
  6. 03_extract_clinical_cases.py (casos clínicos + bifurcación A/B + verificación citas)
  7. 04_build_llms_txt_and_manifest.py (Croissant + llms.txt + llms-full.txt incl. constelaciones)
  8. 08_build_ipld_bundle.py (tabla_cientifica_coverage.json + ipld_manifest_dag.json)
  9. 04_build_llms_txt_and_manifest.py --only-manifest (ro-crate-metadata.json + MANIFEST_GLOBAL_COMPUTABILIDAD.json)
 10. Verificación E2E ciega (hashes 192/192, paridad Parquet, citas, 02_ inmutable, smoke tests MCP).
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import pathlib
import subprocess
import sys
from typing import List

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts_computabilidad"
DATA_DIR = ROOT / "07_datasets_estructurados"
PUB_DIR = ROOT / "08_publicacion_agentes"
CORPUS_02 = ROOT / "02_corpus_hamer_reestructurado"


def run_step(script_name: str, extra_args: List[str] | None = None) -> None:
    cmd = [sys.executable, str(SCRIPTS_DIR / script_name)] + (extra_args or [])
    print(f">> RUN: {' '.join(cmd)}")
    res = subprocess.run(cmd, cwd=str(ROOT), check=True, capture_output=True, text=True)
    if res.stdout.strip():
        print("  ", res.stdout.strip())


def verify_e2e() -> None:
    # 1. Corpus 02 inmutable (212 archivos)
    c02_files = [p for p in CORPUS_02.rglob("*") if p.is_file()]
    assert len(c02_files) == 212, f"Esperados 212 ficheros en 02_, hay {len(c02_files)}"

    # 2. Manifiesto global SHA-256
    man = json.loads((PUB_DIR / "MANIFEST_GLOBAL_COMPUTABILIDAD.json").read_text(encoding="utf-8"))
    arts = man["artefactos"]
    bad = [
        a["relative_path"]
        for a in arts
        if not (ROOT / a["relative_path"]).exists()
        or hashlib.sha256((ROOT / a["relative_path"]).read_bytes()).hexdigest() != a["sha256"]
    ]
    assert not bad, f"Hashes rotos en MANIFEST_GLOBAL: {bad}"

    # 3. Croissant dentro de ipld_manifest_dag
    ipld = json.loads((PUB_DIR / "ipld_manifest_dag.json").read_text(encoding="utf-8"))
    derived_map = {d["relative_path"]: d["sha256"] for d in ipld["derived_datasets"]}
    croissant_p = DATA_DIR / "croissant_gh_metadata.json"
    assert hashlib.sha256(croissant_p.read_bytes()).hexdigest() == derived_map["07_datasets_estructurados/croissant_gh_metadata.json"]

    # 4. Parquet round-trip y paridad ontológica en sbs_matrix
    sbs_json = json.loads((DATA_DIR / "sbs_matrix.json").read_text(encoding="utf-8"))["programas"]
    sbs_pq = pd.read_parquet(DATA_DIR / "sbs_matrix.parquet")
    assert len(sbs_json) == 52 and len(sbs_pq) == 52
    assert sum(1 for p in sbs_json if p["organo_tejido"]["codigo_ontologia_ref"]["fma_id"]) >= 50
    assert all("provenance_terminologica" in p["trazabilidad_fuente"] for p in sbs_json)
    # N-01/N-02: ningun ancla apunta al frontmatter (linea <= 20) y Sträubens ancla en 02_SBS_10
    for p in sbs_json:
        for cmp_k in ("organo_de", "dhs_de", "dhs_es"):
            lin = p["trazabilidad_fuente"]["provenance_terminologica"][cmp_k].get("linea")
            assert lin is None or lin > 20, f"Ancla en frontmatter: {p['sbs_id']}.{cmp_k} L{lin}"
    beta = next(p for p in sbs_json if p["sbs_id"] == "SBS_ECTO_ISLOTES_BETA")
    assert beta["trazabilidad_fuente"]["provenance_terminologica"]["dhs_de"]["archivo"] == "02_SBS_10_PANCREAS_Y_DIABETES.md"

    const_json = json.loads((DATA_DIR / "constellation_edges.json").read_text(encoding="utf-8"))["aristas"]
    const_pq = pd.read_parquet(DATA_DIR / "constellation_edges.parquet")
    assert len(const_json) == 12 and len(const_pq) == 12
    assert all("fuentes_mecanismos_dinamicos" in x for x in const_json)

    # 5. Casos clínicos: 20 casos y bifurcación cuando lat == no_consta
    cases = [json.loads(l) for l in (DATA_DIR / "clinical_cases.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(cases) == 20
    for c in cases:
        if c["variables_individuales"]["lateralidad_aplauso"] == "no_consta":
            assert c["bifurcacion_obligatoria_gh"]["requiere_bifurcacion"] is True

    # 6. Smoke tests MCP y verificaciones doctrinales P0/P1
    assert "### SBS_ECTO_CORONARIAS_ART" in (PUB_DIR / "llms-full.txt").read_text(encoding="utf-8")
    assert "## 3. Constelaciones Cerebrales Combinatorias" in (PUB_DIR / "llms-full.txt").read_text(encoding="utf-8")
    c12 = next(x for x in const_json if x["constellation_id"] == "CONST_GH_12_STOP_MADURACION")
    assert c12["sbs_id_b"] == "SBS_ECTO_LARINGE"
    c02 = next(x for x in const_json if x["constellation_id"] == "CONST_GH_02_CEREBELO_MUERTE_EMOCIONAL")
    assert c02["estado_literalidad_corpus"] == "no_documentado_explicitamente_en_02_sbs_23"

    # H-01, H-03, H-04, K-01 checks
    mio = next(p for p in sbs_json if "MIOMETRIO" in p["sbs_id"])
    assert mio["centro_cerebral"] == "Tronco Cerebral" and "ca-Phase" in mio["curva_bifasica"]["fase_ca_simpaticotonia"]["manifestacion_organica"]
    assert mio["sentido_biologico_quinta_ley"]["fase_ocurrencia"] == "ca-Phase"
    for cs in ("SBS_ENDO_CONST_TRONCO", "SBS_MESO_ANT_CONST_CEREBELO"):
        ce = next(p for p in sbs_json if p["sbs_id"] == cs)
        assert ce["microbios_cuarta_ley"]["ncbi_taxon_ref"]["taxon_id"] is None
    gicht = next(c for c in cases if c["case_id"] == "CASE_GH_TEST_03_GICHT_TCR_CT")
    assert gicht["variables_individuales"]["lateralidad_aplauso"] == "no_consta" and gicht["bifurcacion_obligatoria_gh"]["requiere_bifurcacion"] is True

    spec = importlib.util.spec_from_file_location("mcp_server_gh", str(PUB_DIR / "mcp_server_gh.py"))
    mcp_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mcp_mod)
    assert mcp_mod.consultar_sbs("infarto")["total_coincidencias"] >= 1
    assert mcp_mod.consultar_constelaciones("Stop")["total"] >= 1
    assert mcp_mod.consultar_casos_clinicos("sujeto_resumen")["total"] == 0
    assert mcp_mod.consultar_casos_clinicos("zzz_inexistente")["total"] == 0
    assert "No existe entrada" in mcp_mod.consultar_puente_ontologico("SBS_NO_EXISTE")["resultado"]
    assert "texto_literal_02" in mcp_mod.obtener_cita_literal("CASE_GH_TEST_03_GICHT_TCR_CT")
    assert len(mcp_mod.obtener_cita_literal("SBS_MESO_TRONCO_MIOMETRIO").get("citas_ancladas", [])) >= 1
    c_quote = mcp_mod.obtener_cita_literal("CONST_GH_12_STOP_MADURACION")
    assert c_quote.get("tipo") == "constelacion" and "Ausreifungshemmung" in c_quote.get("texto_literal_02", "")
    assert "Bulimie" in mcp_mod.obtener_cita_literal("CONST_GH_09_BULIMIA").get("texto_literal_02", "")
    assert "Permission is hereby granted" in (ROOT / "LICENSE").read_text(encoding="utf-8")

    # E2 Capa 2/4/Pre-publicacion checks (incl. P0 E-01, E-02, E-05, E-06, E-07, E-12, R-E15..17)
    skos = json.loads((DATA_DIR / "gh_terminology_skos.jsonld").read_text(encoding="utf-8"))
    assert skos["resumen"]["core_concepts"] >= 17 and skos["resumen"]["sbs_aligned"] == 52 and skos["resumen"]["constellations_aligned"] == 12
    ca_node = next(n for n in skos["@graph"] if n.get("@id") == "gh:CaPhase")
    assert ca_node.get("gh:epistemicScope") == "GH-only"
    bridge = json.loads((DATA_DIR / "ontology_bridge.jsonld").read_text(encoding="utf-8"))
    assert bridge["resumen"]["taxones_fungicos_verificados"] >= 1 and bridge["resumen"]["procesos_fisiologicos_mesh"] >= 7
    cov = json.loads((DATA_DIR / "tabla_cientifica_coverage.json").read_text(encoding="utf-8"))
    assert cov["auditoria_matricial_52_sbs"]["celdas_totales"] == 260 and cov["auditoria_matricial_52_sbs"]["completitud_de_campos_pct"] == 100.0
    assert cov["auditoria_matricial_52_sbs"]["ancla_literal_por_eje"]["total_anclas_ejes"] == 0
    assert (ROOT / "LICENSE").exists() and (DATA_DIR / "README.md").exists()
    art_paths = {a["relative_path"] for a in arts}
    assert "LICENSE" in art_paths and "README.md" in art_paths and "scripts_computabilidad/run_all.py" in art_paths
    cases_pq = pd.read_parquet(DATA_DIR / "clinical_cases.parquet")
    assert len(cases_pq) == 20
    try:
        import datasets as hf_datasets
        for cfg_name, expected_n in (("sbs_matrix", 52), ("constellation_edges", 12), ("clinical_cases", 20)):
            ds = hf_datasets.load_dataset(str(DATA_DIR), name=cfg_name, split="train")
            assert len(ds) == expected_n, f"HF load_dataset {cfg_name}: {len(ds)} != {expected_n}"
    except ImportError:
        pass

    print(
        f"E2E_VERIFICATION_OK: 02_files={len(c02_files)} | manifest={len(arts)}/{len(arts)} OK | "
        f"ipld_derived={len(derived_map)} | sbs={len(sbs_json)} | const={len(const_json)} | cases={len(cases)} | mcp_smoke=OK"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Orquestador completo del pipeline computable GH.")
    parser.add_argument("--with-clean", action="store_true", help="Re-ejecuta 00_ y 07_ de limpieza determinista hacia 06_.")
    parser.add_argument("--skip-ontology-api", action="store_true", help="Omite 02_map_medical_ontologies.py si no hay red.")
    args = parser.parse_args()

    if args.with_clean:
        run_step("00_clean_sbs_sources.py")
        run_step("07_clean_books_ocr_diff.py")

    run_step("01_extract_sbs_matrix.py")
    # 01 resetea codigo_ontologia_ref; con --skip-ontology-api se reinyecta desde el puente previo (offline)
    run_step("02_map_medical_ontologies.py", ["--offline-from-bridge"] if args.skip_ontology_api else None)
    run_step("06_build_sssom_mappings.py")
    run_step("05_build_constellation_graph.py")
    run_step("03_extract_clinical_cases.py")
    run_step("09_build_multilingual_skos.py")
    run_step("04_build_llms_txt_and_manifest.py")
    run_step("08_build_ipld_bundle.py")
    run_step("04_build_llms_txt_and_manifest.py", ["--only-manifest"])
    verify_e2e()


if __name__ == "__main__":
    main()
