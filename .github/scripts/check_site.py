#!/usr/bin/env python3
"""
Cortex Club website: content checks.

Runs automatically on every pull request (see .github/workflows/check-site.yml)
and catches the mistakes that otherwise make content silently disappear from
the live site. Run it yourself from the repository folder with:

    python3 .github/scripts/check_site.py

ERRORS (red cross, fix before merging):
  - a JSON file that isn't valid (missing/extra comma, unescaped quote, ...)
  - a file listed in an index.json that doesn't exist
  - an event/news/gallery/committee file missing a required field, or a bad date
  - a photo, image or logo that a file points to but that doesn't exist
  - a file the site needs whose name or folder starts with "_" (GitHub Pages
    doesn't publish those)
  - an event file in the wrong place (e.g. events/events/...) or without ".json"
  - an image over 2 MB
  - a broken link (<a ...>) inside a description
  - week1Sunday in utils/term-neuron.js not being a Sunday

WARNINGS (yellow notes, merging is fine but have a look):
  - an event, news or gallery file that isn't listed in its index.json
    (it won't show on the site; fine if you archived it on purpose)
  - an image over 500 KB (slow to load; aim for under 500 KB)
  - the same file listed twice in an index.json

Uses only Python's standard library.
"""
import datetime
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
IMAGE_WARN_BYTES = 500_000
IMAGE_ERROR_BYTES = 2_000_000
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg")

errors, warnings = [], []


def rel(path):
    return os.path.relpath(path, ROOT)


def error(path, msg):
    errors.append((rel(path), msg))


def warn(path, msg):
    warnings.append((rel(path), msg))


def load_json(path):
    """Return parsed JSON, or None after recording a plain-English error."""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        lines = e.doc.splitlines()
        here = lines[e.lineno - 1] if 0 < e.lineno <= len(lines) else ""
        at_line_start = here[: e.colno - 1].strip() == ""
        # Nearest non-blank line above, for "missing comma" cases.
        prev_no = e.lineno - 1
        while prev_no > 0 and not lines[prev_no - 1].strip():
            prev_no -= 1
        prev = lines[prev_no - 1].strip() if prev_no > 0 else ""

        if "Expecting ',' delimiter" in e.msg and at_line_start and prev:
            msg = (f"Not valid JSON: a comma is probably missing at the end of line {prev_no}, "
                   f"which reads: {prev[:120]}   (add a comma after it, unless it's the last item before ] or }})")
        elif "Expecting ',' delimiter" in e.msg:
            snippet = here[max(0, e.colno - 40): e.colno + 20].strip()
            msg = (f"Not valid JSON on line {e.lineno}, around column {e.colno}: probably a quote mark inside "
                   f"the text that needs a backslash in front (write \\\" instead of \"). Near: ...{snippet}...")
        elif "trailing comma" in e.msg or (("Expecting property name" in e.msg or "Expecting value" in e.msg) and at_line_start):
            where = prev_no if at_line_start and prev else e.lineno
            text = prev if at_line_start and prev else here.strip()
            msg = (f"Not valid JSON: probably an extra comma at the end of line {where}, which reads: {text[:120]}   "
                   f"(the last item before ] or }} must not have a comma after it)")
        else:
            msg = f"Not valid JSON (line {e.lineno}, column {e.colno}: {e.msg})." + (f" Line {e.lineno} reads: {here.strip()[:120]}" if here.strip() else "")
        error(path, msg)
    except UnicodeDecodeError:
        error(path, "Can't be read as text (UTF-8). Was a non-text file saved with a .json name?")
    return None


def underscore_part(path_in_repo):
    """GitHub Pages (Jekyll) skips any file or folder whose name starts with '_'."""
    return any(part.startswith("_") for part in path_in_repo.replace("\\", "/").split("/") if part)


