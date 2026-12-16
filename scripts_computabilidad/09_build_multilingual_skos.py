#!/usr/bin/env python3
"""
Capa 4 (Vocabulario Canónico Multilingüe DE/EN/ES + URIs Canónicas) —
Genera `07_datasets_estructurados/gh_terminology_skos.jsonld`.

Unifica variantes terminológicas (p. ej. HH, FH, Hamerscher Herd, Foco de Hamer, Hamer Focus)
bajo URIs canónicas SKOS/OWL y alinea en DE / EN / ES los conceptos nucleares de la
Germanische Heilkunde (GH), los 52 programas SBS y las 12 constelaciones.
"""

from __future__ import annotations

import json
import pathlib
from typing import Any, Dict, List

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "07_datasets_estructurados"
OUT_PATH = DATA_DIR / "gh_terminology_skos.jsonld"

CORE_CONCEPTS: List[Dict[str, Any]] = [
    {
        "@id": "gh:HamerHerd",
        "pref": {"de": "Hamerscher Herd", "es": "Foco de Hamer", "en": "Hamer Focus"},
        "alt": {"de": ["HH", "Hamer'scher Herd"], "es": ["FH", "Foco Hamer"], "en": ["HH", "HF", "Target Ring Configuration"]},
        "scope": "Configuración en anillos concéntricos (ca) o edema perifocal/glía (pcl) visible en TAC craneal.",
    },
    {
        "@id": "gh:DHS",
        "pref": {"de": "Dirk Hamer Syndrom", "es": "Síndrome de Dirk Hamer", "en": "Dirk Hamer Syndrome"},
        "alt": {"de": ["DHS", "Biologischer Konflikt"], "es": ["DHS", "Choque biológico", "Conflicto biológico"], "en": ["DHS", "Biological Conflict Shock"]},
        "scope": "Choque biológico inesperado, dramático y vivido en aislamiento que dispara un SBS simultáneamente en Psique, Cerebro y Órgano.",
    },
    {
        "@id": "gh:SBS",
        "pref": {"de": "Sinnvolles Biologisches Sonderprogramm", "es": "Programa Biológico Especial con Sentido", "en": "Meaningful Special Biological Program"},
        "alt": {"de": ["SBS"], "es": ["SBS"], "en": ["SBS"]},
        "scope": "Programa bifásico ontogenéticamente determinado (5 Leyes Biológicas de la GH).",
    },
    {
        "@id": "gh:Conflictolysis",
        "pref": {"de": "Konfliktlösung", "es": "Conflictólisis", "en": "Conflict Resolution"},
        "alt": {"de": ["CL", "Conflictolyse"], "es": ["CL"], "en": ["CL"]},
        "scope": "Solución biológica real del DHS que marca el paso de ca-Phase a pcl-Phase.",
    },
    {
        "@id": "gh:CaPhase",
        "pref": {"de": "konflikt-aktive Phase", "es": "Fase de conflicto activo (simpaticotonía)", "en": "Conflict-Active Phase (Sympathicotonia)"},
        "alt": {"de": ["ca-Phase", "Sympathikotonie"], "es": ["ca-Phase", "fase fría"], "en": ["ca-Phase", "cold phase"]},
        "scope": "Primera fase del SBS: pensamiento compulsivo, vasoconstricción periférica, HH en anillos nítidos y alteración tisular inicial.",
    },
    {
        "@id": "gh:PclAPhase",
        "pref": {"de": "pcl-Phase A (exsudative Heilungsphase)", "es": "Fase pcl-A (vagotonía exudativa)", "en": "pcl-A Phase (Exudative Healing Phase)"},
        "alt": {"de": ["pcl-A", "Heilungsphase A"], "es": ["pcl-A"], "en": ["pcl-A"]},
        "scope": "Inicio de la vagotonía tras la CL: edema cerebral y orgánico, fiebre y actuación simbionte microbiana.",
    },
    {
        "@id": "gh:Epicrisis",
        "pref": {"de": "Epikrise / epileptoide Krise", "es": "Epicrisis / Crisis epileptoide", "en": "Epicrisis / Epileptoid Crisis"},
        "alt": {"de": ["Epileptische Krise"], "es": ["Crisis epiléptica / epileptoide"], "en": ["Epileptic / Epileptoid Crisis"]},
        "scope": "Pico simpaticotónico en el punto más profundo de la vagotonía que expulsa el edema cerebral y revierte hacia pcl-B.",
    },
    {
        "@id": "gh:PclBPhase",
        "pref": {"de": "pcl-Phase B (Restitutionsphase)", "es": "Fase pcl-B (cicatrización / restitución)", "en": "pcl-B Phase (Restitution / Scarring Phase)"},
        "alt": {"de": ["pcl-B", "Vernarbungsphase"], "es": ["pcl-B"], "en": ["pcl-B"]},
        "scope": "Fase diurética posterior a la Epicrisis hasta la normalización vegetativa y cicatrización glial.",
    },
    {
        "@id": "gh:BiologicalSense",
        "pref": {"de": "Biologischer Sinn", "es": "Sentido Biológico (5ª Ley)", "en": "Biological Sense (5th Biological Law)"},
        "alt": {"de": ["5. Biologisches Naturgesetz"], "es": ["Quinta Ley Biológica"], "en": ["Fifth Biological Law"]},
        "scope": "Utilidad adaptativa evolutiva de cada SBS (en ca-Phase en Tronco/Cerebelo/Corteza y al final de pcl-B en Sustancia Blanca).",
    },
    {
        "@id": "gh:TheSyndrome",
        "pref": {"de": "Das Syndrom (Nierensammelrohre)", "es": "El Síndrome (Túbulos Colectores Renales)", "en": "The Syndrome (Kidney Collecting Tubules)"},
        "alt": {"de": ["TCR", "Syndrom"], "es": ["TCR", "Síndrome TCR"], "en": ["KCT Syndrome", "The Syndrome"]},
        "scope": "Coincidencia de TCR en ca-Phase con la fase pcl de otro SBS: retención hídrica aguda y agravamiento edematoso.",
    },
    {
        "@id": "gh:LateralHandedness",
        "pref": {"de": "Biologische Händigkeit (Klatschtest)", "es": "Lateralidad biológica (test del aplauso)", "en": "Biological Handedness (Clap Test)"},
        "alt": {"de": ["Rechtshändigkeit / Linkshändigkeit"], "es": ["Diestro / Zurdo por aplauso"], "en": ["Right- / Left-handedness"]},
        "scope": "Determina la correlación cruzada hemisferio-órgano y madre/hijo vs pareja en Cerebelo, Sustancia Blanca y Corteza.",
    },
    {
        "@id": "gh:Constellation",
        "pref": {"de": "Schizophrene Konstellation", "es": "Constelación cerebral / esquizofrénica", "en": "Brain / Schizophrenic Constellation"},
        "alt": {"de": ["Konstellation"], "es": ["Constelación bihemisférica"], "en": ["Bihemispheric Constellation"]},
        "scope": "Presencia simultánea de dos o más Focos de Hamer activos en hemisferios opuestos del mismo nivel cerebral.",
    },
    {
        "@id": "gh:Track",
        "pref": {"de": "Schiene", "es": "Raíl / Pista conflictual", "en": "Track"},
        "alt": {"de": ["Schienen"], "es": ["Raíles", "Alergias"], "en": ["Tracks", "Allergy tracks"]},
        "scope": "Estímulo sensorial memorizado en el segundo del DHS cuya reexposición reactiva el SBS o precipita recidivas.",
    },
    {
        "@id": "gh:Brainstem",
        "pref": {"de": "Stammhirn", "es": "Tronco Cerebral", "en": "Brainstem"},
        "alt": {"de": ["Althirn (Stammhirn)"], "es": ["Endodermo / Tronco"], "en": ["Endoderm Relay"]},
        "scope": "Relés arcaicos de Endodermo (y mesencéfalo para musculatura lisa); proliferación celular en ca-Phase.",
    },
    {
        "@id": "gh:Cerebellum",
        "pref": {"de": "Kleinhirn", "es": "Cerebelo", "en": "Cerebellum"},
        "alt": {"de": ["Althirn (Kleinhirn)"], "es": ["Mesodermo Antiguo"], "en": ["Old Mesoderm Relay"]},
        "scope": "Relés de Mesodermo Antiguo (protección/nido); proliferación adenoide en ca-Phase y cruce lateral.",
    },
    {
        "@id": "gh:CerebralMedulla",
        "pref": {"de": "Großhirnmarklager", "es": "Sustancia Blanca Cerebral", "en": "Cerebral Medulla"},
        "alt": {"de": ["Marklager"], "es": ["Mesodermo Nuevo"], "en": ["New Mesoderm Relay"]},
        "scope": "Relés de Mesodermo Nuevo (desvalorización); necrosis en ca-Phase y Grupo de Lujo en pcl-B.",
    },
    {
        "@id": "gh:CerebralCortex",
        "pref": {"de": "Großhirnrinde (Cortex)", "es": "Corteza Cerebral", "en": "Cerebral Cortex"},
        "alt": {"de": ["Cortex", "Revierbereich"], "es": ["Ectodermo"], "en": ["Ectoderm Relay", "Territorial Area"]},
        "scope": "Relés de Ectodermo (separación/territorio); ulceración o alteración funcional en ca-Phase.",
    },
]

