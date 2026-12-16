#!/usr/bin/env python3
"""
Fase 1B — Extracción granular de la matriz lógica computable `sbs_matrix`
(`1 archivo 02_SBS_*.md -> N programas SBS por hoja embrionaria y relé`).

Salidas en `07_datasets_estructurados/`:
- `sbs_matrix.json` (validado contra `schemas/sbs_matrix.schema.json`)
- `sbs_matrix.parquet` (formato tabular columnar)
- `sbs_knowledge_graph.jsonld` (grafo dirigido JSON-LD)
"""

from __future__ import annotations

import json
import pathlib
import re
import unicodedata
from typing import Any, Dict, List

import jsonschema
import pandas as pd
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
CORPUS_02_DIR = ROOT / "02_corpus_hamer_reestructurado"
CLEAN_DIR = ROOT / "06_corpus_limpio_multilingue" / "02_sbs_limpios"
OUT_DIR = ROOT / "07_datasets_estructurados"
SCHEMA_PATH = OUT_DIR / "schemas" / "sbs_matrix.schema.json"

LAYER_DEFAULTS: Dict[str, Dict[str, Any]] = {
    "Endodermo": {
        "centro": "Tronco Cerebral",
        "lat_aplica": False,
        "bifurcacion_lat": "No aplica cruce Madre/Hijo vs. Pareja (Tronco Cerebral: entrada dcha. / salida izq.).",
        "horm_regla": "Sin dependencia directa de hormonas sexuales territoriales.",
        "micro_clase": "Hongos / Micobacterias Tbc",
        "micro_rol": "Caseificación y degradación necrótica del tumor adenoide excedente en pcl-Phase.",
        "tcr": "Retención hídrica general o agravamiento edematoso de cavernas/abscesos si los TCR están activos.",
        "constel": "Constelación de Tronco Cerebral: consternación, desorientación espacial y temporal.",
        "ca_tac": "Anillos concéntricos nítidos (FH) en Tronco Cerebral (puente/bulbo).",
        "pcl_tac": "Edema perifocal y posterior cicatrización glial en Tronco Cerebral.",
        "sentido_fase": "ca-Phase",
    },
    "Mesodermo Antiguo": {
        "centro": "Cerebelo",
        "lat_aplica": True,
        "bifurcacion_lat": "Cruzada cerebro-órgano por lateralidad de aplauso (Diestro: Izq=Madre/Hijo · Dcha=Pareja; Zurdo: inverso).",
        "horm_regla": "No invierte el cruce lateral base de Cerebelo (sí modula la intensidad clínica).",
        "micro_clase": "Micobacterias Tbc (y bacterias hilfsweise en Cerebelo)",
        "micro_rol": "Desmontaje caseificante por micobacterias (Pilzbakterien / Tbc) en pcl-Phase; las bacterias pueden colaborar de forma auxiliar ('hilfsweise', 05_DOCTRINA_05_P02:201,239).",
        "tcr": "Con TCR activos (El Síndrome), los derrames serosos (pleura/peritoneo/pericardio) y edemas se vuelven masivos.",
        "constel": "Constelación del Cerebelo (bilateral): descrita en fuentes tardías; en 02_SBS_23:720 figura 'Emotionaler Tod' sin vínculo textual explícito al Cerebelo.",
        "ca_tac": "Anillos concéntricos nítidos (FH) en Cerebelo contralateral al órgano.",
        "pcl_tac": "Edema cerebeloso en pcl-A y cicatriz glial en pcl-B.",
        "sentido_fase": "ca-Phase",
    },
    "Mesodermo (Mittelhirn / Musculatura lisa)": {
        "centro": "Tronco Cerebral",
        "lat_aplica": False,
        "bifurcacion_lat": "No aplica cruce de lateralidad de Sustancia Blanca: la musculatura lisa uterina tiene su relé en el Mesencéfalo (Mittelhirn / Tronco Cerebral) según 02_SBS_18:450-454,718.",
        "horm_regla": "Sin inversión hemisférica territorial; crecimiento muscular focal en ca-Phase ante deseo intenso de embarazo.",
        "micro_clase": "No especificado en corpus para miometrio (Mittelhirn)",
        "micro_rol": "No se documenta caseificación fúngica ni osteólisis/reconstrucción bacteriana en 02_SBS_18:714-746; los miomas permanecen inofensivos tras la CL.",
        "tcr": "Con TCR activos (El Síndrome) puede coexistir retención hídrica sistémica, sin necrosis caseificante miometrial descrita.",
        "constel": "Constelación de Tronco Cerebral / Mesencéfalo si coexisten dos focos troncoencefálicos.",
        "ca_tac": "Anillos concéntricos nítidos (FH) en Mesencéfalo (Mittelhirn / Tronco Cerebral).",
        "pcl_tac": "Edema focal en Mesencéfalo (Mittelhirn) en pcl-A y cicatrización glial en pcl-B.",
        "sentido_fase": "ca-Phase",
    },
    "Mesodermo Nuevo": {
        "centro": "Sustancia Blanca",
        "lat_aplica": True,
        "bifurcacion_lat": "Cruzada cerebro-órgano por lateralidad de aplauso (Diestro: Izq=Madre/Hijo · Dcha=Pareja; Zurdo: inverso).",
        "horm_regla": "En gónadas y tejidos mesodérmicos los quistes producen incremento hormonal al madurar en pcl-B.",
        "micro_clase": "Bacterias",
        "micro_rol": "Reconstrucción y rellenado tisular exuberante bajo edema en pcl-Phase hasta consolidar el Grupo de Lujo.",
        "tcr": "Con TCR activos en pcl-A: dolores periósticos/articulares agudos y retención intensa en quistes o derrames.",
        "constel": "Constelación de Sustancia Blanca: megalomanía compensatoria.",
        "ca_tac": "Anillos concéntricos nítidos (FH) en Sustancia Blanca contralateral.",
        "pcl_tac": "Edema en Sustancia Blanca con riesgo compresivo si hay El Síndrome.",
        "sentido_fase": "Final de pcl-B (Grupo de Lujo)",
    },
    "Ectodermo": {
        "centro": "Corteza Cerebral",
        "lat_aplica": True,
        "bifurcacion_lat": "Cruzada en corteza sensitiva/motora; en Corteza Territorial depende además de sexo y estado hormonal.",
        "horm_regla": "Determinante en relés territoriales: píldora anticonceptiva, menopausia, andropausia o constelación invierten hemisferio.",
        "micro_clase": "Sin microbios necesarios (restitución epitelial/funcional)",
        "micro_rol": "Restitución celular epitelial autónoma o normalización funcional cortical (Hamer cuestiona la existencia patógena de virus).",
        "tcr": "Con TCR activos aumenta severamente el edema cortical (mayor riesgo en Epicrisis) y exudados/derrames mucosos.",
        "constel": "Constelación cortical / territorial (maníaca, depresiva, post-mortal, agresiva, mitomanía, etc.).",
        "ca_tac": "Anillos concéntricos nítidos (FH) en Corteza Cerebral.",
        "pcl_tac": "Edema cortical intenso en pcl-A; breve compresión en Epicrisis; resolución glial en pcl-B.",
        "sentido_fase": "ca-Phase",
    },
}