def check_referenced_file(owner, path_in_repo, what):
    """A JSON file points at another file in the repo: it must exist and be publishable."""
    full = os.path.join(ROOT, path_in_repo)
    if not os.path.isfile(full):
        # Help with the most common slip: wrong capitals or extension.
        folder, name = os.path.split(full)
        hint = ""
        if os.path.isdir(folder):
            stem = os.path.splitext(name)[0].lower()
            close = [f for f in os.listdir(folder) if os.path.splitext(f)[0].lower() == stem or f.lower() == name.lower()]
            if close:
                hint = f" Did you mean: {', '.join(close)}? Names must match exactly, including capitals, spaces and the extension."
        error(owner, f'{what} "{path_in_repo}" doesn\'t exist.{hint}')
        return
    if underscore_part(path_in_repo):
        error(owner, f'{what} "{path_in_repo}" starts with "_" (or is in such a folder), so GitHub Pages won\'t publish it and it will be missing on the live site. Rename it without the underscore.')


def valid_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False
    try:
        datetime.date.fromisoformat(value)
        return True
    except ValueError:
        return False


def check_required(path, data, fields):
    ok = True
    for field in fields:
        if field not in data or data[field] in (None, ""):
            error(path, f'Missing the "{field}" field (or it\'s empty).')
            ok = False
    if "date" in fields and data.get("date") not in (None, "") and not valid_date(data["date"]):
        error(path, f'"date" is "{data["date"]}" but must be a real date written YYYY-MM-DD, e.g. 2027-01-21.')
        ok = False
    return ok


def check_html_links(path, text):
    """Descriptions may contain <a href="..."> links; catch half-finished ones."""
    if not isinstance(text, str) or "<a" not in text:
        return
    opens = len(re.findall(r"<a\b", text, flags=re.I))
    closes = len(re.findall(r"</a\s*>", text, flags=re.I))
    if opens != closes:
        error(path, f"The description has {opens} opening <a ...> link tag(s) but {closes} closing </a>. Each link needs: <a href=\"https://...\">link text</a>")
    for tag in re.findall(r"<a\b[^>]*>", text, flags=re.I):
        if tag.count('"') % 2:
            error(path, f"A link tag has an unclosed quote mark: {tag[:120]}  (the address needs a quote at each end).")
        elif not re.search(r'href="(https?://|mailto:|/|\.\.?/|#)[^"]*"', tag):
            warn(path, f"A link tag doesn't seem to have a full web address (https://...): {tag[:120]}")


def check_index(folder, key, label):
    """Folder with an index.json listing its files under `key`.
    Returns the listed names, or None if the list itself couldn't be read
    (then the "isn't listed" warnings are skipped, as they'd all be noise)."""
    index_path = os.path.join(ROOT, folder, "index.json")
    if not os.path.isfile(index_path):
        error(index_path, f"{label} list is missing.")
        return None
    data = load_json(index_path)
    if data is None:
        return None
    listed = data.get(key) if isinstance(data, dict) else None
    if not isinstance(listed, list):
        error(index_path, f'Should contain a list called "{key}".')
        return None
    seen = set()
    for name in listed:
        if not isinstance(name, str):
            error(index_path, f"Every entry must be a file name in quotes; found {name!r}.")
            continue
        if name in seen:
            warn(index_path, f'"{name}" is listed more than once.')
        seen.add(name)
        if not os.path.isfile(os.path.join(ROOT, folder, name)):
            hint = ""
            if not name.endswith(".json"):
                hint = ' (Did you forget the ".json" at the end?)'
            error(index_path, f'Lists "{name}", but there is no file {folder}/{name}.{hint}')
    return listed


def stray_files(folder, allowed_ext=(".json",), recurse_ok=False):
    """Files in a content folder that the site will never read."""
    base = os.path.join(ROOT, folder)
    for dirpath, dirnames, filenames in os.walk(base):
        if dirpath != base and not recurse_ok:
            for f in filenames:
                if f.endswith(".json"):
                    error(os.path.join(dirpath, f), f"Is inside an extra folder, so the site will never find it. Move it directly into {folder}/.")
            continue
        for f in filenames:
            if f in (".DS_Store",):
                continue
            if not f.endswith(allowed_ext):
                error(os.path.join(dirpath, f), f'Has no ".json" ending (or the wrong one), so the site can\'t use it. Rename it, e.g. "{os.path.splitext(f)[0].replace(" ", "")}.json".')


