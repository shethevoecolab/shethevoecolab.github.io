#!/usr/bin/env python3
"""
Find new publications for the lab website and add them to _data/publications.yml.

Runs automatically every week on GitHub (see .github/workflows/sync-publications.yml).
It never publishes anything by itself: GitHub opens a pull request that you review
and merge (or close) with one click.

Where the information comes from (all free, no API keys):
  * ORCID     - the list of papers (Seema's ORCID record updates itself from Crossref)
  * Crossref  - authors, title, journal, volume, pages, year
  * DataCite  - Dryad / Zenodo / Figshare records linked to the paper -> Data / Code buttons

What it does:
  1. New DOIs on ORCID that aren't on the site yet are added (preprints go to
     "preprints", everything else to "published"). Lab members (anyone in
     _data/people.yml) are put in **bold** automatically.
  2. When a preprint on the site has been published, the preprint is removed.
  3. Existing papers without a Data or Code button get one if DataCite knows of one.

To stop a paper from ever being added, put its DOI under "ignore_dois:" at the
bottom of _data/publications.yml.
"""

import html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PUBS = ROOT / "_data" / "publications.yml"
PEOPLE = ROOT / "_data" / "people.yml"
CONFIG = ROOT / "_config.yml"

UA = "ShethLabWebsite/1.0 (mailto:{email})"
ALLOWED_TYPES = {"journal-article", "posted-content", "book-chapter", "proceedings-article",
                 "book", "monograph", "report", "review", "article", "preprint"}


# ----------------------------------------------------------------- helpers
def http_json(url, email, accept="application/json", tries=3):
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": UA.format(email=email)})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if i == tries - 1:
                raise
        except Exception:
            if i == tries - 1:
                raise
        time.sleep(3 * (i + 1))
    return None


def norm_doi(d):
    if not d:
        return ""
    d = str(d).strip().lower()
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", d)
    d = re.sub(r"^doi:\s*", "", d)
    return d


