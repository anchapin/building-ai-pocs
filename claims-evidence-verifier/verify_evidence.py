#!/usr/bin/env python3
"""verify_evidence.py - evidence-link verifier for claim-typed markdown artifacts.

Prototype for POC "claims-evidence-verifier" (proposal 1).  Report-only,
Python standard library only, no LLM, no network.  It complements
``scripts/claimcheck.py`` (which checks claim *shape*): this tool resolves the
evidence an ``[observed]`` claim cites and cites for an ``[inference]`` claim.

Rules
-----
evidence-missing-path      A cited repo-relative path, directory, or glob does
                           not resolve under the artifact's origin directory or
                           the repository root.
evidence-line-out-of-range A cited ``path:line`` reference points past the end
                           of the file (or before line 1).
evidence-vague-source      An ``[observed]`` bullet's source segment carries no
                           concrete evidence: no cited path, URL, ``n = N``
                           ledger, run/PR/issue id, or backticked command.
evidence-number-mismatch   A numeric token in a plain (non-derived)
                           ``[observed]`` claim does not appear in the cited data
                           file(s).  Bullets with derivation/comparison cues
                           (mean, ratio, %, +/- etc.) are skipped on purpose:
                           the cited per-seed files legitimately do not contain
                           computed statistics.
evidence-inference-uncited An ``[inference]`` bullet cites no observation (no
                           ``source:``, URL, ``n = N``, section reference, file
                           name, backticked token, or ``from``/``above``/``cited``
                           cue).

Fenced code blocks are skipped (README.md's copyable template lives inside a
fence).  Bullets inside a ``## Claims`` section are checked; continuation lines
are joined to their bullet.

Usage::

    python3 claims-evidence-verifier/verify_evidence.py FILE [FILE ...]
        [--origin-dir DIR] [--repo-root DIR] [--json]

Exit status: 0 = no findings, 1 = at least one finding, 2 = usage error.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

TAGS = ("observed", "inference", "unsupported", "decision")
BULLET_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])(\s+)(.*)$")
TAG_RE = re.compile(r"^\s*(?:\*\*|__|\*|`)?\[(%s)\](?:\*\*|__|\*|`)?\s*(.*)$"
                    % "|".join(TAGS), re.IGNORECASE)
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE_RE = re.compile(r"^\s*(```+|~~~+)")

# Repo-relative paths the verifier can see.  Extensions of files cited in
# reports; text-readable extensions are also checked by the number rule.
_PATH_EXT = (r"(?:py|md|json|jsonl|csv|tsv|txt|ya?ml|sh|js|ts|jsx|mjs|html|"
              r"pt|npz|png|gpkg|las|laz|cfg|ini|toml)")
PATH_SCAN_RE = re.compile(
    r"(?<![\w/~.])([A-Za-z0-9_][A-Za-z0-9_./-]*\." + _PATH_EXT + r")(?::(\d+))?")
PATH_FULL_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./-]*\." + _PATH_EXT + r"$")
GLOB_FULL_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./*-]*\*[A-Za-z0-9_./*-]*"
                          r"\." + _PATH_EXT + r"$")
DATA_EXT_RE = re.compile(r"\.(json|jsonl|csv|tsv|txt|md)$", re.IGNORECASE)
BACKTICK_RE = re.compile(r"`([^`\n]+)`")

EXPLICIT_SOURCE_RE = re.compile(r"\bsources?\s*:\s*", re.IGNORECASE)
URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
LEDGER_RE = re.compile(r"\bn\s*=\s*\d+", re.IGNORECASE)
RUN_ID_RE = re.compile(
    r"\b(?:run|pr|pull\s+request|issue|commit|sha)\s*(?:id\s*)?[#:]?\s*"
    r"[0-9a-f]{4,}", re.IGNORECASE)
COMMAND_WORDS = frozenset({
    "python", "python3", "pytest", "git", "docker", "ls", "find", "grep",
    "cat", "curl", "wget", "pip", "pip3", "bash", "sh", "node", "npm",
    "make", "roofer",
})

FILE_TOKEN_CUE_RE = re.compile(r"\b[A-Za-z0-9_][A-Za-z0-9_./-]*\." + _PATH_EXT
                               + r"\b")
INFERENCE_CUE_RE = re.compile(
    r"sources?\s*:|https?://|\bn\s*=\s*\d+|§|\babove\b|\bcited\b|\bfrom\b|"
    r"`[^`]+`|\b[A-Za-z0-9_][A-Za-z0-9_./-]*\." + _PATH_EXT + r"\b",
    re.IGNORECASE)

# A claim containing any of these presents a derived or comparative statistic;
# the literal number-presence check is skipped for such bullets.
DERIVATION_CUE_RE = re.compile(
    r"±|×|→|~|≈|≥|≤|%|\bvs\b|\bversus\b|\bratio\b|\bmean(?:s)?\b|"
    r"\baverage\b|\bavg\b|\btotal\b|\bsum\b|\bdelta\b|\bdifference\b|"
    r"\bfaster\b|\bslower\b|\bworse\b|\bbetter\b|\bhigher\b|\blower\b|"
    r"\bcut\b|\bsaving(?:s)?\b|\breduction\b|\bincrease\b|\bdecrease\b",
    re.IGNORECASE)

DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
CLAIM_NUM_RE = re.compile(
    r"(?<![A-Za-z0-9_.\-])-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?")
FILE_NUM_RE = re.compile(r"-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?")


# --------------------------------------------------------------------------
# Markdown claim parsing
# --------------------------------------------------------------------------

def iter_bullets(lines):
    """Yield bullets inside ``## Claims`` sections (fences skipped).

    Each item is ``{"start": i, "end": j, "line": start_line_1based, "text": ...}``
    where ``lines[start:end]`` are the bullet's physical lines (continuations
    joined with a single space into ``text``).
    """
    in_claims = False
    claims_level = None
    fence = False
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        if FENCE_RE.match(line):
            fence = not fence
            i += 1
            continue
        if fence:
            i += 1
            continue
        hm = HEADING_RE.match(line)
        if hm:
            level = len(hm.group(1))
            heading_text = hm.group(2).strip().strip("*_` ").lower()
            if heading_text == "claims":
                in_claims = True
                claims_level = level
            elif claims_level is not None and level <= claims_level:
                in_claims = False
                claims_level = None
            i += 1
            continue
        bm = BULLET_RE.match(line)
        if in_claims and bm:
            start = i
            parts = [bm.group(4).strip()]
            j = i + 1
            while j < n:
                nxt = lines[j]
                if (not nxt.strip() or BULLET_RE.match(nxt)
                        or HEADING_RE.match(nxt) or FENCE_RE.match(nxt)):
                    break
                parts.append(nxt.strip())
                j += 1
            text = " ".join(parts)
            yield {"start": start, "end": j, "line": start + 1, "text": text}
            i = j
            continue
        i += 1


def split_source(text):
    """Return (tag, claim_text, source_text, has_source_marker)."""
    tm = TAG_RE.match(text)
    if not tm:
        return None, text, text, False
    tag = tm.group(1).lower()
    body = tm.group(2)
    sm = EXPLICIT_SOURCE_RE.search(body)
    if sm:
        return tag, body[:sm.start()], body[sm.end():], True
    return tag, body, body, False


# --------------------------------------------------------------------------
# Cited-evidence extraction and resolution
# --------------------------------------------------------------------------

def _split_line_suffix(token):
    m = re.fullmatch(r"(.+):(\d+)", token)
    if m:
        return m.group(1), int(m.group(2))
    return token, None


def extract_refs(segment):
    """Extract cited path-like references from a text segment.

    Returns a list of dicts: ``{"token", "line", "kind", "via"}`` with kind in
    ``path`` / ``dir`` / ``glob``.
    """
    refs = []
    seen = set()

    def add(token, line, kind, via):
        key = (token, line, kind)
        if key in seen:
            return
        seen.add(key)
        refs.append({"token": token, "line": line, "kind": kind, "via": via})

    for m in BACKTICK_RE.finditer(segment):
        content = m.group(1).strip()
        if not content or any(ch.isspace() for ch in content):
            continue
        token, line = _split_line_suffix(content)
        if token.endswith("/") and re.search(r"[A-Za-z0-9_.-]", token):
            add(token, line, "dir", "backtick")
        elif GLOB_FULL_RE.match(token):
            add(token, line, "glob", "backtick")
        elif PATH_FULL_RE.match(token):
            add(token, line, "path", "backtick")

    for m in PATH_SCAN_RE.finditer(segment):
        token = m.group(1)
        line = int(m.group(2)) if m.group(2) else None
        add(token, line, "path", "plain")

    return refs


def resolve_ref(ref, origin_dir, repo_root):
    """Resolve a ref under origin_dir first, then repo_root.

    Returns ``{"ok": bool, "path": first match or None, "matches": [...]}``.
    References outside the repository root are never resolved.
    """
    token = ref["token"].rstrip("/")
    kind = ref["kind"]
    if token.startswith("~") or os.path.isabs(token):
        return {"ok": False, "path": None, "matches": []}
    root_abs = os.path.abspath(repo_root)
    bases = []
    for base in (origin_dir, repo_root):
        if base is None:
            continue
        base_abs = os.path.abspath(base)
        if base_abs not in bases:
            bases.append(base_abs)
    for base in bases:
        cand = os.path.normpath(os.path.join(base, token))
        cand_abs = os.path.abspath(cand)
        if not (cand_abs == root_abs or cand_abs.startswith(root_abs + os.sep)):
            continue
        if kind == "glob":
            matches = sorted(glob.glob(cand))
            matches = [m for m in matches
                       if os.path.abspath(m).startswith(root_abs + os.sep)]
            if matches:
                return {"ok": True, "path": matches[0], "matches": matches}
        elif os.path.exists(cand):
            return {"ok": True, "path": cand, "matches": [cand]}
    return {"ok": False, "path": None, "matches": []}


def has_command_token(segment):
    """True if the segment contains a backticked command or command name."""
    for m in BACKTICK_RE.finditer(segment):
        content = m.group(1).strip()
        if not content:
            continue
        first = content.split()[0]
        if first.lower() in COMMAND_WORDS:
            return True
    return False


def has_concrete_source(segment):
    if URL_RE.search(segment) or LEDGER_RE.search(segment):
        return True
    if RUN_ID_RE.search(segment):
        return True
    if extract_refs(segment):
        return True
    if has_command_token(segment):
        return True
    return False


# --------------------------------------------------------------------------
# Number rule
# --------------------------------------------------------------------------

def claim_numbers(claim_text):
    """Informative numeric tokens in a claim: decimals or 2+ digit integers,
    dates removed, percentages dropped, tokens adjacent to identifiers ignored.
    """
    masked = DATE_RE.sub(" ", claim_text)
    tokens = []
    for m in CLAIM_NUM_RE.finditer(masked):
        tok = m.group(0)
        if tok.endswith("%"):
            continue
        digits = re.sub(r"\D", "", tok)
        if "." not in tok and len(digits) < 2:
            continue
        tokens.append(tok)
    return tokens


def file_numbers(path):
    """Set of numeric values present in a text file (formatted as numbers)."""
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as handle:
            text = handle.read()
    except OSError:
        return set()
    values = set()
    for m in FILE_NUM_RE.finditer(" ".join(text.split())):
        try:
            values.add(float(m.group(0).replace(",", "")))
        except ValueError:
            pass
    return values


def number_present(token, values):
    value = float(token.replace(",", ""))
    decimals = len(token.split(".")[1]) if "." in token else 0
    tolerance = 0.5 * (10 ** -decimals) + 1e-12
    return any(abs(v - value) <= tolerance for v in values)


# --------------------------------------------------------------------------
# The five rules
# --------------------------------------------------------------------------

def check_bullet(bullet, artifact_path, origin_dir, repo_root,
                 scope_numbers=True, derived_scope=True):
    """Return findings (list of dicts) for one bullet."""
    text = bullet["text"]
    line = bullet["line"]
    tag, claim, source_seg, has_marker = split_source(text)
    findings = []

    if tag == "observed":
        refs = extract_refs(source_seg)
        # Rule 1 and rule 2: every cited path must resolve, line in range.
        for ref in refs:
            resolved = resolve_ref(ref, origin_dir, repo_root)
            if not resolved["ok"]:
                findings.append({
                    "rule": "evidence-missing-path",
                    "line": line,
                    "message": "cited path does not resolve: %r" % ref["token"],
                    "detail": {"token": ref["token"], "kind": ref["kind"]},
                })
                continue
            if ref["line"] is not None and resolved["path"] \
                    and os.path.isfile(resolved["path"]):
                try:
                    with open(resolved["path"], "r", encoding="utf-8",
                              errors="ignore") as handle:
                        n_lines = sum(1 for _ in handle)
                except OSError:
                    n_lines = None
                if n_lines is not None and not (1 <= ref["line"] <= n_lines):
                    findings.append({
                        "rule": "evidence-line-out-of-range",
                        "line": line,
                        "message": ("cited line %d is outside %s (%d lines)"
                                    % (ref["line"],
                                       os.path.relpath(resolved["path"],
                                                       repo_root),
                                       n_lines)),
                        "detail": {"token": ref["token"], "line": ref["line"],
                                   "file_lines": n_lines},
                    })
        # Rule 3: a source segment must carry concrete evidence.
        if not has_concrete_source(source_seg):
            findings.append({
                "rule": "evidence-vague-source",
                "line": line,
                "message": ("[observed] source shows no path, URL, n= count, "
                            "run id or backticked command: %r"
                            % _short(source_seg)),
                "detail": {"source": _short(source_seg)},
            })
        # Rule 4: plain numeric tokens must appear in the cited data file(s).
        if scope_numbers and (not derived_scope
                              or not DERIVATION_CUE_RE.search(claim)):
            data_files = []
            for ref in refs:
                if ref["kind"] != "path":
                    continue
                resolved = resolve_ref(ref, origin_dir, repo_root)
                if not resolved["ok"] or not resolved["path"]:
                    continue
                cand = resolved["path"]
                if not os.path.isfile(cand) or not DATA_EXT_RE.search(cand):
                    continue
                if os.path.abspath(cand) == os.path.abspath(artifact_path):
                    continue  # self-citation is not an independent data file
                if os.path.abspath(cand) not in [os.path.abspath(p)
                                                 for p in data_files]:
                    data_files.append(cand)
            if data_files:
                values = set()
                for path in data_files:
                    values |= file_numbers(path)
                missing = [tok for tok in claim_numbers(claim)
                           if not number_present(tok, values)]
                if missing:
                    findings.append({
                        "rule": "evidence-number-mismatch",
                        "line": line,
                        "message": ("numeric token(s) absent from cited file(s) "
                                    "%s: %s"
                                    % ([os.path.relpath(p, repo_root)
                                        for p in data_files],
                                       ", ".join(missing))),
                        "detail": {"missing": missing,
                                   "files": [os.path.relpath(p, repo_root)
                                             for p in data_files]},
                    })

    elif tag == "inference":
        # Rule 5: an inference must point at the observations it is drawn from.
        if not INFERENCE_CUE_RE.search(text):
            findings.append({
                "rule": "evidence-inference-uncited",
                "line": line,
                "message": "[inference] bullet cites no observation",
                "detail": {},
            })

    return findings


def _short(text, limit=100):
    text = " ".join(text.split())
    if len(text) > limit:
        text = text[:limit - 3] + "..."
    return text


def check_file(path, origin_dir=None, repo_root=None, scope_numbers=True,
               derived_scope=True):
    """Check one markdown artifact; return a list of finding dicts."""
    path = os.path.abspath(path)
    if repo_root is None:
        repo_root = os.getcwd()
    repo_root = os.path.abspath(repo_root)
    if origin_dir is None:
        origin_dir = os.path.dirname(path)
    origin_dir = os.path.abspath(origin_dir)
    with open(path, "r", encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    findings = []
    for bullet in iter_bullets(lines):
        findings.extend(check_bullet(bullet, path, origin_dir, repo_root,
                                     scope_numbers=scope_numbers,
                                     derived_scope=derived_scope))
    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="verify_evidence.py",
        description="Evidence-link verifier for claim-typed markdown artifacts "
                    "(report-only, stdlib only).")
    parser.add_argument("files", nargs="+", help="markdown artifacts to check")
    parser.add_argument("--origin-dir", default=None,
                        help="directory that relative citations are resolved "
                             "against first (default: the artifact's directory)")
    parser.add_argument("--repo-root", default=None,
                        help="repository root (default: current directory)")
    parser.add_argument("--json", action="store_true",
                        help="emit findings as JSON")
    parser.add_argument("--unscoped-numbers", action="store_true",
                        help="also check numbers in derived/comparative claims "
                             "(sensitivity only; noisier)")
    args = parser.parse_args(argv)

    repo_root = args.repo_root or os.getcwd()
    all_findings = []
    for path in args.files:
        if not os.path.isfile(path):
            sys.stderr.write("verify_evidence.py: %s: no such file\n" % path)
            return 2
        for f in check_file(path, origin_dir=args.origin_dir,
                            repo_root=repo_root,
                            derived_scope=not args.unscoped_numbers):
            f = dict(f)
            f["file"] = path
            all_findings.append(f)

    if args.json:
        print(json.dumps(all_findings, indent=2, sort_keys=True))
    else:
        for f in all_findings:
            print("%s:%d: [%s] %s" % (f["file"], f["line"], f["rule"],
                                      f["message"]))
        print("verify_evidence.py: %d finding(s) in %d file(s)"
              % (len(all_findings), len(args.files)))
    return 1 if all_findings else 0


if __name__ == "__main__":
    sys.exit(main())
