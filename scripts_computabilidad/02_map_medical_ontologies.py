#!/usr/bin/env python3
"""
Fase 2 — Puente Ontológico Biomédico (`ontology_bridge.jsonld`).

Reglas estrictas:
- Prohibido inventar identificadores SNOMED CT, FMA, MeSH o NCBI Taxonomy de memoria.
- Consulta APIs públicas oficiales en vivo:
  * EBI OLS4 (`fma`, `ncbitaxon`)
  * NLM MeSH Lookup API (`mesh`)
- Mapea únicamente entidades anatómicas/taxonómicas sin importar hipótesis causales ajenas a la GH.
- Actualiza las referencias verificadas en `07_datasets_estructurados/sbs_matrix.json` y revalida contra Schema.
"""

from __future__ import annotations

import importlib.util
import json
import pathlib
import sys
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

import jsonschema

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "07_datasets_estructurados"
SBS_MATRIX_PATH = OUT_DIR / "sbs_matrix.json"
JSONLD_PATH = OUT_DIR / "sbs_knowledge_graph.jsonld"
PARQUET_PATH = OUT_DIR / "sbs_matrix.parquet"
SCHEMA_PATH = OUT_DIR / "schemas" / "sbs_matrix.schema.json"
BRIDGE_PATH = OUT_DIR / "ontology_bridge.jsonld"

PATHOLOGY_BLOCKLIST = {"injury", "failure", "disease", "syndrome", "neoplasm", "carcinoma", "cancer", "asthma"}

# Consultas anatómicas exactas en inglés para consultar FMA (OLS4) y MeSH (NLM)
ANATOMY_QUERIES: Dict[str, Tuple[str, str]] = {
    "SBS_ECTO_CORONARIAS_ART": ("Coronary artery", "Coronary Vessels"),
    "SBS_ECTO_CORONARIAS_VEN": ("Cardiac vein", "Coronary Vessels"),
    "SBS_MESO_NUE_MIOCARDIO": ("Myocardium", "Myocardium"),
    "SBS_MESO_ANT_PERICARDIO": ("Pericardium", "Pericardium"),
    "SBS_ENDO_TCR": ("Collecting duct of renal tubule", "Kidney Tubules, Collecting"),
    "SBS_MESO_NUE_RINON_PAR": ("Parenchyma of renal segment", "Kidney"),
    "SBS_ECTO_PELVIS_RENAL": ("Renal pelvis", "Kidney Pelvis"),
    "SBS_ENDO_ALVEOLOS": ("Pulmonary alveolus", "Pulmonary Alveoli"),
    "SBS_ECTO_BRONQUIOS": ("Bronchus", "Bronchi"),
    "SBS_ECTO_LARINGE": ("Larynx", "Larynx"),
    "SBS_MESO_NUE_HUESOS": ("Bone marrow", "Bone Marrow"),
    "SBS_ENDO_HIGADO_PAR": ("Liver parenchyma", "Liver"),
    "SBS_ECTO_VIAS_BILIARES": ("Bile duct", "Bile Ducts"),
    "SBS_ENDO_ESTOMAGO": ("Mucosa of stomach", "Gastric Mucosa"),
    "SBS_ECTO_ESTOMAGO_MENOR": ("Lesser curvature of stomach", "Stomach"),
    "SBS_ENDO_COLON": ("Colon", "Colon"),
    "SBS_ECTO_RECTO": ("Rectum", "Rectum"),
    "SBS_ENDO_PANCREAS": ("Pancreas", "Pancreas"),
    "SBS_ECTO_ISLOTES_BETA": ("Pancreatic islet", "Islets of Langerhans"),
    "SBS_MESO_ANT_MAMA_GLAND": ("Mammary gland", "Mammary Glands, Human"),
    "SBS_ECTO_MAMA_DUCTAL": ("Lactiferous duct", "Breast"),
    "SBS_ECTO_EPIDERMIS": ("Epidermis", "Epidermis"),
    "SBS_MESO_ANT_DERMIS": ("Dermis", "Dermis"),
    "SBS_ECTO_RETINA": ("Retina", "Retina"),
    "SBS_ECTO_OIDO_TINNITUS": ("Internal ear", "Ear, Inner"),
    "SBS_ECTO_DIENTE_ESMALTE": ("Enamel of tooth", "Dental Enamel"),
    "SBS_MESO_NUE_DENTINA": ("Dentin", "Dentin"),
    "SBS_ENDO_VEJIGA_SUBMUC": ("Trigone of urinary bladder", "Urinary Bladder"),
    "SBS_ECTO_VEJIGA_MUCOSA": ("Mucosa of urinary bladder", "Urinary Bladder"),
    "SBS_MESO_NUE_GONADA_INTER": ("Gonad", "Gonads"),
    "SBS_ENDO_TERATOMA": ("Primordial germ cell", "Germ Cells"),
    "SBS_ENDO_PROSTATA": ("Prostate", "Prostate"),
    "SBS_ECTO_UTERO_CUELLO": ("Cervix of uterus", "Cervix Uteri"),
    "SBS_ENDO_TIROIDES": ("Thyroid gland", "Thyroid Gland"),
    "SBS_ENDO_ESOFAGO_INF": ("Esophagus", "Esophagus"),
    "SBS_MESO_NUE_GANGLIOS": ("Lymph node", "Lymph Nodes"),
    "SBS_ECTO_CORTEZA_MOTORA": ("Primary motor cortex", "Motor Cortex"),
    "SBS_ECTO_MUCOSA_BUCAL": ("Mucosa of mouth", "Mouth Mucosa"),
    "SBS_ECTO_MUCOSA_NASAL": ("Mucosa of nose", "Nasal Mucosa"),
    "SBS_MESO_ANT_PLEURA_PERITONEO": ("Pleura", "Pleura"),
    "SBS_ECTO_ASMA_BRONQUIAL": ("Bronchus", "Bronchi"),
    "SBS_ECTO_PANCREAS_ALFA": ("Pancreatic islet", "Islets of Langerhans"),
    "SBS_ECTO_CORNEA": ("Cornea", "Cornea"),
    "SBS_ECTO_CRISTALINO": ("Lens", "Lens, Crystalline"),
    "SBS_ENDO_UTERO_CUERPO": ("Endometrium", "Endometrium"),
    "SBS_MESO_TRONCO_MIOMETRIO": ("Myometrium", "Myometrium"),
    "SBS_ECTO_TIROIDES_DUCT": ("Thyroid gland", "Thyroid Gland"),
    "SBS_ECTO_ESOFAGO_SUP": ("Esophagus", "Esophagus"),
    "SBS_ENDO_CONST_TRONCO": ("Brainstem", "Brain Stem"),
    "SBS_MESO_ANT_CONST_CEREBELO": ("Cerebellum", "Cerebellum"),
    "SBS_ECTO_CONST_TERRITORIAL": ("Cerebral cortex", "Cerebral Cortex"),
    "SBS_ECTO_BULIMIA_CONST": ("Stomach", "Stomach"),
}

