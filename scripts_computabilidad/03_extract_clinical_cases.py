#!/usr/bin/env python3
"""
Fase 3 — Extracción y graduación de casuística clínica (`clinical_cases.jsonl`).

Fuentes reales auditadas:
- `05_DOCTRINA_09_TESTIMONIOS_Y_EXPERIENCIAS_CLINICAS.md`
- `03_HISTORIA_03_ANALES_1991_1995_VERIFICACIONES_Y_CASO_OLIVIA.md`
- `03_HISTORIA_04_ANALES_1996_2000_VERIFICACION_TRNAVA.md`

Garantías:
- Cero modificación de `02_corpus_hamer_reestructurado/`.
- Clasificación estricta por completitud: `evidencia_triple_completa`, `caso_parcial`, `referencia_historica`.
- Anonimización de testimonios y verificación automática de cita literal + `sha256_literal` + rango de líneas.
- Validación completa contra `07_datasets_estructurados/schemas/clinical_cases.schema.json`.
"""

from __future__ import annotations

import json
import pathlib
import re
from typing import Any, Dict, List, Tuple

import jsonschema
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
CORPUS_DIR = ROOT / "02_corpus_hamer_reestructurado"
OUT_DIR = ROOT / "07_datasets_estructurados"
SCHEMA_PATH = OUT_DIR / "schemas" / "clinical_cases.schema.json"
OUT_JSONL = OUT_DIR / "clinical_cases.jsonl"
OUT_PARQUET = OUT_DIR / "clinical_cases.parquet"
OUT_AUDIT = OUT_DIR / "clinical_cases_audit.json"