def norm_title(t):
    t = re.sub(r"<[^>]+>", "", t or "")
    t = t.replace("*", "")
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def strip_accents(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def yq(s):
    """Quote a string safely for YAML (double quotes)."""
    s = re.sub(r'"([^"]*)"', "\u201c\\1\u201d", str(s)).replace('"', "\u201d").replace("\\", "\\\\")
    return f'"{s}"'


# ----------------------------------------------------------------- lab members
def lab_members():
    people = yaml.safe_load(PEOPLE.read_text(encoding="utf-8")) or {}
    out = []
    for group in ("people",):
        for p in people.get(group) or []:
            name = re.sub(r"\(.*?\)", "", p.get("name", "")).split()
            if len(name) >= 2:
                out.append((strip_accents(name[0])[0], strip_accents(name[-1])))
            for alias in p.get("publish_as", []) or []:      # optional: other surnames
                parts = alias.split()
                if len(parts) >= 2:
                    out.append((strip_accents(parts[0])[0], strip_accents(parts[-1])))
    return set(out)


def is_member(given, family, members):
    if not given or not family:
        return False
    fam = strip_accents(family)
    return any(fam == m_fam and strip_accents(given)[:1] == m_init for m_init, m_fam in members)


def initials(given):
    parts = re.split(r"[\s.]+", given.strip())
    out = ""
    for p in parts:
        if not p:
            continue
        if "-" in p:
            out += "-".join(x[0].upper() for x in p.split("-") if x)
        else:
            out += p[0].upper()
    return out


def format_authors(authors, members):
    names = []
    for i, a in enumerate(authors):
        fam = a.get("family") or a.get("name") or ""
        giv = a.get("given") or ""
        ini = initials(giv) if giv else ""
        if i == 0:
            s = f"{fam}, {ini}" if ini else fam
        else:
            s = f"{ini} {fam}".strip()
        if is_member(giv, fam, members):
            s = f"**{s}**"
        names.append(s)
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return ", ".join(names[:-1]) + ", and " + names[-1]


# ----------------------------------------------------------------- italics for species
GENERA = ["Mimulus", "Erythranthe", "Chamaecrista", "Clarkia", "Arabidopsis", "Polemonium",
          "Diplacus", "Primula", "Townsendia", "Erigeron", "Anelsonia"]


def italicize(title):
    title = re.sub(r"</?(i|em)>", "*", title)
    title = re.sub(r"<[^>]+>", "", title)
    if "*" in title:
        return title
    for g in GENERA:
        title = re.sub(rf"\b({g}(?: [a-z]+)?)\b", r"*\1*", title)
    return title


# ----------------------------------------------------------------- sources
def orcid_dois(orcid, email):
    data = http_json(f"https://pub.orcid.org/v3.0/{orcid}/works", email)
    found = {}
    for g in (data or {}).get("group", []):
        for ws in g.get("work-summary", []):
            for ext in ((ws.get("external-ids") or {}).get("external-id") or []):
                if ext.get("external-id-type") == "doi" and ext.get("external-id-relationship", "self") == "self":
                    d = norm_doi(ext.get("external-id-value"))
                    if d:
                        found.setdefault(d, ws.get("type"))
    return found


def crossref_orcid_dois(orcid, email):
    url = (f"https://api.crossref.org/works?filter=orcid:{orcid},from-pub-date:2015-01-01"
           f"&rows=200&select=DOI,type&mailto={email}")
    data = http_json(url, email) or {}
    return {norm_doi(i["DOI"]): ("preprint" if i.get("type") == "posted-content" else i.get("type"))
            for i in (data.get("message") or {}).get("items", [])}


def crossref(doi, email):
    data = http_json(f"https://api.crossref.org/works/{urllib.parse.quote(doi)}?mailto={email}", email)
    return (data or {}).get("message")


def related_outputs(doi, title, email):
    """Return (data_url, code_url) using DataCite, plus links mentioned in Crossref references."""
    data_url = code_url = None
    q = urllib.parse.quote(f'relatedIdentifiers.relatedIdentifier:"{doi}"')
    res = http_json(f"https://api.datacite.org/dois?query={q}&page[size]=25", email) or {}
    tnorm = norm_title(title)
    candidates = []
    for item in res.get("data", []):
        a = item.get("attributes", {})
        kind = (a.get("types") or {}).get("resourceTypeGeneral", "")
        dtitle = " ".join(t.get("title", "") for t in a.get("titles", []))
        rels = a.get("relatedIdentifiers") or []
        own = any(r.get("relationType") in ("IsSupplementTo", "IsSourceOf", "IsReferencedBy", "IsDocumentedBy",
                                            "IsCitedBy", "IsPartOf", "IsDescribedBy")
                  and norm_doi(r.get("relatedIdentifier")) == doi for r in rels)
        similar = tnorm and (tnorm in norm_title(dtitle) or norm_title(dtitle).endswith(tnorm[:60]))
        if own or similar:
            candidates.append((kind, a.get("doi"), rels, dtitle))
    for kind, ddoi, rels, dtitle in candidates:
        url = f"https://doi.org/{ddoi}"
        if kind == "Software" and not code_url:
            code_url = url
        elif kind != "Software" and not data_url:
            data_url = url
            if re.search(r"\bcode\b", dtitle, re.I) and not code_url:   # "Data and code for: ..."
                code_url = url
            # Dryad datasets usually point to their Zenodo code deposit
            for r in rels:
                rid = norm_doi(r.get("relatedIdentifier"))
                if "zenodo" in rid and r.get("relationType") in ("IsDerivedFrom", "IsSupplementedBy", "References", "HasPart") and not code_url:
                    code_url = f"https://doi.org/{rid}"
    return data_url, code_url


# ----------------------------------------------------------------- YAML text editing (keeps comments)
def split_sections(text):
    """Return dict name -> (start, end) line index of the top-level sections."""
    lines = text.split("\n")
    heads = [(i, m.group(1)) for i, l in enumerate(lines) if (m := re.match(r"^([a-z_]+):\s*$", l))]
    out = {}
    for k, (i, name) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        out[name] = (i, end)
    return lines, out


def entry_block(e):
    lines = [f"  - authors: {yq(e['authors'])}",
             f"    year: {e['year']}",
             f"    title: {yq(e['title'])}",
             f"    journal: {yq(e['journal'])}"]
    if e.get("details"):
        lines.append(f"    details: {yq(e['details'])}")
    lines.append(f"    doi: {e['doi']}")
    if e.get("data"):
        lines.append(f"    data: {e['data']}")
    if e.get("code"):
        lines.append(f"    code: {e['code']}")
    lines.append("    # added automatically from ORCID/Crossref - please check")
    lines.append("")
    return lines


def main():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8")) or {}
    orcid = cfg.get("orcid")
    email = cfg.get("email", "website@example.org")
    if not orcid:
        sys.exit("No 'orcid:' set in _config.yml")

    text = PUBS.read_text(encoding="utf-8")
    pubs = yaml.safe_load(text) or {}
    existing = (pubs.get("preprints") or []) + (pubs.get("published") or [])
    have_dois = {norm_doi(p.get("doi")) for p in existing if p.get("doi")}
    for p in existing:   # DOIs hidden inside "link:" URLs
        m = re.search(r"(10\.\d{4,9}/[^\s?#]+)", str(p.get("link", "")))
        if m:
            have_dois.add(norm_doi(m.group(1)))
    have_titles = {norm_title(p.get("title")) for p in (pubs.get("published") or [])}
    preprint_titles = {norm_title(p.get("title")) for p in (pubs.get("preprints") or [])}
    ignore = {norm_doi(d) for d in (pubs.get("ignore_dois") or [])}
    members = lab_members()

    summary = []
    new_pubs, new_preprints = [], []

    found = {}
    try:
        found.update(crossref_orcid_dois(orcid, email))
    except Exception as e:
        print("Crossref ORCID search failed:", e)
    found.update(orcid_dois(orcid, email))
    for doi, otype in found.items():
        if doi in have_dois or doi in ignore:
            continue
        cr = crossref(doi, email)
        if not cr or cr.get("type") not in ALLOWED_TYPES:
            continue
        title = html.unescape((cr.get("title") or [""])[0])
        if not title or norm_title(title) in have_titles:
            continue
        year = None
        for key in ("published-print", "published-online", "issued", "posted", "created"):
            dp = (cr.get(key) or {}).get("date-parts")
            if dp and dp[0] and dp[0][0]:
                year = dp[0][0]
                break
        is_preprint = cr.get("type") == "posted-content" or otype == "preprint"
        if is_preprint and norm_title(title) in preprint_titles:
            continue
        journal = (cr.get("container-title") or [""])[0] or cr.get("institution", [{}])[0].get("name", "") \
            or ("bioRxiv" if doi.startswith("10.1101/") else cr.get("publisher", ""))
        vol = cr.get("volume")
        pages = cr.get("page") or cr.get("article-number")
        details = f"{vol}: {pages}" if vol and pages else (vol or "")
        details = details.replace("-", "–") if details else ""
        data_url, code_url = related_outputs(doi, title, email)
        entry = dict(authors=format_authors(cr.get("author") or [], members), year=year or "",
                     title=italicize(title), journal=html.unescape(journal), details=details,
                     doi=doi, data=data_url, code=code_url)
        (new_preprints if is_preprint else new_pubs).append(entry)
        have_titles.add(norm_title(title))
        summary.append(f"- {'Preprint' if is_preprint else 'Paper'}: {title} ({journal}, {year}) https://doi.org/{doi}"
                       + (" [+data]" if data_url else "") + (" [+code]" if code_url else ""))
        time.sleep(0.3)

    new_pubs.sort(key=lambda e: e["year"] or 0, reverse=True)
    new_titles = {norm_title(e["title"]) for e in new_pubs}

    lines, sec = split_sections(text)

    # --- 3. fill in missing data/code buttons on existing published papers (DOI only)
    fills = {}
    for p in pubs.get("published") or []:
        d = norm_doi(p.get("doi"))
        if d and (not p.get("data") or not p.get("code")) and int(p.get("year") or 0) >= 2015:
            dd, cc = related_outputs(d, p.get("title", ""), email)
            add = {}
            if dd and not p.get("data"):
                add["data"] = dd
            if cc and not p.get("code"):
                add["code"] = cc
            if add:
                fills[d] = add
                summary.append(f"- Added {' & '.join(add)} link(s) to: {p.get('title')}")
            time.sleep(0.3)

    out = []
    i = 0
    s_pre = sec.get("preprints", (None, None))
    s_pub = sec.get("published", (None, None))
    while i < len(lines):
        line = lines[i]
        # drop preprints that are now published
        if s_pre[0] is not None and s_pre[0] < i < s_pre[1] and line.startswith("  - "):
            j = i + 1
            while j < s_pre[1] and not lines[j].startswith("  - ") and not re.match(r"^\S", lines[j]):
                j += 1
            block = "\n".join(lines[i:j])
            tm = re.search(r'title:\s*"?(.*?)"?\s*$', block, re.M)
            if tm and norm_title(tm.group(1)) in new_titles:
                summary.append(f"- Removed preprint (now published): {tm.group(1)}")
                i = j
                continue
        out.append(line)
        # data/code fill-ins: insert after the doi line
        dm = re.match(r"^    doi:\s*(\S+)", line)
        if dm and norm_doi(dm.group(1)) in fills:
            for k, v in fills[norm_doi(dm.group(1))].items():
                out.append(f"    {k}: {v}")
        if line.rstrip() == "preprints:" and new_preprints:
            for e in new_preprints:
                out.extend(entry_block(e))
        if line.rstrip() == "published:" and new_pubs:
            for e in new_pubs:
                out.extend(entry_block(e))
        i += 1

    if not summary:
        print("No changes.")
        return
    PUBS.write_text("\n".join(out), encoding="utf-8")
    body = "Changes found by the weekly publication check:\n\n" + "\n".join(summary) + \
        "\n\nPlease look over author names, bolding of lab members, and italics before merging."
    Path(os.environ.get("SUMMARY_FILE", ROOT / "pub-sync-summary.md")).write_text(body, encoding="utf-8")
    print(body)


if __name__ == "__main__":
    main()
