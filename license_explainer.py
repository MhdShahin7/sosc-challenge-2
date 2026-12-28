#!/usr/bin/env python3
"""Plain-English license explainer for beginner open-source contributors.

Stdlib only. Step 1: locate a license file and identify common licenses.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

LICENSE_PREFIXES = ("license", "licence", "copying")
LICENSE_EXTS = ("", ".md", ".txt", ".rst", ".html", ".text")
# Files whose names say they are commentary about licensing, not the license itself.
NON_LICENSE_STEM_WORDS = ("readme", "faq", "notes", "guide", "summary", "info", "howto", "explanation")
MIN_LICENSE_CHARS = 220

# Bonus: OpenRouter free-model fallback, key read from .env.
DEFAULT_KEY_FILE = Path(__file__).with_name(".env")
ENV_KEY_NAME = "OPENROUTER_API_KEY"
DEFAULT_MODEL = "openrouter/free"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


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
            if (
                stem.startswith(LICENSE_PREFIXES)
                and suffix in LICENSE_EXTS
                and not any(word in stem for word in NON_LICENSE_STEM_WORDS)
            ):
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


# Each rule: (id, display name, all required distinctive phrases).
# A rule needs BOTH the formal header/version AND real grant/body language,
# so a README that merely names or links a license cannot match.
RULES: list[tuple[str, str, tuple[str, ...]]] = [
    (
        "Unlicense",
        "The Unlicense (public domain)",
        (
            "this is free and unencumbered software released into the public domain",
            "anyone is free to copy",
            "unlicense.org",
        ),
    ),
    (
        "MIT",
        "MIT License",
        (
            "permission is hereby granted, free of charge, to any person obtaining a copy",
            "without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense",
            "the above copyright notice and this permission notice shall be included",
            "without warranty of any kind",
        ),
    ),
    (
        "Apache-2.0",
        "Apache License 2.0",
        (
            "apache license",
            "version 2.0, january 2004",
            "http://www.apache.org/licenses/",
            "terms and conditions for use, reproduction, and distribution",
            "grant of copyright license",
        ),
    ),
    (
        "GPL-3.0-or-later",
        "GNU GPL v3 (or later)",
        (
            "gnu general public license",
            "version 3, 29 june 2007",
            "everyone is permitted to copy and distribute verbatim copies",
            "copyleft",
        ),
    ),
    (
        "GPL-2.0-or-later",
        "GNU GPL v2 (or later)",
        (
            "gnu general public license",
            "version 2, june 1991",
            "everyone is permitted to copy and distribute verbatim copies",
            "preamble",
        ),
    ),
    (
        "LGPL-3.0",
        "GNU LGPL v3",
        (
            "gnu lesser general public license",
            "version 3, 29 june 2007",
            "everyone is permitted to copy and distribute verbatim copies",
            "preamble",
        ),
    ),
    (
        "LGPL-2.1",
        "GNU LGPL v2.1",
        (
            "gnu lesser general public license",
            "version 2.1, february 1999",
            "everyone is permitted to copy and distribute verbatim copies",
            "preamble",
        ),
    ),
    (
        "BSD-3-Clause",
        "BSD 3-Clause License",
        (
            "redistribution and use in source and binary forms",
            "neither the name of",
            "may be used to endorse or promote products derived",
            "this software is provided by the copyright holders",
        ),
    ),
    (
        "BSD-2-Clause",
        "BSD 2-Clause License",
        (
            "redistribution and use in source and binary forms",
            "list of conditions and the following disclaimer",
            "retain the above copyright notice",
        ),
    ),
    (
        "MPL-2.0",
        "Mozilla Public License 2.0",
        (
            "mozilla public license version 2.0",
            "mozilla.org/mpl/2.0/",
            "definitions",
            "license grants and conditions",
        ),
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
    # A short note or README mention is never enough evidence of a license grant.
    if len(norm) < MIN_LICENSE_CHARS:
        return {"id": "unknown", "name": "Unknown license", "tricky": False}

    # BSD-3 must be tested before BSD-2 (its text is a superset).
    for lic_id, display, required in RULES:
        if all(p in norm for p in required):
            # The Unlicense explicitly says "commercial or non-commercial", so
            # restriction markers only flag non-standard licenses.
            tricky = False if lic_id == "Unlicense" else any(m in norm for m in TRICKY_MARKERS)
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
        if result.get("tricky"):
            lines.append("HEADS UP: this file adds restrictions that may override the standard rules below.")
            lines.append("")
        lines.append("You can:")
        lines.extend(f"  - {item}" for item in summary["can"])
        lines.append("You must:")
        lines.extend(f"  - {item}" for item in summary["must"])
        lines.append("Watch out:")
        lines.extend(f"  - {item}" for item in summary["watch"])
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


def save_key(api_key: str, path: Path = DEFAULT_KEY_FILE) -> Path:
    """Write OPENROUTER_API_KEY into a .env file, keeping any other lines."""
    api_key = api_key.strip()
    if not api_key:
        raise ValueError("API key is empty")
    existing = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    lines: list[str] = []
    replaced = False
    for line in existing:
        stripped = line.strip()
        if stripped.startswith(ENV_KEY_NAME + "=") or stripped.startswith("# " + ENV_KEY_NAME + "="):
            if not replaced:
                lines.append(f"{ENV_KEY_NAME}={api_key}")
                replaced = True
            continue
        lines.append(line)
    if not replaced:
        lines.append(f"{ENV_KEY_NAME}={api_key}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass  # Windows ignores POSIX mode bits; .gitignore keeps .env out of git.
    return path


def parse_env(text: str) -> dict[str, str]:
    """Minimal stdlib .env parser: KEY=VALUE lines, # comments, optional quotes."""
    values: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        values[key] = value
    return values