# ---------------------------------------------------------------- events
def check_events():
    listed = check_index("events", "events", "The events")
    stray_files("events")
    for f in sorted(os.listdir(os.path.join(ROOT, "events"))):
        path = os.path.join(ROOT, "events", f)
        if not f.endswith(".json") or f == "index.json" or not os.path.isfile(path):
            continue
        data = load_json(path)
        if data is None:
            continue
        if not isinstance(data, dict):
            error(path, "Should be a single { ... } object.")
            continue
        if f.startswith("_") or f == "template.json":
            continue  # the template isn't a real event
        check_required(path, data, ["title", "date", "description"])
        check_html_links(path, data.get("description"))
        for opt in ("speaker", "topic"):
            if opt in data and not isinstance(data[opt], str):
                error(path, f'"{opt}" must be text in quotes (or "" to use the default).')
        if listed is not None and f not in listed:
            warn(path, "Isn't listed in events/index.json, so it won't appear on the site. Add it to the list (fine to ignore if archived on purpose).")


# ------------------------------------------------------------ committees
def check_committees():
    listed = check_index("committees", "committees", "The committee")
    base = os.path.join(ROOT, "committees")
    index_path = os.path.join(base, "index.json")
    all_listed = set(listed or [])
    # Optional "past" section: {"2025-26": ["2025-26/name.json", ...], ...}
    # (only read again if the first read worked, so a broken file is reported once)
    index_data = load_json(index_path) if listed is not None else None
    past = index_data.get("past") if isinstance(index_data, dict) else None
    if past is not None:
        if not isinstance(past, dict):
            error(index_path, '"past" should look like { "2025-26": ["2025-26/name.json", ...] }.')
        else:
            for year, files in past.items():
                if not re.fullmatch(r"\d{4}-\d{2}", year):
                    error(index_path, f'Past committee year "{year}" should be written like "2025-26".')
                elif int(year[2:4]) + 1 != int(year[5:7]) % 100 and not (year[2:4] == "99" and year[5:7] == "00"):
                    warn(index_path, f'Past committee year "{year}" doesn\'t look like two consecutive years (e.g. "2025-26").')
                if not isinstance(files, list):
                    error(index_path, f'Past committee "{year}" should be a list of file names in square brackets.')
                    continue
                seen = set()
                for name in files:
                    if not isinstance(name, str):
                        error(index_path, f'Every entry under "{year}" must be a file name in quotes; found {name!r}.')
                        continue
                    if name in seen:
                        warn(index_path, f'"{name}" is listed more than once under "{year}".')
                    seen.add(name)
                    all_listed.add(name)
                    if not os.path.isfile(os.path.join(base, name)):
                        hint = ' (Did you forget the ".json" at the end?)' if not name.endswith(".json") else ""
                        error(index_path, f'Past committee "{year}" lists "{name}", but there is no file committees/{name}.{hint}')
    for dirpath, _, filenames in os.walk(base):
        for f in sorted(filenames):
            path = os.path.join(dirpath, f)
            if f == "index.json" and dirpath == base:
                continue
            if f == ".DS_Store":
                continue
            if not f.endswith(".json"):
                error(path, 'Has no ".json" ending, so the site can\'t use it.')
                continue
            data = load_json(path)
            if data is None or not isinstance(data, dict):
                continue
            if check_required(path, data, ["name", "role", "photo"]):
                check_referenced_file(path, "assets/committee_photos/" + data["photo"], "Photo")
            rel = os.path.relpath(path, base).replace(os.sep, "/")
            if listed is not None and rel not in all_listed:
                warn(path, "Isn't listed in committees/index.json (current or past), so it won't appear on the site.")