MICROBE_QUERIES: Dict[str, Optional[str]] = {
    "Hongos / Micobacterias Tbc": "Mycobacterium tuberculosis",
    "Micobacterias Tbc (y bacterias hilfsweise en Cerebelo)": "Mycobacterium tuberculosis",
    "Bacterias": "Bacteria",
    "Sin microbios necesarios (restitución epitelial/funcional)": None,
    "No especificado en corpus para miometrio (Mittelhirn)": None,
    "No aplica (constelación psíquica)": None,
}

FUNGI_TAXON_TERMS = ("Fungi",)

PHASE_PROCESS_QUERIES: List[Tuple[str, str, str]] = [
    ("gh:CaPhase", "Simpaticotonía activa (ca-Phase GH)", "Sympathetic Nervous System"),
    ("gh:PclAPhase", "Vagotonía exudativa (pcl-A GH)", "Parasympathetic Nervous System"),
    ("gh:CaPhase", "Proliferación celular adenoide (Althirn ca-Phase)", "Hyperplasia"),
    ("gh:CaPhase", "Osteólisis / necrosis mesodérmica (Sustancia Blanca ca-Phase)", "Osteolysis"),
    ("gh:CaPhase", "Ulceración pavimentosa cortical (Ectodermo ca-Phase)", "Ulcer"),
    ("gh:PclAPhase", "Edema perifocal cerebral y orgánico (pcl-A)", "Edema"),
    ("gh:PclAPhase", "Caseificación necrótica simbionte por hongos/Tbc (pcl-A)", "Necrosis"),
]


def fetch_json(url: str) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "GH-Corpus-OntologyBridge/1.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def lookup_ols4(ontology: str, term: str) -> Tuple[Optional[str], Optional[str]]:
    for exact_flag in ("true", "false"):
        url = (
            f"https://www.ebi.ac.uk/ols4/api/search?q={urllib.parse.quote(term)}"
            f"&ontology={ontology}&exact={exact_flag}&rows=3"
        )
        try:
            data = fetch_json(url)
            docs = data.get("response", {}).get("docs", [])
            if not docs:
                continue
            for d in docs:
                if str(d.get("label", "")).lower() == term.lower():
                    return d.get("obo_id") or d.get("short_form"), d.get("label")
            if exact_flag == "false":
                return docs[0].get("obo_id") or docs[0].get("short_form"), docs[0].get("label")
        except Exception:
            continue
    return None, None


