#!/usr/bin/env python3
"""
Fase P1A — Grafo combinatorio de Constelaciones Cerebrales (`constellation_edges.json`,
`constellation_edges.parquet` y plantilla `sql/duckpgq_constellations.sql`).

Modela las constelaciones bihemisféricas de `02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md` como
aristas combinatorias entre 2+ `sbs_id` de `sbs_matrix.json`, verificando integridad referencial.
"""

from __future__ import annotations

import json
import pathlib
import re
from typing import Any, Dict, List

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT / "06_corpus_limpio_multilingue" / "02_sbs_limpios"
DATA_DIR = ROOT / "07_datasets_estructurados"
SQL_DIR = DATA_DIR / "sql"

# Combinatorias bihemisféricas verificadas en 02_SBS_23 y monografías asociadas
CONSTELLATION_EDGES: List[Dict[str, Any]] = [
    {
        "constellation_id": "CONST_GH_01_TRONCO_CONSTERNACION",
        "nombre_gh": "Constelación de Tronco Cerebral (Consternación / Desorientación)",
        "nivel_cerebral": "Tronco Cerebral (Endodermo)",
        "sbs_id_a": "SBS_ENDO_TCR",
        "sbs_id_b": "SBS_ENDO_ALVEOLOS",
        "hemisferios": "Bilateral en Tronco Cerebral (p. ej. ambos TCR o TCR + otro foco troncoencefálico)",
        "condicion_activacion": "Al menos 2 conflictos arcaicos de supervivencia activos simultáneamente en lados opuestos del Tronco.",
        "regla_balanza_y_masa": "Detiene parcialmente la progresión conflictual en consternación; riesgo edematoso grave si uno resuelve manteniendo TCR activo.",
        "manifestacion_psiquica": "Consterniertheit (consternación, perplejidad, desorientación espacial/temporal, bloqueo quieto).",
        "sentido_biologico_ubersinn": "Inmovilizar al individuo en un punto seguro ('quedarse quieto') frente a amenazas vitales simultáneas de huida/asfixia/hambre.",
        "fuente_archivo": "02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md",
    },
    {
        "constellation_id": "CONST_GH_02_CEREBELO_MUERTE_EMOCIONAL",
        "nombre_gh": "Constelación del Cerebelo ('Muerte Emocional' / Emotionaler Tod)",
        "nivel_cerebral": "Cerebelo (Mesodermo Antiguo)",
        "sbs_id_a": "SBS_MESO_ANT_DERMIS",
        "sbs_id_b": "SBS_MESO_ANT_MAMA_GLAND",
        "hemisferios": "Hemisferio cerebeloso izquierdo + Hemisferio cerebeloso derecho",
        "condicion_activacion": "Dos conflictos activos de ataque contra integridad o preocupación/pelea en el nido en ambos lados del Cerebelo.",
        "regla_balanza_y_masa": "Aplana la respuesta afectiva mientras ambos focos sigan activos en el Cerebelo.",
        "manifestacion_psiquica": "Emotionaler Tod (figura en la lista de 02_SBS_23:720; su vínculo textual específico al Cerebelo no consta literalmente en 02_SBS_23, aunque existe constelación de Cerebelo en otras fuentes del corpus).",
        "sentido_biologico_ubersinn": "No documentado explícitamente para Cerebelo en 02_SBS_23 (sí en síntesis secundarias).",
        "estado_literalidad_corpus": "no_documentado_explicitamente_en_02_sbs_23",
        "fuente_archivo": "02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md",
    },
    {
        "constellation_id": "CONST_GH_03_MEDULA_MEGALOMANIA",
        "nombre_gh": "Constelación de Sustancia Blanca (Megalomanía / Größenwahn)",
        "nivel_cerebral": "Sustancia Blanca Cerebral (Mesodermo Nuevo)",
        "sbs_id_a": "SBS_MESO_NUE_HUESOS",
        "sbs_id_b": "SBS_MESO_NUE_GONADA_INTER",
        "hemisferios": "Sustancia Blanca izquierda + Sustancia Blanca derecha",
        "condicion_activacion": "Dos o más desvalorizaciones (SWE) o pérdidas activas en hemisferios opuestos de Sustancia Blanca.",
        "regla_balanza_y_masa": "Desplaza el estado psíquico hacia sobrevaloración compensatoria mientras ambos focos están activos.",
        "manifestacion_psiquica": "Megalomanie (sentimiento exagerado de capacidad o invulnerabilidad compensatoria).",
        "sentido_biologico_ubersinn": "Compensar psíquicamente una doble desvalorización profunda para seguir actuando sin colapso.",
        "fuente_archivo": "02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md",
    },
    {
        "constellation_id": "CONST_GH_04_TERRITORIAL_MANIACO_DEPRESIVA",
        "nombre_gh": "Constelación Esquizofrénica Territorial (Balanza Maníaco-Depresiva)",
        "nivel_cerebral": "Corteza Territorial (Lóbulos Temporales Periinsulares)",
        "sbs_id_a": "SBS_ECTO_CORONARIAS_ART",
        "sbs_id_b": "SBS_ECTO_CORONARIAS_VEN",
        "hemisferios": "Lóbulo temporal derecho (masculino) + Lóbulo temporal izquierdo (femenino)",
        "condicion_activacion": "Un foco activo en zona territorial derecha y un segundo foco activo en zona territorial izquierda (incluye cierre hormonal).",
        "regla_balanza_y_masa": "Regla de la Balanza (Regel der Waage): domina manía si pesa más el foco izquierdo, o depresión si pesa más el derecho; frena acumulación mortal orgánica mientras ambos sigan activos.",
        "manifestacion_psiquica": "Alternancia o fijación maníaco-depresiva ('Hemisphären-Patt'); cuidado crítico al resolver un foco si la masa previa > 9 meses.",
        "sentido_biologico_ubersinn": "Detener la progresión ulcerosa orgánica potencialmente mortal mediante bloqueo bihemisférico ('Hemisphären-Patt').",
        "fuente_archivo": "02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md",
    },
    {
        "constellation_id": "CONST_GH_05_TERRITORIAL_POST_MORTAL",
        "nombre_gh": "Constelación Post-Mortal (Pensamiento Obsesivo sobre la Propia Muerte)",
        "nivel_cerebral": "Corteza Territorial (Lóbulos Temporales)",
        "sbs_id_a": "SBS_ECTO_CORONARIAS_VEN",
        "sbs_id_b": "SBS_ECTO_CORONARIAS_ART",
        "hemisferios": "Temporal izquierdo acentuado + Temporal derecho activo",
        "condicion_activacion": "Constelación territorial activa con acentuación en hemisferio izquierdo o adición de tercer conflicto territorial en lado izquierdo.",
        "regla_balanza_y_masa": "Depresión acompañada de miedo pánico/maníaco y pensamiento obsesivo post-mortal.",
        "manifestacion_psiquica": "Postmortales Zwangsdenken (verse en el ataúd, pensar obsesivamente en qué pasará con la familia tras morir; base de ideación suicida si se agrava).",
        "sentido_biologico_ubersinn": "Alerta extrema de supervivencia y proyección del clan ante doble pérdida/frustración territorial.",
        "fuente_archivo": "02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md",
    },
    {
        "constellation_id": "CONST_GH_06_TERRITORIAL_AGRESIVA_BIOMANIACA",
        "nombre_gh": "Constelación Agresiva-Biomaníaca",
        "nivel_cerebral": "Corteza Territorial Digestiva / Rectal-Biliar",
        "sbs_id_a": "SBS_ECTO_VIAS_BILIARES",
        "sbs_id_b": "SBS_ECTO_RECTO",
        "hemisferios": "Temporal derecho (Revierärger) + Temporal izquierdo (Identität)",
        "condicion_activacion": "Conflicto activo de contrariedad territorial (der.) + conflicto de identidad (izq.) con acentuación maníaca izquierda.",
        "regla_balanza_y_masa": "Mayor carga izquierda inclina la balanza hacia impulsividad agresiva biomaníaca.",
        "manifestacion_psiquica": "Irritabilidad agresiva súbita o descarga violenta (Strafdelikts-Disposition descrita en 02_SBS_23).",
        "sentido_biologico_ubersinn": "Movilizar agresividad extrema para defender o reconquistar territorio e identidad disputados.",
        "fuente_archivo": "02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md",
    },
    {
        "constellation_id": "CONST_GH_07_ASMA_BRONQUIAL",
        "nombre_gh": "Constelación de Asma Bronquial (Motora + Sensorial Territorial)",
        "nivel_cerebral": "Corteza Motora + Corteza Territorial Bronquial",
        "sbs_id_a": "SBS_ECTO_BRONQUIOS",
        "sbs_id_b": "SBS_ECTO_CORTEZA_MOTORA",
        "hemisferios": "Dos focos activos en hemisferios opuestos (uno en centro motor/sensorial izquierdo y otro en relé bronquial derecho)",
        "condicion_activacion": "Amenaza territorial (hemisferio derecho) combinada con foco cortical activo en hemisferio izquierdo (p. ej. susto-miedo motor/laríngeo), estando al menos uno en Epicrisis o ambos activos.",
        "regla_balanza_y_masa": "Crisis espiratoria prolongada durante la fase epileptoide mientras persiste la constelación cortical.",
        "manifestacion_psiquica": "Sobresalto respiratorio con espiración dificultada (Asma bronquial).",
        "sentido_biologico_ubersinn": "Coordinar espasmo bronquial y alerta cortical ante amenaza simultánea en dos frentes.",
        "fuente_archivo": "02_SBS_04_LARINGE_BRONQUIOS_Y_ASMA.md",
    },
    {
        "constellation_id": "CONST_GH_08_ASMA_LARINGEO",
        "nombre_gh": "Constelación de Asma Laríngeo",
        "nivel_cerebral": "Corteza Laríngea + Corteza Territorial Derecha",
        "sbs_id_a": "SBS_ECTO_LARINGE",
        "sbs_id_b": "SBS_ECTO_BRONQUIOS",
        "hemisferios": "Hemisferio izquierdo (Schreckangst / laringe) + Hemisferio derecho (Revier / conflicto cortical)",
        "condicion_activacion": "Susto-miedo activo o en Epicrisis en hemisferio izquierdo combinado con foco cortical activo en hemisferio derecho.",
        "regla_balanza_y_masa": "Produce dificultad inspiratoria (jadeo laríngeo) en la fase epileptoide.",
        "manifestacion_psiquica": "Disnea inspiratoria súbita (asma laríngeo).",
        "sentido_biologico_ubersinn": "Modular de golpe la entrada de aire ante doble amenaza territorial/susto.",
        "fuente_archivo": "02_SBS_04_LARINGE_BRONQUIOS_Y_ASMA.md",
    },
    {
        "constellation_id": "CONST_GH_09_BULIMIA",
        "nombre_gh": "Constelación de Bulimia (Hipoglucemia + Úlcera Gástrica)",
        "nivel_cerebral": "Corteza Territorial Derecha + Corteza Endocrina Izquierda",
        "sbs_id_a": "SBS_ECTO_ESTOMAGO_MENOR",
        "sbs_id_b": "SBS_ECTO_PANCREAS_ALFA",
        "hemisferios": "Hemisferio derecho (contrariedad territorial / curva menor) + Hemisferio izquierdo (miedo con asco / glucagón)",
        "condicion_activacion": "Combinación activa simultánea de conflicto de contrariedad territorial (úlcera gástrica) y miedo con asco (hipoglucemia por glucagón).",
        "regla_balanza_y_masa": "Forma simultáneamente una constelación esquizofrénica cortical de balanza alimentaria.",
        "manifestacion_psiquica": "Atracones por hipoglucemia seguidos de vómito reflejo por espasmo gástrico (Bulimie).",
        "sentido_biologico_ubersinn": "Compensar de inmediato la baja glucosa y expulsar el estímulo territorial indigesto.",
        "fuente_archivo": "02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md",
    },
    {
        "constellation_id": "CONST_GH_10_AUDICION_STIMMENHOEREN",
        "nombre_gh": "Constelación Auditiva (Escuchar Voces / Stimmenhören)",
        "nivel_cerebral": "Corteza Auditiva Bilateral",
        "sbs_id_a": "SBS_ECTO_OIDO_TINNITUS",
        "sbs_id_b": "SBS_ECTO_OIDO_TINNITUS",
        "hemisferios": "Corteza auditiva temporal derecha + Corteza auditiva temporal izquierda",
        "condicion_activacion": "Dos conflictos auditivos activos simultáneamente ('no puedo creer lo que oigo' por ambos oídos/fuentes).",
        "regla_balanza_y_masa": "En constelación cortical auditiva se manifiesta percepción interna de voces (Stimmenhören).",
        "manifestacion_psiquica": "Escuchar voces o diálogos internos ligados a los raíles acústicos de ambos DHS.",
        "sentido_biologico_ubersinn": "Mantener vigilancia acústica interna constante sobre ambas fuentes sonoras amenazantes.",
        "fuente_archivo": "02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md",
    },
    {
        "constellation_id": "CONST_GH_11_VISUAL_PERSECUCION_RETINA",
        "nombre_gh": "Constelación Visual de Retina (Manía Persecutoria / Verfolgungswahn)",
        "nivel_cerebral": "Corteza Visual / Retina Bilateral",
        "sbs_id_a": "SBS_ECTO_RETINA",
        "sbs_id_b": "SBS_ECTO_RETINA",
        "hemisferios": "Corteza visual occipital/retinal derecha + izquierda",
        "condicion_activacion": "Dos conflictos activos de 'miedo en la nuca' (Angst im Nacken) en ambos hemisferios.",
        "regla_balanza_y_masa": "Frena pérdida visual progresiva y desencadena hipervigilancia de peligro invisible por detrás.",
        "manifestacion_psiquica": "Verfolgungswahn (sensación de ser acechado o vigilado por la espalda).",
        "sentido_biologico_ubersinn": "Maximizar la alerta defensiva frente a múltiples peligros ocultos tras la espalda.",
        "fuente_archivo": "02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md",
    },
    {
        "constellation_id": "CONST_GH_12_STOP_MADURACION",
        "nombre_gh": "Constelación Cortical Territorial de Detención de Maduración (Ausreifungshemmung / Reifestop)",
        "nivel_cerebral": "Corteza Territorial Bilateral (Revierbereich — Infancia / Adolescencia)",
        "sbs_id_a": "SBS_ECTO_CORONARIAS_ART",
        "sbs_id_b": "SBS_ECTO_LARINGE",
        "hemisferios": "Dos relés activos en hemisferios opuestos del área territorial (Revierbereich: coronarias art./ven., laringe, bronquios, vías biliares, recto/vejiga)",
        "condicion_activacion": "Dos SBS corticales del área territorial (Revierbereich) activos simultáneamente en hemisferios opuestos antes de completar la maduración.",
        "regla_balanza_y_masa": "La edad madurativa queda detenida en la edad del 2º DHS mientras persista la constelación (aplica a Revierbereiche y también a Verfolgungswahn/áreas frontales según 02_SBS_23:624-636); el 3er conflicto (Rösselsprung) y la salida requieren considerar la Regla de la Balanza y posible curación pendiente (Hängende Heilung).",
        "manifestacion_psiquica": "Inmadurez cronológica detenida (Ausreifungshemmung / Reifestop).",
        "sentido_biologico_ubersinn": "Pausar el desarrollo madurativo mientras persiste la doble conflictividad territorial hasta lograr la conflictolisis segura.",
        "fuente_archivo": "02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md",
    },
]