# Alineación EN científica de los 52 SBS (organo_en, dhs_en)
SBS_EN_MAP: Dict[str, tuple[str, str]] = {
    "SBS_ECTO_CORONARIAS_ART": ("Coronary artery intima", "Territorial loss conflict"),
    "SBS_ECTO_CORONARIAS_VEN": ("Coronary vein intima and ectocervix", "Sexual conflict (Sexueller Konflikt)"),
    "SBS_MESO_NUE_MIOCARDIO": ("Myocardium (striated heart muscle)", "Overwhelm conflict ('I cannot cope with it')"),
    "SBS_MESO_ANT_PERICARDIO": ("Pericardium", "Attack against the heart conflict"),
    "SBS_ENDO_TCR": ("Kidney collecting tubules (KCT)", "Refugee / abandonment / existence conflict"),
    "SBS_MESO_NUE_RINON_PAR": ("Renal parenchyma", "Water or fluid conflict"),
    "SBS_ECTO_PELVIS_RENAL": ("Renal pelvis and ureter", "Territorial marking conflict"),
    "SBS_ENDO_ALVEOLOS": ("Pulmonary alveoli", "Death-fright conflict"),
    "SBS_ECTO_BRONQUIOS": ("Bronchial squamous mucosa", "Territorial fear or scare-fright conflict"),
    "SBS_ECTO_LARINGE": ("Laryngeal squamous mucosa", "Scare-fright conflict"),
    "SBS_MESO_NUE_HUESOS": ("Bones and joints", "Severe self-devaluation conflict"),
    "SBS_ENDO_HIGADO_PAR": ("Liver parenchyma", "Starvation fear conflict"),
    "SBS_ECTO_VIAS_BILIARES": ("Bile ducts (squamous mucosa)", "Territorial anger conflict"),
    "SBS_ENDO_ESTOMAGO": ("Gastric submucosa and glands (greater curvature)", "Indigestible morsel conflict"),
    "SBS_ECTO_ESTOMAGO_MENOR": ("Stomach lesser curvature and duodenum", "Territorial anger conflict"),
    "SBS_ENDO_COLON": ("Colon and cecum", "Ugly indigestible anger/morsel conflict"),
    "SBS_ECTO_RECTO": ("Rectal squamous mucosa", "Identity conflict"),
    "SBS_ENDO_PANCREAS": ("Exocrine pancreas", "Ugly dispute with family members / inheritance conflict"),
    "SBS_ECTO_ISLOTES_BETA": ("Pancreatic beta-islet cells (insulin)", "Resistance conflict (Sich-Sträuben-Konflikt; handedness/hormone dependent)"),
    "SBS_MESO_ANT_MAMA_GLAND": ("Mammary glands", "Worry or nest-dispute conflict"),
    "SBS_ECTO_MAMA_DUCTAL": ("Lactiferous ducts", "Separation conflict (torn from breast/partner)"),
    "SBS_ECTO_EPIDERMIS": ("Epidermis", "Separation conflict (loss of physical contact)"),
    "SBS_MESO_ANT_DERMIS": ("Dermis / Corium", "Attack against integrity / disfigurement / soiling conflict"),
    "SBS_ECTO_RETINA": ("Retina", "Fear from behind ('neck fear') conflict"),
    "SBS_ECTO_OIDO_TINNITUS": ("Inner ear / auditory cortex", "Hearing conflict ('I cannot believe what I hear')"),
    "SBS_ECTO_DIENTE_ESMALTE": ("Dental enamel", "Not being allowed to bite conflict"),
    "SBS_MESO_NUE_DENTINA": ("Dentin and jawbone", "Not being able to bite conflict"),
    "SBS_ENDO_VEJIGA_SUBMUC": ("Bladder submucosa (trigone)", "Ugly conflict (Häßlicher Konflikt)"),
    "SBS_ECTO_VEJIGA_MUCOSA": ("Bladder transitional mucosa", "Territorial boundary marking conflict"),
    "SBS_MESO_NUE_GONADA_INTER": ("Testicular / ovarian interstitial tissue", "Profound loss conflict"),
    "SBS_ENDO_TERATOMA": ("Primitive germ cells (teratoma)", "Profound loss conflict (midbrain exception)"),
    "SBS_ENDO_PROSTATA": ("Prostate gland", "Ugly half-genital conflict"),
    "SBS_ECTO_UTERO_CUELLO": ("Uterine cervix", "Female sexual conflict / not being possessed"),
    "SBS_ENDO_TIROIDES": ("Thyroid acini", "Not-fast-enough morsel conflict"),
    "SBS_ENDO_ESOFAGO_INF": ("Esophagus lower third (adenoid)", "Inability to swallow the morsel conflict"),
    "SBS_MESO_NUE_GANGLIOS": ("Lymph nodes", "Mild self-devaluation conflict"),
    "SBS_ECTO_CORTEZA_MOTORA": ("Motor cortex / striated muscle innervation", "Motor conflict (not being able to escape or hold)"),
    "SBS_ECTO_MUCOSA_BUCAL": ("Oral mucosa", "Oral separation / morsel-mouth conflict"),
    "SBS_ECTO_MUCOSA_NASAL": ("Nasal mucosa", "Stink conflict ('this stinks / foreboding')"),
    "SBS_MESO_ANT_PLEURA_PERITONEO": ("Pleura and peritoneum", "Attack against chest or abdominal cavity"),
    "SBS_ECTO_ASMA_BRONQUIAL": ("Bronchial asthma constellation", "Territorial fear + cortical motor constellation"),
    "SBS_ECTO_PANCREAS_ALFA": ("Pancreatic alpha-islet cells (glucagon)", "Fear-disgust conflict"),
    "SBS_ECTO_CORNEA": ("Cornea", "Severe visual separation conflict"),
    "SBS_ECTO_CRISTALINO": ("Eye lens", "Very severe visual separation conflict"),
    "SBS_ENDO_UTERO_CUERPO": ("Endometrium (uterine corpus mucosa)", "Ugly half-genital / implantation conflict"),
    "SBS_MESO_TRONCO_MIOMETRIO": ("Myometrium (uterine smooth muscle)", "Self-devaluation of 'not being pregnant' (midbrain)"),
    "SBS_ECTO_TIROIDES_DUCT": ("Thyroid excretory ducts", "Powerlessness conflict ('hands are tied')"),
    "SBS_ECTO_ESOFAGO_SUP": ("Upper 2/3 esophagus (squamous)", "Not wanting to swallow conflict"),
    "SBS_ENDO_CONST_TRONCO": ("Brainstem constellation", "Double brainstem survival conflict"),
    "SBS_MESO_ANT_CONST_CEREBELO": ("Cerebellar constellation", "Bilateral cerebellum conflict"),
    "SBS_ECTO_CONST_TERRITORIAL": ("Territorial cortical constellation", "Bilateral temporal territorial conflicts"),
    "SBS_ECTO_BULIMIA_CONST": ("Bulimia constellation", "Territorial anger + fear-disgust constellation"),
}

