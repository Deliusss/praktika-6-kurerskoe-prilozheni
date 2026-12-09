#!/usr/bin/env python3
"""Lightweight source-level validation for the practice 6 documentation set."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "docs" / "specification.adoc"
README = ROOT / "README.adoc"
DOT = ROOT / "models" / "system-architecture.dot"

REQUIRED_FILES = [
    README,
    SPEC,
    DOT,
    ROOT / "models" / "system-architecture.svg",
    ROOT / "models" / "system-architecture.png",
    ROOT / "models" / "README.adoc",
    ROOT / "models" / "ui-01-courier-mockup.png",
    ROOT / "models" / "ui-02-accountant-mockup.png",
    ROOT / "sources" / "practice-3.docx",
    ROOT / "sources" / "practice-4.docx",
    ROOT / "sources" / "practice-5.docx",
]

REQ_IDS = [
    "BR-01", "UR-01", "FR-01", "FR-02", "FR-03", "FR-04", "FR-05", "FR-06", "FR-07",
    "NFR-01", "NFR-02", "BP-01",
]
EXPECTED_COMPONENTS = ["C-01", "C-02", "C-03", "C-04", "C-05"]
EXPECTED_INTERFACES = ["UI-01", "UI-02", "IF-01", "IF-02"]
EXPECTED_ACTORS = ["A-01", "A-02", "A-03", "D-01"]

errors = []
checks = []

missing = [str(p.relative_to(ROOT)) for p in REQUIRED_FILES if not p.exists()]
if missing:
    errors.append("Отсутствуют обязательные файлы: " + ", ".join(missing))
else:
    checks.append(f"Наличие обязательных файлов: OK ({len(REQUIRED_FILES)} файлов)")

spec_text = SPEC.read_text(encoding="utf-8") if SPEC.exists() else ""
dot_text = DOT.read_text(encoding="utf-8") if DOT.exists() else ""
readme_text = README.read_text(encoding="utf-8") if README.exists() else ""

# Anchors and internal cross-references.
anchors = re.findall(r"^\[\[([A-Za-z0-9_-]+)\]\]$", spec_text, flags=re.M)
if len(anchors) != len(set(anchors)):
    errors.append("В specification.adoc обнаружены повторяющиеся якоря")
else:
    checks.append(f"Уникальность якорей AsciiDoc: OK ({len(anchors)} якорей)")
anchor_set = set(anchors)
xrefs = re.findall(r"<<([A-Za-z0-9_-]+)(?:,[^>]*)?>>", spec_text)
missing_xrefs = sorted(set(xrefs) - anchor_set)
if missing_xrefs:
    errors.append("Не найдены цели внутренних ссылок: " + ", ".join(missing_xrefs))
else:
    checks.append(f"Внутренние ссылки AsciiDoc: OK ({len(xrefs)} ссылок)")

# Local file links in the README and the converted specification.
local_link_errors = []
local_link_count = 0
for doc_path in [README, SPEC, ROOT / "models" / "README.adoc", ROOT / "sources" / "README.adoc"]:
    if not doc_path.exists():
        continue
    text = doc_path.read_text(encoding="utf-8")
    for target in re.findall(r"link:([^\[]+)\[", text):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        local_link_count += 1
        if not (doc_path.parent / target).resolve().exists():
            local_link_errors.append(f"{doc_path.relative_to(ROOT)} -> {target}")
if local_link_errors:
    errors.append("Не разрешены локальные файловые ссылки: " + "; ".join(local_link_errors))
else:
    checks.append(f"Локальные файловые ссылки: OK ({local_link_count} ссылок)")

# Images must resolve relative to the specification file.
image_targets = re.findall(r"^image::([^\[]+)\[", spec_text, flags=re.M)
missing_images = []
for target in image_targets:
    imagesdir_match = re.search(r"^:imagesdir:\s*(.+)$", spec_text, flags=re.M)
    image_base = (SPEC.parent / imagesdir_match.group(1).strip()) if imagesdir_match else SPEC.parent
    if not (image_base / target).resolve().exists():
        missing_images.append(target)
if missing_images:
    errors.append("Не найдены файлы изображений: " + ", ".join(missing_images))
else:
    checks.append(f"Ссылки на изображения: OK ({len(image_targets)} изображений)")

# Each requirement must have an explicit anchor and one heading.
for req in REQ_IDS:
    anchor = "req-" + req.lower()
    if anchor not in anchor_set:
        errors.append(f"Нет якоря для требования {req}")
    if not re.search(rf"^={{2,4}}\s+{re.escape(req)}\b", spec_text, flags=re.M):
        errors.append(f"Нет отдельного раздела с формулировкой {req}")
if not any(e.startswith("Нет якоря") or e.startswith("Нет отдельного раздела") for e in errors):
    checks.append(f"Идентификаторы требований: OK ({len(REQ_IDS)} из {len(REQ_IDS)})")

# Check that the selected architecture and all key identifiers match in text and model.
for token in EXPECTED_COMPONENTS + EXPECTED_INTERFACES + EXPECTED_ACTORS:
    if token not in spec_text:
        errors.append(f"В спецификации отсутствует обозначение {token}")
    if token not in dot_text:
        errors.append(f"В архитектурной модели отсутствует обозначение {token}")
if "модульный монолит" not in spec_text.lower() or "модульный монолит" not in dot_text.lower():
    errors.append("Выбранная архитектура 'модульный монолит' не согласована между спецификацией и моделью")
if not any("отсутствует обозначение" in e or "архитектура" in e for e in errors):
    checks.append("Согласованность компонентов, интерфейсов, акторов и выбранной архитектуры: OK")

# Ensure the scope and the open BR-01 numeric discrepancy are preserved and visible.
for phrase in ["5 минут", "30 секунд", "80%", "1 минуту"]:
    if phrase not in spec_text:
        errors.append(f"В спецификации не отражён вопрос числовой цели BR-01: нет '{phrase}'")
if not any("числовой цели BR-01" in e for e in errors):
    checks.append("Открытый вопрос по числовой цели BR-01 отмечен: OK")

# README's source and build separation.
for folder in ["docs/", "models/", "sources/", "build/"]:
    if folder not in readme_text:
        errors.append(f"В README не описан каталог {folder}")
if not any(e.startswith("В README") for e in errors):
    checks.append("Описание структуры и разделение исходников/сборки: OK")

print("Проверка комплекта документации (локальная проверка исходников)")
print("=" * 62)
for item in checks:
    print("[OK] " + item)
for item in errors:
    print("[ОШИБКА] " + item)
print("=" * 62)
print(f"Итог: {'УСПЕШНО' if not errors else 'ЕСТЬ ОШИБКИ'}")
sys.exit(1 if errors else 0)
