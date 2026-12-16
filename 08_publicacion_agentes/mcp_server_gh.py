#!/usr/bin/env python3
"""
Servidor MCP determinista para consulta verificada del corpus computable de la
Germanische Heilkunde (GH). Opera en modo lectura sobre `07_datasets_estructurados/`.
"""

from __future__ import annotations

import json
import os
import pathlib
import unicodedata
from functools import lru_cache
from typing import Any, Dict, List

from mcp.server.fastmcp import FastMCP

ROOT = pathlib.Path(os.environ.get("GH_CORPUS_ROOT", pathlib.Path(__file__).resolve().parent.parent))
CORPUS_02_DIR = ROOT / "02_corpus_hamer_reestructurado"
DATA_DIR = ROOT / "07_datasets_estructurados"

mcp = FastMCP("gh-corpus-server")

ADVERTENCIA_OBLIGATORIA = (
    "Datos documentales de la Germanische Heilkunde (GH). Toda aplicación clínica real "
    "exige verificar lateralidad biológica por aplauso, estado hormonal, cronología DHS/CL, "
    "El Síndrome (TCR) y posibles constelaciones cerebrales. "
    "Los nombres DHS en español y los términos alemanes de la matriz pueden ser glosas no literales: "
    "contrastar con 02_corpus_hamer_reestructurado/ antes de citarlos como textuales de Hamer."
)


def _norm(text: str) -> str:
    nfd = unicodedata.normalize("NFD", str(text or ""))
    return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn").lower().strip()


def _flat_values(obj: Any) -> str:
    """Extrae solo valores (sin claves JSON) para evitar falsos positivos al buscar."""
    if isinstance(obj, dict):
        return " ".join(_flat_values(v) for v in obj.values())
    if isinstance(obj, list):
        return " ".join(_flat_values(v) for v in obj)
    return str(obj or "")


@lru_cache(maxsize=1)
def _load_sbs() -> tuple[Dict[str, Any], ...]:
    data = json.loads((DATA_DIR / "sbs_matrix.json").read_text(encoding="utf-8"))
    return tuple(data.get("programas", []))


@lru_cache(maxsize=1)
def _load_bridge() -> Dict[str, Any]:
    data = json.loads((DATA_DIR / "ontology_bridge.jsonld").read_text(encoding="utf-8"))
    return {item["sbs_id"]: item for item in data.get("@graph", [])}


@lru_cache(maxsize=1)
def _load_cases() -> tuple[Dict[str, Any], ...]:
    lines = (DATA_DIR / "clinical_cases.jsonl").read_text(encoding="utf-8").splitlines()
    return tuple(json.loads(l) for l in lines if l.strip())


@lru_cache(maxsize=1)
def _load_constellations() -> tuple[Dict[str, Any], ...]:
    p = DATA_DIR / "constellation_edges.json"
    if not p.exists():
        return ()
    return tuple(json.loads(p.read_text(encoding="utf-8")).get("aristas", []))


@mcp.tool()
def consultar_sbs(query_o_id: str) -> Dict[str, Any]:
    """Busca programas SBS deterministas por `sbs_id`, órgano, término alemán o conflicto DHS (insensible a tildes)."""
    q = _norm(query_o_id)
    if not q:
        return {"error": "Debes indicar un identificador o término de búsqueda.", "advertencia_gh": ADVERTENCIA_OBLIGATORIA}
    matches = []
    for p in _load_sbs():
        hay = _norm(" ".join([
            p["sbs_id"],
            p["organo_tejido"]["nombre_gh"],
            p["organo_tejido"]["nombre_de"],
            p["organo_tejido"]["grupo_organico_monografia"],
            p["dhs_conflicto_biologico"]["nombre_gh_es"],
            p["dhs_conflicto_biologico"]["nombre_gh_de"],
            " ".join(p["dhs_conflicto_biologico"].get("railes_schienen_tipicos", [])),
            " ".join(
                str(v.get(k, ""))
                for v in p.get("curva_bifasica", {}).values() if isinstance(v, dict)
                for k in ("manifestacion_organica", "clinica_tipica")
            ),
        ]))
        if q in hay:
            matches.append(p)
    if not matches:
        return {
            "resultado": (
                "Sin coincidencias en el índice léxico de sbs_matrix.json (id, órgano, DHS, raíles, curva bifásica). "
                "Esto NO implica ausencia en el corpus de Hamer: consultar 02_corpus_hamer_reestructurado/."
            ),
            "advertencia_gh": ADVERTENCIA_OBLIGATORIA,
        }

    resp: Dict[str, Any] = {
        "total_coincidencias": len(matches),
        "programas": matches,
        "advertencia_gh": ADVERTENCIA_OBLIGATORIA,
    }
    if any(p["reglas_variables_gh"]["lateralidad_aplica"] for p in matches):
        resp["bifurcacion_obligatoria_consulta"] = (
            "Aplicar siempre test del aplauso antes de interpretar lateralidad: "
            "en Cerebelo, Sustancia Blanca y Corteza Sensitivo-Motora (Diestro: Izq=Madre/Hijo · Dcha=Pareja; Zurdo: inverso); "
            "en Corteza Territorial depende además de sexo, estado hormonal y constelaciones previas."
        )
    if any(p["hoja_embrionaria"] == "Ectodermo" for p in matches):
        resp["alerta_estado_hormonal"] = (
            "Ectodermo / Corteza Territorial: verificar si hay píldora anticonceptiva, menopausia, "
            "andropausia o embarazo (pueden invertir o desplazar el hemisferio cerebral implicado)."
        )
    resp["alerta_sindrome_tcr_y_constelacion"] = (
        "Verificar si existen Túbulos Colectores Renales activos (El Síndrome TCR agrava cualquier pcl-A) "
        "y descartar constelación bilateral si hay dos o más Focos de Hamer activos en hemisferios opuestos."
    )
    return resp