CONST_DE_EN_MAP: Dict[str, tuple[str, str]] = {
    "CONST_GH_01_TRONCO_CONSTERNACION": ("Stammhirn-Konstellation (Konsterniertheit)", "Brainstem Constellation (Consternation / Disorientation)"),
    "CONST_GH_02_CEREBELO_MUERTE_EMOCIONAL": ("Kleinhirn-Konstellation (Emotionaler Tod — unbestätigt in 02_SBS_23)", "Cerebellar Constellation ('Emotional Death' — unverified direct link in 02_SBS_23)"),
    "CONST_GH_03_MEDULA_MEGALOMANIA": ("Marklager-Konstellation (Größenwahn)", "Cerebral Medulla Constellation (Megalomania)"),
    "CONST_GH_04_TERRITORIAL_MANIACO_DEPRESIVA": ("Schizophrene Revierbereichs-Konstellation (Manisch-depressiv / Waage)", "Territorial Manic-Depressive Constellation (Scale Principle)"),
    "CONST_GH_05_TERRITORIAL_POST_MORTAL": ("Postmortale Konstellation", "Post-Mortal Constellation"),
    "CONST_GH_06_TERRITORIAL_AGRESIVA_BIOMANIACA": ("Aggressiv-biomanische Konstellation", "Aggressive-Biomanic Constellation"),
    "CONST_GH_07_ASMA_BRONQUIAL": ("Bronchial-Asthma-Konstellation", "Bronchial Asthma Constellation"),
    "CONST_GH_08_ASMA_LARINGEO": ("Larynx-Asthma-Konstellation", "Laryngeal Asthma Constellation"),
    "CONST_GH_09_BULIMIA": ("Bulimie-Konstellation", "Bulimia Constellation"),
    "CONST_GH_10_AUDICION_STIMMENHOEREN": ("Auditorische Konstellation (Stimmenhören)", "Auditory Voices Constellation (Hearing Voices)"),
    "CONST_GH_11_VISUAL_PERSECUCION_RETINA": ("Visuelle Retina-Konstellation (Verfolgungswahn)", "Retinal Persecution Constellation (Paranoia)"),
    "CONST_GH_12_STOP_MADURACION": ("Ausreifungshemmung / Reifestopp (Revierbereichs-Konstellation)", "Territorial Maturation Arrest Constellation (Reifestop)"),
}