# Catálogo granular extraído de las 27 monografías reales `02_SBS_*.md`
# Cada tupla define: (sbs_id, archivo_glob, verify_de, hoja, organo_gh, es, de, grupo, conf_es, conf_de, tipo, railes, ca_org, ca_clin, cl, pcl_a_org, pcl_a_tcr, epi_org, epi_pico, pcl_b_org, lujo, sentido_desc)
RAW_SBS_SPECS = [
    ("SBS_ECTO_CORONARIAS_ART", "02_SBS_01_*.md", "Koronararterien", "Ectodermo",
     "Íntima de arterias coronarias", "Arterias coronarias (íntima)", "Herzkranzarterien", "Corazón",
     "Pérdida de territorio", "Revierverlust", "Territorial masculino", ["Objetos o lugares del territorio perdido"],
     "Ulceración indolora o con angina de pecho en la íntima coronaria.", "Angina de pecho leve a severa, manos frías.",
     "Recuperación del territorio o solución real.",
     "Edema reparador con placa de colesterol transitoria (pseudorreestenosis).", "El Síndrome agrava edema periinsular derecho y riesgo en Epicrisis.",
     "Infarto cardíaco izquierdo (arterial) entre 2 y 6 semanas post-CL.", "Pico frío con ausencia, taquicardia/bradicardia ventricular, sudor frío.",
     "Reepitelización coronaria completa si masa conflictual < 9 meses.", "No aplica (Grupo de Lujo exclusivo Mesodermo Nuevo).",
     "Ensanchar la luz arterial en ca-Phase para bombear más sangre y reconquistar el territorio."),

    ("SBS_ECTO_CORONARIAS_VEN", "02_SBS_01_*.md", "Koronarvenen", "Ectodermo",
     "Íntima de venas coronarias y cuello uterino", "Venas coronarias", "Koronarvenen", "Corazón",
     "Frustración sexual / no ser poseída", "Sexueller Konflikt", "Territorial femenino", ["Pareja, dormitorio o situación del DHS"],
     "Ulceración de la íntima venosa coronaria (+ mucosa ectocervical).", "Asintomática o ligera opresión; oligomenorrea asociada.",
     "Realización sexual o resolución del vínculo.",
     "Inflamación reparadora de la íntima venosa y mucosa cervical.", "Aumento de edema venoso y cerebral en lóbulo temporal izquierdo.",
     "Embolia pulmonar (desprendimiento de coágulos venosos coronarios) con taquipnea.", "Pico frío súbito con taquicardia e hipoxia pasajera.",
     "Restitución de la pared venosa.", "No aplica.",
     "Ampliar la luz venosa coronaria para optimizar el retorno cardíaco en fase activa."),

    ("SBS_MESO_NUE_MIOCARDIO", "02_SBS_01_*.md", "Myokard", "Mesodermo Nuevo",
     "Miocardio estriado", "Músculo cardíaco (miocardio)", "Myokard", "Corazón",
     "Sobrecarga ('esto me supera / no puedo soportarlo')", "Überforderungskonflikt", "Desvalorización / sobrecarga cardíaca", ["Situación familiar o laboral sobrecargante"],
     "Necrosis progresiva de fibras del miocardio.", "Debilidad asintomática en fase activa.",
     "Descarga de la responsabilidad o superación de la sobrecarga.",
     "Reconstrucción e hinchazón del músculo cardíaco.", "Mayor edema miocárdico si los TCR retienen líquido.",
     "Infarto miocárdico muscular (tónico-clónico) con caída súbita de presión.", "Espasmo tónico-clónico miocárdico y calambre breve.",
     "Miocardio más grueso y resistente que antes del DHS.", "Sí: refuerzo estructural del músculo cardíaco al final de pcl-B.",
     "Construir un miocardio más potente al final de pcl-B para soportar futuras cargas."),

    ("SBS_MESO_ANT_PERICARDIO", "02_SBS_01_*.md", "Perikard", "Mesodermo Antiguo",
     "Pericardio (hoja serosa cardíaca)", "Pericardio", "Perikard / Herzbeutel", "Corazón",
     "Ataque contra el corazón", "Attacke gegen das Herz", "Ataque físico o verbal contra el corazón", ["Diagnóstico médico cardíaco o dolor precordial"],
     "Proliferación de mesotelioma pericárdico plano en césped.", "Generalmente asintomático salvo si es muy voluminoso.",
     "Seguridad restaurada sobre el corazón.",
     "Derrame pericárdico seroso y limpieza caseificante por Tbc.", "Con TCR activos produce taponamiento pericárdico masivo.",
     "Breve pico frío sin necrosis aguda.", "Escalofríos breves.",
     "Cicatrización serosa estable.", "No aplica.",
     "Engrosar el escudo seroso alrededor del corazón durante ca-Phase frente al ataque."),

    ("SBS_ENDO_TCR", "02_SBS_02_*.md", "Nierensammelrohr", "Endodermo",
     "Túbulos colectores renales (TCR)", "Túbulos colectores renales", "Nierensammelrohre", "Riñón",
     "Refugiado, existencia, abandono ('pez fuera del agua')", "Flüchtlings- / Existenzkonflikt", "Supervivencia existencial / hídrica", ["Hospitalización en soledad, ambulancia, sirenas"],
     "Proliferación adenoide y retención masiva de agua, urea y creatinina.", "Oliguria (<300 ml/día), aumento rápido de peso y edemas en otros SBS.",
     "Sentirse acogido en casa o a salvo con los suyos.",
     "Caseificación de nódulos por micobacterias/hongos.", "Es el propio órgano generador de El Síndrome.",
     "Escalofrios breves de transición vagotónica.", "Sudor frío corto.",
     "Pinkelphase: poliuria masiva liberando todo el líquido retenido.", "No aplica.",
     "Ahorrar hasta la última gota de agua y proteína para sobrevivir fuera del medio propio (ca-Phase)."),

    ("SBS_MESO_NUE_RINON_PAR", "02_SBS_02_*.md", "Nierenparenchym", "Mesodermo Nuevo",
     "Parénquima renal", "Parénquima renal", "Nierenparenchym", "Riñón",
     "Conflicto de agua o líquido (inundación, ahogamiento, fuga)", "Wasserkonflikt", "Conflicto biológico con líquidos", ["Lluvia intensa, cañerías, piscina, infusiones"],
     "Necrosis del parénquima renal e hipertensión compensatoria.", "Hipertensión arterial silenciosa para filtrar con menos glomérulos.",
     "Superación del peligro líquido o reparación material.",
     "Formación de quiste líquido renal (tumor de Wilms) que madura en 9 meses.", "El Síndrome acelera la expansión quística y la presión.",
     "Pico tensional breve.", "Espasmo vascular pasajero.",
     "Induración del quiste que pasa a producir orina funcionalmente.", "Sí: nefrona adicional funcionante que refuerza la capacidad renal.",
     "Incrementar permanentemente el tejido filtrante renal tras superar la fase de reparación (pcl-B)."),

    ("SBS_ECTO_PELVIS_RENAL", "02_SBS_02_*.md", "Nierenbecken", "Ectodermo",
     "Epitelio plano de pelvis renal / uréter", "Pelvis renal y uréter", "Nierenbecken / Harnleiter", "Riñón",
     "No poder delimitar internamente el territorio", "Reviermarkierungskonflikt", "Marcaje territorial interno", ["Disputas de límites domésticos o laborales"],
     "Ulceración indolora o escozor leve en pelvis renal o uréter.", "Escozor pasajero, orina clara.",
     "Definición clara de los límites territoriales.",
     "Inflamación mucosa con posible cólico por cierre temporal y hematuria.", "Con TCR puede desencadenar cólico renal agudo con estasis.",
     "Cólico nefrítico en Epicrisis si hay cálculo o tapón.", "Dolor espástico breve con escalofríos.",
     "Normalización de la luz ureteral.", "No aplica.",
     "Ampliar el conducto urinario en ca-Phase para facilitar el marcaje territorial."),

    ("SBS_ENDO_ALVEOLOS", "02_SBS_03_*.md", "Lungenrundherdkrebs", "Endodermo",
     "Alvéolos pulmonares", "Alvéolos pulmonares", "Lungenalveolen", "Pulmón",
     "Miedo a morir (Todesangst)", "Todesangst-Konflikt", "Supervivencia vital / oxígeno", ["Diagnóstico grave recibido bruscamente, asfixia"],
     "Nódulos pulmonares compactos (adenocarcinoma alveolar).", "Tos seca leve o asintomático en ca-Phase.",
     "Desaparición del peligro vital.",
     "Caseificación tuberculosa por Tbc, sudores nocturnos y esputo con sangre/pus.", "El Síndrome provoca grandes cavernas edematosas.",
     "Sudor frío intenso y posible hemoptisis breve.", "Escalofrío nocturno marcado.",
     "Cavernas limpias cicatrizadas.", "No aplica.",
     "Multiplicar la superficie alveolar para absorber más oxígeno ante amenaza de muerte (ca-Phase)."),

    ("SBS_ECTO_BRONQUIOS", "02_SBS_03_*.md", "Bronchialkarzinom", "Ectodermo",
     "Mucosa bronquial (epitelio plano)", "Mucosa bronquial", "Bronchialschleimhaut", "Pulmón",
     "Amenaza territorial (Revierangst) o susto-miedo según sexo/hormonas", "Revierangst / Schreckangst", "Territorial cortical aéreo", ["Gritos, amenazas de invasión territorial"],
     "Ulceración indolora de la mucosa intrabronquial.", "Sensibilidad alterada sin tos ni fiebre.",
     "Fin de la amenaza en el territorio.",
     "Edema bronquial, atelectasia transitoria y tos intensa (neumonía).", "El Síndrome agrava la atelectasia y el edema cortical.",
     "Lisis en neumonía o crisis asmática si hay constelación motora+sensorial.", "Caída súbita febril, pico frío breve.",
     "Reepitelización bronquial limpia.", "No aplica.",
     "Ampliar el calibre bronquial ulcerando mucosa en ca-Phase para captar más aire frente al invasor."),

    ("SBS_ECTO_LARINGE", "02_SBS_04_*.md", "Kehlkopf", "Ectodermo",
     "Mucosa laríngea y cuerdas vocales", "Laringe", "Kehlkopfschleimhaut", "Laringe",
     "Susto-miedo inesperado (Schreckangst) o amenaza territorial en zurdo/hormonas", "Schreckangst-Konflikt", "Susto agudo cortical femenino", ["Sonido brusco o llamada amenazante"],
     "Ulceración indolora de mucosa laríngea.", "Voz ligeramente áspera o muda en el instante del susto.",
     "Desaparición del motivo de susto.",
     "Edema de cuerdas vocales, afonía y tos perruna.", "El Síndrome produce inflamación laríngea obstructiva severa.",
     "Lisis respiratoria o laringoespasmo breve.", "Pico frío con disnea fugaz.",
     "Recuperación completa de la voz.", "No aplica.",
     "Ensanchar la entrada laríngea para inhalar oxígeno rápidamente durante el susto (ca-Phase)."),

    ("SBS_MESO_NUE_HUESOS", "02_SBS_05_*.md", "Leukämie", "Mesodermo Nuevo",
     "Huesos y médula ósea", "Esqueleto y médula ósea", "Knochen / Knochenmark", "Huesos",
     "Desvalorización profunda de sí mismo (SWE)", "Selbstwerteinbruch (SWE)", "Desvalorización estructural", ["Comparaciones humillantes, derrota física o laboral"],
     "Osteólisis (descalcificación indolora) y depresión hematopoyética (anemia).", "Palidez, cansancio por anemia sin dolor óseo.",
     "Recuperación real del valor o aptitud.",
     "Recalcificación, tensión perióstica muy dolorosa y fase leucémica de reparación.", "El Síndrome dispara dolor perióstico extremo y retención en huesos.",
     "Pico febril con escalofríos al reequilibrar la hematopoyesis.", "Sudor frío corto.",
     "Callo óseo definitivo y analítica hemática normalizada.", "Sí: hueso más denso y resistente que antes del conflicto.",
     "Reforzar la estructura esquelética al finalizar pcl-B para no volver a sufrir desvalorización."),

    ("SBS_ENDO_HIGADO_PAR", "02_SBS_06_*.md", "Leber-Ca", "Endodermo",
     "Parénquima hepático", "Hígado (parénquima)", "Leberparenchym", "Hígado",
     "Miedo a morir de hambre (escasez alimentaria o económica)", "Verhungerungsangst", "Supervivencia metabólica / alimento", ["Quiebra, miedo a quedarse sin sustento"],
     "Nódulos hepáticos adenoides (solitarios o múltiples).", "Habitualmente asintomático en ca-Phase.",
     "Seguridad de sustento restablecida.",
     "Caseificación tuberculosa y reabsorción de los nódulos.", "Con TCR activos produce hepatomegalia gigante y riesgo de estallido cápsular.",
     "Escalofríos y sudor frío breve.", "Transición hacia pcl-B.",
     "Cicatrización hepática limpia o cavernas calcificadas.", "No aplica.",
     "Aumentar la capacidad metabólica del hígado para aprovechar al máximo los nutrientes en ca-Phase."),

    ("SBS_ECTO_VIAS_BILIARES", "02_SBS_06_*.md", "Ulcera", "Ectodermo",
     "Epitelio de vías biliares y vesícula", "Vías biliares", "Gallengänge", "Hígado",
     "Contrariedad / rencor territorial (Revierärger)", "Revierärger-Konflikt", "Territorial digestivo", ["Disputas por dinero, herencias o límites injustos"],
     "Ulceración dolorosa (espasmódica) en vías biliares.", "Dolor tipo cólico biliar en fase activa.",
     "Acuerdo justo o fin del agravio territorial.",
     "Edema mucoso biliar, colestasis e ictericia/hepatitis.", "El Síndrome produce hepatitis muy voluminosa y bilirrubina elevada.",
     "Ausencia hepática (ausencia cortical) o hipoglucemia pasajera.", "Pico frío con palidez e inquietud breve.",
     "Normalización de transaminasas y conductos.", "No aplica.",
     "Ampliar el flujo biliar ulcerando el conducto para digerir simbólicamente la contrariedad territorial."),

    ("SBS_ENDO_ESTOMAGO", "02_SBS_07_*.md", "Magenkrebs", "Endodermo",
     "Submucosa y glándulas gástricas (curvatura mayor)", "Estómago (curva mayor)", "Magenschleimhaut (große Kurvatur)", "Estómago",
     "Bocado indigesto no digerible (contrariedad familiar/herencia)", "Unverdaulicher Brocken", "Bocado / digestión arcaica", ["Pleitos familiares, insulto imposible de tragar"],
     "Tumor gástrico compacto en coliflor secretor de jugo ácido.", "Sensación de peso gástrico sin dolor ulceroso agudo.",
     "Asimilación o superación del bocado conflictivo.",
     "Caseificación fúngica/Tbc con halitosis y sudor nocturno.", "Con TCR se edematiza la pared gástrica aumentando exudado.",
     "Breve espasmo frío en estómago.", "Sudor frío corto.",
     "Cicatrización de la mucosa glandular.", "No aplica.",
     "Producir jugo gástrico en exceso durante ca-Phase para deshacer el bocado atascado."),

    ("SBS_ECTO_ESTOMAGO_MENOR", "02_SBS_07_*.md", "ulcerös", "Ectodermo",
     "Mucosa pavimentosa gástrica (curvatura menor y bulbo duodenal)", "Estómago (curva menor) / Duodeno", "Kleine Magenkurvatur / Zwölffingerdarm", "Estómago",
     "Contrariedad territorial injusta (Revierärger)", "Revierärger-Konflikt", "Territorial digestivo", ["Discusiones en el hogar/trabajo"],
     "Úlcera gástrica o duodenal con dolor vivo.", "Dolor epigástrico agudo en ca-Phase (esquema mucosa externa).",
     "Cese de la contrariedad territorial.",
     "Hinchazón curativa indolora con posible sangrado digestivo.", "Con TCR el edema del bulbo puede generar estenosis transitoria.",
     "Cólico gástrico intenso breve con sudor frío (hematemesis).", "Crisis dolorosa aguda corta.",
     "Reepitelización completa sin dolor.", "No aplica.",
     "Agrandar el paso gastroduodenal mediante ulceración en ca-Phase para evacuar el conflicto."),

    ("SBS_ENDO_COLON", "02_SBS_08_*.md", "Darmkrebs", "Endodermo",
     "Mucosa de intestino grueso / colon", "Colon", "Dickdarm", "Intestino",
     "Marranada fea e indigesta ('porquería inmunda')", "Häßlicher unverdaulicher Ärger", "Bocado arcaico excretor", ["Traición sucia, estafa vil, acusación injusta"],
     "Adenocarcinoma intestinal compacto en coliflor o plano.", "Tránsito alterado, raramente dolor intenso en ca-Phase.",
     "Resolución real de la marranada sufrida.",
     "Caseificación por hongos/Tbc con diarrea fétida, moco y sangre.", "El Síndrome agrava la diarrea serosa y riesgo de suboclusión.",
     "Cólico intestinal breve con escalofríos.", "Sudor frío corto.",
     "Normalización de la pared cólica.", "No aplica.",
     "Segregar más jugo digestivo y lubricante para descomponer y expulsar el bocado inmundo (ca-Phase)."),

    ("SBS_ECTO_RECTO", "02_SBS_08_*.md", "Rectum", "Ectodermo",
     "Mucosa ectodérmica del recto (12 cm distales)", "Recto distal", "Rektumschleimhaut", "Intestino",
     "Conflicto de identidad ('no saber cuál es mi lugar / adónde pertenezco')", "Identitätskonflikt", "Territorial / identidad femenina", ["Mudanza forzada, indefinición de rol familiar/social"],
     "Ulceración rectal totalmente indolora en fase activa.", "Asintomático en ca-Phase.",
     "Recuperación de lugar propio y rol definido.",
     "Edema inflamatorio doloroso ('hemorroides') y sangrado rojo vivo.", "Con TCR genera gran hinchazón hemorroidal y dolor agudo.",
     "Dolor espástico anal breve y pico frío.", "Tenemso corto en Epicrisis.",
     "Desinflamación y reepitelización rectal.", "No aplica.",
     "Ensanchar la ampolla rectal en ca-Phase para facilitar el marcaje territorial mediante defecación."),

    ("SBS_ENDO_PANCREAS", "02_SBS_10_*.md", "Pankreas-Karzinom", "Endodermo",
     "Parénquima exocrino pancreático", "Páncreas exocrino", "Bauchspeicheldrüse", "Páncreas",
     "Disputa por el bocado ('herencia, reparto injusto con familiares')", "Ärger mit Familienangehörigen / Erbstreit", "Bocado metabólico", ["Conflictos por herencia o reparto familiar"],
     "Proliferación adenoide compacta de células acinares.", "Aumento de amilasa/lipasa; asintomático en ca-Phase.",
     "Resolución del reparto o disputa familiar.",
     "Caseificación Tbc (o encapsulación asintomática si no hay microbios).", "Con TCR aparece edema pancreático y derrame peripancreático.",
     "Escalofríos nocturnos breves.", "Pico frío corto.",
     "Caverna pancreática limpia o encapsulada.", "No aplica.",
     "Segregar más jugos pancreáticos en ca-Phase para digerir el bocado disputado."),

    ("SBS_ECTO_ISLOTES_BETA", "02_SBS_10_*.md", "Diabetes", "Ectodermo",
     "Células beta de los islotes de Langerhans (corteza funcional)", "Páncreas endocrino (insulina)", "Inselzellen (Beta)", "Páncreas",
     "Resistencia y asco ('defenderse de alguien repugnante')", "Sich-Sträuben-Konflikt", "Territorial funcional cortical (signo invertido por lateralidad/hormonas: 02_SBS_10:1349-1360)", ["Coacción, amenaza física repugnante"],
     "Reducción progresiva de secreción de insulina → hiperglucemia (diabetes).", "Glucemia elevada para proveer energía muscular en ca-Phase.",
     "Fin de la situación que exigía resistencia.",
     "Normalización gradual glucémica tras inflamación de islotes.", "Con TCR el edema cerebral cortical mantiene más inestabilidad glucémica.",
     "Hipoglucemia intensa pasajera en Epicrisis (riesgo si se administra insulina extra).", "Temblor, sudor frío, descenso rápido de glucosa.",
     "Normoglucemia estable.", "No aplica.",
     "Mantener glucosa libre disponible en sangre durante ca-Phase para sostener la musculatura en resistencia."),

    ("SBS_MESO_ANT_MAMA_GLAND", "02_SBS_11_*.md", "Brustdrüsen", "Mesodermo Antiguo",
     "Glándulas mamarias (corion invaginado)", "Glándula mamaria", "Brustdrüsen (Brustkrebs)", "Mama",
     "Preocupación o pelea en el nido (hijo/madre vs. pareja según aplauso)", "Sorgekonflikt", "Nido / cría cerebeloso", ["Accidente o enfermedad de hijo/pareja"],
     "Proliferación adenoide compacta (nódulo firme en el pecho).", "Crecimiento proporcional a duración e intensidad en ca-Phase.",
     "Tranquilidad confirmada sobre el ser querido / nido.",
     "Caseificación Tbc dolorosa con inflamación, calor y secreción purulenta si abre.", "El Síndrome agrava severamente el volumen del pecho.",
     "Pico febril frío breve.", "Transición a pcl-B.",
     "Cicatrización con pequeña caverna calcificada o vacía.", "No aplica.",
     "Producir más leche materna en ca-Phase para nutrir y salvar a la cría o ser amado en peligro."),

    ("SBS_ECTO_MAMA_DUCTAL", "02_SBS_11_*.md", "Milchgänge", "Ectodermo",
     "Epitelio plano de conductos galactóforos", "Conductos galactóforos", "Milchgänge (Intraduktal)", "Mama",
     "Conflicto de separación ('me arrancaron a mi hijo/pareja del pecho')", "Trennungskonflikt", "Separación sensorial cortical", ["Ruptura súbita o pérdida de contacto físico"],
     "Ulceración intraductal y pérdida sensorial epidérmica ('esquema epidermis').", "Tirantez o leve pinchazo sin bulto palpable en ca-Phase.",
     "Reencuentro o asimilación real de la separación.",
     "Edema ductal, enrojecimiento y congestión dolorosa detrás del pezón.", "El Síndrome crea inflamación mamaria tensa y dura ('mastitis').",
     "Breve pico de ausencia y entumecimiento pasajero.", "Sensación breve de frío local.",
     "Descongestión ductal completa.", "No aplica.",
     "Ampliar el diámetro ductal en ca-Phase para vaciar leche si la cría ya no mama."),

    ("SBS_ECTO_EPIDERMIS", "02_SBS_12_*.md", "Neurodermitis", "Ectodermo",
     "Epidermis (capa superficial cutánea)", "Epidermis", "Epidermis / Oberhaut", "Piel",
     "Conflicto de separación (pérdida de contacto físico deseado o no deseado)", "Trennungskonflikt", "Separación sensorial cortical", ["Despedidas, hospitalización, colonia o prenda"],
     "Ulceración microscópica, piel pálida, fría, áspera, hipoestesia y amnesia breve.", "Piel seca fría sin picor en ca-Phase.",
     "Recuperación del contacto o aceptación de la separación.",
     "Eccema rojo, caliente, inflamado y pruriginoso (neurodermitis).", "Con TCR el eccema supura exudado intenso y prolongado.",
     "Absence cortical (desconexión sensorial de segundos/minutos).", "Frialdad cutánea breve y ausencia.",
     "Piel lisa y recuperada.", "No aplica.",
     "Reducir sensibilidad táctil y memoria reciente en ca-Phase para atenuar el dolor de la separación."),

    ("SBS_MESO_ANT_DERMIS", "02_SBS_12_*.md", "Melanom", "Mesodermo Antiguo",
     "Corion / dermis profunda", "Dermis (corion)", "Lederhaut / Corium", "Piel",
     "Ataque contra la integridad o mancillamiento ('sentirse ensuciado/desfigurado')", "Verunstaltungs- / Besudelungskonflikt", "Ataque / mancillamiento cerebeloso", ["Agresión verbal humillante, cicatriz visible"],
     "Engrosamiento compacto protector pigmentado (melanoma/lunares elevados).", "Tumor dérmico oscuro firme en ca-Phase.",
     "Restauración de la dignidad o fin de la agresión.",
     "Reblandecimiento caseificante por hongos/micobacterias Tbc.", "Con TCR el nódulo dérmico se hincha intensamente.",
     "Escalofríos breves.", "Pico frío corto.",
     "Reabsorción o cicatriz plana.", "No aplica.",
     "Construir un escudo/coraza dérmica más gruesa en el punto atacado o mancillado (ca-Phase)."),

    ("SBS_ECTO_RETINA", "02_SBS_13_*.md", "Retina", "Ectodermo",
     "Retina visual (corteza visual)", "Retina", "Netzhaut / Retina", "Ojos",
     "Miedo en la nuca (peligro invisible por detrás)", "Angst im Nacken", "Miedo cortical visual", ["Amenaza oculta de persona o depredador"],
     "Disminución local de agudeza visual en el campo retiniano afectado.", "Visión borrosa o escotoma progresivo en ca-Phase.",
     "Desaparición de la amenaza que acechaba detrás.",
     "Edema retiniano subretiniano con descenso temporal de visión (desprendimiento si dura).", "Con TCR el desprendimiento retiniano por edema se agrava severamente.",
     "Pico visual frío breve.", "Destello visual o escotoma fugaz.",
     "Reaplicación retiniana y recuperación visual gradual.", "No aplica.",
     "Fijar y filtrar percepción visual en la dirección amenazante durante el peligro activo."),

    ("SBS_ECTO_OIDO_TINNITUS", "02_SBS_14_*.md", "Tinnitus", "Ectodermo",
     "Oído interno (cóclea / corteza auditiva)", "Oído interno", "Innenohr / Hörorgan", "Oído",
     "Conflicto auditivo ('no puedo creer lo que oigo / esto no puede ser verdad')", "Hörkonflikt", "Auditivo cortical", ["Noticia chocante, grito o timbre brusco"],
     "Zumbido, pitido o ruido constante (tinnitus) sin pérdida de tejido.", "Acúfeno tonal o ruido continuo en ca-Phase.",
     "Asimilación o desmentido de la noticia oída.",
     "Edema del oído interno con caída auditiva súbita transitoria.", "Con TCR la hipoacusia edematosa de pcl-A se acentúa mucho.",
     "Pico auditivo breve y giro hacia recuperación.", "Escalofrío fugaz con cambio tonal.",
     "Recuperación progresiva de la audición.", "No aplica.",
     "Mantener una señal acústica interna de alerta ante un mensaje chocante inesperado (ca-Phase)."),

    ("SBS_ECTO_DIENTE_ESMALTE", "02_SBS_15_*.md", "Zähne", "Ectodermo",
     "Esmalte dental", "Esmalte dental", "Zahnschmelz", "Dientes",
     "No poder o no deber morder (inhibición del mordisco)", "Nicht-zubeißen-Dürfen", "Mordisco cortical inhibido", ["Contención verbal obligada frente a agresión"],
     "Desmineralización / defecto del esmalte dental.", "Sensibilidad al frío o dulce en ca-Phase.",
     "Poder expresarse o defenderse abiertamente.",
     "Remineralización lenta e indolora sin inflamación aguda.", "Con TCR aumenta levemente la sensibilidad local.",
     "Sensación fría fugaz en el diente.", "Breve pico sensitivo.",
     "Esmalte estabilizado.", "No aplica.",
     "Ablandamiento/adelgazamiento cortical en el borde de mordida durante la inhibición activa."),

    ("SBS_MESO_NUE_DENTINA", "02_SBS_15_*.md", "Dentin", "Mesodermo Nuevo",
     "Dentina y hueso maxilar/alveolar", "Dentina y hueso maxilar", "Zahnbein (Dentin) / Kieferknochen", "Dientes",
     "No poder morder al adversario por ser más débil (desvalorización oral)", "Nicht-zubeißen-Können", "Desvalorización / mordida ósea", ["Impotencia física frente a un rival superior"],
     "Osteólisis dentinaria (agujero interno asintomático).", "Hueco interno visible radiológicamente sin dolor en ca-Phase.",
     "Superación de la impotencia o salida del conflicto.",
     "Recalcificación y dolor dental intenso en pcl-A por expansión.", "Con TCR la inflamación alveolar maxilar presiona fuertemente la pieza.",
     "Dolor agudo breve.", "Escalofrío rápido.",
     "Dentina más densa que antes.", "Sí: refuerzo dentinario/óseo maxilar en pcl-B.",
     "Fortalecer la mandíbula y dentina tras superar la prueba (Grupo de Lujo en pcl-B)."),

    ("SBS_ENDO_VEJIGA_SUBMUC", "02_SBS_16_*.md", "Blasenkarzinom", "Endodermo",
     "Submucosa vesical (trígono vesical)", "Trígono vesical", "Blasensubmukosa (Trigonum)", "Vejiga",
     "Conflicto feo, sucio y marrano ('guarrada indecente')", "Häßlicher Konflikt", "Bocado / suciedad excretora", ["Ofensa sucia íntima o económica"],
     "Pólipo compacto adenoide en la pared vesical.", "Asintomático en ca-Phase.",
     "Superación o cierre de la ofensa sufrida.",
     "Caseificación tuberculosa con orina turbia, escozor y hematuria.", "Con TCR aumenta la congestión vesical.",
     "Escalofríos breves de micción.", "Pico frío rápido.",
     "Normalización de la mucosa vesical.", "No aplica.",
     "Secretar moco en ca-Phase para facilitar la expulsión de la suciedad conflictual."),

    ("SBS_ECTO_VEJIGA_MUCOSA", "02_SBS_16_*.md", "Ulcus", "Ectodermo",
     "Mucosa pavimentosa vesical", "Mucosa vesical", "Blasenschleimhaut", "Vejiga",
     "No poder delimitar el territorio (marcaje territorial)", "Reviermarkierungskonflikt", "Marcaje territorial cortical", ["Invasión doméstica o laboral sin límites claros"],
     "Ulceración indolora de mucosa vesical.", "Ligera urgencia miccional sin infección ni sangre en ca-Phase.",
     "Restablecimiento de fronteras territoriales claras.",
     "Cistitis aguda: escozor al orinar, edema y posible hematuria.", "Con TCR la cistitis curativa dura más y produce mayor edema.",
     "Espasmo vesical doloroso breve en Epicrisis.", "Escalofríos con micción urgente corta.",
     "Mucosa vesical íntegra.", "No aplica.",
     "Aumentar la capacidad vesical en ca-Phase para disponer de más orina de marcaje territorial."),

    ("SBS_MESO_NUE_GONADA_INTER", "02_SBS_17_*.md", "Hoden", "Mesodermo Nuevo",
     "Tejido intersticial de testículo / ovario", "Gónadas intersticiales", "Hoden- / Ovarialinterstitium", "Gónadas",
     "Pérdida grave de un ser querido o cría (o golpe bajo en testículo/ovario)", "Verlustkonflikt", "Pérdida afectiva / desvalorización", ["Fallecimiento o pérdida afectiva abrupta"],
     "Necrosis intersticial asintomática y caída hormonal transitoria.", "Sin dolor en ca-Phase.",
     "Aceptación del duelo o llegada de un nuevo vínculo.",
     "Formación de quiste gonadal que madura durante ~9 meses incrementando estrógenos/testosterona.", "El Síndrome vuelve el quiste muy tenso y de crecimiento acelerado.",
     "Pico vascular abdominal/escrotal breve.", "Escalofrío corto.",
     "Quiste solidificado productor activo de hormonas sexuales.", "Sí: aumento sostenido de fertilidad y hormonas sexuales (aspecto juvenil).",
     "Compensar la pérdida multiplicando la fertilidad y atracción biológica al final de pcl-B."),

    ("SBS_ENDO_TERATOMA", "02_SBS_17_*.md", "Teratom", "Endodermo",
     "Células germinales primitivas", "Células germinales (teratoma)", "Keimzellen (Teratom)", "Gónadas",
     "Pérdida gravísima de un descendiente o ser cercano", "Schwerer Verlustkonflikt", "Supervivencia reproductiva arcaica", ["Muerte súbita de hijo o pareja íntima"],
     "Proliferación rápida embrionaria (teratoma).", "Crecimiento rápido desde el DHS en ca-Phase.",
     "Superación profunda de la pérdida.",
     "Detención de crecimiento y degradación caseificante por micobacterias.", "Con TCR presenta aumento rápido de volumen líquido.",
     "Pico frío corto.", "Transición a pcl-B.",
     "Cicatrización estable.", "No aplica.",
     "Reproducir biológicamente al individuo perdido de forma directa e inmediata (ca-Phase)."),

    ("SBS_ENDO_PROSTATA", "02_SBS_18_*.md", "Prostata-Ca", "Endodermo",
     "Glándula prostática", "Próstata", "Prostata", "Próstata y Útero",
     "Conflicto semigenital feo ('rechazo, disputa sucia con mujer / por hijos/nietos')", "Häßlicher halbgenitaler Konflikt", "Reproductivo endodérmico masculino", ["Infidelidad humillante o pleito por nietos"],
     "Tumor prostático compacto y aumento de secreción prostática (PSA elevado).", "Frecuencia miccional si comprime la uretra en ca-Phase.",
     "Reconciliación o cierre definitivo del conflicto.",
     "Caseificación Tbc: orina turbia, mal olor y sudor nocturno.", "Con TCR el edema prostático comprime la uretra causando retención aguda.",
     "Escalofríos intensos breves.", "Pico frío nocturno.",
     "Descompresión uretral y limpieza total.", "No aplica.",
     "Aumentar la producción de líquido seminal en ca-Phase para compensar la pérdida reproductiva."),

    ("SBS_ECTO_UTERO_CUELLO", "02_SBS_18_*.md", "Gebärmutterhals", "Ectodermo",
     "Cuello y boca del útero (ectocérvix)", "Cuello uterino", "Gebärmutterhals / -mund", "Próstata y Útero",
     "Frustración sexual ('no ser poseída por el macho deseado')", "Sexueller Konflikt", "Territorial femenino cortical", ["Ruptura amorosa o rechazo sexual"],
     "Ulceración indolora en cuello uterino + venas coronarias.", "Amenorrea o retraso menstrual en fase activa.",
     "Encuentro sexual real o cambio de situación afectiva.",
     "Edema inflamatorio, sangrado rojo vivo y vuelta de la menstruación.", "Con TCR la inflamación cervical se torna muy exudativa.",
     "Pico frío breve con posible arritmia asociada (venas coronarias).", "Transición rápida.",
     "Reepitelización cervical normal ('Papanicolaou normalizado').", "No aplica.",
     "Facilitar el paso espermático ampliando la luz cervical en ca-Phase."),

    ("SBS_ENDO_TIROIDES", "02_SBS_19_*.md", "Schilddrüse", "Endodermo",
     "Acinos tiroideos (parénquima glandular)", "Tiroides (acinos)", "Schilddrüse", "Tiroides",
     "No ser suficientemente rápido para atrapar el bocado (o soltarlo)", "Konflikt des nicht-schnell-genug-Seins", "Bocado temporal / metabolismo", ["Prisas críticas, perder oportunidad clave por segundos"],
     "Proliferación nodular e hipertiroidismo (más tiroxina para ir más rápido).", "Nerviosismo, aceleración metabólica y bocio compacto en ca-Phase.",
     "Haber atrapado o entregado el bocado a tiempo.",
     "Caseificación Tbc de nódulos (quistes fríos si faltan micobacterias) y vuelta a eutiroidismo.", "Con TCR el cuello se hincha ostensiblemente en pcl-A.",
     "Breve pico de taquicardia fría.", "Sudor frío corto.",
     "Función tiroidea equilibrada.", "No aplica.",
     "Acelerar el metabolismo del individuo mediante más hormona tiroidea para alcanzar el bocado (ca-Phase)."),

    ("SBS_ENDO_ESOFAGO_INF", "02_SBS_20_*.md", "Speiseröhren-Ca", "Endodermo",
     "Tercio inferior del esófago", "Esófago inferior", "Ösophagus (Speiseröhre), unteres Drittel", "Esófago",
     "No poder tragar un bocado ya atrapado", "den-Brocken-nicht-herunterschlucken-Könnens", "Bocado digestivo proximal", ["Trato firmado que luego te arrebatan"],
     "Adenocarcinoma esofágico inferior (tumor compacto).", "Disfagia progresiva si el nódulo obstruye la luz.",
     "Aceptar o recuperar definitivamente lo acordado.",
     "Caseificación tuberculosa con halitosis y tos productiva.", "Con TCR el edema parietal cierra más el paso de sólidos.",
     "Escalofríos breves.", "Pico frío nocturno.",
     "Paso esofágico despejado.", "No aplica.",
     "Facilitar secreción glandular en el tercio inferior para digerir el bocado trabado (ca-Phase)."),

    ("SBS_MESO_NUE_GANGLIOS", "02_SBS_21_*.md", "Lymphknoten", "Mesodermo Nuevo",
     "Ganglios linfáticos", "Ganglios linfáticos", "Lymphknoten", "Ganglios linfáticos",
     "Desvalorización leve en la zona orgánica drenada", "Selbstwerteinbruch-Konflikt", "Desvalorización estructural leve", ["Sentirse poco capaz en un área concreta"],
     "Necrosis microscópica ganglionar indolora.", "Sin hinchazón visible en ca-Phase.",
     "Superación de la sensación de incapacidad leve.",
     "Hinchazón ganglionar limpia ('linfoma de Hodgkin' benigno curativo).", "Con TCR los ganglios alcanzan gran tamaño y retención.",
     "Pico febril frío breve.", "Escalofrío corto.",
     "Ganglio ligeramente endurecido y más capaz.", "Sí: sistema linfático reforzado en pcl-B.",
     "Fortalecer la red ganglionar regional al concluir la reparación (pcl-B)."),

    ("SBS_ECTO_CORTEZA_MOTORA", "02_SBS_22_*.md", "Lähmungen", "Ectodermo",
     "Corteza motora (motricidad muscular estriada)", "Corteza motora", "Motorische Rinde", "Sistema Nervioso",
     "Conflicto motor ('no poder escapar, seguir el paso, sujetar o defenderse')", "Motorischer Konflikt", "Motor cortical", ["Susto físico inmovilizante o caída humillante"],
     "Parálisis motora progresiva indolora del grupo muscular implicado.", "Pérdida paulatina de fuerza sin dolor ni atrofia inicial.",
     "Recuperación de movilidad o salida del atrapamiento.",
     "Edema cortical motor: empeoramiento pasajero antes de recuperar fuerza.", "El Síndrome agrava la paresia temporal en pcl-A por edema cerebral.",
     "Crisis epiléptica (sacudida tónico-clónica localizada o generalizada).", "Descarga cortical motora súbita al expulsar el edema.",
     "Recuperación progresiva de la movilidad normal.", "No aplica.",
     "Reflejo arcaico de inmovilización ('hacerse el muerto') cuando huir resulta imposible (ca-Phase)."),

    ("SBS_ECTO_MUCOSA_BUCAL", "02_SBS_25_*.md", "Mundbereich", "Ectodermo",
     "Mucosa pavimentosa oral (encías, lengua superficial, labios)", "Mucosa bucal", "Mundschleimhaut", "Boca y Faringe",
     "No poder sacar o mantener algo en la boca / separación oral", "Oraler Trennungs- / Bissenkonflikt", "Separación / contacto oral cortical", ["Alimento rechazado, beso perdido, aparato dental"],
     "Ulceración dolorosa de la mucosa bucal (aftas en fase activa).", "Dolor y escozor mucoso durante ca-Phase.",
     "Cese del contacto indeseado o reencuentro.",
     "Inflamación, edema gingival/lingual indoloro (aftosis en reparación).", "Con TCR aumenta la hinchazón de encías y labios.",
     "Sensación fría breve en boca.", "Escozor fugaz.",
     "Mucosa oral sana.", "No aplica.",
     "Aumentar sensibilidad y paso en cavidad oral en ca-Phase para discriminar el contacto."),

    ("SBS_ECTO_MUCOSA_NASAL", "02_SBS_26_*.md", "Nase", "Ectodermo",
     "Mucosa nasal (pituitaria)", "Mucosa nasal", "Nasenschleimhaut", "Nariz",
     "Conflicto de mal olor / algo que apesta ('no puedo oler/soportar esto')", "Stinke-Konflikt", "Territorial olfativo cortical", ["Olores químicos, ambiente hostil o premonición"],
     "Ulceración seca y formación de costras en fosas nasales sin moco.", "Sequedad e irritación nasal fría en ca-Phase.",
     "Fin del ambiente o amenaza percibida.",
     "Rinitis aguda ('resfriado'): congestión, estornudos, mucosidad abundante.", "Con TCR el edema de cornetes bloquea severamente la respiración nasal.",
     "Salva de estornudos y breve pico frío.", "Descarga brusca del edema nasal.",
     "Vías nasales despejadas.", "No aplica.",
     "Ensanchar fosas nasales ulcerando mucosa en ca-Phase para olfatear mejor el peligro."),

    ("SBS_MESO_ANT_PLEURA_PERITONEO", "02_SBS_27_*.md", "Mesotheliome", "Mesodermo Antiguo",
     "Pleura y Peritoneo", "Pleura y peritoneo", "Pleura / Peritoneum", "Mesotelios",
     "Ataque contra la cavidad torácica o abdominal", "Attacke gegen Brust- oder Bauchraum", "Ataque físico o diagnóstico contra cavidad", ["Traumatismo, cirugía anunciada o diagnóstico"],
     "Mesotelioma plano en césped engrosando la serosa.", "Asintomático salvo grandes placas.",
     "Cese de la amenaza o aceptación segura.",
     "Derrame pleural o ascitis con limpieza caseificante por Tbc.", "Con TCR activos el derrame pleural o ascitis se vuelve masivo y recidivante.",
     "Escalofríos breves de transición.", "Sudor frío corto.",
     "Resorción completa del derrame.", "No aplica.",
     "Blindar internamente tórax o abdomen frente a la agresión percibida (ca-Phase)."),

    ("SBS_ECTO_ASMA_BRONQUIAL", "02_SBS_04_*.md", "Asthma", "Ectodermo",
     "Musculatura bronquial en constelación motora+sensorial", "Asma bronquial (musculatura)", "Bronchialasthma", "Pulmón y Laringe",
     "Constelación motora/amenaza territorial bilateral en corteza motora+sensorial", "Revierangst + motorische Konstellation", "Constelación cortical motora aérea", ["Amenaza simultánea y bloqueo motor respiratorio"],
     "Espasmo o hiperreactividad latente en ambos focos corticales activos.", "Disnea espiratoria prolongada durante la crisis.",
     "Desactivación de al menos uno de los dos focos activos.",
     "Edema cortical motor en pcl-A previo a la crisis epiléptica.", "Con TCR el edema cortical agrava la intensidad del espasmo.",
     "Crisis asmática bronquial (espiración dificultada en Epicrisis).", "Crisis epileptoide tónico-clónica espiratoria breve.",
     "Respiración normalizada tras superar ambos conflictos.", "No aplica.",
     "Movilizar de golpe el aire retenido al activar la respuesta de defensa cortical bilateral."),

    ("SBS_ECTO_PANCREAS_ALFA", "02_SBS_10_*.md", "Glukagon", "Ectodermo",
     "Células alfa de los islotes de Langerhans (glucagón)", "Páncreas endocrino (glucagón)", "Inselzellen (Alpha / Glukagon)", "Páncreas",
     "Miedo con asco / repugnancia ('no quiero esto, me da asco y miedo')", "Angst-Ekel-Konflikt", "Territorial femenino funcional", ["Situación repugnante y atemorizante"],
     "Disminución de secreción de glucagón → hipoglucemia (hambre de azúcar).", "Hipoglucemia crónica y mareo en fase activa.",
     "Salida real de la situación repugnante.",
     "Normalización gradual con edema insular cortical.", "El Síndrome acentúa la fluctuación glucémica durante pcl-A.",
     "Hiperglucemia reactiva breve en Epicrisis antes de estabilizar.", "Pico simpaticotónico pasajero.",
     "Estabilidad glucémica completa.", "No aplica.",
     "Ahorrar glucógeno hepático o forzar búsqueda rápida de alimento dulce."),

    ("SBS_ECTO_CORNEA", "02_SBS_13_*.md", "Hornhaut", "Ectodermo",
     "Córnea ocular (epitelio pavimentoso)", "Córnea", "Hornhaut (Cornea)", "Ojos",
     "Separación visual severa ('perder de vista a alguien')", "visueller Trennungskonflikt", "Separación visual cortical", ["Partida repentina de persona querida"],
     "Ulceración indolora o anestésica del epitelio corneal.", "Ardor leve o sin síntomas en ca-Phase.",
     "Volver a ver a la persona o resolver la pérdida visual.",
     "Edema y opacidad corneal pasajera ('queratitis curativa').", "Con TCR la opacidad corneal y el edema ocular se prolongan.",
     "Picor agudo o escozor corneal breve.", "Breve pico frío sensorial.",
     "Córnea transparente sin secuelas.", "No aplica.",
     "Atenuar temporalmente la agudeza visual superficial ante el objeto de separación (ca-Phase)."),

    ("SBS_ECTO_CRISTALINO", "02_SBS_13_*.md", "Linse", "Ectodermo",
     "Cristalino ocular", "Cristalino", "Augenlinse", "Ojos",
     "Separación visual muy grave ('perder completamente de vista')", "visueller Trennungskonflikt", "Separación visual profunda", ["Desaparición súbita de ser amado"],
     "Necrosis/ulceración de células del cristalino sin pérdida de transparencia en ca.", "Visión más nítida a distancia en algunos casos en ca.",
     "Reencuentro visual real.",
     "Opacidad curativa del cristalino (catarata en fase de reparación).", "Con TCR aumenta la hinchazón capsular del cristalino.",
     "Destello frío o cambio súbito breve de refracción.", "Pico frío corto.",
     "Estabilización progresiva del cristalino.", "No aplica.",
     "Permitir mayor entrada luminosa o enfoque distal durante la búsqueda en ca-Phase."),

    ("SBS_ENDO_UTERO_CUERPO", "02_SBS_18_*.md", "Gebärmutterkörper", "Endodermo",
     "Mucosa del cuerpo uterino (endometrio)", "Endometrio", "Gebärmutterschleimhaut (Endometrium)", "Próstata y Útero",
     "Conflicto feo semigenital o pérdida con la pareja / no implantación", "Häßlicher halbgenitaler Konflikt", "Reproductivo endodérmico femenino", ["Trato indigno o desilusión de fecundidad"],
     "Proliferación adenoide endometrial compacta (engrosamiento focal).", "Asintomático salvo volumen alto o flujo mucoso en ca-Phase.",
     "Cierre o superación del conflicto feo.",
     "Caseificación Tbc (flujo purulento/sanguinolento fétido) o descamación menstrual.", "Con TCR la hinchazón uterina y el sangrado aumentan.",
     "Escalofríos y contracción uterina breve.", "Pico frío corto.",
     "Cavidad uterina limpia.", "No aplica.",
     "Engrosar la mucosa receptora uterina durante ca-Phase para facilitar la nidación."),

    ("SBS_MESO_TRONCO_MIOMETRIO", "02_SBS_18_*.md", "Gebärmuttermuskulatur", "Mesodermo (Mittelhirn / Musculatura lisa)",
     "Musculatura lisa del cuerpo uterino (miometrio)", "Miometrio", "Gebärmuttermuskulatur", "Próstata y Útero",
     "Desvalorización específica ('no poder quedar embarazada')", "Selbstwerteinbruch-Konflikt des «Nicht-schwanger-seins»", "Musculatura lisa regida por Mesencéfalo (Mittelhirn)", ["Deseo intenso de hijo o dificultad de embarazo"],
     "Proliferación y engrosamiento de la musculatura lisa uterina (= mioma) en ca-Phase, como todo órgano regido por Tronco Cerebral (02_SBS_18:722-738).", "Crecimiento muscular uterino focal indoloro en ca-Phase.",
     "Embarazo o superación del conflicto de no quedar embarazada.",
     "Detención del crecimiento del mioma; los miomas son inofensivos (02_SBS_18:746).", "Con TCR puede asociarse retención hídrica general.",
     "Estabilización vegetativa breve sin caseificación descrita.", "Transición vegetativa corta.",
     "Musculatura uterina reforzada que permanece estable sin necrosis caseificante.", "No aplica (el sentido biológico ocurre en ca-Phase, no en pcl-B).",
     "Engrosar la musculatura lisa uterina en ca-Phase para posibilitar y sostener el embarazo (02_SBS_18:722-744)."),

    ("SBS_ECTO_TIROIDES_DUCT", "02_SBS_19_*.md", "Ausführungsgänge", "Ectodermo",
     "Conductos excretores tiroideos (epitelio plano)", "Conductos tiroideos", "Schilddrüsen-Ausführungsgänge", "Tiroides",
     "Conflicto de impotencia ('tengo las manos atadas, hay que hacer algo y nadie hace nada')", "Ohnmächtigkeits-Konflikt", "Territorial femenino cortical cervical", ["Crisis grave sin poder actuar"],
     "Ulceración indolora de los conductos excretores tiroideos.", "Sin bulto ni dolor en ca-Phase.",
     "Sentir que se recupera capacidad de acción.",
     "Quiste tiroideo eutiroideo lleno de líquido en cuello.", "El Síndrome (TCR) vuelve el quiste tiroideo grande y tenso.",
     "Sensación de presión cervical fría breve.", "Pico frío corto.",
     "Reabsorción gradual del quiste.", "No aplica.",
     "Ampliar el calibre excretor ductal en ca-Phase para verter más tiroxina."),

    ("SBS_ECTO_ESOFAGO_SUP", "02_SBS_20_*.md", "Plattenepithel", "Ectodermo",
     "Mucosa pavimentosa de 2/3 superiores del esófago", "Esófago superior (epitelio plano)", "Obere 2/3 Speiseröhre", "Esófago",
     "No querer tragar algo impuesto a la fuerza", "Nicht-schlucken-Wollen", "Rechazo cortical oral/esofágico", ["Imposición injusta imposible de rechazar"],
     "Ulceración dolorosa con espasmo esofágico en ca-Phase.", "Dolor al tragar y opresión alta en fase activa.",
     "Rechazo efectivo o fin de la imposición.",
     "Edema mucoso con disfagia temporal indolora.", "Con TCR el edema de pared dificulta temporalmente la deglución.",
     "Espasmo doloroso breve con sudor frío.", "Crisis corta de deglución.",
     "Luz esofágica superior despejada.", "No aplica.",
     "Ensanchar e irritar sensitivamente la entrada esofágica para expulsar lo impuesto (ca-Phase)."),

    ("SBS_ENDO_CONST_TRONCO", "02_SBS_23_*.md", "Stammhirn", "Endodermo",
     "Constelación de Tronco Cerebral (focos bilaterales en tronco)", "Constelación de Tronco Cerebral", "Stammhirn-Konstellation", "Psiquismo y Constelaciones",
     "Dos conflictos arcaicos de supervivencia activos simultáneamente a ambos lados del tronco", "Doppelter Stammhirn-Konflikt", "Constelación bilateral de Tronco", ["Hospitalización en soledad con miedo a morir/hambre"],
     "Consternación, desorientación espacial/temporal y obnubilación protectora.", "Paciente quieto, perplejo, sin rumbo espacial en ca.",
     "Resolución secuencial de al menos uno de los conflictos del tronco.",
     "Desaparición progresiva de la consternación al salir de constelación.", "Si un TCR permanece activo mantiene edema en el foco contralateral curándose.",
     "Breve pico de lucidez agitada y sudor frío.", "Transición vegetativa corta.",
     "Claridad mental y orientación recuperadas.", "No aplica.",
     "Detener al organismo en un lugar seguro ('quedarse quieto') ante dos amenazas vitales simultáneas."),

    ("SBS_MESO_ANT_CONST_CEREBELO", "02_SBS_23_*.md", "Kleinhirn", "Mesodermo Antiguo",
     "Constelación del Cerebelo (focos bilaterales cerebelosos)", "Constelación del Cerebelo", "Kleinhirn-Konstellation", "Psiquismo y Constelaciones",
     "Dos impactos de ataque o preocupación de nido en ambos hemisferios del cerebelo", "Kleinhirn-Konstellation", "Constelación bilateral cerebelosa", ["Doble golpe afectivo o ataque simultáneo"],
     "'Muerte emocional' (atribución en síntesis secundarias; en 02_SBS_23:720 'Emotionaler Tod' figura en lista general sin vínculo textual explícito al Cerebelo).", "No documentada explícitamente la correlación directa en 02_SBS_23.",
     "Solución de uno de los conflictos protegiendo la masa del otro.",
     "Retorno gradual de la sensibilidad afectiva tras resolver.", "El Síndrome aumenta el edema cerebeloso y vértigo/presión occipital.",
     "Pico emocional frío y breve.", "Escalofrío rápido.",
     "Equilibrio afectivo restaurado.", "No aplica.",
     "Supramundo (Übersinn): anestesiar temporalmente el dolor afectivo para seguir funcionando."),

    ("SBS_ECTO_CONST_TERRITORIAL", "02_SBS_23_*.md", "Schizophrenie", "Ectodermo",
     "Constelaciones corticales territoriales (periinsulares bilaterales)", "Constelación Territorial", "Revierbereichs-Konstellation", "Psiquismo y Constelaciones",
     "Dos conflictos territoriales activos en ambos lóbulos temporales (maníaco-depresiva, post-mortal, agresiva, mitomanía)", "Territoriale Konstellation", "Constelación cortical bilateral", ["Anillos, despido y ruptura en una misma semana"],
     "Detención extrema del crecimiento tumoral orgánico + cambio conductual en balanza manía/depresión.", "Pensamiento obsesivo o actividad exaltada según balanza hormonal/lateral.",
     "Resolución cuidadosa y secuencial evitando descarga masiva simultánea tras >9 meses.",
     "Edema cortical del relé resuelto con riesgo coronario en Epicrisis según masa.", "Con TCR activos el edema temporal exige extrema vigilancia clínica.",
     "Infarto o embolia en el lado territorial resuelto si hubo larga duración previa.", "Pico simpaticotónico crítico.",
     "Salida estable de constelación.", "No aplica.",
     "Redistribuir la carga conflictual entre hemisferios (balanza) frenando la destrucción orgánica mortal (Übersinn)."),

    ("SBS_ECTO_BULIMIA_CONST", "02_SBS_23_*.md", "Bulimie", "Ectodermo",
     "Constelación de Bulimia (estómago/vías biliares + células alfa páncreas)", "Constelación Bulímica", "Bulimie-Konstellation", "Psiquismo y Constelaciones",
     "Contrariedad territorial (corteza der.) + miedo con asco (corteza izq.)", "Revierärgerkonflikt / Angst-Ekel-Konflikt", "Constelación cortical metabólica", ["Ambiente familiar hostil y repugnante"],
     "Alternancia de hambre voraz por hipoglucemia (cél. alfa) y vómito por espasmo gástrico (curva menor).", "Atracón por glucemia baja seguido de expulsión gástrica.",
     "Resolución de los conflictos de asco y contrariedad en el entorno.",
     "Normalización gástrica y glucémica progresiva.", "Con TCR se intensifican náuseas edematosas.",
     "Crisis breve hipoglucémica/gástrica.", "Sudor frío corto.",
     "Conducta alimentaria equilibrada.", "No aplica.",
     "Obtener energía rápida ante el miedo y expulsar lo indigesto ante la contrariedad territorial."),
]


