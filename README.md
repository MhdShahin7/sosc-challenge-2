# License Explainer — plain English for beginner open-source contributors

## The problem

A beginner clones an open-source repo, opens the `LICENSE` file, and hits a wall of legal text.
They want three simple answers before they touch the code: **am I allowed to use it, modify it, and share it?**
Most license files do not answer that in a way a newcomer can read quickly.

## What this tool does

`license_explainer.py` is a small Python 3 script, **standard library only** (no `pip install` needed):

1. Finds a `LICENSE`, `LICENCE`, or `COPYING` file in a folder (root first, then `docs/`, `doc/`, `legal/`, `licenses/`).
2. Recognizes the common licenses by their actual text:
   MIT, Apache-2.0, GPL-2.0/3.0, LGPL-2.1/3.0, BSD-2-Clause, BSD-3-Clause, MPL-2.0, and The Unlicense.
3. Prints a short **You can / You must / Watch out** summary in plain English.
4. Flags known licenses that contain extra restrictions (e.g. MIT with a "non-commercial only" clause).
5. **Says "Unknown license" honestly** when it does not recognize the text — it never guesses.
   A `README.md` that merely mentions MIT/Apache/GPL is not treated as a license file, and short
   "MIT License — see link" stubs are not recognized as a full grant.
6. Always prints a **not legal advice** note.
7. Bonus: for unknown or tricky licenses, `--ai` sends the license text to a free OpenRouter model for a second opinion, using an API key read from `.env`.

## Run it from scratch (follow these steps literally)

You need Python 3.10 or newer and Git. Check Python first:

```bash
python --version
```

If that says Python is not found on Windows, try `py -3 --version` and use `py -3` in place of `python` in every command below.

1. Clone the repo:

   ```bash
   git clone https://github.com/MhdShahin7/sosc-challenge-2.git
   ```

2. Go into the folder:

   ```bash
   cd sosc-challenge-2
   ```

3. Run the quick test suite (should print `OK`):

   ```bash
   python -m unittest -v test_license_explainer.py
   ```

4. Try it on a known license:

   ```bash
   python license_explainer.py samples/mit
   ```

5. Try it on something it should **not** recognize:

   ```bash
   python license_explainer.py samples/custom-unknown
   ```

6. Try the tricky case (MIT plus a non-commercial clause):

   ```bash
   python license_explainer.py samples/mit-modified
   ```

7. Check the false-positive case (a README that mentions MIT/Apache/GPL but is not a license):

   ```bash
   python license_explainer.py samples/readme-mentions-mit
   ```

   It should say `Recognized: Unknown license` and give you no permissions.

8. Use it on any repo you cloned, passing that repo's folder path:

   ```bash
   python license_explainer.py path/to/the/cloned/repo
   ```

   With no folder argument it checks the current folder:

   ```bash
   cd path/to/the/cloned/repo
   python license_explainer.py
   ```

   On Windows, paste the full path in quotes if it has spaces, e.g.
   `python license_explainer.py "C:\Users\<your-username>\Documents\My Repo"`.

## Bonus: AI explanation for unknown or tricky licenses

![AI feature output](screenshot.jpg)

The local detector is deliberately honest: when it does not know, it says so.
If you want a second opinion from an AI model, use OpenRouter's free model router
(`openrouter/free`, $0 prompt and completion on the free tier).

1. Make a free account and create an API key at <https://openrouter.ai/keys>.
   It starts with `sk-or-...`.

2. Store the key next to the script. Replace the placeholder with your real key:

   ```bash
   python license_explainer.py --set-key "sk-or-v1-PASTE_YOUR_KEY_HERE"
   ```

   This writes `.env` in the repo folder with a single line:
   `OPENROUTER_API_KEY=sk-or-...`. Or create `.env` yourself with that line.
   `.gitignore` excludes `.env` — **never commit `.env`**; treat it as a secret file.

3. Ask for an AI explanation on an unknown license:

   ```bash
   python license_explainer.py --ai samples/custom-unknown
   ```

   Or on a modified/tricky license:

   ```bash
   python license_explainer.py --ai samples/mit-modified
   ```

4. Optional: choose a different OpenRouter model (the default `openrouter/free` rotates through
   free models, several of which are reasoning models):

   ```bash
   python license_explainer.py --ai samples/custom-unknown --model "openrouter/free"
   ```

   The request sets `reasoning: {"effort": "low"}` and a 2500-token budget, and retries up to
   3 times if the router picks a reasoning model that burns the whole budget without an answer.
   For a non-reasoning free model, try `--model "google/gemma-4-31b-it:free"` (free-tier rate
   limits apply). The prompt tells the AI not to guess when a file only references a license or
   is a truncated excerpt; tiny sample files are excerpts, so the AI will often flag them as
   incomplete while full license files get a complete summary.

`--ai` only calls the API when the local result is **unknown** or **tricky**. For a clean recognized
license it uses the local summary and tells you no AI call was needed. The AI section is always
labelled "unverified, second opinion only", and the "not legal advice" note stays at the bottom.

To use a `.env` file elsewhere, pass `--key-file path/to/.env`.
If you want to remove the key, just delete `.env`.

## Command reference

| Command | What it does |
|---|---|
| `python license_explainer.py [folder]` | Find and explain the license in `folder` (default: `.`) |
| `python license_explainer.py --set-key "KEY"` | Save `OPENROUTER_API_KEY` to `.env` and exit |
| `python license_explainer.py --ai [folder]` | Add an AI second opinion for unknown/tricky licenses |
| `python license_explainer.py --model ID --ai [folder]` | Override the default `openrouter/free` model |
| `python license_explainer.py --key-file PATH --ai [folder]` | Read the key from a different `.env` file |
| `python -m unittest -v test_license_explainer.py` | Run all 13 tests |

## Sample files

- `samples/mit/LICENSE`, `samples/apache-2.0/COPYING`, `samples/gpl-3.0/LICENSE`,
  `samples/bsd-3-clause/LICENSE`, `samples/mpl-2.0/LICENSE`, `samples/unlicense/LICENSE` —
  tiny recognizable license texts.
- `samples/mit-modified/LICENSE` — MIT with an added "non-commercial" clause (tricky).
- `samples/custom-unknown/LICENSE` — a hand-written rule set the detector must **not** recognize.
- `samples/readme-mentions-mit/README.md`, `samples/license-stub/LICENSE`,
  `samples/license-notes/LICENSE-NOTES.md` — false-positive traps that must stay "Unknown license"
  (or be ignored as documentation rather than a license file).

## AI session log

- Full build transcript: [`ai-session.json`](https://github.com/MhdShahin7/sosc-challenge-2/blob/main/ai-session.json)
- Short written log: [`AI-LOG.md`](AI-LOG.md)
- Notes folder: [`ai-session/`](ai-session/README.md)

## Limits

- Detection matches distinctive phrases from license texts. Abbreviated, translated, or heavily
  edited license files can fall through to "Unknown license" on purpose.
- "or later" vs "only" in GPL/LGPL files is inferred from the version header, so check the full
  text before relying on it.
- This is a plain-English summary, **not legal advice**. Read the full `LICENSE` file for the real terms.
