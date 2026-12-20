#!/usr/bin/env python3
"""Verified bibliographic records in the paper library, and reference lines built from them.

The library index ``LIBRARY/INDEX.tsv`` has the tab-separated columns

    label  arxiv_id  year  title  authors  journal_ref  doi  checked

``journal_ref`` and ``doi`` hold the verified published version, ``-`` if a check found
none, and are empty if the paper has not been checked. ``checked`` is the ISO date of the
last check. A row without a folder ``LIBRARY/LABEL/`` is a paper that is cited but not
downloaded.

Usage:
    python3 refs.py lookup LABEL:ARXIV_ID ... [--force]   # verify, update INDEX, print lines
    python3 refs.py lookup LABEL ...                      # same, arXiv ID taken from INDEX
    python3 refs.py lookup 'LABEL:doi:DOI' ...            # journal-only paper or book (no arXiv);
                                                          # quote it: DOIs may contain parentheses
    python3 refs.py check FILE ...                        # compare reference lists with INDEX

A DOI given by hand is looked up on Crossref, then on DataCite (e-periodica, Zenodo, ...);
one known to neither is reported as an error and nothing is recorded. Books get the journal
reference 'Publisher (year)'; DataCite records have no volume or page, so their journal
reference must be completed by hand in INDEX.tsv.

``lookup`` reads authors, title, year and the author-supplied DOI from the arXiv API, then
verifies the journal version on Crossref (by DOI, or by a title-and-author search when
arXiv lists no DOI). A search hit is accepted only if title and first author match;
otherwise the candidates are printed for a manual check and nothing is recorded. Rows
with a verified DOI are not looked up again unless ``--force``; rows recorded as
unpublished (``-``) are looked up again, since papers get published.

``check`` reports, for every ``[LABEL] ...`` line after the references heading: labels
missing from INDEX or unchecked there, a missing arXiv link, a missing or mislabelled
journal link ``[journal_ref](https://doi.org/doi)``, and the word "unverified".
"""
import argparse
import csv
import datetime
import difflib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

LIBRARY = os.path.expanduser(os.environ.get("PAPER_LIBRARY", "~/Science/papers"))
COLUMNS = ["label", "arxiv_id", "year", "title", "authors", "journal_ref", "doi", "checked"]
UA = {"User-Agent": "research-refs-script/1.0"}
ATOM = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}
MAX_AUTHORS = 6


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"<[^>]+>|\$[^$]*\$", " ", s)
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", s.lower()).split())