def load_frontmatter(path: pathlib.Path) -> tuple[Dict[str, Any], str]:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n(.*)$", text, flags=re.DOTALL)
    if not m:
        raise ValueError(f"Sin frontmatter YAML en {path.name}")
    meta = yaml.safe_load(m.group(1))
    return meta, m.group(2)


def _norm_text(text: str) -> str:
    s = text.lower().replace("ß", "ss")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    s = re.sub(r"[^a-z0-9\s-]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def load_02_corpus_index() -> Dict[str, List[str]]:
    """Carga líneas normalizadas del bloque literal de 02_corpus_hamer_reestructurado/ (excluye frontmatter)."""
    idx: Dict[str, List[str]] = {}
    lit_marker = "## 📖 TEXTO ORIGINAL ÍNTEGRO"
    for p in sorted(CORPUS_02_DIR.glob("*.md")):
        raw_lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
        start_body = 0
        for i, line in enumerate(raw_lines):
            if lit_marker in line:
                start_body = i + 1
                break
        if start_body == 0 and raw_lines and raw_lines[0].strip() == "---":
            for i in range(1, len(raw_lines)):
                if raw_lines[i].strip() == "---":
                    start_body = i + 1
                    break
        idx[p.name] = [
            "" if i < start_body else _norm_text(line)
            for i, line in enumerate(raw_lines)
        ]
    return idx


def _find_anchor_line(lines_norm: List[str], cand_full: str) -> int | None:
    """Devuelve la línea 1-based exacta (o inicial del primer token) dentro del bloque literal."""
    for lineno, nline in enumerate(lines_norm, 1):
        if nline and cand_full in nline:
            return lineno
    first_tok = cand_full.split()[0]
    for lineno in range(1, len(lines_norm)):
        window = lines_norm[lineno - 1 : min(lineno + 5, len(lines_norm))]
        joined = " ".join(x for x in window if x)
        if cand_full in joined:
            for offset, wline in enumerate(window):
                if wline and first_tok in wline:
                    return lineno + offset
            return lineno
    return None


def verify_term_in_02(
    term: str,
    cited_filename: str,
    corpus_idx: Dict[str, List[str]],
    default_nonlit: str,
    allow_subterms: bool = True,
) -> Dict[str, Any]:
    """Verifica si un término existe literalmente (normalizado) en el cuerpo de la monografía 02 o en otro fichero de 02."""
    cand_full = _norm_text(term)
    if not cand_full:
        return {"estado": default_nonlit, "archivo": None, "linea": None}
    cited_lines = corpus_idx.get(cited_filename, [])
    hit_line = _find_anchor_line(cited_lines, cand_full)
    if hit_line is not None:
        return {"estado": "literal_en_monografia", "archivo": cited_filename, "linea": hit_line}
    for fname, nlines in corpus_idx.items():
        if fname == cited_filename:
            continue
        hit_line = _find_anchor_line(nlines, cand_full)
        if hit_line is not None:
            return {"estado": "literal_en_corpus_02", "archivo": fname, "linea": hit_line}
    if allow_subterms:
        subterms = [s for s in (_norm_text(p) for p in re.split(r"[/()]", term)) if len(s) >= 4]
        if len(subterms) > 1:
            for fname in [cited_filename] + [k for k in corpus_idx if k != cited_filename]:
                for lineno, nline in enumerate(corpus_idx.get(fname, []), 1):
                    if nline and any(st in nline for st in subterms):
                        return {"estado": "subtermino_parcial_en_02", "archivo": fname, "linea": lineno}
    return {
        "estado": default_nonlit,
        "archivo": None,
        "linea": None,
        "nota": "No documentado literalmente con esta redacción exacta en 02_corpus_hamer_reestructurado/ (glosa descriptiva).",
    }


CONSTELLATION_SBS_IDS = {
    "SBS_ENDO_CONST_TRONCO",
    "SBS_MESO_ANT_CONST_CEREBELO",
    "SBS_ECTO_CONST_TERRITORIAL",
    "SBS_ECTO_BULIMIA_CONST",
    "SBS_ECTO_ASMA_BRONQUIAL",
}


def build_entry(
    row: tuple,
    validator: jsonschema.Draft202012Validator,
    corpus_idx: Dict[str, List[str]],
) -> Dict[str, Any]:
    (sbs_id, glob_pat, verify_de, hoja, organo_gh, es, de, grupo, conf_es, conf_de,
     tipo, railes, ca_org, ca_clin, cl, pcl_a_org, pcl_a_tcr, epi_org, epi_pico,
     pcl_b_org, lujo, sentido_desc) = row

    matches = sorted(CLEAN_DIR.glob(glob_pat))
    if not matches:
        raise FileNotFoundError(f"No existe monografía para {glob_pat}")
    src_file = matches[0]
    meta, body = load_frontmatter(src_file)

    if verify_de.lower() not in body.lower():
        raise ValueError(f"Término de verificación '{verify_de}' no encontrado en {src_file.name}")

    d = LAYER_DEFAULTS[hoja]
    entry: Dict[str, Any] = {
        "sbs_id": sbs_id,
        "denominacion_paradigma": "Germanische Heilkunde (GH)",
        "hoja_embrionaria": hoja,
        "centro_cerebral": d["centro"],
        "organo_tejido": {
            "nombre_gh": organo_gh,
            "nombre_anatomico_es": es,
            "nombre_de": de,
            "grupo_organico_monografia": grupo,
            "codigo_ontologia_ref": {
                "snomed_ct": None,
                "fma_id": None,
                "mesh_id": None,
                "verification_status": "pending_lookup",
            },
        },
        "dhs_conflicto_biologico": {
            "nombre_gh_es": conf_es,
            "nombre_gh_de": conf_de,
            "tipo_conflicto": tipo,
            "railes_schienen_tipicos": railes,
        },
        "reglas_variables_gh": {
            "lateralidad_aplica": d["lat_aplica"],
            "bifurcacion_lateralidad": d["bifurcacion_lat"],
            "estado_hormonal_regla": d["horm_regla"],
            "sindrome_tcr_efecto": d["tcr"],
            "constelacion_cerebral": d["constel"],
        },
        "curva_bifasica": {
            "fase_ca_simpaticotonia": {
                "manifestacion_organica": ca_org,
                "foco_hamer_tac": d["ca_tac"],
                "clinica_tipica": ca_clin,
            },
            "conflictolisis_cl": cl,
            "fase_pcl_a_vagotonia": {
                "manifestacion_organica": pcl_a_org,
                "foco_hamer_tac": d["pcl_tac"],
                "riesgo_sindrome_tcr": pcl_a_tcr,
            },
            "epicrisis": {
                "manifestacion_organica": epi_org,
                "pico_simpaticotonico": epi_pico,
            },
            "fase_pcl_b_vagotonia": {
                "manifestacion_organica": pcl_b_org,
                "grupo_de_lujo": lujo,
            },
        },
        "microbios_cuarta_ley": (
            {
                "clase_microorganismo": "No aplica (constelación psíquica)",
                "rol_biologico": "Las constelaciones cerebrales son estados bihemisféricos psíquicos/funcionales; la 4ª Ley actúa en cada SBS orgánico subyacente.",
                "ncbi_taxon_ref": {"taxon_id": None, "verification_status": "not_applicable"},
            }
            if sbs_id in CONSTELLATION_SBS_IDS else
            {
                "clase_microorganismo": d["micro_clase"],
                "rol_biologico": d["micro_rol"],
                "ncbi_taxon_ref": {
                    "taxon_id": None,
                    "verification_status": (
                        "not_applicable"
                        if hoja in ("Ectodermo", "Mesodermo (Mittelhirn / Musculatura lisa)")
                        else "pending_lookup"
                    ),
                },
            }
        ),
        "sentido_biologico_quinta_ley": {
            "fase_ocurrencia": d["sentido_fase"],
            "descripcion": sentido_desc,
        },
        "trazabilidad_fuente": {
            "archivo_id": str(meta["id_archivo"]),
            "archivo_origen": src_file.name,
            "sha256_literal": str(meta["sha256_literal"]),
            "fuentes_originales_ids": list(meta.get("fuentes_originales_ids", [])),
            "procedencia_facetas": "canon_hamer_curado_contra_monografia_citada (solo provenance_terminologica tiene ancla automatica archivo:linea)",
            "provenance_terminologica": {
                "organo_de": verify_term_in_02(de, src_file.name, corpus_idx, "glosa_o_no_verificado_02"),
                "dhs_de": verify_term_in_02(conf_de, src_file.name, corpus_idx, "glosa_o_no_verificado_02"),
                "dhs_es": verify_term_in_02(conf_es, src_file.name, corpus_idx, "glosa_tecnica_es", allow_subterms=False),
            },
        },
    }
    validator.validate(entry)
    return entry


def to_knowledge_graph(entries: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {
        "@context": {
            "gh": "https://gh-corpus.local/vocab#",
            "sbs_id": "gh:sbsId",
            "hoja_embrionaria": "gh:germLayer",
            "centro_cerebral": "gh:brainRelay",
            "organo_tejido": "gh:organTissue",
            "dhs_conflicto_biologico": "gh:biologicalConflict",
            "reglas_variables_gh": "gh:variablesRules",
            "curva_bifasica": "gh:biphasicLaw",
            "microbios_cuarta_ley": "gh:fourthLawMicrobes",
            "sentido_biologico_quinta_ley": "gh:fifthLawBiologicalSense",
            "trazabilidad_fuente": "gh:sourceTraceability",
        },
        "@id": "gh:sbs_knowledge_graph",
        "paradigma": "Germanische Heilkunde (GH)",
        "total_sbs": len(entries),
        "@graph": entries,
    }


def export_sbs_parquet(entries: List[Dict[str, Any]], parquet_path: pathlib.Path) -> int:
    """Exporta la matriz SBS completa (incluyendo referencias ontológicas) a Parquet y valida paridad."""
    flat_rows = []
    for e in entries:
        ont = e["organo_tejido"].get("codigo_ontologia_ref", {})
        tax = e["microbios_cuarta_ley"].get("ncbi_taxon_ref", {})
        flat_rows.append({
            "sbs_id": e["sbs_id"],
            "hoja_embrionaria": e["hoja_embrionaria"],
            "centro_cerebral": e["centro_cerebral"],
            "organo_gh": e["organo_tejido"]["nombre_gh"],
            "organo_de": e["organo_tejido"]["nombre_de"],
            "grupo_organico": e["organo_tejido"]["grupo_organico_monografia"],
            "conflicto_es": e["dhs_conflicto_biologico"]["nombre_gh_es"],
            "conflicto_de": e["dhs_conflicto_biologico"]["nombre_gh_de"],
            "lateralidad_aplica": e["reglas_variables_gh"]["lateralidad_aplica"],
            "estado_hormonal_regla": e["reglas_variables_gh"]["estado_hormonal_regla"],
            "fma_id": ont.get("fma_id"),
            "mesh_id": ont.get("mesh_id"),
            "snomed_ct": ont.get("snomed_ct"),
            "ontology_status": ont.get("verification_status"),
            "ncbi_taxon_id": tax.get("taxon_id"),
            "ca_organica": e["curva_bifasica"]["fase_ca_simpaticotonia"]["manifestacion_organica"],
            "pcl_a_organica": e["curva_bifasica"]["fase_pcl_a_vagotonia"]["manifestacion_organica"],
            "epicrisis": e["curva_bifasica"]["epicrisis"]["manifestacion_organica"],
            "pcl_b_organica": e["curva_bifasica"]["fase_pcl_b_vagotonia"]["manifestacion_organica"],
            "microbios": e["microbios_cuarta_ley"]["clase_microorganismo"],
            "sentido_fase": e["sentido_biologico_quinta_ley"]["fase_ocurrencia"],
            "sentido_descripcion": e["sentido_biologico_quinta_ley"]["descripcion"],
            "archivo_id": e["trazabilidad_fuente"]["archivo_id"],
            "sha256_literal": e["trazabilidad_fuente"]["sha256_literal"],
        })
    df = pd.DataFrame(flat_rows)
    df.to_parquet(parquet_path, index=False)
    df_back = pd.read_parquet(parquet_path)
    if len(df_back) != len(entries) or list(df_back["sbs_id"]) != [e["sbs_id"] for e in entries]:
        raise RuntimeError("Fallo de paridad round-trip JSON <-> Parquet")
    return parquet_path.stat().st_size


def main() -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)

    corpus_idx = load_02_corpus_index()
    entries = [build_entry(row, validator, corpus_idx) for row in RAW_SBS_SPECS]

    # Guardar JSON principal con cobertura explícita de monografías transversales
    json_path = OUT_DIR / "sbs_matrix.json"
    json_path.write_text(
        json.dumps(
            {
                "paradigma": "Germanische Heilkunde (GH)",
                "version_esquema": "1.1.0",
                "total_programas_sbs": len(entries),
                "monografias_transversales_cubiertas": [
                    {"archivo": "02_SBS_00_PRINCIPIOS_GENERALES_PROGRAMAS_SBS.md", "rol": "Taxonomía general transversal de las 5 Leyes"},
                    {"archivo": "02_SBS_24_SINDROME_TUBULOS_COLECTORES.md", "rol": "Monografía ampliada del programa SBS_ENDO_TCR (El Síndrome)"},
                ],
                "programas": entries,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # Guardar JSON-LD
    jsonld_path = OUT_DIR / "sbs_knowledge_graph.jsonld"
    jsonld_path.write_text(
        json.dumps(to_knowledge_graph(entries), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    parquet_path = OUT_DIR / "sbs_matrix.parquet"
    parquet_bytes = export_sbs_parquet(entries, parquet_path)

    print(
        f"SBS_MATRIX_OK: {len(entries)} programas validados contra schema | "
        f"JSON={json_path.stat().st_size}B | PARQUET={parquet_bytes}B | JSONLD={jsonld_path.stat().st_size}B"
    )


if __name__ == "__main__":
    main()