# ------------------------------------------------------------------ news
def check_news():
    listed = check_index("news/json", "news", "The news")
    stray_files("news/json")
    for f in sorted(os.listdir(os.path.join(ROOT, "news/json"))):
        path = os.path.join(ROOT, "news/json", f)
        if not f.endswith(".json") or f == "index.json":
            continue
        data = load_json(path)
        if data is None or not isinstance(data, dict):
            continue
        check_required(path, data, ["title", "date", "description"])
        check_html_links(path, data.get("description"))
        if data.get("readmore"):
            check_referenced_file(path, "news/html/" + data["readmore"], 'Article page ("readmore")')
        link = data.get("link")
        if link not in (None, "", "#") and not re.match(r"https?://", str(link)):
            warn(path, f'"link" should be a full web address starting https://, but is "{link}".')
        if listed is not None and f not in listed:
            warn(path, "Isn't listed in news/json/index.json, so it won't appear on the site (fine to ignore if archived on purpose).")


# --------------------------------------------------------------- gallery
def check_gallery():
    listed = check_index("gallery", "images", "The gallery")
    stray_files("gallery")
    for f in sorted(os.listdir(os.path.join(ROOT, "gallery"))):
        path = os.path.join(ROOT, "gallery", f)
        if not f.endswith(".json") or f == "index.json":
            continue
        data = load_json(path)
        if data is None or not isinstance(data, dict):
            continue
        if check_required(path, data, ["title", "image", "date"]):
            check_referenced_file(path, data["image"], "Image")
        if listed is not None and f not in listed:
            warn(path, "Isn't listed in gallery/index.json, so it won't appear on the site (fine to ignore if archived on purpose).")


# -------------------------------------------------------------- sponsors
def check_sponsors():
    path = os.path.join(ROOT, "sponsors", "input.json")
    if not os.path.isfile(path):
        return
    data = load_json(path)
    if data is None:
        return
    for i, s in enumerate(data.get("sponsors", []), 1):
        if not isinstance(s, dict) or not s.get("logo"):
            error(path, f"Sponsor number {i} has no \"logo\".")
            continue
        check_referenced_file(path, s["logo"], "Logo")


# ---------------------------------------------------------------- images
def check_images():
    for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, "assets")):
        for f in filenames:
            if not f.lower().endswith(IMAGE_EXTS):
                continue
            path = os.path.join(dirpath, f)
            size = os.path.getsize(path)
            if size > IMAGE_ERROR_BYTES:
                error(path, f"Is {size/1e6:.1f} MB. Images must be under 2 MB (aim for under 500 KB): resize to about 1200 px on the longest side and save as JPEG.")
            elif size > IMAGE_WARN_BYTES:
                warn(path, f"Is {size/1e3:.0f} KB, which loads slowly. Aim for under 500 KB.")


# -------------------------------------------------------------- corbrief
PDF_WARN_BYTES = 3_000_000
PDF_ERROR_BYTES = 10_000_000
TERMS = ("Michaelmas", "Hilary", "Trinity")