def lookup_mesh(term: str, filter_pathology: bool = True) -> Tuple[Optional[str], Optional[str]]:
    for match_mode in ("exact", "contains"):
        url = f"https://id.nlm.nih.gov/mesh/lookup/descriptor?label={urllib.parse.quote(term)}&match={match_mode}&limit=5"
        try:
            res = fetch_json(url)
            if not res:
                continue
            filtered = (
                [
                    r for r in res
                    if not any(bad in str(r.get("label", "")).lower() for bad in PATHOLOGY_BLOCKLIST)
                ]
                if filter_pathology else res
            )
            if not filtered:
                continue
            chosen = next((r for r in filtered if str(r.get("label", "")).lower() == term.lower()), filtered[0])
            uri = str(chosen.get("resource", ""))
            mesh_id = uri.rsplit("/", 1)[-1] if "/" in uri else uri
            return mesh_id or None, chosen.get("label")
        except Exception:
            continue
    return None, None


def main() -> None:
    matrix = json.loads(SBS_MATRIX_PATH.read_text(encoding="utf-8"))
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)

    fma_cache: Dict[str, Tuple[Optional[str], Optional[str]]] = {}
    mesh_cache: Dict[str, Tuple[Optional[str], Optional[str]]] = {}
    taxon_cache: Dict[str, Tuple[Optional[str], Optional[str]]] = {}

    offline = "--offline-from-bridge" in sys.argv
    old_map: Dict[str, Dict[str, Any]] = {}
    old_phases: List[Dict[str, Any]] = []
    if offline:
        old = json.loads(BRIDGE_PATH.read_text(encoding="utf-8"))
        old_map = {e["sbs_id"]: e["mappings"] for e in old["@graph"]}
        old_phases = old.get("procesos_fisiologicos_mesh", [])

    if offline and old_phases:
        fungi_refs = next((e["mappings"].get("ncbi_taxonomy_fungi", []) for e in old["@graph"] if e["mappings"].get("ncbi_taxonomy_fungi")), [])
        phase_entries = old_phases
    else:
        fungi_refs = []
        for ft in FUNGI_TAXON_TERMS:
            tid, tlbl = lookup_ols4("ncbitaxon", ft)
            if tid:
                fungi_refs.append({"id": tid, "label": tlbl, "source": "https://www.ebi.ac.uk/ols4", "status": "verified"})
        phase_entries = []
        for gh_uri, desc_es, mesh_term in PHASE_PROCESS_QUERIES:
            mid, mlbl = lookup_mesh(mesh_term, filter_pathology=False)
            phase_entries.append({
                "@id": gh_uri,
                "descripcion_gh": desc_es,
                "mesh_id": mid,
                "mesh_label": mlbl,
                "source": "https://id.nlm.nih.gov/mesh",
                "epistemic_scope": "GH-only",
                "aislamiento_epistemologico": "gh:epistemicScope=GH-only; descriptor morfológico/vegetativo MeSH sin herencia causal alopática.",
            })

    bridge_entries: List[Dict[str, Any]] = []
    verified_anatomy = 0
    exact_fma_count = 0
    verified_microbes = 0

    for item in matrix["programas"]:
        sid = item["sbs_id"]
        fma_q, mesh_q = ANATOMY_QUERIES.get(sid, (item["organo_tejido"]["nombre_anatomico_es"], item["organo_tejido"]["nombre_anatomico_es"]))

        if offline:
            om = old_map[sid]  # KeyError explicito si el puente previo no cubre el SBS
            fma_id, fma_lbl = om["fma"]["id"], om["fma"]["label"]
            mesh_id, mesh_lbl = om["mesh"]["id"], om["mesh"]["label"]
            fma_exact = bool(om["fma"].get("exact_label_match", fma_lbl and fma_lbl.lower() == fma_q.lower()))
        else:
            if fma_q not in fma_cache:
                fma_cache[fma_q] = lookup_ols4("fma", fma_q)
            if mesh_q not in mesh_cache:
                mesh_cache[mesh_q] = lookup_mesh(mesh_q)
            fma_id, fma_lbl = fma_cache[fma_q]
            mesh_id, mesh_lbl = mesh_cache[mesh_q]
            fma_exact = bool(fma_lbl and fma_lbl.lower() == fma_q.lower())
        anat_status = "partial" if (fma_id or mesh_id) else "pending_lookup"
        if anat_status in ("verified", "partial"):
            verified_anatomy += 1
        if fma_exact:
            exact_fma_count += 1

        item["organo_tejido"]["codigo_ontologia_ref"] = {
            "snomed_ct": None,  # Requiere licencia UMLS/SNOMED; no se infiere por memoria
            "fma_id": fma_id,
            "mesh_id": mesh_id,
            "verification_status": anat_status,
        }

        m_clase = item["microbios_cuarta_ley"]["clase_microorganismo"]
        tax_term = MICROBE_QUERIES.get(m_clase)
        if tax_term is None:
            tax_id, tax_lbl = None, None
            tax_status = "not_applicable"
        elif offline:
            ot = old_map[sid]["ncbi_taxonomy"]
            tax_id, tax_lbl, tax_status = ot["id"], ot["label"], ot["status"]
            if tax_status == "verified":
                verified_microbes += 1
        else:
            if tax_term not in taxon_cache:
                taxon_cache[tax_term] = lookup_ols4("ncbitaxon", tax_term)
            tax_id, tax_lbl = taxon_cache[tax_term]
            tax_status = "verified" if tax_id else "pending_lookup"
            if tax_status == "verified":
                verified_microbes += 1

        item["microbios_cuarta_ley"]["ncbi_taxon_ref"] = {
            "taxon_id": tax_id,
            "verification_status": tax_status,
        }

        validator.validate(item)

        bridge_entries.append({
            "@id": f"gh:{sid}",
            "sbs_id": sid,
            "organo_gh": item["organo_tejido"]["nombre_gh"],
            "organo_de": item["organo_tejido"]["nombre_de"],
            "hoja_embrionaria": item["hoja_embrionaria"],
            "mappings": {
                "fma": {"id": fma_id, "label": fma_lbl, "query": fma_q, "exact_label_match": fma_exact, "source": "https://www.ebi.ac.uk/ols4"},
                "mesh": {"id": mesh_id, "label": mesh_lbl, "source": "https://id.nlm.nih.gov/mesh"},
                "snomed_ct": {"id": None, "status": "pending_licensed_lookup"},
                "ncbi_taxonomy": {"id": tax_id, "label": tax_lbl, "source": "https://www.ebi.ac.uk/ols4", "status": tax_status},
                "ncbi_taxonomy_fungi": fungi_refs if m_clase == "Hongos / Micobacterias Tbc" else [],
            },
            "aislamiento_epistemologico": (
                "Mapeo exclusivamente anatómico/taxonómico. La etiología bifásica (DHS/SBS) "
                "y el rol simbionte microbiano se rigen íntegramente por la Germanische Heilkunde (GH)."
            ),
            "sha256_literal_fuente": item["trazabilidad_fuente"]["sha256_literal"],
        })

    # Actualizar sbs_matrix.json, sbs_knowledge_graph.jsonld y sbs_matrix.parquet sincronizados
    SBS_MATRIX_PATH.write_text(json.dumps(matrix, ensure_ascii=False, indent=2), encoding="utf-8")

    spec = importlib.util.spec_from_file_location("extract_sbs", str(ROOT / "scripts_computabilidad" / "01_extract_sbs_matrix.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    JSONLD_PATH.write_text(
        json.dumps(mod.to_knowledge_graph(matrix["programas"]), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    parquet_bytes = mod.export_sbs_parquet(matrix["programas"], PARQUET_PATH)

    bridge_doc = {
        "@context": {
            "gh": "https://gh-corpus.local/vocab#",
            "fma": "http://purl.obolibrary.org/obo/fma#",
            "mesh": "http://id.nlm.nih.gov/mesh/",
            "ncbitaxon": "http://purl.obolibrary.org/obo/NCBITaxon_",
        },
        "@id": "gh:ontology_bridge",
        "paradigma_causal": "Germanische Heilkunde (GH)",
        "politica_verificacion": "Cero códigos generados de memoria por LLM; verificados vía EBI OLS4 y NLM MeSH API (match exacto + filtro antipatología).",
        "resumen": {
            "total_sbs": len(bridge_entries),
            "anatomia_parcial_fma_mesh": verified_anatomy,
            "anatomia_exacta_fma": exact_fma_count,
            "anatomia_aproximada_fma": len(bridge_entries) - exact_fma_count,
            "microbios_verificados": verified_microbes,
            "taxones_fungicos_verificados": len(fungi_refs),
            "procesos_fisiologicos_mesh": len([x for x in phase_entries if x.get("mesh_id")]),
        },
        "procesos_fisiologicos_mesh": phase_entries,
        "@graph": bridge_entries,
    }
    BRIDGE_PATH.write_text(json.dumps(bridge_doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"ONTOLOGY_BRIDGE_OK: total={len(bridge_entries)} | "
        f"anatomia_parcial={verified_anatomy} (exact_fma={exact_fma_count}) | microbios_verificados={verified_microbes} | "
        f"PARQUET_SYNC={parquet_bytes}B | BRIDGE={BRIDGE_PATH.stat().st_size}B"
    )


if __name__ == "__main__":
    main()
