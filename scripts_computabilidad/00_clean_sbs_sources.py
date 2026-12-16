#!/usr/bin/env python3
"""
Fase 1A — Limpieza determinista de cabeceras de scraping web y saltos de línea
partidos en las 27 monografías `02_SBS_*.md` hacia `06_corpus_limpio_multilingue/02_sbs_limpios/`.

Garantía:
- `02_corpus_hamer_reestructurado/` permanece 100% inmutable.
- Cero reescritura por LLM: el flujo de palabras clínicas se verifica 1:1 antes/después
  de unir saltos de línea partidos por hipervínculos HTML del scraping original.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
from typing import Dict, List, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "02_corpus_hamer_reestructurado"
OUT_DIR = ROOT / "06_corpus_limpio_multilingue" / "02_sbs_limpios"

SEP_LINE = "=" * 80
HEADER_START_MARKER = "AKTUELL\n"
HEADER_END_MARKER = "entsprechend den Erkenntnissen der Germanischen Heilkunde® von Dr. med. Ryke Geerd Hamer"
SIDEBAR_START_RE = re.compile(
    r"(?:2026\s*\r?\n\s*-\s*\r?\n\s*ein Schritt näher unserer wahren Lebensart\s*\r?\n\s*)?"
    r"SBS\s*\r?\n\s*Sinnvolle Biologische Sonderprogramme der Natur"
)
SIDEBAR_END_MARKER = "Zuckerkrankheiten\n\nDiabetes"

CONNECTOR_TAILS = {
    "der", "die", "das", "den", "dem", "des", "ein", "eine", "einen", "einem",
    "einer", "eines", "im", "in", "am", "an", "auf", "aus", "bei", "bis", "durch",
    "für", "gegen", "mit", "nach", "ohne", "über", "um", "unter", "vom", "von",
    "vor", "zu", "zum", "zur", "als", "wie", "und", "oder", "aber", "dass", "daß",
    "wenn", "weil", "so", "sowie", "bzw.", "z.b.", "d.h.", "sog.",
}


def split_frontmatter_and_literal(raw: str) -> Tuple[str, str, str, str]:
    """Separa frontmatter YAML, cabecera descriptiva y bloque literal."""
    literal_marker = "## 📖 TEXTO ORIGINAL ÍNTEGRO (100% LITERAL — Sin Alteraciones ni Síntesis)"
    audit_marker = "## 🛡️ Auditoría de Integridad y Trazabilidad"

    fm_match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", raw, flags=re.DOTALL)
    frontmatter = fm_match.group(1) if fm_match else ""

    idx_lit = raw.find(literal_marker)
    idx_aud = raw.find(audit_marker)
    if idx_lit == -1:
        raise ValueError("No se encontró marcador TEXTO ORIGINAL ÍNTEGRO")

    pre_literal = raw[: idx_lit + len(literal_marker)]
    body = raw[idx_lit + len(literal_marker) : idx_aud if idx_aud != -1 else len(raw)]
    audit_tail = raw[idx_aud:] if idx_aud != -1 else ""
    return frontmatter, pre_literal, body, audit_tail


def strip_web_chrome(body: str) -> Tuple[str, int, int]:
    """Elimina cabeceras AKTUELL y barras laterales de navegación por bloque web."""
    cleaned = body
    headers_removed = 0
    sidebars_removed = 0

    while True:
        start = cleaned.find(HEADER_START_MARKER)
        end = cleaned.find(HEADER_END_MARKER, start) if start != -1 else -1
        if start == -1 or end == -1:
            break
        cleaned = cleaned[:start] + cleaned[end + len(HEADER_END_MARKER) :]
        headers_removed += 1

    while True:
        m = SIDEBAR_START_RE.search(cleaned)
        if not m:
            break
        start = m.start()
        end = cleaned.find(SIDEBAR_END_MARKER, start)
        if end == -1:
            break
        cleaned = cleaned[:start] + cleaned[end + len(SIDEBAR_END_MARKER) :]
        sidebars_removed += 1

    return cleaned, headers_removed, sidebars_removed


def should_join_lines(prev: str, nxt: str) -> bool:
    """Determina si dos párrafos son en realidad la misma frase rota por enlaces HTML."""
    p = prev.strip()
    n = nxt.strip()
    if not p or not n:
        return False
    if p.startswith(("=", "TÍTULO:", "URL:", "#", "---")) or n.startswith(("=", "TÍTULO:", "URL:", "#", "---")):
        return False
    if n[0] in (",", ".", ";", ":", ")", "]", "!", "?", "-"):
        return True
    if n[0].islower():
        return True
    last_tok = p.split()[-1].lower().strip("„\"'(")
    if last_tok in CONNECTOR_TAILS:
        return True
    # Enlace alemán corto (sustantivo aislado tras artículo o coma en línea previa)
    if len(p.split()) <= 3 and not p.endswith((".", ":", "?", "!")):
        # Evita unir títulos claros en mayúsculas sostenidas
        if not p.isupper() and p.endswith(","):
            return True
    if not p.endswith((".", ":", "?", "!", "”", '"', ")")) and len(n.split()) <= 3 and len(p.split()) >= 5:
        return True
    return False


def reflow_paragraphs(text: str) -> str:
    """Reconstruye párrafos rotos manteniendo intactas todas las palabras en orden."""
    blocks = [b.strip() for b in re.split(r"\r?\n\s*\r?\n", text) if b.strip()]
    merged: List[str] = []
    blocks_since_sep = 99
    for blk in blocks:
        if blk == SEP_LINE:
            blocks_since_sep = 0
            merged.append(blk)
            continue
        blocks_since_sep += 1
        # Preservar el título corto inmediatamente después de la cabecera URL sin fundirlo en el primer párrafo largo
        if blocks_since_sep == 2 and len(merged[-1]) <= 110 and len(blk.split()) >= 8:
            merged.append(blk)
            continue
        if merged and should_join_lines(merged[-1], blk):
            # Si el bloque siguiente empieza con puntuación de cierre/coma, pegar sin espacio extra
            if blk[0] in (",", ".", ";", ":", ")", "]", "!", "?"):
                merged[-1] = merged[-1] + blk
            else:
                merged[-1] = merged[-1] + " " + blk
        else:
            merged.append(blk)
    return "\n\n".join(merged)


def normalize_whitespace_tokens(text: str) -> List[str]:
    """Tokenización de palabras estable para auditar fidelidad 1:1."""
    # Normaliza puntuación pegada tras unión de línea solo para comparar secuencia léxica
    return re.findall(r"\w+", text, flags=re.UNICODE)


def extract_yaml_field(fm: str, key: str) -> str:
    m = re.search(rf"^{re.escape(key)}:\s*\"?([^\r\n\"]+)\"?", fm, flags=re.MULTILINE)
    return m.group(1).strip() if m else ""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(SRC_DIR.glob("02_SBS_*.md"))
    report: List[Dict[str, object]] = []

    for src_path in files:
        raw = src_path.read_text(encoding="utf-8")
        fm, pre_lit, body, audit_tail = split_frontmatter_and_literal(raw)
        stripped, n_hdr, n_side = strip_web_chrome(body)
        reflowed = reflow_paragraphs(stripped)

        # Verificación estricta: todas las palabras del texto clínico sin cabeceras coinciden 1:1
        words_before = normalize_whitespace_tokens(stripped)
        words_after = normalize_whitespace_tokens(reflowed)
        exact_word_fidelity = words_before == words_after
        if not exact_word_fidelity:
            raise RuntimeError(f"Pérdida o alteración de palabras detectada en {src_path.name}")

        sha_clean = hashlib.sha256(reflowed.encode("utf-8")).hexdigest()
        sha_orig = extract_yaml_field(fm, "sha256_literal")

        out_doc = (
            f"---\n"
            f"{fm}\n"
            f"sha256_limpio: \"{sha_clean}\"\n"
            f"limpieza_cabeceras_web: {n_hdr}\n"
            f"limpieza_barras_laterales: {n_side}\n"
            f"fidelidad_lexica_1a1: true\n"
            f"---\n\n"
            f"<!-- TEXTO CLÍNICO LIMPIO SIN RUÍDO WEB (FIDELIDAD LÉXICA 1:1 VERIFICADA) -->\n"
            f"<!-- sha256_literal_fuente: {sha_orig} -->\n\n"
            f"{reflowed}\n"
        )
        out_path = OUT_DIR / src_path.name
        out_path.write_text(out_doc, encoding="utf-8")

        report.append({
            "file": src_path.name,
            "headers_removed": n_hdr,
            "sidebars_removed": n_side,
            "word_tokens": len(words_after),
            "exact_word_fidelity": exact_word_fidelity,
            "sha256_literal_fuente": sha_orig,
            "sha256_limpio": sha_clean,
        })

    manifest_out = OUT_DIR / "CLEANING_AUDIT_MANIFEST.json"
    manifest_out.write_text(
        json.dumps({"total_files": len(report), "files": report}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"CLEANED_OK: {len(report)} archivos | fidelidad_1a1=100% | salida={OUT_DIR}")


if __name__ == "__main__":
    main()