def check_corbrief():
    """corbrief/index.json lists the newsletter issues; PDFs live in assets/corbrief/."""
    index_path = os.path.join(ROOT, "corbrief", "index.json")
    pdf_dir = os.path.join(ROOT, "assets", "corbrief")
    if not os.path.isfile(index_path):
        if os.path.isdir(pdf_dir):
            error(index_path, "The CorBrief list is missing, so no newsletters will show on the News page.")
        return
    data = load_json(index_path)
    if data is None:
        return
    issues = data.get("issues") if isinstance(data, dict) else None
    if not isinstance(issues, list):
        error(index_path, 'Should contain a list called "issues".')
        return
    listed = set()
    for n, issue in enumerate(issues, 1):
        where = f"Issue {n} in the list"
        if not isinstance(issue, dict):
            error(index_path, f"{where} should be a block in curly brackets {{ ... }}.")
            continue
        label = issue.get("file") or where
        for field in ("date", "file"):
            if not issue.get(field):
                error(index_path, f'{label}: "{field}" is missing.')
        date = issue.get("date")
        if date and not valid_date(str(date)):
            error(index_path, f'{label}: date is "{date}" but must be written YYYY-MM-DD (the day it was sent).')
        if not issue.get("title"):
            if issue.get("term") not in TERMS:
                error(index_path, f'{label}: "term" must be one of {", ".join(TERMS)} (or give a "title" instead), but is {issue.get("term")!r}.')
            week = issue.get("week")
            if not isinstance(week, int) or not 0 <= week <= 10:
                error(index_path, f'{label}: "week" must be a number from 0 to 10 without quotes (or give a "title" instead), but is {week!r}.')
        f = issue.get("file")
        if f:
            if f in listed:
                warn(index_path, f'"{f}" is listed more than once.')
            listed.add(f)
            if not str(f).lower().endswith(".pdf"):
                error(index_path, f'{label}: the file should be a PDF ending ".pdf".')
            check_referenced_file(index_path, "assets/corbrief/" + str(f), "Newsletter PDF")
    if os.path.isdir(pdf_dir):
        for f in sorted(os.listdir(pdf_dir)):
            path = os.path.join(pdf_dir, f)
            if f == ".DS_Store" or not os.path.isfile(path):
                continue
            if not f.lower().endswith(".pdf"):
                warn(path, "Isn't a PDF; only PDFs belong in assets/corbrief/.")
                continue
            size = os.path.getsize(path)
            if size > PDF_ERROR_BYTES:
                error(path, f"Is {size/1e6:.1f} MB. Newsletter PDFs must be under 10 MB (aim for 1-2 MB): compress the images before adding it.")
            elif size > PDF_WARN_BYTES:
                warn(path, f"Is {size/1e6:.1f} MB, which is slow to open on phones. Aim for 1-2 MB.")
            if f not in listed:
                warn(path, "Isn't listed in corbrief/index.json, so it won't appear on the News page.")


# -------------------------------------------------------------- termcard
def check_termcard():
    path = os.path.join(ROOT, "utils", "term-neuron.js")
    if not os.path.isfile(path):
        return
    m = re.search(r"week1Sunday:\s*'([^']*)'", open(path, encoding="utf-8").read())
    if not m:
        error(path, "Couldn't find the week1Sunday setting.")
        return
    value = m.group(1)
    if not valid_date(value):
        error(path, f'week1Sunday is "{value}" but must be a date written YYYY-MM-DD.')
    elif datetime.date.fromisoformat(value).weekday() != 6:
        day = datetime.date.fromisoformat(value).strftime("%A")
        error(path, f"week1Sunday is {value}, which is a {day}. It must be the Sunday that starts Week 1.")


def main():
    for check in (check_events, check_committees, check_news, check_corbrief, check_gallery, check_sponsors, check_images, check_termcard):
        check()

    in_ci = os.environ.get("GITHUB_ACTIONS") == "true"
    lines = []
    for kind, items in (("error", errors), ("warning", warnings)):
        for path, msg in items:
            if in_ci:  # one line per problem; also shows as a note on the pull request
                print(f"::{kind} file={path},title=Website check::{path}: {msg}")
            else:
                print(f"{'ERROR  ' if kind == 'error' else 'WARNING'}  {path}: {msg}")
            lines.append(f"| {'❌ Error' if kind == 'error' else '⚠️ Warning'} | `{path}` | {msg} |")

    verdict = (f"❌ {len(errors)} error(s) to fix before merging" if errors
               else "✅ No errors: safe to merge") + (f", {len(warnings)} warning(s) to look at" if warnings else "")
    print("\n" + verdict.replace("❌ ", "").replace("✅ ", ""))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(f"## Website content check\n\n**{verdict}**\n\n")
            if lines:
                f.write("| | File | What's wrong |\n|---|---|---|\n" + "\n".join(lines) + "\n")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