def similar(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


# ---------------------------------------------------------------- index file

def read_index():
    path = os.path.join(LIBRARY, "INDEX.tsv")
    with open(path, newline="") as f:
        rows = list(csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    body = rows[1:] if rows and rows[0][:1] == ["label"] else rows
    out = {}
    for r in body:
        if r:
            r = (r + [""] * len(COLUMNS))[: len(COLUMNS)]
            out[r[0]] = dict(zip(COLUMNS, r))
    return out


def write_index(index):
    path = os.path.join(LIBRARY, "INDEX.tsv")
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write("\t".join(COLUMNS) + "\n")
        for rec in index.values():
            f.write("\t".join(" ".join(rec[c].split()) for c in COLUMNS) + "\n")
    os.replace(tmp, path)


# ---------------------------------------------------------------- sources

def arxiv_records(ids):
    """Return {arxiv_id: dict(title, authors, year, doi, journal_ref)} from the arXiv API."""
    out = {}
    for i in range(0, len(ids), 50):
        chunk = ids[i : i + 50]
        q = urllib.parse.urlencode({"id_list": ",".join(chunk), "max_results": len(chunk)})
        root = ET.fromstring(get("https://export.arxiv.org/api/query?" + q))
        for e in root.findall("a:entry", ATOM):
            aid = re.sub(r"v\d+$", "", e.findtext("a:id", "", ATOM).split("/abs/")[-1])
            out[aid] = {
                "title": " ".join(e.findtext("a:title", "", ATOM).split()),
                "authors": [n.text for n in e.findall("a:author/a:name", ATOM)],
                "year": e.findtext("a:published", "", ATOM)[:4],
                "doi": (e.findtext("x:doi", "", ATOM) or "").strip(),
                "journal_ref": " ".join((e.findtext("x:journal_ref", "", ATOM) or "").split()),
            }
        time.sleep(3)
    return out


def mathml_text(e):
    """Plain text of a MathML element: 'nu=1/2+1/2', 'QED3', 'Z_k' for fractions, scripts, rows."""
    tag = e.tag.split("}")[-1]
    kids = [mathml_text(c) for c in e]
    if tag == "mfrac" and len(kids) == 2:
        return f"{kids[0]}/{kids[1]}"
    if tag == "msup" and len(kids) == 2:
        return f"{kids[0]}^{kids[1]}"
    if tag == "msub" and len(kids) == 2 and not kids[1].isdigit():
        return f"{kids[0]}_{kids[1]}"
    return (e.text or "").strip() + "".join(kids)


def clean_title(s):
    """Plain one-line title: inline MathML rendered as text, other markup removed."""
    s = re.sub(r">\s+<", "><", s)

    def math(m):
        x = re.sub(r"\sxmlns(:\w+)?=\"[^\"]*\"", "", m.group(0))
        x = re.sub(r"<(/?)\w+:", r"<\1", x)
        try:
            return " " + mathml_text(ET.fromstring(x)) + " "
        except ET.ParseError:
            return " " + re.sub(r"<[^>]+>", "", m.group(0)) + " "

    s = re.sub(r"<(\w+:)?math\b.*?</(\w+:)?math>", math, s, flags=re.S)
    s = " ".join(re.sub(r"<[^>]+>", "", s).split())
    return re.sub(r" ([,.:;)]|-(?=\w))", r"\1", s)


def crossref_work(doi):
    """Crossref record of a DOI, or None if Crossref does not know it (HTTP 404)."""
    try:
        return json.loads(get("https://api.crossref.org/works/" + urllib.parse.quote(doi)))["message"]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def datacite_work(doi):
    """DataCite record of a DOI (e-periodica, Zenodo, ...) in the shape of a Crossref record, or None.

    DataCite has no volume or page, so ``journal_ref`` falls back to the publisher and year and
    is flagged for a hand edit by ``lookup``.
    """
    try:
        d = json.loads(get("https://api.datacite.org/dois/" + urllib.parse.quote(doi)))["data"]["attributes"]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    authors = []
    for c in d.get("creators", []):
        fam, given = c.get("familyName"), c.get("givenName")
        if not fam:  # only "Halperin, B.I." given
            fam, _, given = c.get("name", "").partition(",")
        authors.append({"family": fam.strip(), "given": (given or "").strip()})
    year = d.get("publicationYear")
    return {
        "DOI": d.get("doi", doi),
        "type": "datacite",
        "title": [t["title"] for t in d.get("titles", [])][:1],
        "author": authors,
        "publisher": d.get("publisher") if isinstance(d.get("publisher"), str)
        else (d.get("publisher") or {}).get("name", ""),
        "issued": {"date-parts": [[int(year)]]} if year else {},
    }


def crossref_search(title, first_author):
    q = urllib.parse.urlencode({"query.bibliographic": f"{title} {first_author}", "rows": 5})
    items = json.loads(get("https://api.crossref.org/works?" + q))["message"]["items"]
    return [w for w in items if w.get("type") in ("journal-article", "proceedings-article", "book-chapter")]


def journal_ref(w):
    """Format a Crossref work as 'Phys. Rev. B 85, 205122 (2012)'; a book as 'Publisher (2017)'."""
    books = ("book", "monograph", "edited-book", "reference-book", "datacite")
    if w.get("type") in books:
        d = w.get("published-print") or w.get("issued") or {}
        year = d["date-parts"][0][0] if d.get("date-parts") and d["date-parts"][0][0] else "?"
        return f"{w.get('publisher') or '?'} ({year})"
    jn = (w.get("short-container-title") or w.get("container-title") or ["?"])[0]
    vol = w.get("volume", "")
    page = w.get("article-number") or (w.get("page") or "").split("-")[0]
    for key in ("published-print", "journal-issue", "published-online", "issued"):
        d = w.get(key, {})
        d = d.get("published-print", d) if key == "journal-issue" else d
        if d.get("date-parts") and d["date-parts"][0][0]:
            year = d["date-parts"][0][0]
            break
    else:
        year = "?"
    s = f"{jn} {vol}".strip()
    return f"{s}, {page} ({year})" if page else f"{s} ({year})"


def family(name):
    return norm(name.split()[-1]) if name else ""


def match(w, title, authors):
    t = (w.get("title") or [""])[0]
    fam = norm((w.get("author") or [{}])[0].get("family", ""))
    return similar(t, title) >= 0.85 and (not authors or fam == family(authors[0]))


# ---------------------------------------------------------------- formatting

def initials(name):
    parts = []
    for tok in name.replace(".", ". ").split():
        if tok.startswith("-") and parts:  # "J. -B. Fouet"
            parts[-1] += tok
        else:
            parts.append(tok)
    if len(parts) < 2:
        return name
    lead, last = parts[:-1], [parts[-1]]
    while lead and lead[-1][:1].islower():  # particles: van, de, der
        last.insert(0, lead.pop())
    ini = " ".join("-".join(p[0].upper() + "." for p in w.split("-") if p) for w in lead)
    return f"{ini} {' '.join(last)}".strip()


def crossref_names(w):
    """Authors of a Crossref/DataCite record as 'P. Di Francesco': initials of the given names only,
    so that a multi-word family name is never abbreviated."""
    out = []
    for x in w.get("author", []):
        given, fam = x.get("given", "").strip(), x.get("family", "").strip()
        out.append(f"{initials(given + ' X')[:-2].strip()} {fam}".strip() if given else fam)
    return out


def author_string(authors, formatted=False):
    names = list(authors) if formatted else [initials(a) for a in authors]
    if len(names) > MAX_AUTHORS:
        names = names[:3] + ["et al."]
    return ", ".join(names)


def reference_line(rec):
    parts = []
    if rec["arxiv_id"]:
        parts.append(f"[arXiv:{rec['arxiv_id']}](https://arxiv.org/abs/{rec['arxiv_id']})")
    if rec["doi"] not in ("", "-"):
        parts.append(f"[{rec['journal_ref']}](https://doi.org/{rec['doi']})")
    title = rec["title"].rstrip(".")
    return f"[{rec['label']}] {rec['authors']}. {title}. " + "; ".join(parts)


# ---------------------------------------------------------------- commands

def lookup(specs, force):
    index = read_index()
    today = datetime.date.today().isoformat()
    todo = []
    created = set()
    for spec in specs:
        label, _, ident = spec.partition(":")
        if label not in index:
            created.add(label)
        rec = index.get(label) or dict.fromkeys(COLUMNS, "")
        rec["label"] = label
        if ident.startswith("doi:"):
            rec["doi_hint"] = ident[4:]
        elif ident:
            if rec["arxiv_id"] and rec["arxiv_id"] != ident:
                sys.exit(f"{label}: INDEX has arXiv {rec['arxiv_id']}, not {ident}; pick another label")
            rec["arxiv_id"] = ident
        index[label] = rec
        todo.append(rec)
    arx = arxiv_records([r["arxiv_id"] for r in todo if r["arxiv_id"]])
    ok = True
    for rec in todo:
        if rec["doi"] not in ("", "-") and not force:
            print(reference_line(rec))
            continue
        a = arx.get(rec["arxiv_id"], {})
        if rec["arxiv_id"] and not a:
            print(f"!! {rec['label']}: arXiv {rec['arxiv_id']} not found", file=sys.stderr)
            ok = False
            continue
        if a:
            rec["title"], rec["year"] = a["title"], a["year"]
            rec["authors"] = author_string(a["authors"])
        same_author = []
        hinted = bool(rec.get("doi_hint"))
        doi = rec.pop("doi_hint", "") or a.get("doi", "")
        if not a and not doi:
            print(f"!! {rec['label']}: nothing to look up; give LABEL:ARXIV_ID or LABEL:doi:DOI",
                  file=sys.stderr)
            ok = False
            continue
        w = crossref_work(doi) if doi else None
        if w is None and doi:
            w = datacite_work(doi)
        if w is None and hinted:
            # A DOI given by hand that resolves nowhere is a wrong DOI, not an unpublished paper.
            print(f"!! {rec['label']}: DOI {doi} is known neither to Crossref nor to DataCite; "
                  "check it (DOIs with parentheses must be quoted in the shell)", file=sys.stderr)
            ok = False
            continue
        if w is not None and a and not match(w, a["title"], a["authors"]):
            print(f"?? {rec['label']}: DOI {doi} has title '{(w.get('title') or [''])[0]}'; "
                  "check by hand", file=sys.stderr)
        if w is None and a:
            found = crossref_search(a["title"], family(a["authors"][0] if a["authors"] else ""))
            hits = [h for h in found if match(h, a["title"], a["authors"])]
            same_author = [h for h in found if h not in hits and a["authors"] and
                           norm((h.get("author") or [{}])[0].get("family", "")) == family(a["authors"][0])]
            w = hits[0] if len(hits) == 1 else None
            if len(hits) > 1:
                print(f"?? {rec['label']}: several Crossref matches: "
                      + "; ".join(h["DOI"] for h in hits), file=sys.stderr)
                ok = False
                continue
            if w is None and a.get("journal_ref"):
                print(f"?? {rec['label']}: arXiv lists '{a['journal_ref']}' but Crossref has no "
                      "match; verify by web search and record with LABEL:doi:DOI", file=sys.stderr)
                ok = False
                continue
        if w is not None:
            rec["doi"], rec["journal_ref"] = w["DOI"].lower(), journal_ref(w)
            if not a:
                rec["title"] = clean_title((w.get("title") or [""])[0])
                rec["authors"] = author_string(crossref_names(w), formatted=True)
                rec["year"] = rec["journal_ref"][-5:-1]
        else:
            rec["doi"] = rec["journal_ref"] = "-"
            print(f"?? {rec['label']}: no published version found. Confirm by a web search (the "
                  "journal title may differ from the arXiv one); if published, record it with "
                  "LABEL:doi:DOI", file=sys.stderr)
            for h in same_author if a else []:
                print(f"   same first author: {h['DOI']} '{(h.get('title') or [''])[0]}' "
                      f"{journal_ref(h)}", file=sys.stderr)
        if w is not None and w.get("type") == "datacite":
            print(f"?? {rec['label']}: DataCite record has no volume or page; journal_ref is "
                  f"'{rec['journal_ref']}', edit it in INDEX.tsv by hand", file=sys.stderr)
        elif (rec["journal_ref"] != "-" and "." not in rec["journal_ref"].split(" ")[0]
              and not (w is not None and w.get("type") in ("book", "monograph", "edited-book",
                                                            "reference-book"))):
            print(f"?? {rec['label']}: journal name '{rec['journal_ref']}' looks unabbreviated; "
                  "edit journal_ref in INDEX.tsv by hand", file=sys.stderr)
        rec["checked"] = today
        print(reference_line(rec))
        time.sleep(1)
    for rec in index.values():
        rec.pop("doi_hint", None)
    for label in created:  # a new label whose lookup failed leaves no row behind
        if not index[label]["checked"]:
            del index[label]
    write_index(index)
    return ok


def check(files):
    index = read_index()
    head = re.compile(r"^## (\d+\. )?References\s*$", re.M)
    entry = re.compile(r"^\[([A-Za-z]+[0-9]{2}[a-z]?)\] (.*)$")
    bad = 0
    for fn in files:
        text = open(fn).read()
        m = head.search(text)
        if not m:
            print(f"{fn}: no references heading")
            bad += 1
            continue
        lineno0 = text[: m.end()].count("\n") + 1
        for k, line in enumerate(text[m.end():].split("\n")):
            e = entry.match(line)
            if not e:
                continue
            lab, where = e.group(1), f"{fn}:{lineno0 + k}"
            rec = index.get(lab)
            msgs = []
            if rec is None:
                msgs.append("label not in INDEX.tsv (run refs.py lookup)")
            else:
                if not rec["checked"]:
                    msgs.append("not verified in INDEX.tsv (run refs.py lookup)")
                if rec["arxiv_id"] and f"arxiv.org/abs/{rec['arxiv_id']}" not in line:
                    msgs.append(f"missing arXiv link {rec['arxiv_id']}")
                if rec["doi"] not in ("", "-"):
                    want = f"[{rec['journal_ref']}](https://doi.org/{rec['doi']})"
                    if want.lower() not in line.lower():
                        msgs.append(f"journal link should read {want}")
            if re.search(r"unverified", line, re.I):
                msgs.append("says 'unverified'")
            for msg in msgs:
                print(f"{where}: [{lab}] {msg}")
                bad += 1
    return bad == 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    lk = sub.add_parser("lookup")
    lk.add_argument("specs", nargs="+")
    lk.add_argument("--force", action="store_true")
    ck = sub.add_parser("check")
    ck.add_argument("files", nargs="+")
    args = ap.parse_args()
    ok = lookup(args.specs, args.force) if args.cmd == "lookup" else check(args.files)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