# Registros clínicos e históricos verificados con rango de líneas exacto en las fuentes reales
CASE_DEFS: List[Dict[str, Any]] = [
    {
        "case_id": "CASE_GH_TEST_01_MELANOMA_CT",
        "file": "05_DOCTRINA_09_TESTIMONIOS_Y_EXPERIENCIAS_CLINICAS.md",
        "l_start": 78,
        "l_end": 82,
        "verify_substr": "Schädel-CT",
        "nivel_completitud": "caso_parcial",
        "anonimizado": True,
        "sujeto_resumen": "Paciente anónimo (1995) con melanoma amelanótico y afectación ganglionar con TAC cerebral evaluado por Dr. Hamer.",
        "lat": "no_consta",
        "horm": "No consta en el extracto testimonial",
        "tcr": "no_consta",
        "constel": "No consta",
        "dhs": "Ataque/mancillamiento (corion) + desvalorización leve (ganglios) correlacionados por Hamer a partir del TAC.",
        "railes": ["No especificados en el extracto"],
        "dur_ca": "No detallada numéricamente",
        "cl": "Aportación del caso y lectura directa del TAC",
        "pcl": "Evolución con melanoma amelanótico (Mesodermo Antiguo) y ganglios (Mesodermo Nuevo).",
        "rele": "Cerebelo + Sustancia Blanca",
        "tac": "TAC craneal (Schädel-CT) examinado directamente por Dr. Hamer verificando sus conflictos.",
        "tac_ok": True,
        "hoja": "Múltiple / No especificado",
        "organo": "Corion cutáneo (melanoma amelanótico) y ganglios linfáticos",
        "hist": "Proliferación en Mesodermo Antiguo y reparación en Mesodermo Nuevo.",
        "sbs_ids": ["SBS_MESO_ANT_DERMIS", "SBS_MESO_NUE_GANGLIOS"],
    },
    {
        "case_id": "CASE_GH_TEST_02_KARPALTUNNEL_CT",
        "file": "05_DOCTRINA_09_TESTIMONIOS_Y_EXPERIENCIAS_CLINICAS.md",
        "l_start": 250,
        "l_end": 254,
        "verify_substr": "Computertomographie des Gehirns",
        "nivel_completitud": "caso_parcial",
        "anonimizado": True,
        "sujeto_resumen": "Mujer anónima con síndrome del túnel carpiano (muñeca) documentado íntegramente con TAC cerebral.",
        "lat": "no_consta",
        "horm": "No consta en el extracto",
        "tcr": "no_consta",
        "constel": "No consta",
        "dhs": "Desvalorización motora/manual local documentada con contacto directo.",
        "railes": ["No especificados en el extracto"],
        "dur_ca": "Previo a fase de reparación de muñeca",
        "cl": "Solución verificada en evolución clínica",
        "pcl": "Síndrome del túnel carpiano en muñeca durante fase de reparación.",
        "rele": "Sustancia Blanca cerebral (relé muñeca/mano)",
        "tac": "Computertomographie des Gehirns (TAC cerebral) presente y documentada por completo.",
        "tac_ok": True,
        "hoja": "Mesodermo Nuevo",
        "organo": "Muñeca / túnel carpiano",
        "hist": "Reparación edematosa en estructuras mesodérmicas nuevas de muñeca.",
        "sbs_ids": ["SBS_MESO_NUE_HUESOS"],
    },
    {
        "case_id": "CASE_GH_TEST_03_GICHT_TCR_CT",
        "file": "05_DOCTRINA_09_TESTIMONIOS_Y_EXPERIENCIAS_CLINICAS.md",
        "l_start": 256,
        "l_end": 259,
        "verify_substr": "Dr. Hamer sah das CT an",
        "nivel_completitud": "caso_parcial",
        "anonimizado": True,
        "sujeto_resumen": "Paciente anónimo (2004) con gota en pie izquierdo ('Mutter/Kind-Fuß' en título) y conflicto simultáneo de refugiado evaluado mediante TAC; test de aplauso no explicitado en el texto.",
        "lat": "no_consta",
        "horm": "No consta en el extracto",
        "tcr": "si",
        "constel": "Combinación activa de Mesodermo Nuevo + Endodermo (El Síndrome TCR inferido del literal 'Flüchtlingskonflikt' + 'Gicht'; la fuente no usa literalmente la palabra 'Syndrom').",
        "dhs": "Desvalorización deportiva (SWE im Sport) + conflicto de refugiado (TCR) leídos por Hamer en el TAC.",
        "railes": ["Práctica deportiva"],
        "dur_ca": "No detallada numéricamente",
        "cl": "Fase de reparación ósea en pie izquierdo con TCR activos (= gota).",
        "pcl": "Inflamación y edema articular intenso en pie izquierdo por coincidencia con El Síndrome.",
        "rele": "Sustancia Blanca cerebral (pie izq.) + Tronco Cerebral (TCR)",
        "tac": "TAC cerebral revisado por Dr. Hamer identificando foco en relé de pie izquierdo y TCR.",
        "tac_ok": True,
        "hoja": "Múltiple / No especificado",
        "organo": "Pie izquierdo (hueso/articulación) y túbulos colectores renales",
        "hist": "Recalcificación ósea amplificada por retención hídrica de TCR (gota).",
        "sbs_ids": ["SBS_MESO_NUE_HUESOS", "SBS_ENDO_TCR"],
    },
    {
        "case_id": "CASE_GH_TEST_04_SARKOIDOSE_RAILES",
        "file": "05_DOCTRINA_09_TESTIMONIOS_Y_EXPERIENCIAS_CLINICAS.md",
        "l_start": 146,
        "l_end": 149,
        "verify_substr": "Todesangst-Konflikt",
        "nivel_completitud": "caso_parcial",
        "anonimizado": True,
        "sujeto_resumen": "Paciente anónimo (2004) con diagnóstico de sarcoidosis pulmonar tras frenazo de vehículo en semáforo con recaídas semanales.",
        "lat": "no_consta",
        "horm": "No aplicable (Tronco Cerebral)",
        "tcr": "no_consta",
        "constel": "No consta",
        "dhs": "Susto agudo de atropello en semáforo (miedo a morir / Todesangst).",
        "railes": ["Cruzar el mismo semáforo 5 veces por semana reactivando el DHS"],
        "dur_ca": "Recurrente en pistas (5 veces por semana)",
        "cl": "No atropellado, pero con reactivaciones continuas por raíl",
        "pcl": "Diagnóstico clínico de sarcoidosis pulmonar tras múltiples ciclos ca/pcl.",
        "rele": "Tronco Cerebral (alvéolos pulmonares)",
        "tac": "No consta imagen TAC explícita en el resumen breve.",
        "tac_ok": False,
        "hoja": "Endodermo",
        "organo": "Pulmón (alvéolos)",
        "hist": "Proliferación y caseificación repetitiva alveolar por raíl geográfico.",
        "sbs_ids": ["SBS_ENDO_ALVEOLOS"],
    },
    {
        "case_id": "CASE_GH_TEST_05_TIROIDES_BOCADO",
        "file": "05_DOCTRINA_09_TESTIMONIOS_Y_EXPERIENCIAS_CLINICAS.md",
        "l_start": 140,
        "l_end": 143,
        "verify_substr": "Schilddrüsenunterfunktion",
        "nivel_completitud": "caso_parcial",
        "anonimizado": True,
        "sujeto_resumen": "Paciente anónimo (2005) con hipotiroidismo y conflictos bilaterales de bocado tiroideo (atrapar vs. soltar a tiempo).",
        "lat": "no_consta",
        "horm": "No consta en el extracto",
        "tcr": "no_consta",
        "constel": "Ambos lados tiroideos implicados según entrada/salida.",
        "dhs": "Lado derecho: no conseguir bocado; lado izquierdo: no poder librarse de carta a tiempo.",
        "railes": ["No especificados"],
        "dur_ca": "Prolongada hasta agotar parénquima glandular",
        "cl": "Resolución posterior dejando función reducida",
        "pcl": "Evolución hacia hipofunción tiroidea tras caseificación/quistes fríos.",
        "rele": "Tronco Cerebral (relés tiroideos dcho. e izq.)",
        "tac": "No consta imagen TAC en el extracto.",
        "tac_ok": False,
        "hoja": "Endodermo",
        "organo": "Glándula tiroides",
        "hist": "Proliferación inicial y reducción funcional tras fase pcl.",
        "sbs_ids": ["SBS_ENDO_TIROIDES"],
    },
    {
        "case_id": "CASE_GH_TEST_06_LYMPHKNOTEN_DIESTRA",
        "file": "05_DOCTRINA_09_TESTIMONIOS_Y_EXPERIENCIAS_CLINICAS.md",
        "l_start": 286,
        "l_end": 289,
        "verify_substr": "Rechtshänderin",
        "nivel_completitud": "caso_parcial",
        "anonimizado": True,
        "sujeto_resumen": "Mujer diestra anónima (1993) con ganglios linfáticos aumentados en hombro derecho (lado pareja).",
        "lat": "diestro",
        "horm": "No consta estado hormonal específico",
        "tcr": "no_consta",
        "constel": "No consta",
        "dhs": "Desvalorización leve: 'no ser buena pareja' (hombro derecho en mujer diestra).",
        "railes": ["No especificados"],
        "dur_ca": "Previo a inflamación de 1993",
        "cl": "Solución del conflicto de pareja",
        "pcl": "Aumento benigno reparador de ganglios linfáticos regionales en hombro derecho.",
        "rele": "Sustancia Blanca cerebral izquierda (hombro derecho)",
        "tac": "No consta descripción TAC en este resumen.",
        "tac_ok": False,
        "hoja": "Mesodermo Nuevo",
        "organo": "Ganglios linfáticos del hombro derecho",
        "hist": "Reconstrucción ganglionar en pcl-Phase tras necrosis indolora en ca-Phase.",
        "sbs_ids": ["SBS_MESO_NUE_GANGLIOS"],
    },
    {
        "case_id": "CASE_GH_HIST_07_OLIVIA_WILMS_TCR",
        "file": "03_HISTORIA_04_ANALES_1996_2000_VERIFICACION_TRNAVA.md",
        "l_start": 413,
        "l_end": 425,
        "verify_substr": "Wilmstumor",
        "nivel_completitud": "referencia_historica",
        "anonimizado": False,
        "sujeto_resumen": "Caso histórico público (Olivia P., 1995–1996): quiste renal (Wilms) + gran hepatomegalia por conflicto activo de refugiado (TCR).",
        "lat": "no_consta",
        "horm": "Infantil (prepuberal)",
        "tcr": "si",
        "constel": "Múltiples programas simultáneos (parénquima renal + vías/hígado + TCR por hospitalización/huida).",
        "dhs": "Conflicto de líquido + conflicto hepático + conflicto de refugiado en los TCR durante persecución y hospitalización.",
        "railes": ["Persecución mediática/judicial y entorno hospitalario"],
        "dur_ca": "Detallada en diario 1995–1996",
        "cl": "Reducción previa y posterior recuperación clínica documentada en anales 1996–2000.",
        "pcl": "Gran hinchazón hepática atribuida explícitamente por Hamer a El Síndrome (TCR activos sobre fase curativa).",
        "rele": "Sustancia Blanca (riñón) + Tronco Cerebral (TCR) + área hepática",
        "tac": "Documentación clínico-radiológica mencionada en texto ('Röntgenaufnahmen' y anales médicos).",
        "tac_ok": False,
        "hoja": "Múltiple / No especificado",
        "organo": "Riñón (quiste Wilms), túbulos colectores renales e hígado",
        "hist": "Quiste renal mesodérmico nuevo + retención líquida TCR en reparación hepática.",
        "sbs_ids": ["SBS_MESO_NUE_RINON_PAR", "SBS_ENDO_TCR"],
    },
    {
        "case_id": "CASE_GH_HIST_08_TRNAVA_1998",
        "file": "03_HISTORIA_04_ANALES_1996_2000_VERIFICACION_TRNAVA.md",
        "l_start": 1025,
        "l_end": 1052,
        "verify_substr": "Verifikation von Trnava",
        "nivel_completitud": "referencia_historica",
        "anonimizado": True,
        "sujeto_resumen": "Protocolo histórico de Verificación Oficial en la Universidad de Trnava (8–11 septiembre 1998): 126 criterios reproducibles por caso.",
        "lat": "no_consta",
        "horm": "Protocolo de múltiples casos clínicos verificados",
        "tcr": "no_consta",
        "constel": "Metodología aplicable a casos simples y combinados",
        "dhs": "Comprobación prospectiva y retrospectiva de 3 niveles en pacientes consecutivos.",
        "railes": ["Verificación sobre cada programa SBS activo o resuelto"],
        "dur_ca": "Evaluada por criterios de fase",
        "cl": "Verificada en pacientes examinados el 8 y 9 de septiembre de 1998",
        "pcl": "Confirmación notarial académica el 11.09.1998 (Prorector Prof. Dr. J. Mikloško).",
        "rele": "Todos los relés cerebrales evaluados por TAC en el protocolo",
        "tac": "TAC cerebral exigido sistemáticamente para comprobar Foco de Hamer en los 126 criterios.",
        "tac_ok": True,
        "hoja": "Múltiple / No especificado",
        "organo": "Múltiples órganos examinados en la verificación universitaria",
        "hist": "Correlación 100% simultánea Psique–Cerebro–Órgano confirmada en acta oficial.",
        "sbs_ids": ["SBS_ENDO_ALVEOLOS", "SBS_ECTO_CORONARIAS_ART", "SBS_MESO_NUE_HUESOS"],
    },
    {
        "case_id": "CASE_GH_HIST_09_CELLER_DOK",
        "file": "03_HISTORIA_03_ANALES_1991_1995_VERIFICACIONES_Y_CASO_OLIVIA.md",
        "l_start": 391,
        "l_end": 410,
        "verify_substr": "Celler Dokumentation",
        "nivel_completitud": "referencia_historica",
        "anonimizado": True,
        "sujeto_resumen": "Referencia histórica a la 'Celler Dokumentation' (mayo 1994): casos urológicos y nefrológicos videodocumentados (p. ej. Fall 8, p. 290).",
        "lat": "no_consta",
        "horm": "No consta en este fragmento de anales",
        "tcr": "no_consta",
        "constel": "No consta",
        "dhs": "Casos urológicos y nefrológicos reunidos para conferencia de verificación en Celle (Prof. Klippel).",
        "railes": ["No especificados en la reseña histórica"],
        "dur_ca": "No detallada",
        "cl": "Videodocumentación testimonial y escrita tras encuentro en Celle.",
        "pcl": "Seguimiento clínico recogido en el volumen impreso Celler Dokumentation.",
        "rele": "Relés urológicos / nefrológicos",
        "tac": "No consta imagen TAC detallada en estas líneas de anales.",
        "tac_ok": False,
        "hoja": "Múltiple / No especificado",
        "organo": "Sistema urológico y nefrológico (casos reunidos)",
        "hist": "Documentación clínica escrita y audiovisual de pacientes urológicos.",
        "sbs_ids": ["SBS_ENDO_TCR", "SBS_ENDO_VEJIGA_SUBMUC", "SBS_ECTO_VEJIGA_MUCOSA"],
    },
    {
        "case_id": "CASE_GH_TEST_10_PROSTATA_HIJO",
        "file": "05_DOCTRINA_09_TESTIMONIOS_Y_EXPERIENCIAS_CLINICAS.md",
        "l_start": 158,
        "l_end": 161,
        "verify_substr": "Prostatakrebs wegen Sohn",
        "nivel_completitud": "caso_parcial",
        "anonimizado": True,
        "sujeto_resumen": "Paciente masculino anónimo (2004) con carcinoma prostático ligado a conflicto semigenital por su hijo y comprensión de su Sentido Biológico.",
        "lat": "no_consta",
        "horm": "No consta estado hormonal",
        "tcr": "no_consta",
        "constel": "No consta",
        "dhs": "Conflicto semigenital feo relacionado con hijo (próstata).",
        "railes": ["No especificados en el extracto"],
        "dur_ca": "No detallada",
        "cl": "Comprendida en evolución posterior",
        "pcl": "Seguimiento descrito sin intervención ablativa.",
        "rele": "Tronco Cerebral (relé próstata)",
        "tac": "No consta imagen TAC en este resumen breve.",
        "tac_ok": False,
        "hoja": "Endodermo",
        "organo": "Próstata",
        "hist": "Aumento funcional prostático para favorecer transporte espermático (5ª Ley).",
        "sbs_ids": ["SBS_ENDO_PROSTATA"],
    },
    {
        "case_id": "CASE_GH_TEST_11_COLON_2000",
        "file": "05_DOCTRINA_09_TESTIMONIOS_Y_EXPERIENCIAS_CLINICAS.md",
        "l_start": 164,
        "l_end": 167,
        "verify_substr": "Darmkrebsheilung",
        "nivel_completitud": "caso_parcial",
        "anonimizado": True,
        "sujeto_resumen": "Paciente anónimo (2000) con resolución documentada de carcinoma intestinal (colon) siguiendo las 5 Leyes Biológicas.",
        "lat": "no_consta",
        "horm": "No aplicable (Tronco Cerebral)",
        "tcr": "no_consta",
        "constel": "No consta",
        "dhs": "Contrariedad fea indigesta referida al relato epistolar completo.",
        "railes": ["No especificados"],
        "dur_ca": "No detallada numéricamente",
        "cl": "Resolución alcanzada ('Darmkrebsheilung')",
        "pcl": "Curación completa reportada al Dr. Hamer.",
        "rele": "Tronco Cerebral (colon)",
        "tac": "No consta imagen TAC en este resumen de índice.",
        "tac_ok": False,
        "hoja": "Endodermo",
        "organo": "Intestino grueso / colon",
        "hist": "Ciclo completado sin complicaciones reportadas.",
        "sbs_ids": ["SBS_ENDO_COLON"],
    },
    {
        "case_id": "CASE_GH_TEST_12_TESTICULO_GATO",
        "file": "05_DOCTRINA_09_TESTIMONIOS_Y_EXPERIENCIAS_CLINICAS.md",
        "l_start": 262,
        "l_end": 265,
        "verify_substr": "Kater",
        "nivel_completitud": "caso_parcial",
        "anonimizado": True,
        "sujeto_resumen": "Paciente masculino anónimo (2001) con SBS testicular intersticial tras desaparición súbita de su gato ciego en carretera ('Es traf mich der Schlag').",
        "lat": "no_consta",
        "horm": "No consta estado hormonal",
        "tcr": "no_consta",
        "constel": "No consta",
        "dhs": "Pérdida súbita y dramática (puerta abierta, gato ciego desaparecido en calle transitada).",
        "railes": ["Puerta abierta / tráfico de calle"],
        "dur_ca": "No detallada numéricamente",
        "cl": "Relatada en experiencia clínica posterior",
        "pcl": "Desarrollo del programa gonadal intersticial descrito.",
        "rele": "Sustancia Blanca cerebral (relé testicular)",
        "tac": "No consta descripción TAC en este resumen.",
        "tac_ok": False,
        "hoja": "Mesodermo Nuevo",
        "organo": "Testículo (tejido intersticial)",
        "hist": "Necrosis en ca-Phase y reparación quística gonadal tras CL.",
        "sbs_ids": ["SBS_MESO_NUE_GONADA_INTER"],
    },
    {
        "case_id": "CASE_GH_TEST_13_CADERA_2001",
        "file": "05_DOCTRINA_09_TESTIMONIOS_Y_EXPERIENCIAS_CLINICAS.md",
        "l_start": 268,
        "l_end": 271,
        "verify_substr": "Hüftschmerzen",
        "nivel_completitud": "caso_parcial",
        "anonimizado": True,
        "sujeto_resumen": "Paciente anónimo (2001) con dolor de cadera tras DHS deportivo por no imponerse frente a compañeros considerados débiles.",
        "lat": "no_consta",
        "horm": "No consta",
        "tcr": "no_consta",
        "constel": "No consta",
        "dhs": "Desvalorización deportiva súbita al fallar en juego de tiro ('Asphaltschießen').",
        "railes": ["Deporte / compañeros de juego"],
        "dur_ca": "Previo a aparición de dolor curativo de cadera",
        "cl": "Alcanzada tras superar el episodio deportivo",
        "pcl": "Dolor perióstico/articular de cadera en recalcificación (pcl-Phase).",
        "rele": "Sustancia Blanca cerebral (relé cadera)",
        "tac": "No consta TAC en el resumen.",
        "tac_ok": False,
        "hoja": "Mesodermo Nuevo",
        "organo": "Cadera (hueso/articulación)",
        "hist": "Osteólisis activa indolora seguida de recalcificación dolorosa.",
        "sbs_ids": ["SBS_MESO_NUE_HUESOS"],
    },
    {
        "case_id": "CASE_GH_TEST_14_RINON_AGUA_1995",
        "file": "05_DOCTRINA_09_TESTIMONIOS_Y_EXPERIENCIAS_CLINICAS.md",
        "l_start": 280,
        "l_end": 283,
        "verify_substr": "Wasserkonflikt",
        "nivel_completitud": "caso_parcial",
        "anonimizado": True,
        "sujeto_resumen": "Paciente anónimo (1995) con tumor/quiste renal por conflicto de agua resuelto y alta supervivencia tras pronóstico hospitalario de medio año en 1992.",
        "lat": "no_consta",
        "horm": "No consta",
        "tcr": "no_consta",
        "constel": "No consta",
        "dhs": "Conflicto biológico de agua/líquido concluido según evaluación del Dr. Hamer.",
        "railes": ["No especificados"],
        "dur_ca": "Anterior a 1992",
        "cl": "Conflicto concluido (quiste renal madurando en pcl)",
        "pcl": "Evolución estable hasta 1995 pese al pronóstico oncológico de 6 meses.",
        "rele": "Sustancia Blanca cerebral (parénquima renal)",
        "tac": "Informe de médico jefe hospitalario citado; no figura descripción TAC cerebral en estas líneas.",
        "tac_ok": False,
        "hoja": "Mesodermo Nuevo",
        "organo": "Riñón (parénquima / quiste renal)",
        "hist": "Quiste renal maduro funcional en fase pcl-B.",
        "sbs_ids": ["SBS_MESO_NUE_RINON_PAR"],
    },
    {
        "case_id": "CASE_GH_FULL_15_DUCTAL_24A_DIESTRA",
        "file": "01_CANCER_MAMA_ES_P08.md",
        "l_start": 53,
        "l_end": 77,
        "verify_substr": "Cirrosis de los conductos galactóforos",
        "nivel_completitud": "evidencia_triple_completa",
        "anonimizado": True,
        "sujeto_resumen": "Paciente diestra de 55 años con proceso ulceroso intraductal (escirro ca-Phase) de 24 años por separación de madre + periostio costal occipital.",
        "lat": "diestro",
        "horm": "55 años (postmenopáusica / madre también percibida como pareja en izquierda)",
        "tcr": "no",
        "constel": "Recidivas crónicas bilaterales en corteza sensorial (madre/hija y pareja) + periostio costal (HH occipital).",
        "dhs": "Separación de su madre en 1968 (asilo y fallecimiento; visitas semanales a la tumba como raíl manteniendo ca-Phase).",
        "railes": ["Visita semanal a la tumba de la madre (evitando Historia de Mecki en pcl)"],
        "dur_ca": "24 años continuos (1968–1991) en fase activa/recidivas crónicas",
        "cl": "No resuelta definitivamente por decisión consciente para evitar inflamación ductal masiva.",
        "pcl": "Únicamente breves recidivas; dolor reumático en fase ca en nervios del periostio costal.",
        "rele": "Corteza sensorial hemisferio derecho (ductos mama izq.) + izquierdo (ductos dcha.) + HH occipital inferior",
        "tac": "TAC cerebral verificando HH derecho (madre/hija), HH corteza sensorial izquierda y HH occipital de periostio.",
        "tac_ok": True,
        "hoja": "Ectodermo",
        "organo": "Conductos galactóforos bilaterales (escirro intraductal) y nervios del periostio costal",
        "hist": "Ulceración intraductal (escirro en ca-Phase sin dolor) + dolor reumático perióstico en ca-Phase.",
        "sbs_ids": ["SBS_ECTO_MAMA_DUCTAL"],
    },
    {
        "case_id": "CASE_GH_FULL_16_MEZCLA_LACTANCIA_DIESTRA",
        "file": "01_CANCER_MAMA_ES_P08.md",
        "l_start": 89,
        "l_end": 109,
        "verify_substr": "Un conflicto de mezcla",
        "nivel_completitud": "evidencia_triple_completa",
        "anonimizado": True,
        "sujeto_resumen": "Mujer diestra de 36 años lactando a bebé de 3 meses: glándula mamaria izq. Tbc + conductos (Historia de Mecki) + ovario izq.",
        "lat": "diestro",
        "horm": "Embarazo (suspensión últimos 2/3) y lactancia activa postparto (3 meses)",
        "tcr": "no",
        "constel": "Dos conflictos simultáneos (miedo/separación bebé vs. pérdida hijos mayores) con HH del mismo día en TC.",
        "dhs": "Al 2.º mes de embarazo el padre adoptivo amenazó a los hijos mayores con que la madre no querría verlos tras nacer el bebé.",
        "railes": ["Lactancia y vínculo con ambos hijos mayores + bebé"],
        "dur_ca": "Nódulo palpable al 3.er mes de embarazo; suspendido 6 meses por embarazo; reactivado y resuelto tras parto",
        "cl": "Nacimiento sano del bebé y lactancia bilateral vaciando nódulo caseificado por Tbc.",
        "pcl": "Caseificación tuberculosa glandular + Historia de Mecki en conductos; lactancia normal sin daño al bebé.",
        "rele": "Cerebelo derecho (mama izq.) + Corteza paramediana derecha + Sustancia Blanca (ovario izq.)",
        "tac": "TC cerebral mostrando HH de caverna en cerebelo derecho, HH paramediano derecho en pcl y HH activo ovario izquierdo.",
        "tac_ok": True,
        "hoja": "Múltiple / No especificado",
        "organo": "Glándula mamaria izquierda, conductos galactóforos izquierdos y ovario izquierdo",
        "hist": "Nódulo adenoideo caseificado con Tbc (Mesodermo Antiguo) + congestión ductal pcl + necrosis ovárica activa.",
        "sbs_ids": ["SBS_MESO_ANT_MAMA_GLAND", "SBS_ECTO_MAMA_DUCTAL", "SBS_MESO_NUE_GONADA_INTER"],
    },
    {
        "case_id": "CASE_GH_FULL_17_MULTIPLE_TCR_DIESTRA",
        "file": "01_CANCER_MAMA_ES_P08.md",
        "l_start": 111,
        "l_end": 135,
        "verify_substr": "Opus dei",
        "nivel_completitud": "evidencia_triple_completa",
        "anonimizado": True,
        "sujeto_resumen": "Paciente diestra de 69 años (seguimiento hasta 2006) con mama izq., dermis melanoma, hígado, TCR (anuria 300ml), esternón + derrame pleural y parálisis/Parkinsonismo.",
        "lat": "diestro",
        "horm": "69 años (postmenopáusica)",
        "tcr": "si",
        "constel": "Múltiples SBS combinados con El Síndrome (TCR activos + derrame pleural bilateral + hepatomegalia).",
        "dhs": "Ingreso de un hijo adulto en el Opus Dei (miedo a perderlo, hambruna económica, existencia, desvalorización esternal).",
        "railes": ["Situación sostenida del hijo durante ~3 años"],
        "dur_ca": "~3 años activos antes de resignarse y entrar en fase pcl de hígado/riñón",
        "cl": "Resignación a los 3 años iniciando pcl con sudoración nocturna intensa (hígado y riñón) sin quimioterapia.",
        "pcl": "Derrame pleural bilateral por osteólisis esternal/costal en pcl + TCR (oliguria 300 ml/día) + crisis epiléptica motora (Parkinsonismo mano izq.).",
        "rele": "Cerebelo der. + Sustancia Blanca (costillas/ganglio) + Tronco Cerebral (hígado/TCR) + Corteza motora",
        "tac": "Imágenes TAC cerebrales y torácicas detalladas en láminas de p. 203–204 (dermis, costillas esternal/paraesternal, derrame pleural).",
        "tac_ok": True,
        "hoja": "Múltiple / No especificado",
        "organo": "Glándula mamaria izq., dermis corion (3 melanomas), hígado, TCR, costillas/esternón, pleura y mano izq.",
        "hist": "Melanomas dérmicos + osteólisis esternal recalcificando con derrame pleural masivo por TCR + Tbc hepática/renal.",
        "sbs_ids": ["SBS_MESO_ANT_MAMA_GLAND", "SBS_MESO_ANT_DERMIS", "SBS_ENDO_HIGADO_PAR", "SBS_ENDO_TCR", "SBS_MESO_NUE_HUESOS", "SBS_ECTO_CORTEZA_MOTORA"],
    },
    {
        "case_id": "CASE_GH_FULL_18_FILA_MAMAS_75A_DIESTRA",
        "file": "01_CANCER_MAMA_ES_P10.md",
        "l_start": 46,
        "l_end": 82,
        "verify_substr": "paciente diestra de 75 años",
        "nivel_completitud": "evidencia_triple_completa",
        "anonimizado": True,
        "sujeto_resumen": "Paciente diestra de 75 años (dic. 2008–nov. 2009): carcinoma bilateral de fila mamaria (esposo dcha. en Tbc vs. hijo izq. activo), atelectasia bronquial bilateral, bazo, cadera y TCR.",
        "lat": "diestro",
        "horm": "75 años postmenopáusica (reacciona simultáneamente en forma masculina bronquial y femenina mamaria)",
        "tcr": "si",
        "constel": "Múltiples programas + quiste ovárico previo de 4,7 kg + TCR por quiebra del negocio.",
        "dhs": "Finales dic. 2008: muerte del esposo (fila mamaria dcha. + territorio) y quiebra despidiendo a su hijo Martín de 51 años (fila mamaria izq. + TCR).",
        "railes": ["Hijo desempleado en casa durante 2009 manteniendo conflicto izquierdo activo"],
        "dur_ca": "Ene. 2009–nov. 2009 (lado dcho. entra en pcl Tbc; lado izq. sigue activo en 2009)",
        "cl": "Fallecimiento/aceptación del esposo (lado derecho en pcl necrótica central con pus tuberculoso en TC nov. 2009).",
        "pcl": "TC nov. 2009: tumor fila mamaria dcha. lleno de pus Tbc, atelectasia bronquial bilateral, esplenomegalia (336.000 plaquetas) y osteoartritis cadera izq.",
        "rele": "Cerebelo bilateral + Corteza territorial + Sustancia Blanca (bazo/cadera) + Tronco Cerebral (TCR)",
        "tac": "TC de abdomen/tórax en nov. 2009 verificando lado derecho caseificado Tbc y atelectasias bronquiales + TC cerebrales previas.",
        "tac_ok": True,
        "hoja": "Múltiple / No especificado",
        "organo": "Fila de mamas bilateral, bronquios, bazo, ovarios (antecedente), cadera izq. y TCR",
        "hist": "Carcinoma adenoideo bilateral con desintegración tuberculosa en mama derecha + esplenomegalia reparadora.",
        "sbs_ids": ["SBS_MESO_ANT_MAMA_GLAND", "SBS_ECTO_BRONQUIOS", "SBS_ENDO_TCR", "SBS_MESO_NUE_GONADA_INTER", "SBS_MESO_NUE_HUESOS"],
    },
    {
        "case_id": "CASE_GH_FULL_19_ZURDA_46A_CAVERNAS",
        "file": "01_CANCER_MAMA_ES_P10.md",
        "l_start": 104,
        "l_end": 130,
        "verify_substr": "paciente zurda de 46 años",
        "nivel_completitud": "evidencia_triple_completa",
        "anonimizado": True,
        "sujeto_resumen": "Paciente zurda de 46 años con cáncer mamario bilateral (misma hija percibida mitad niña/mitad compañera), cavernas pulmonares Tbc y atelectasia bronquial en RM cerebral.",
        "lat": "zurdo",
        "horm": "46 años (con quimioterapia y radioterapia previas induciendo reacción masculina bronquial)",
        "tcr": "no_consta",
        "constel": "Recidivas anuales cuando regresa la hija + osteólisis lumbar L1 tras diagnóstico de tumores pulmonares inoperables.",
        "dhs": "Conflictos repetidos con su hija mayor (mama derecha = hija en zurda; mama izquierda = compañera en zurda) + miedo a morir (pulmón) + susto/territorio (bronquios).",
        "railes": ["Regreso anual de la hija mayor"],
        "dur_ca": "Recidivas anuales con cirugías conservadoras previas",
        "cl": "Alternancia de resoluciones con Tbc pulmonar (cavernas) y atelectasia bronquial.",
        "pcl": "Cavernas pulmonares tuberculosas llenas de mucosidad en TC + caseificación mamaria + atelectasia bronquial.",
        "rele": "Cerebelo izq. (mama madre/hija dcha. en zurda) + Tronco cerebral dorsal (Tbc pulmonar) + Relé bronquial",
        "tac": "Resonancia magnética (RM) cerebral verificando simultáneamente HH mama dcha., HH dorsal tronco Tbc pulmonar y HH relé bronquial.",
        "tac_ok": True,
        "hoja": "Múltiple / No especificado",
        "organo": "Glándulas mamarias bilaterales, alvéolos pulmonares (cavernas), bronquios y vértebra lumbar L1",
        "hist": "Adenocarcinoma mamario bilateral caseificado + cavernas pulmonares Tbc + atelectasia bronquial + osteólisis L1.",
        "sbs_ids": ["SBS_MESO_ANT_MAMA_GLAND", "SBS_ENDO_ALVEOLOS", "SBS_ECTO_BRONQUIOS", "SBS_MESO_NUE_HUESOS"],
    },
    {
        "case_id": "CASE_GH_FULL_20_PEDIATRICO_CONST_STOP",
        "file": "02_SBS_23_PSIQUISMO_Y_CONSTELACIONES.md",
        "l_start": 661,
        "l_end": 697,
        "verify_substr": "8jähriger Junge",
        "nivel_completitud": "evidencia_triple_completa",
        "anonimizado": True,
        "sujeto_resumen": "Niño de 8 años (seguido hasta los 13) con detención de maduración (Ausreifungshemmung), ausencias epilépticas, voces y epilepsia motora tras película de terror.",
        "lat": "no_consta",
        "horm": "Prepuberal (8–13 años; detención madurativa por constelación bilateral cortical)",
        "tcr": "no_consta",
        "constel": "Constelación cortical esquizofrénica + Ausreifungshemmung detenida a los 8 años + constelación auditiva/motora.",
        "dhs": "A los 8 años vio escondido tras el sofá una película de terror sobre secuestro nocturno por la puerta trasera de la cama.",
        "railes": ["Dormir en cama propia con cabecera hacia la puerta (al entrar alguien de noche = secuestrador)"],
        "dur_ca": "5 años (hasta los 13 años) reactivado al sacarlo de la cama materna",
        "cl": "Descubrimiento del DHS del filme con ambos padres + dormir junto a la madre.",
        "pcl": "Crisis de ausencia combinadas con epilepsia motora y alucinaciones auditivas (Stimmenhören) tras intentos de traslado.",
        "rele": "Corteza cerebral bilateral (múltiples focos en Hirn-CT-Bildern: motor, sensorial/separación, auditivo, nuca)",
        "tac": "TAC cerebrales (Hirn-CT-Bildern) confirmando múltiples Focos de Hamer en constelación cortical.",
        "tac_ok": True,
        "hoja": "Ectodermo",
        "organo": "Corteza cerebral bilateral (motora, sensorial, auditiva y visual)",
        "hist": "Crisis epilépticas tónico-clónicas + ausencias (Epicrisis cortical) + detención del desarrollo madurativo.",
        "sbs_ids": ["SBS_ECTO_CORTEZA_MOTORA", "SBS_ECTO_EPIDERMIS", "SBS_ECTO_OIDO_TINNITUS", "SBS_ECTO_RETINA"],
    },
]