DUCKPGQ_SQL = """-- Plantilla DuckDB 2.0+ con DuckPGQ sobre los artefactos Parquet de GH
-- Requisitos en entorno analítico:
--   INSTALL duckpgq FROM community;
--   LOAD duckpgq;
--   SET active_grammar_extensions = ['duckpgq'];

CREATE OR REPLACE TABLE sbs_nodes AS
SELECT * FROM read_parquet('../sbs_matrix.parquet');

CREATE OR REPLACE TABLE constellation_edges AS
SELECT * FROM read_parquet('../constellation_edges.parquet');

CREATE OR REPLACE PROPERTY GRAPH gh_graph
  VERTEX TABLES (
    sbs_nodes LABEL SBSProgram
  )
  EDGE TABLES (
    constellation_edges
      SOURCE KEY (sbs_id_a) REFERENCES sbs_nodes (sbs_id)
      DESTINATION KEY (sbs_id_b) REFERENCES sbs_nodes (sbs_id)
      LABEL FormsConstellation
  );

-- Consulta 1: Obtener todas las constelaciones posibles para un SBS concreto
SELECT *
FROM GRAPH_TABLE (gh_graph
  MATCH (a:SBSProgram)-[c:FormsConstellation]-(b:SBSProgram)
  WHERE a.sbs_id = 'SBS_ECTO_CORONARIAS_ART'
  COLUMNS (
    c.constellation_id,
    c.nombre_gh,
    a.organo_gh AS foco_a,
    b.organo_gh AS foco_b,
    c.manifestacion_psiquica,
    c.sha256_literal_fuente
  )
);
"""