@mcp.tool()
def listar_por_hoja_embrionaria(hoja: str) -> Dict[str, Any]:
    """Lista los SBS pertenecientes a Endodermo, Mesodermo Antiguo, Mesodermo Nuevo o Ectodermo."""
    q = _norm(hoja)
    items = [
        {
            "sbs_id": p["sbs_id"],
            "organo": p["organo_tejido"]["nombre_gh"],
            "dhs": p["dhs_conflicto_biologico"]["nombre_gh_es"],
            "sha256_literal": p["trazabilidad_fuente"]["sha256_literal"],
        }
        for p in _load_sbs()
        if q and _norm(p["hoja_embrionaria"]).startswith(q)
    ]
    return {
        "hoja_embrionaria": hoja,
        "total": len(items),
        "programas": items,
        "advertencia_gh": ADVERTENCIA_OBLIGATORIA,
    }


@mcp.tool()
def consultar_puente_ontologico(sbs_id: str) -> Dict[str, Any]:
    """Devuelve mapeos anatómicos/taxonómicos verificados (FMA, MeSH, NCBITaxon) sin alterar causalidad GH."""
    bridge = _load_bridge()
    entry = bridge.get(sbs_id.strip())
    if not entry:
        return {"resultado": f"No existe entrada ontológica para {sbs_id}", "advertencia_gh": ADVERTENCIA_OBLIGATORIA}
    return {**entry, "advertencia_gh": ADVERTENCIA_OBLIGATORIA}


@mcp.tool()
def consultar_casos_clinicos(filtro: str = "", nivel_completitud: str = "todos") -> Dict[str, Any]:
    """Consulta `clinical_cases.jsonl` graduado (`evidencia_triple_completa`, `caso_parcial`, `referencia_historica`)."""
    f = _norm(filtro)
    lvl = _norm(nivel_completitud)
    out = []
    for c in _load_cases():
        if lvl != "todos" and _norm(c["nivel_completitud"]) != lvl:
            continue
        if f and f not in _norm(_flat_values(c)):
            continue
        out.append(c)
    return {"total": len(out), "casos": out, "advertencia_gh": ADVERTENCIA_OBLIGATORIA}


@mcp.tool()
def consultar_constelaciones(filtro_o_sbs_id: str = "") -> Dict[str, Any]:
    """Consulta el grafo de constelaciones cerebrales bihemisféricas por `sbs_id`, nombre o síntoma psíquico."""
    q = _norm(filtro_o_sbs_id)
    out = []
    for c in _load_constellations():
        hay = _norm(_flat_values(c))
        if not q or q in hay:
            out.append(c)
    return {
        "total": len(out),
        "constelaciones": out,
        "advertencia_gh": ADVERTENCIA_OBLIGATORIA,
    }


