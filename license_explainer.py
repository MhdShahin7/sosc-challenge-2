#!/usr/bin/env python3
"""Plain-English license explainer for beginner open-source contributors.

Stdlib only. Step 1: locate a license file and identify common licenses.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LICENSE_PREFIXES = ("license", "licence", "copying")
LICENSE_EXTS = ("", ".md", ".txt", ".rst", ".html", ".text")


def find_license(folder: Path) -> Path | None:
    """Return the best LICENSE/COPYING file in folder, or None."""
    if not folder.is_dir():
        return None

    def candidates(directory: Path) -> list[Path]:
        found = []
        for entry in directory.iterdir():
            if not entry.is_file():
                continue
            name = entry.name.lower()
            stem = Path(name).stem.lower()
            suffix = Path(name).suffix.lower()
            if stem.startswith(LICENSE_PREFIXES) and suffix in LICENSE_EXTS:
                found.append(entry)
        return found

    def priority(path: Path) -> tuple[int, str]:
        name = path.name.lower()
        exact = ("license", "license.md", "license.txt", "copying", "licence")
        if name in exact:
            return (0, name)
        return (1, name)

    root_hits = sorted(candidates(folder), key=priority)
    if root_hits:
        return root_hits[0]

    # Some repos keep the license in docs/ or legal/.
    for sub in sorted(p for p in folder.iterdir() if p.is_dir()):
        if sub.name.lower() in {"docs", "doc", "legal", "licenses"}:
            hits = sorted(candidates(sub), key=priority)
            if hits:
                return hits[0]
    return None


def normalize(text: str) -> str:
    """Lowercase and collapse whitespace/punctuation spacing for matching."""
    text = text.replace("\ufeff", "")
    text = re.sub(r"\s+", " ", text.lower()).strip()
    return text


# Each rule: (id, display name, all required distinctive phrases)
RULES: list[tuple[str, str, tuple[str, ...]]] = [
    (
        "Unlicense",
        "The Unlicense (public domain)",
        ("this is free and unencumbered software released into the public domain",),
    ),
    (
        "MIT",
        "MIT License",
        (
            "permission is hereby granted, free of charge, to any person obtaining a copy",
            "the above copyright notice and this permission notice shall be included",
            "without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense",
        ),
    ),
    (
        "Apache-2.0",
        "Apache License 2.0",
        ("apache license", "version 2.0, january 2004", "http://www.apache.org/licenses/"),
    ),
    (
        "GPL-3.0-or-later",
        "GNU GPL v3 (or later)",
        ("gnu general public license", "version 3, 29 june 2007"),
    ),
    (
        "GPL-2.0-or-later",
        "GNU GPL v2 (or later)",
        ("gnu general public license", "version 2, june 1991"),
    ),
    (
        "LGPL-3.0",
        "GNU LGPL v3",
        ("gnu lesser general public license", "version 3, 29 june 2007"),
    ),
    (
        "LGPL-2.1",
        "GNU LGPL v2.1",
        ("gnu lesser general public license", "version 2.1, february 1999"),
    ),
    (
        "BSD-3-Clause",
        "BSD 3-Clause License",
        (
            "redistribution and use in source and binary forms",
            "neither the name of",
            "may be used to endorse or promote products derived",
        ),
    ),
    (
        "BSD-2-Clause",
        "BSD 2-Clause License",
        ("redistribution and use in source and binary forms", "list of conditions and the following disclaimer"),
    ),
    (
        "MPL-2.0",
        "Mozilla Public License 2.0",
        ("mozilla public license version 2.0", "mozilla.org/mpl/2.0/"),
    ),
]

TRICKY_MARKERS = (
    "non-commercial",
    "noncommercial",
    "not for commercial",
    "no commercial",
    "personal use only",
    "educational purposes only",
    "you may not sell",
    "without prior written permission",
    "prior written consent",
    "do not redistribute",
    "no redistribution",
)


def detect_license(text: str) -> dict[str, object]:
    """Identify a common license. Never guess when evidence is missing."""
    norm = normalize(text)
    if len(norm) < 40:
        return {"id": "unknown", "name": "Unknown license", "tricky": False}

    # BSD-3 must be tested before BSD-2 (its text is a superset).
    for lic_id, display, required in RULES:
        if all(p in norm for p in required):
            tricky = any(m in norm for m in TRICKY_MARKERS)
            return {
                "id": lic_id + (" (modified)" if tricky else ""),
                "name": display + (" — with extra/restricted terms" if tricky else ""),
                "tricky": tricky,
            }
    return {"id": "unknown", "name": "Unknown license", "tricky": False}


# Plain-English guidance for each recognized license.
SUMMARIES: dict[str, dict[str, list[str]]] = {
    "MIT": {
        "can": ["Use, copy, modify, merge, publish, distribute, sublicense and sell the code."],
        "must": ["Keep the copyright notice and this permission notice in copies or substantial parts."],
        "watch": ["No warranty and no promise of liability from the author.", "Using a trademark or the author's name to endorse your product is not granted."],
    },
    "Apache-2.0": {
        "can": ["Use, copy, modify, merge, publish, distribute, sublicense and sell the code.", "Use patents held by contributors that cover their contributed code."],
        "must": ["Keep the copyright, license and NOTICE contents in what you distribute.", "State clearly when you change files.", "Include a copy of the Apache-2.0 license."],
        "watch": ["Patent grant ends if you sue over patents tied to this work.", "No warranty; trademark use is not granted."],
    },
    "GPL-3.0-or-later": {
        "can": ["Use, study, modify and share the code, including commercially."],
        "must": ["If you distribute a modified or combined program, release that whole work under GPL-3.0 (or later) too.", "Give recipients the source code and a copy of the license.", "State changes you made."],
        "watch": ["Strong copyleft: linking this into a closed-source product you distribute usually forces that product to be GPL too.", "Private/internal use without distributing does not trigger the source-release duty."],
    },
    "GPL-2.0-or-later": {
        "can": ["Use, study, modify and share the code, including commercially."],
        "must": ["If you distribute a modified or combined program, license that work under GPL-2.0 (or later).", "Give recipients source code and a copy of the license.", "State changes you made."],
        "watch": ["Strong copyleft: distributing a closed-source work that combines with this code is usually not allowed.", "Check whether the file says 'or later' or 'only' — this tool assumes 'or later' from the version header."],
    },
    "LGPL-3.0": {
        "can": ["Use, modify and redistribute the library, including in proprietary apps, if you follow its rules.", "Link this library into your own program without making your whole program LGPL."],
        "must": ["When you redistribute the library itself, pass along the LGPL and keep notices.", "If you modify the library, license those changes under the LGPL.", "Give recipients the library's source (or a written offer) and let them relink against their own modified version."],
        "watch": ["Rules tighten if you modify the library or statically link it in ways that block relinking.", "This is not the GPL: your own separate code does not have to be LGPL."],
    },
    "LGPL-2.1": {
        "can": ["Use, modify and redistribute the library, including in proprietary apps, if you follow its rules.", "Link this library into your own program without making your whole program LGPL."],
        "must": ["Pass along the LGPL and copyright notices when you redistribute the library.", "License changes to the library under the LGPL.", "Provide the library's source and allow relinking with a modified version."],
        "watch": ["Static linking or modifications bring extra relinking/source obligations.", "This is not the GPL: your own separate code does not have to be LGPL."],
    },
    "BSD-3-Clause": {
        "can": ["Use, copy, modify and redistribute the code in source or binary form, even commercially.", "Release your changes under a different license."],
        "must": ["Keep the copyright notice, conditions and disclaimer in source distributions.", "Repeat the notice and disclaimer in the docs/materials of binary distributions.", "Get written permission before using the author's or contributors' names to endorse your product."],
        "watch": ["The no-endorsement clause is the main difference from BSD-2-Clause.", "No warranty."],
    },
    "BSD-2-Clause": {
        "can": ["Use, copy, modify and redistribute the code in source or binary form, even commercially.", "Release your changes under a different license."],
        "must": ["Keep the copyright notice, conditions and disclaimer in source distributions.", "Repeat the notice and disclaimer in the docs/materials of binary distributions."],
        "watch": ["No warranty.", "Check the notice files for any extra attribution rules added by the project."],
    },
    "MPL-2.0": {
        "can": ["Use, copy, modify and distribute the code, including commercially.", "Combine it with your own closed-source code in separate files."],
        "must": ["Share source for any MPL-licensed files you modify or distribute, under MPL-2.0.", "Keep the copyright and license notices; tell recipients where the source is."],
        "watch": ["File-level copyleft: changes to MPL files must stay MPL, but your own separate files can stay proprietary.", "Patent and notice terms apply — check the full text before shipping."],
    },
    "Unlicense": {
        "can": ["Do anything with the code: use, modify, share, sell or ignore it — no conditions."],
        "must": ["Nothing required by the license."],
        "watch": ["Public-domain dedication; check for any third-party code inside the repo with its own license.", "No warranty."],
    },
}

NOT_LEGAL_ADVICE = "Note: This is a plain-English summary, not legal advice. Check the full LICENSE file for the real terms."


def explain(result: dict[str, object], ai_text: str | None = None) -> str:
    """Build the plain-English 'you can / must / watch out' report."""
    lic_id = str(result["id"])
    base_id = lic_id.replace(" (modified)", "")
    lines: list[str] = []

    if base_id in SUMMARIES:
        lines.append(f"Recognized: {result['name']}")
        summary = SUMMARIES[base_id]
        lines.append("")
        lines.append("You can:")
        lines.extend(f"  - {item}" for item in summary["can"])
        lines.append("You must:")
        lines.extend(f"  - {item}" for item in summary["must"])
        lines.append("Watch out:")
        lines.extend(f"  - {item}" for item in summary["watch"])
        if result.get("tricky"):
            lines.append("  - This file has extra or restrictive terms beyond the standard license; read the full text.")
    else:
        lines.append("Recognized: Unknown license")
        lines.append("")
        lines.append("I don't recognize this license, so I won't guess what it allows or requires.")
        lines.append("Read the LICENSE file itself, or ask someone who knows licensing.")

    if ai_text:
        lines.append("")
        lines.append("AI explanation (unverified, second opinion only):")
        lines.append(ai_text.strip())

    lines.append("")
    lines.append(NOT_LEGAL_ADVICE)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Explain a repo's license in plain English.")
    parser.add_argument("folder", nargs="?", default=".", help="Folder to inspect (default: current folder)")
    args = parser.parse_args(argv)

    folder = Path(args.folder)
    path = find_license(folder)
    if path is None:
        print(f"No LICENSE / COPYING file found in: {folder.resolve()}")
        return 1

    result = detect_license(path.read_text(encoding="utf-8", errors="replace"))
    print(f"License file: {path}\n")
    print(explain(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
