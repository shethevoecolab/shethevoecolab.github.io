#!/usr/bin/env python3
"""
Turn a filled-in GitHub issue form ("Add news", "Add a lab member",
"Move someone to Former lab members") into an edit of the site's data files.
Run by .github/workflows/site-forms.yml. Edits text in place so the comments
and layout of the YAML files are kept.
"""
import io
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NEWS = ROOT / "_data" / "news.yml"
PEOPLE = ROOT / "_data" / "people.yml"
PHOTO_DIR = ROOT / "assets" / "img" / "people"
GALLERY = ROOT / "_data" / "photos.yml"
SLIDES = ROOT / "_data" / "slideshow.yml"
GALLERY_DIR = ROOT / "assets" / "img" / "photos"


def parse_form(body):
    """GitHub issue forms produce '### Label\\n\\nvalue' blocks."""
    fields = {}
    for m in re.finditer(r"^###\s+(.+?)\s*\n(.*?)(?=^###\s|\Z)", body or "", re.S | re.M):
        val = m.group(2).strip()
        if val == "_No response_":
            val = ""
        fields[m.group(1).strip().lower()] = val
    return fields


def yq(s):
    s = re.sub(r'"([^"]*)"', "\u201c\\1\u201d", str(s)).replace('"', "\u201d").replace("\\", "\\\\")
    return f'"{s}"'


def slug(name):
    import unicodedata
    n = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", n).strip("-")


# ------------------------------------------------------------------ news
def add_news(f):
    season = f.get("season", "").strip()
    raw = f.get("news items", "")
    items = [re.sub(r"^\s*[-*•]\s+", "", l).strip() for l in re.split(r"\n\s*\n|\n", raw)]
    items = [i for i in items if i]
    if not season or not items:
        raise SystemExit("Season and at least one news item are required.")
    text = NEWS.read_text(encoding="utf-8")
    lines = text.split("\n")
    first = next(i for i, l in enumerate(lines) if l.startswith("- season:"))
    top_season = lines[first].split(":", 1)[1].strip().strip('"')
    new_items = [f"    - {yq(i)}" for i in items]
    if top_season.lower() == season.lower():
        at = first + 2                     # after "- season:" and "  items:"
        lines[at:at] = new_items           # newest items at the top of the season
    else:
        block = [f"- season: {yq(season)}", "  items:"] + new_items + [""]
        lines[first:first] = block
    NEWS.write_text("\n".join(lines), encoding="utf-8")
    return f"Added {len(items)} news item(s) to {season}."


# ------------------------------------------------------------------ people
def photo_links(md):
    """Return [(label, url)] for every image in an issue text box."""
    out = re.findall(r"!\[([^\]]*)\]\((https://[^)\s]+)\)", md or "")
    out += [(a, u) for u, a in re.findall(r'<img[^>]*src="(https://[^"]+)"[^>]*?(?:alt="([^"]*)")?', md or "")]
    return out