def get_sha_for_clean_file(filename: str) -> str:
    txt = (CLEAN_DIR / filename).read_text(encoding="utf-8")
    m = re.search(r'^sha256_literal:\s*"([a-f0-9]{64})"', txt, flags=re.MULTILINE)
    if not m:
        raise ValueError(f"Sin sha256_literal en {filename}")
    return m.group(1)


def main() -> None:
    matrix = json.loads((DATA_DIR / "sbs_matrix.json").read_text(encoding="utf-8"))
    valid_sbs_ids = {p["sbs_id"] for p in matrix["programas"]}

    enriched: List[Dict[str, Any]] = []
    for edge in CONSTELLATION_EDGES:
        if edge["sbs_id_a"] not in valid_sbs_ids or edge["sbs_id_b"] not in valid_sbs_ids:
            raise ValueError(f"ID de SBS inválido en constelación {edge['constellation_id']}")
        es_bilateral = edge["sbs_id_a"] == edge["sbs_id_b"]
        es_asma = "ASMA" in edge["constellation_id"]
        es_territorial = "Corteza Territorial" in edge["nivel_cerebral"]
        rec = {
            **edge,
            "denominacion_paradigma": "Germanische Heilkunde (GH)",
            "estado_literalidad_corpus": edge.get("estado_literalidad_corpus", "documentado_en_corpus"),
            "tipo_arista": "bilateral_mismo_sbs" if es_bilateral else "combinatoria_inter_sbs",
            "fase_requerida": "ca_o_epicrisis_en_al_menos_uno" if es_asma else "ca_simultanea_bihemisferica",
            "mecanismos_dinamicos_gh": (
                "Regel der Waage (Balanza manía/depresión), Hemisphären-Patt, Consecutio, Rösselsprung (3er conflicto) y riesgo de Hängende Heilung."
                if es_territorial else
                "Constelación bihemisférica; evaluar Hängende Heilung y regla general de masa conflictual."
            ),
            "fuentes_mecanismos_dinamicos": (
                [
                    "02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md (Waage, Hemisphären-Patt, Reifestop L624-636)",
                    "01_BLOG_DR_HAMER_VOL_1_P03.md:193 (Consecutio)",
                    "01_AIDS_MYTHOS_P02.md:1407 / P06.md:392 (Rösselsprung)",
                    "01_BLOG_DR_HAMER_VOL_1_P04.md:1103 / P11.md:775 (Hängende Heilung)",
                ]
                if es_territorial else
                ["01_BLOG_DR_HAMER_VOL_1_P04.md:1103 (Hängende Heilung)"]
            ),
            "sha256_literal_fuente": get_sha_for_clean_file(edge["fuente_archivo"]),
        }
        enriched.append(rec)

    json_path = DATA_DIR / "constellation_edges.json"
    json_path.write_text(
        json.dumps(
            {
                "paradigma": "Germanische Heilkunde (GH)",
                "total_constelaciones": len(enriched),
                "aristas": enriched,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    parquet_path = DATA_DIR / "constellation_edges.parquet"
    df = pd.DataFrame(enriched)
    df.to_parquet(parquet_path, index=False)
    df_back = pd.read_parquet(parquet_path)
    if len(df_back) != len(enriched):
        raise RuntimeError("Fallo de paridad en constellation_edges.parquet")

    SQL_DIR.mkdir(parents=True, exist_ok=True)
    sql_path = SQL_DIR / "duckpgq_constellations.sql"
    sql_path.write_text(DUCKPGQ_SQL, encoding="utf-8")

    print(
        f"CONSTELLATION_GRAPH_OK: {len(enriched)} aristas combinatorias | "
        f"JSON={json_path.stat().st_size}B | PARQUET={parquet_path.stat().st_size}B | SQL={sql_path.stat().st_size}B"
    )


if __name__ == "__main__":
    main()