def load_key(path: Path = DEFAULT_KEY_FILE) -> str:
    """Read OPENROUTER_API_KEY from a .env file."""
    if not path.is_file():
        raise ValueError(f"No .env file at {path}. Run: python license_explainer.py --set-key YOUR_KEY")
    key = parse_env(path.read_text(encoding="utf-8")).get(ENV_KEY_NAME, "").strip()
    if not key:
        raise ValueError(f"{ENV_KEY_NAME} is missing or empty in {path}")
    return key


def ask_openrouter(
    license_text: str, api_key: str, model: str = DEFAULT_MODEL, detected_id: str = "unknown"
) -> str:
    """Ask an OpenRouter free model to explain an unknown or tricky license."""
    system = (
        "You explain software license text in plain English for beginners. "
        "Describe only what the text grants for the covered software, not the permission "
        "to copy the license document itself. "
        "Reply with exactly three short labeled bullets: 'You can:', 'You must:', 'Watch out:'. "
        "If the text is only a short note, title, or link that references a license instead of "
        "the actual terms, do NOT list permissions; say plainly that the file does not contain "
        "enough terms to tell what it allows. If it is a truncated excerpt, say so. "
        "If the text is not a real license or is ambiguous, say so plainly instead of guessing. "
        "Under 140 words. No legal advice."
    )
    user = (
        f"Local detector result: {detected_id}\n\n"
        f"LICENSE TEXT:\n{license_text[:12000]}"
    )
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0,
        "max_tokens": 2500,  # reasoning-enabled free models burn tokens before the answer
        "reasoning": {"effort": "low"},
    }
    request = urllib.request.Request(
        OPENROUTER_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/sosc-challenge-2",
            "X-Title": "license-explainer",
        },
        method="POST",
    )
    last_failure = ""
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:300]
            raise RuntimeError(f"OpenRouter HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"OpenRouter request failed: {exc.reason}") from exc

        try:
            choice = body["choices"][0]
            content = (choice.get("message") or {}).get("content")
            if content and content.strip():
                return content.strip()
            model_used = body.get("model", model)
            usage = body.get("usage", {})
            last_failure = (
                f"OpenRouter model {model_used} returned no answer "
                f"(finish_reason={choice.get('finish_reason')}, "
                f"reasoning_tokens={usage.get('completion_tokens_details', {}).get('reasoning_tokens', 0)})."
            )
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(f"Unexpected OpenRouter response: {str(body)[:300]}") from exc

    raise RuntimeError(
        f"{last_failure} Retried 3 times; retry later or use --model google/gemma-4-31b-it:free."
    )


def console_safe(text: str) -> str:
    """Map fancy Unicode punctuation to ASCII and drop chars the console cannot print."""
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    replacements = str.maketrans({
        "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
        "\u2013": "-", "\u2014": "-", "\u2011": "-", "\u2212": "-",
        "\u2022": "-", "\u2026": "...", "\u00a0": " ",
    })
    return text.translate(replacements).encode(encoding, errors="replace").decode(encoding)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Explain a repo's license in plain English.")
    parser.add_argument("folder", nargs="?", default=".", help="Folder to inspect (default: current folder)")
    parser.add_argument("--set-key", metavar="KEY", help="Store an OpenRouter API key in .env and exit")
    parser.add_argument("--key-file", type=Path, default=DEFAULT_KEY_FILE, help="Path to the .env file")
    parser.add_argument("--ai", action="store_true", help="Ask OpenRouter about an unknown or tricky license")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"OpenRouter model (default: {DEFAULT_MODEL})")
    args = parser.parse_args(argv)

    if args.set_key is not None:
        try:
            saved = save_key(args.set_key, args.key_file)
        except ValueError as exc:
            print(f"Key error: {exc}", file=sys.stderr)
            return 1
        print(f"Saved {ENV_KEY_NAME} to {saved} (.env is gitignored; never commit it).")
        return 0

    folder = Path(args.folder)
    path = find_license(folder)
    if path is None:
        print(f"License file: none found in {folder.resolve()}\n")
        print(explain({"id": "unknown", "name": "Unknown license", "tricky": False}))
        return 1

    license_text = path.read_text(encoding="utf-8", errors="replace")
    result = detect_license(license_text)
    ai_text: str | None = None
    ai_error = False

    if args.ai:
        if result["id"] == "unknown" or result.get("tricky"):
            try:
                api_key = load_key(args.key_file)
                ai_text = ask_openrouter(license_text, api_key, args.model, str(result["id"]))
            except (ValueError, RuntimeError) as exc:
                print(console_safe(f"AI fallback unavailable: {exc}"), file=sys.stderr)
                ai_error = True
        else:
            print("AI fallback is only used for unknown or tricky licenses; using the local summary.")

    print(console_safe(f"License file: {path}\n"))
    print(console_safe(explain(result, ai_text)))
    return 1 if ai_error else 0


if __name__ == "__main__":
    sys.exit(main())