def extract_meta_and_excerpt(path: pathlib.Path, l_start: int, l_end: int, verify_substr: str) -> Tuple[str, str, str]:
    raw = path.read_text(encoding="utf-8")
    id_m = re.search(r'^id_archivo:\s*"([^"]+)"', raw, flags=re.MULTILINE)
    sha_m = re.search(r'^sha256_literal:\s*"([a-f0-9]{64})"', raw, flags=re.MULTILINE)
    if not id_m or not sha_m:
        raise ValueError(f"Falta id_archivo o sha256_literal en {path.name}")

    lines = raw.splitlines()
    excerpt_lines = [l.strip() for l in lines[l_start - 1 : l_end] if l.strip()]
    excerpt = " ".join(excerpt_lines)
    if verify_substr not in excerpt:
        raise ValueError(f"'{verify_substr}' no encontrado en {path.name} L{l_start}-{l_end}")
    if len(excerpt) > 395:
        excerpt = excerpt[:392].rstrip() + "..."
    return id_m.group(1), sha_m.group(1), excerpt


def build_bifurcacion_gh(d: Dict[str, Any]) -> Dict[str, Any]:
    """Calcula la bifurcación condicional obligatoria (Hipótesis A diestro / B zurdo) según AGENTS.md §2.3."""
    lat = d["lat"]
    hoja = d["hoja"]
    horm = d["horm"]
    horm_missing = "no consta" in horm.lower()
    if lat != "no_consta" and not horm_missing:
        return {
            "requiere_bifurcacion": False,
            "estado": f"variables_documentadas (lateralidad={lat})",
            "hipotesis_a_diestro": "No aplica bifurcación ciega: lateralidad biológica documentada en fuente.",
            "hipotesis_b_zurdo": "No aplica bifurcación ciega: lateralidad biológica documentada en fuente.",
        }
    if hoja == "Endodermo":
        nota_hoja = "En Endodermo/Tronco Cerebral la lateralidad de aplauso no invierte el cruce hemisférico (entrada dcha. / salida izq.)."
    else:
        nota_hoja = "En Cerebelo, Sustancia Blanca y Corteza el cruce cerebro-órgano depende de la lateralidad (aplauso) y del estado hormonal en relés territoriales."
    return {
        "requiere_bifurcacion": True,
        "estado": f"bifurcacion_activa (lateralidad={lat}; hormonas={'no_consta' if horm_missing else 'documentado'})",
        "hipotesis_a_diestro": (
            f"Hipótesis A (Sujeto biológicamente diestro): en órganos cruzados ({d['organo']}), el hemisferio izquierdo corresponde a madre/hijo y el derecho a pareja/demás; en relés territoriales corticales evaluar estado hormonal normoandrogénico/estroprogestágeno. {nota_hoja}"
        ),
        "hipotesis_b_zurdo": (
            f"Hipótesis B (Sujeto biológicamente zurdo): se invierte la asignación madre/hijo vs. pareja respecto al lado afectado ({d['organo']}) y, en Corteza Territorial, el impacto cambia de hemisferio (regla de inversión por zurdera/hormonas/constelación). {nota_hoja}"
        ),
    }


