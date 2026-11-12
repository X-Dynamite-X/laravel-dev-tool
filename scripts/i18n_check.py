#!/usr/bin/env bash
#!/usr/bin/env python3
"""scripts/i18n_check.py - Verify 100% parity between 'en' and 'ar' in i18n.js."""

import re
import sys
from pathlib import Path

I18N_FILE = Path(__file__).resolve().parent.parent / "ui" / "web" / "i18n.js"


def parse_dict(text: str, lang: str) -> dict[str, str]:
    # Locate dictionary block for the requested language
    start_match = re.search(rf"\b{lang}\s*:\s*\{{", text)
    if not start_match:
        print(f"Error: Could not find '{lang}' dictionary block in {I18N_FILE}")
        sys.exit(1)

    idx = start_match.end()
    depth = 1
    end_idx = idx
    while depth > 0 and end_idx < len(text):
        if text[end_idx] == "{":
            depth += 1
        elif text[end_idx] == "}":
            depth -= 1
        end_idx += 1

    block = text[idx : end_idx - 1]
    # Extract key: value pairs
    pairs = {}
    for line in block.splitlines():
        line = line.strip()
        if not line or line.startswith("//"):
            continue
        m = re.match(r'^([a-zA-Z0-9_\-]+)\s*:\s*["\'](.*)["\'],?\s*$', line)
        if m:
            pairs[m.group(1)] = m.group(2)
    return pairs


def main():
    if not I18N_FILE.is_file():
        print(f"File not found: {I18N_FILE}")
        sys.exit(1)

    text = I18N_FILE.read_text(encoding="utf-8")
    en_dict = parse_dict(text, "en")
    ar_dict = parse_dict(text, "ar")

    print(f"i18n Parity Check: Found {len(en_dict)} 'en' keys, {len(ar_dict)} 'ar' keys.")

    missing_in_ar = [k for k in en_dict if k not in ar_dict]
    missing_in_en = [k for k in ar_dict if k not in en_dict]

    if missing_in_ar:
        print(f"❌ Error: {len(missing_in_ar)} keys missing in 'ar' dictionary:")
        for k in missing_in_ar[:20]:
            print(f"   - {k}")
        if len(missing_in_ar) > 20:
            print(f"   ... and {len(missing_in_ar) - 20} more.")

    if missing_in_en:
        print(f"❌ Error: {len(missing_in_en)} keys missing in 'en' dictionary:")
        for k in missing_in_en[:20]:
            print(f"   - {k}")
        if len(missing_in_en) > 20:
            print(f"   ... and {len(missing_in_en) - 20} more.")

    if missing_in_ar or missing_in_en:
        sys.exit(1)

    print("✔ Parity 100%: All keys are present in both English and Arabic! 🎉")


if __name__ == "__main__":
    main()