def main() -> None:
    sbs_data = json.loads((DATA_DIR / "sbs_matrix.json").read_text(encoding="utf-8"))["programas"]
    const_data = json.loads((DATA_DIR / "constellation_edges.json").read_text(encoding="utf-8"))["aristas"]

    missing_sbs = [p["sbs_id"] for p in sbs_data if p["sbs_id"] not in SBS_EN_MAP]
    missing_const = [c["constellation_id"] for c in const_data if c["constellation_id"] not in CONST_DE_EN_MAP]
    if missing_sbs or missing_const:
        raise ValueError(f"Faltan traducciones EN: sbs={missing_sbs}, const={missing_const}")

    graph: List[Dict[str, Any]] = [
        {
            "@id": "gh:ConceptScheme",
            "@type": "skos:ConceptScheme",
            "dcterms:title": {"de": "Germanische Heilkunde — Kanonisches Vokabular", "es": "Germanische Heilkunde (GH) — Vocabulario Canónico Multilingüe", "en": "Germanische Heilkunde (GH) — Canonical Multilingual Vocabulary"},
            "dcterms:license": "https://creativecommons.org/licenses/by/4.0/",
        }
    ]

    for c in CORE_CONCEPTS:
        node = {
            "@id": c["@id"],
            "@type": "skos:Concept",
            "skos:inScheme": {"@id": "gh:ConceptScheme"},
            "skos:prefLabel": c["pref"],
            "skos:altLabel": c["alt"],
            "skos:definition": {"es": c["scope"]},
        }
        if c["@id"] in ("gh:CaPhase", "gh:PclAPhase", "gh:Epicrisis", "gh:PclBPhase"):
            node["gh:epistemicScope"] = "GH-only"
        graph.append(node)

    for p in sbs_data:
        sid = p["sbs_id"]
        org_en, dhs_en = SBS_EN_MAP[sid]
        graph.append({
            "@id": f"gh:{sid}",
            "@type": "skos:Concept",
            "skos:inScheme": {"@id": "gh:ConceptScheme"},
            "skos:prefLabel": {
                "de": p["organo_tejido"]["nombre_de"],
                "es": p["organo_tejido"]["nombre_gh"],
                "en": org_en,
            },
            "gh:biologicalConflictLabel": {
                "de": p["dhs_conflicto_biologico"]["nombre_gh_de"],
                "es": p["dhs_conflicto_biologico"]["nombre_gh_es"],
                "en": dhs_en,
            },
            "gh:germLayer": p["hoja_embrionaria"],
            "gh:brainRelay": p["centro_cerebral"],
            "gh:sourceSha256": p["trazabilidad_fuente"]["sha256_literal"],
        })

    for ce in const_data:
        cid = ce["constellation_id"]
        c_de, c_en = CONST_DE_EN_MAP[cid]
        graph.append({
            "@id": f"gh:{cid}",
            "@type": "skos:Concept",
            "skos:inScheme": {"@id": "gh:ConceptScheme"},
            "skos:prefLabel": {
                "de": c_de,
                "es": ce["nombre_gh"],
                "en": c_en,
            },
            "gh:sbsPair": [ce["sbs_id_a"], ce["sbs_id_b"]],
            "gh:sourceSha256": ce["sha256_literal_fuente"],
        })

    doc = {
        "@context": {
            "gh": "https://gh-corpus.local/vocab#",
            "skos": "http://www.w3.org/2004/02/skos/core#",
            "dcterms": "http://purl.org/dc/terms/",
        },
        "paradigma": "Germanische Heilkunde (GH)",
        "languages": ["de", "en", "es"],
        "resumen": {
            "core_concepts": len(CORE_CONCEPTS),
            "sbs_aligned": len(sbs_data),
            "constellations_aligned": len(const_data),
        },
        "@graph": graph,
    }
    OUT_PATH.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SKOS_MULTILINGUAL_OK: core={len(CORE_CONCEPTS)} | sbs={len(sbs_data)} | const={len(const_data)} | size={OUT_PATH.stat().st_size}B")


if __name__ == "__main__":
    main()
