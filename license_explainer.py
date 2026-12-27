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
    print(f"License file: {path}")
    print(f"Detected: {result['name']} [{result['id']}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