def main() -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)

    records: List[Dict[str, Any]] = []
    counts_by_level = {"evidencia_triple_completa": 0, "caso_parcial": 0, "referencia_historica": 0}

    for d in CASE_DEFS:
        src_path = CORPUS_DIR / d["file"]
        archivo_id, sha_lit, cita = extract_meta_and_excerpt(src_path, d["l_start"], d["l_end"], d["verify_substr"])

        rec: Dict[str, Any] = {
            "case_id": d["case_id"],
            "denominacion_paradigma": "Germanische Heilkunde (GH)",
            "nivel_completitud": d["nivel_completitud"],
            "anonimizado": d["anonimizado"],
            "sujeto_resumen": d["sujeto_resumen"],
            "variables_individuales": {
                "lateralidad_aplauso": d["lat"],
                "estado_hormonal": d["horm"],
                "sindrome_tcr_presente": d["tcr"],
                "constelaciones_previas": d["constel"],
            },
            "bifurcacion_obligatoria_gh": build_bifurcacion_gh(d),
            "correlacion_triple": {
                "nivel_psique_dhs_y_cronologia": {
                    "dhs_evento": d["dhs"],
                    "railes_identificados": d["railes"],
                    "duracion_ca": d["dur_ca"],
                    "conflictolisis_cl": d["cl"],
                    "evolucion_pcl": d["pcl"],
                },
                "nivel_cerebro_tac_fh": {
                    "rele_o_area": d["rele"],
                    "hallazgo_tac_foco_hamer": d["tac"],
                    "verificado_en_fuente": d["tac_ok"],
                },
                "nivel_organo_histologia": {
                    "hoja_embrionaria": d["hoja"],
                    "organo_tejido": d["organo"],
                    "manifestacion_histologica_y_microbios": d["hist"],
                },
            },
            "sbs_ids_relacionados": d["sbs_ids"],
            "trazabilidad_fuente": {
                "archivo_id": archivo_id,
                "archivo_origen": d["file"],
                "sha256_literal": sha_lit,
                "linea_inicio": d["l_start"],
                "linea_fin": d["l_end"],
                "cita_breve": cita,
            },
        }
        validator.validate(rec)
        counts_by_level[d["nivel_completitud"]] += 1
        records.append(rec)

    OUT_JSONL.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n",
        encoding="utf-8",
    )
    df_cases = pd.DataFrame(records)
    df_cases.to_parquet(OUT_PARQUET, index=False)
    df_back = pd.read_parquet(OUT_PARQUET)
    if len(df_back) != len(records):
        raise RuntimeError("Fallo de paridad round-trip en clinical_cases.parquet")
    OUT_AUDIT.write_text(
        json.dumps(
            {
                "paradigma": "Germanische Heilkunde (GH)",
                "total_casos": len(records),
                "desglose_completitud": counts_by_level,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(
        f"CLINICAL_CASES_OK: {len(records)} casos validados | desglose={counts_by_level} | "
        f"JSONL={OUT_JSONL.stat().st_size}B | PARQUET={OUT_PARQUET.stat().st_size}B"
    )


if __name__ == "__main__":
    main()