def download_photo(md, name, url=None):
    if url is None:
        links = photo_links(md)
        if not links:
            return None
        url = links[0][1]
    req = urllib.request.Request(url, headers={"User-Agent": "lab-site"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and "github" in url:
        req.add_header("Authorization", f"Bearer {tok}")
    data = urllib.request.urlopen(req, timeout=60).read()
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    im.thumbnail((900, 900))
    PHOTO_DIR.mkdir(parents=True, exist_ok=True)
    fname = f"{slug(name)}.jpg"
    im.save(PHOTO_DIR / fname, "JPEG", quality=85, optimize=True, progressive=True)
    return fname


def add_person(f, photo_url=None, photo_box=None):
    name, role, start = f.get("name", ""), f.get("role", ""), f.get("start year", "")
    if not (name and role and re.match(r"^\d{4}$", start)):
        raise SystemExit("Name, role, and a 4-digit start year are required.")
    text = PEOPLE.read_text(encoding="utf-8")
    if re.search(rf"^\s*- name:\s*\"?{re.escape(name)}\"?\s*$", text, re.M):
        raise SystemExit(f"{name} is already on the People page.")
    if photo_url:
        photo = download_photo(None, name, photo_url)
    elif photo_box is not None:
        photo = None
    else:
        photo = download_photo(f.get("photo", ""), name)
    entry = [f"  - name: {yq(name)}"]
    if f.get("pronouns (optional)"):
        entry.append(f"    pronouns: {f['pronouns (optional)']}")
    entry += [f"    role: {yq(role)}", f"    start: {start}"]
    if photo:
        entry.append(f"    photo: {photo}")
    if f.get("e-mail (optional)"):
        entry.append(f"    email: {f['e-mail (optional)']}")
    if f.get("personal website (optional)"):
        entry += ["    links:", f"      - label: Website", f"        url: {f['personal website (optional)']}"]
    if f.get("bio"):
        entry.append(f"    bio: {yq(' '.join(f['bio'].split()))}")
    entry.append("")
    # insert after the last current member (entries without an end:)
    lines = text.split("\n")
    starts = [i for i, l in enumerate(lines) if l.startswith("  - name:")]
    insert_at = None
    for k, i in enumerate(starts):
        j = starts[k + 1] if k + 1 < len(starts) else len(lines)
        if not any(l.startswith("    end:") for l in lines[i:j]):
            insert_at = j
    if insert_at is None:
        insert_at = starts[0] if starts else len(lines)
    lines[insert_at:insert_at] = entry
    PEOPLE.write_text("\n".join(lines), encoding="utf-8")
    return f"Added {name} ({role}, {start}–present)" + (" with photo." if photo else ". No photo attached; initials will show.")


def add_people(f):
    """Bulk form: blocks of 'Key: value' lines separated by ---."""
    blocks = re.split(r"\n\s*-{3,}\s*\n", "\n" + f.get("people", "") + "\n")
    photos = photo_links(f.get("photos", ""))
    def norm(x):
        x = re.sub(r"\.(jpe?g|png|heic|webp|gif)$", "", x, flags=re.I)
        return re.sub(r"[^a-z]", "", x.lower())
    msgs = []
    for b in blocks:
        d = {}
        for line in b.strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                d[k.strip().lower()] = v.strip()
        if not d.get("name"):
            continue
        fields = {"name": d.get("name"), "role": d.get("role", ""), "start year": d.get("start", d.get("start year", "")),
                  "e-mail (optional)": d.get("email", ""), "personal website (optional)": d.get("website", ""),
                  "bio": d.get("bio", ""), "pronouns (optional)": d.get("pronouns", "")}
        url = next((u for lab, u in photos if norm(lab) and (norm(lab) == norm(d["name"]) or norm(d["name"]) in norm(lab))), None)
        msgs.append(add_person(fields, photo_url=url, photo_box=True))
    if not msgs:
        raise SystemExit("No people found. Each block needs at least a 'Name:' line.")
    return " ".join(msgs)


def person_left(f):
    name, end, now = f.get("name", ""), f.get("year they left", ""), f.get("current position (optional)", "")
    if not (name and re.match(r"^\d{4}$", end)):
        raise SystemExit("Name and a 4-digit year are required.")
    lines = PEOPLE.read_text(encoding="utf-8").split("\n")
    starts = [i for i, l in enumerate(lines) if l.startswith("  - name:")]
    target = None
    for k, i in enumerate(starts):
        nm = lines[i].split(":", 1)[1].strip().strip('"')
        if nm.lower() == name.lower():
            target = (i, starts[k + 1] if k + 1 < len(starts) else len(lines))
    if not target:
        raise SystemExit(f"Couldn't find '{name}' on the People page. Check the spelling.")
    i, j = target
    block = [l for l in lines[i:j] if not l.startswith("    end:") and not (now and l.startswith("    now:"))]
    pos = next((k for k, l in enumerate(block) if l.startswith("    start:")), 1) + 1
    add = [f"    end: {end}"] + ([f"    now: {yq(now)}"] if now else [])
    block[pos:pos] = add
    # move the block to the top of the former members (just after the last current member)
    del lines[i:j]
    starts = [k for k, l in enumerate(lines) if l.startswith("  - name:")]
    insert_at = len(lines)
    for k, s in enumerate(starts):
        e = starts[k + 1] if k + 1 < len(starts) else len(lines)
        if any(l.startswith("    end:") for l in lines[s:e]):
            insert_at = s
            break
    lines[insert_at:insert_at] = block
    PEOPLE.write_text("\n".join(lines), encoding="utf-8")
    return f"Moved {name} to Former lab members (left {end})."


# ------------------------------------------------------------------ photos
def photos_with_captions(md):
    """Split the box into [(url, caption)]: each image followed by the text under it."""
    pat = re.compile(r'!\[[^\]]*\]\((https://[^)\s]+)\)|<img[^>]*src="(https://[^"]+)"[^>]*>')
    marks = list(pat.finditer(md or ""))
    out = []
    for k, m in enumerate(marks):
        end = marks[k + 1].start() if k + 1 < len(marks) else len(md)
        cap = " ".join(l.strip() for l in md[m.end():end].splitlines() if l.strip())
        out.append((m.group(1) or m.group(2), cap))
    return out


def save_gallery_photo(url, base):
    req = urllib.request.Request(url, headers={"User-Agent": "lab-site"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and "github" in url:
        req.add_header("Authorization", f"Bearer {tok}")
    data = urllib.request.urlopen(req, timeout=120).read()
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    im.thumbnail((1800, 1800))
    GALLERY_DIR.mkdir(parents=True, exist_ok=True)
    fname, n = f"{base}.jpg", 2
    while (GALLERY_DIR / fname).exists():
        fname, n = f"{base}-{n}.jpg", n + 1
    im.save(GALLERY_DIR / fname, "JPEG", quality=84, optimize=True, progressive=True)
    return fname


def add_photos(f):
    items = photos_with_captions(f.get("photos and captions", ""))
    if not items:
        raise SystemExit("No photos found. Drag at least one photo into the box.")
    where = f.get("where should they go?", "").lower()
    to_gallery, to_slides = "photos page" in where, "slideshow" in where
    if not (to_gallery or to_slides):
        raise SystemExit("Choose the Photos page, the slideshow, or both.")
    section = f.get("photos page section", "").strip() or "Lab life"
    year = f.get("year (optional)", "").strip()
    year = year if re.fullmatch(r"\d{4}", year) else ""
    saved = []
    for url, cap in items:
        base = "-".join(x for x in [year, slug(cap)[:40].strip("-")] if x) or "photo"
        saved.append((save_gallery_photo(url, base), cap))
    if to_gallery:
        lines = GALLERY.read_text(encoding="utf-8").split("\n")
        try:
            i = next(k for k, l in enumerate(lines) if l.strip().lower() == f"- section: {section}".lower())
        except StopIteration:
            raise SystemExit(f"No section called '{section}' on the Photos page.")
        j = next(k for k in range(i + 1, len(lines)) if lines[k].strip() == "photos:") + 1
        block = []
        for fname, cap in saved:
            block += [f"    - file: {fname}", f"      caption: {yq(cap)}"] + ([f"      year: {year}"] if year else [])
        lines[j:j] = block                     # newest first
        GALLERY.write_text("\n".join(lines), encoding="utf-8")
    if to_slides:
        lines = SLIDES.read_text(encoding="utf-8").split("\n")
        first = next(k for k, l in enumerate(lines) if l.startswith("- file:"))
        block = []
        for fname, cap in saved:
            block += [f"- file: photos/{fname}", f"  caption: {yq(cap)}"]
        lines[first:first] = block              # new photos lead the slideshow
        SLIDES.write_text("\n".join(lines), encoding="utf-8")
    places = " and ".join(p for p, ok in [("the Photos page", to_gallery), ("the Research-page slideshow", to_slides)] if ok)
    return f"Added {len(saved)} photo(s) to {places}."


def main():
    labels = os.environ.get("ISSUE_LABELS", "")
    f = parse_form(os.environ.get("ISSUE_BODY", ""))
    if "site: add news" in labels:
        msg = add_news(f)
    elif "site: add person" in labels:
        msg = add_person(f)
    elif "site: add people" in labels:
        msg = add_people(f)
    elif "site: person left" in labels:
        msg = person_left(f)
    elif "site: add photos" in labels:
        msg = add_photos(f)
    else:
        sys.exit("Not a site form.")
    import yaml   # sanity check: files must still parse
    yaml.safe_load(NEWS.read_text(encoding="utf-8"))
    yaml.safe_load(PEOPLE.read_text(encoding="utf-8"))
    yaml.safe_load(GALLERY.read_text(encoding="utf-8"))
    yaml.safe_load(SLIDES.read_text(encoding="utf-8"))
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as fh:
            fh.write(f"message={msg}\n")
    print(msg)


if __name__ == "__main__":
    main()
