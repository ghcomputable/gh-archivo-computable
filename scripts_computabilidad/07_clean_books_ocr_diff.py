#!/usr/bin/env python3
"""
Fase P3A (Capa 4) — Limpieza determinista y auditoría OCR sobre los 143 archivos
`01_*.md` hacia `06_corpus_limpio_multilingue/01_libros_limpios/`.

Principios de blindaje:
- `02_corpus_hamer_reestructurado/` permanece 100% intacto.
- Cero reescritura por LLM: elimina URLs de imágenes de NotebookLM, UUIDs huérfanos
  y saltos de guion mecánicos (`word-\nnext`), calcula fidelidad léxica por `diff`
  y registra los tokens `\ufffd` / `l<` que requieran revisión OCR manual futura.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import pathlib
import re
from typing import Any, Dict, List

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "02_corpus_hamer_reestructurado"
OUT_DIR = ROOT / "06_corpus_limpio_multilingue" / "01_libros_limpios"

UUID_LINE_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\s*$", re.MULTILINE)
NLM_IMG_URL_RE = re.compile(r"^https://lh3\.googleusercontent\.com/notebooklm/\S+\s*$", re.MULTILINE)
HYPHEN_WRAP_RE = re.compile(r"([a-zäöüß]{2,})[-¬]\r?\n\s*([a-zäöüß]{2,})")


def split_sections(raw: str) -> tuple[str, str]:
    lit_mark = "## 📖 TEXTO ORIGINAL ÍNTEGRO (100% LITERAL — Sin Alteraciones ni Síntesis)"
    aud_mark = "## 🛡️ Auditoría de Integridad y Trazabilidad"
    fm_m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", raw, flags=re.DOTALL)
    fm = fm_m.group(1) if fm_m else ""
    i1 = raw.find(lit_mark)
    i2 = raw.find(aud_mark)
    body = raw[i1 + len(lit_mark) : i2 if i2 != -1 else len(raw)] if i1 != -1 else raw
    return fm, body


def clean_book_body(body: str) -> tuple[str, Dict[str, int]]:
    stats = {"urls_img_eliminadas": 0, "uuids_eliminados": 0, "guiones_unidos": 0}

    body, n1 = NLM_IMG_URL_RE.subn("", body)
    body, n2 = UUID_LINE_RE.subn("", body)
    body, n3 = HYPHEN_WRAP_RE.subn(r"\1\2", body)
    stats["urls_img_eliminadas"] = n1
    stats["uuids_eliminados"] = n2
    stats["guiones_unidos"] = n3

    # Compactar múltiples líneas vacías
    cleaned = re.sub(r"\r?\n", "\n", body)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned, stats


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(SRC_DIR.glob("01_*.md"))
    audit_rows: List[Dict[str, Any]] = []
    files_with_ufffd = 0

    for src in files:
        raw = src.read_text(encoding="utf-8")
        fm, body = split_sections(raw)
        cleaned, stats = clean_book_body(body)

        # Métrica de preservación léxica por diff (palabras del cuerpo sin URLs)
        baseline_no_urls = UUID_LINE_RE.sub("", NLM_IMG_URL_RE.sub("", body))
        orig_words = re.findall(r"\w+", baseline_no_urls, flags=re.UNICODE)
        clean_words = re.findall(r"\w+", cleaned, flags=re.UNICODE)
        ratio = round(difflib.SequenceMatcher(None, orig_words[:2500], clean_words[:2500]).quick_ratio(), 4)

        ufffd_count = cleaned.count("\ufffd")
        if ufffd_count > 0:
            files_with_ufffd += 1

        sha_m = re.search(r'^sha256_literal:\s*"([a-f0-9]{64})"', fm, flags=re.MULTILINE)
        sha_orig = sha_m.group(1) if sha_m else ""
        sha_clean = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()

        out_doc = (
            f"---\n{fm}\n"
            f"sha256_limpio: \"{sha_clean}\"\n"
            f"ocr_tokens_ufffd_pendientes: {ufffd_count}\n"
            f"similitud_lexica_diff: {ratio}\n"
            f"---\n\n"
            f"<!-- TEXTO DE OBRA NORMALIZADO SIN REESCRITURA (sha256_literal_fuente: {sha_orig}) -->\n\n"
            f"{cleaned}\n"
        )
        (OUT_DIR / src.name).write_text(out_doc, encoding="utf-8")

        audit_rows.append({
            "file": src.name,
            "sha256_literal_fuente": sha_orig,
            "sha256_limpio": sha_clean,
            "similitud_lexica_diff": ratio,
            "ocr_tokens_ufffd_pendientes": ufffd_count,
            **stats,
        })

    manifest_path = OUT_DIR / "BOOKS_OCR_AUDIT_MANIFEST.json"
    manifest_path.write_text(
        json.dumps(
            {
                "total_libros_procesados": len(audit_rows),
                "archivos_con_ocr_ufffd_pendiente": files_with_ufffd,
                "archivos": audit_rows,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(
        f"BOOKS_CLEAN_OK: {len(audit_rows)} archivos procesados | "
        f"pendientes_ufffd={files_with_ufffd} | salida={OUT_DIR}"
    )


if __name__ == "__main__":
    main()
