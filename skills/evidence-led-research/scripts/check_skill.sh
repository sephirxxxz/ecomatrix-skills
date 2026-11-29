#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

required=(
  "SKILL.md"
  "references/INDEX.md"
  "references/user/INDEX.md"
  "references/search.md"
  "references/structure.md"
  "references/delivery.md"
  "references/presentation.md"
  "references/review.md"
  "references/materials.md"
  "references/figures.md"
  "references/figure-style.md"
  "templates/figure-schematic.html"
  "templates/brief.md"
  "templates/evidence.md"
  "templates/outline.md"
  "templates/review.md"
  "templates/figure-spec.md"
  "templates/sources.md"
  "templates/coverage.md"
  "CHANGELOG.md"
  "scripts/audit_figures.py"
  "scripts/wordcount.py"
  "scripts/make_docx.py"
  "scripts/check_skill.sh"
)

missing=0

for f in "${required[@]}"; do
  if [[ ! -f "$f" ]]; then
    echo "MISSING: $f"
    missing=1
  fi
done

if ! awk '
  NR > 1 && /^---$/ { exit }
  /^metadata:[[:space:]]*$/ { in_metadata = 1; next }
  /^[^[:space:]]/ { in_metadata = 0 }
  in_metadata && /^  version:[[:space:]]+[^[:space:]]/ { found = 1 }
  END { exit !found }
' SKILL.md; then
  echo "MISSING: metadata.version in SKILL.md frontmatter"
  missing=1
fi

while IFS= read -r ref; do
  if [[ -n "$ref" && ! -f "$ref" ]]; then
    echo "BROKEN INDEX REF: $ref"
    missing=1
  fi
done < <(grep -oE '`(references|templates)/[^`]+`' references/INDEX.md | tr -d '`' | sort -u)

if [[ $missing -ne 0 ]]; then
  echo "Skill check failed."
  exit 1
fi

echo "Skill check passed: ${#required[@]} required files, version present, INDEX references resolve."