@mcp.tool()
def obtener_cita_literal(identificador: str) -> Dict[str, Any]:
    """Recupera la cita literal exacta y rango de líneas desde `02_corpus_hamer_reestructurado/` para un `case_id` o `sbs_id`."""
    ident = identificador.strip()
    if not ident:
        return {"error": "Debes indicar un case_id o sbs_id.", "advertencia_gh": ADVERTENCIA_OBLIGATORIA}

    for c in _load_cases():
        if c["case_id"] == ident:
            tr = c["trazabilidad_fuente"]
            fp = CORPUS_02_DIR / tr["archivo_origen"]
            if not fp.exists():
                return {"error": f"Archivo no hallado: {tr['archivo_origen']}", "advertencia_gh": ADVERTENCIA_OBLIGATORIA}
            lines = fp.read_text(encoding="utf-8").splitlines()
            s_idx = max(1, int(tr["linea_inicio"]))
            e_idx = min(len(lines), int(tr["linea_fin"]))
            extracto = "\n".join(lines[s_idx - 1 : e_idx])
            return {
                "identificador": ident,
                "tipo": "caso_clinico",
                "archivo_origen": tr["archivo_origen"],
                "linea_inicio": s_idx,
                "linea_fin": e_idx,
                "sha256_literal": tr["sha256_literal"],
                "texto_literal_02": extracto,
                "advertencia_gh": ADVERTENCIA_OBLIGATORIA,
            }

    for p in _load_sbs():
        if p["sbs_id"] == ident:
            tr = p["trazabilidad_fuente"]
            prov = tr.get("provenance_terminologica", {})
            citas: List[Dict[str, Any]] = []
            for campo in ("dhs_de", "organo_de"):
                info = prov.get(campo, {})
                arch = info.get("archivo")
                lin = info.get("linea")
                if arch and lin and (CORPUS_02_DIR / arch).exists():
                    lines = (CORPUS_02_DIR / arch).read_text(encoding="utf-8").splitlines()
                    s_idx = max(1, int(lin) - 1)
                    e_idx = min(len(lines), int(lin) + 2)
                    citas.append({
                        "campo": campo,
                        "estado": info.get("estado"),
                        "archivo": arch,
                        "linea_ancla": lin,
                        "extracto": "\n".join(lines[s_idx - 1 : e_idx]),
                    })
            return {
                "identificador": ident,
                "tipo": "sbs",
                "archivo_monografia": tr["archivo_origen"],
                "sha256_literal": tr["sha256_literal"],
                "citas_ancladas": citas,
                "advertencia_gh": ADVERTENCIA_OBLIGATORIA,
            }

    CONST_PASSAGE_ANCHORS = {
        "CONST_GH_01_TRONCO_CONSTERNACION": ("02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md", 718, 722, "lista_general_sintomas_compartida"),
        "CONST_GH_02_CEREBELO_MUERTE_EMOCIONAL": ("02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md", 718, 722, "lista_general_sintomas_compartida_sin_vinculo_cerebelo"),
        "CONST_GH_03_MEDULA_MEGALOMANIA": ("02_SBS_17_TESTICULOS_Y_OVARIOS.md", 214, 224, "pasaje_especifico"),
        "CONST_GH_04_TERRITORIAL_MANIACO_DEPRESIVA": ("02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md", 50, 62, "pasaje_especifico"),
        "CONST_GH_05_TERRITORIAL_POST_MORTAL": ("02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md", 184, 194, "pasaje_especifico"),
        "CONST_GH_06_TERRITORIAL_AGRESIVA_BIOMANIACA": ("02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md", 214, 224, "pasaje_especifico"),
        "CONST_GH_07_ASMA_BRONQUIAL": ("02_SBS_04_LARINGE_BRONQUIOS_Y_ASMA.md", 554, 566, "pasaje_compartido_asma_04"),
        "CONST_GH_08_ASMA_LARINGEO": ("02_SBS_04_LARINGE_BRONQUIOS_Y_ASMA.md", 554, 566, "pasaje_compartido_asma_04"),
        "CONST_GH_09_BULIMIA": ("01_BLOG_DR_HAMER_VOL_1_P10.md", 69, 97, "pasaje_especifico"),
        "CONST_GH_10_AUDICION_STIMMENHOEREN": ("02_SBS_14_OIDO_Y_TINNITUS.md", 216, 222, "pasaje_especifico"),
        "CONST_GH_11_VISUAL_PERSECUCION_RETINA": ("02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md", 484, 496, "pasaje_especifico"),
        "CONST_GH_12_STOP_MADURACION": ("02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md", 622, 638, "pasaje_especifico"),
    }

    for ce in _load_constellations():
        if ce["constellation_id"] == ident:
            arch, l_ini, l_fin, alcance = CONST_PASSAGE_ANCHORS.get(ident, (ce["fuente_archivo"], 30, 42, "fallback_cabecera"))
            fp = CORPUS_02_DIR / arch
            extracto = ""
            if fp.exists():
                lines = fp.read_text(encoding="utf-8").splitlines()
                s_idx = max(1, l_ini)
                e_idx = min(len(lines), l_fin)
                extracto = "\n".join(l for l in lines[s_idx - 1 : e_idx] if l.strip())
            return {
                "identificador": ident,
                "tipo": "constelacion",
                "nombre_gh": ce["nombre_gh"],
                "archivo_origen": arch,
                "linea_inicio": l_ini,
                "linea_fin": l_fin,
                "alcance_cita": alcance,
                "sha256_literal_fuente": ce["sha256_literal_fuente"],
                "fuentes_mecanismos_dinamicos": ce.get("fuentes_mecanismos_dinamicos", []),
                "estado_literalidad_corpus": ce.get("estado_literalidad_corpus", "documentado_en_corpus"),
                "texto_literal_02": extracto,
                "advertencia_gh": ADVERTENCIA_OBLIGATORIA,
            }

    return {"resultado": f"No se encontró el identificador {ident}", "advertencia_gh": ADVERTENCIA_OBLIGATORIA}


if __name__ == "__main__":
    mcp.run()
