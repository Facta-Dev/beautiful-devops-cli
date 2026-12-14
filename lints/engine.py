#!/usr/bin/env python3
"""The beautiful-devops-cli policy engine: a stdlib-only port of the CLI
release rules of PLAYBOOK_DEVOPS_CLI.md.

Each rule restates one playbook requirement, carries the section it comes
from, and is exercised by fixtures under lints/fixtures/<rule>/:

    lints/fixtures/<rule>/failing   must fire the rule (a finding with its id)
    lints/fixtures/<rule>/passing   must be silent for the rule

`python3 lints/engine.py --selftest` runs the matrix and prints the
rule-by-rule table; it exits non-zero when an expected rule does not fire.
The same scanner backs scripts/check-examples.py, which validates the YAML
example blocks in the docs. Every rule maps 1:1 to a playbook section and
can be ported to a workflow-policy checker (actionlint rules, zizmor,
Checkov/Trivy config); the Python harness is the gate that proves the rules
fire.

Surfaces the CLI release story actually has: GitHub Actions workflows and
channel update manifests (YAML), npm package manifests (package.json),
install scripts (shell) and Dockerfiles. Other file types are ignored in
directory scans.

Stdlib only, Python 3.9+.
"""

from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Sequence, Tuple

ENGINE_DIR = Path(__file__).resolve().parent
REPO_ROOT = ENGINE_DIR.parent


def _load_check_skill():
    """Import scripts/check-skill.py by path to reuse its YAML subset parser."""
    if _load_check_skill.module is not None:
        return _load_check_skill.module
    script = REPO_ROOT / "scripts" / "check-skill.py"
    spec = importlib.util.spec_from_file_location("check_skill", script)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load %s" % script)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    _load_check_skill.module = module
    return module


_load_check_skill.module = None


_ENTRY_RE = re.compile(r"^([^:{}\s\"'][^:]*?)\s*:(\s|$)")


def parse_yaml(text: str) -> Tuple[Any, Dict[Tuple[str, ...], int]]:
    """Parse one YAML document, tolerating inline map sequence entries.

    The workflow surface writes lists like `steps:` as `- run: ...` items
    with sibling keys on deeper lines. The skill checker's subset parser
    reads those items as bare scalars, so the engine parses with a subclass
    whose sequence branch treats such an item as the first entry of a map
    and consumes the deeper sibling keys with it.
    """
    module = _load_check_skill()
    return _parser_class(module)(text).parse()


def _parser_class(module):
    YamlParser = module.YamlParser

    class Patched(YamlParser):
        def _parse_seq(self, indent, path):
            items: List[Any] = []
            index = 0
            while True:
                self._skip_empty()
                if self.i >= len(self.lines):
                    break
                line = self.lines[self.i]
                ind = self._indent(line)
                if ind < indent:
                    break
                if ind != indent:
                    raise module.YamlError(self.i + 1, "unexpected indent")
                content = line[ind:]
                if not (content.startswith("- ") or content == "-"):
                    break
                line_no = self.i + 1
                self.i += 1
                item_path = path + (str(index),)
                self.locs[item_path] = line_no
                rest = "" if content == "-" else content[2:].strip()
                if rest == "":
                    self._skip_empty()
                    if self.i < len(self.lines) and self._indent(self.lines[self.i]) > indent:
                        items.append(self._parse_value(self._indent(self.lines[self.i]), item_path))
                    else:
                        items.append(None)
                elif _ENTRY_RE.match(rest):
                    items.append(_parse_inline_map_item(self, rest, indent, item_path))
                else:
                    items.append(self._parse_scalar(rest, line_no))
                index += 1
            return items

    return Patched


def _parse_inline_map_item(parser, rest, seq_indent, path):
    """One sequence item `- key: value` plus its deeper sibling keys."""
    line_no = parser.i  # the sequence loop has already advanced past the line
    key, tail = parser._split_key(rest, line_no)
    result: Dict[str, Any] = {}
    parser.locs[path + (key,)] = line_no
    tail = tail.strip()

    def deeper_keys():
        # Comment (and blank) lines between sibling keys must not end the map:
        # skip them before peeking, or the remaining deeper keys never parse.
        parser._skip_empty()
        if parser.i < len(parser.lines) and not parser._is_empty(parser.lines[parser.i]):
            indent = parser._indent(parser.lines[parser.i])
            if indent > seq_indent:
                result.update(parser._parse_map(indent, path))
                return True
        return False

    if tail in ("|", "|-", "|+", ">", ">-", ">+"):
        result[key] = parser._parse_block(seq_indent, tail)
    elif tail:
        result[key] = parser._parse_scalar(tail, line_no)
        deeper_keys()
    else:
        parser._skip_empty()
        if parser.i < len(parser.lines) and not parser._is_empty(parser.lines[parser.i]) and parser._indent(parser.lines[parser.i]) > seq_indent:
            result[key] = parser._parse_value(parser._indent(parser.lines[parser.i]), path + (key,))
            deeper_keys()
        else:
            result[key] = None
    return result


@dataclass(frozen=True)
class Finding:
    rule: str          # the rule id this finding belongs to
    message: str       # what failed
    path: str          # the file the finding came from
    line: int          # 1-based line, 1 when not tied to a line


@dataclass
class Rule:
    """One playbook requirement the engine enforces."""

    id: str                      # stable rule id, e.g. "npm-no-install-scripts"
    section: str                 # the playbook section it restates
    summary: str                 # one line for the rule table


def _element_line(
    locs: Dict[Tuple[str, ...], int],
    doc_start: int,
    *path: str,
) -> int:
    """The parser locs line for an element, falling back to the doc start."""
    line_num = locs.get(tuple(path), 0)
    return line_num + doc_start - 1 if line_num else doc_start


def _walk_lines(doc: Any) -> Iterator[Tuple[Tuple[str, ...], Any]]:
    """Preorder walk yielding (flat path to node, node) pairs."""
    def walk(node: Any, path: Tuple[str, ...]):
        yield (path, node)
        if isinstance(node, dict):
            for key, value in node.items():
                yield from walk(value, path + (str(key),))
        elif isinstance(node, list):
            for index, item in enumerate(node):
                yield from walk(item, path + (str(index),))
    yield from walk(doc, ())


def _flat_path(path: Tuple[str, ...], *leaf: str) -> Tuple[str, ...]:
    return tuple(path) + tuple(leaf)


def _strings(node: Any) -> List[str]:
    """Every string in a parsed YAML value."""
    if isinstance(node, str):
        return [node]
    if isinstance(node, dict):
        out: List[str] = []
        for value in node.values():
            out.extend(_strings(value))
        return out
    if isinstance(node, list):
        out = []
        for item in node:
            out.extend(_strings(item))
        return out
    return []


def _node_text(node: Any) -> str:
    """The string values of one node joined with spaces."""
    if isinstance(node, dict):
        return " ".join(" ".join(_strings(value)) for value in node.values())
    return " ".join(_strings(node))


# Document checks over parsed YAML -------------------------------------------

TOKEN_KEY_RE = re.compile(r"\b(?:NODE_AUTH_TOKEN|NPM_TOKEN)\b")
SHA_MARKS = ("sha256", "shasum", "checksums", "b2sum")
SIG_MARKS = ("cosign", "minisign", "attestation", "gpg --verify")
SHA_PIN_RE = re.compile(r"@[0-9a-f]{40}(?:\s|$|#)")
PROMOTE_RE = re.compile(r"dist-tag")
VERIFY_MARKS = ("verify", "smoke", "clean-install")


def _npm_oidc_publishing(rule_id: str, doc, locs, doc_start, rel: str, findings: List[Finding]) -> None:
    """§3.2 Trusted publishing: an npm publish job authenticates with OIDC
    (`id-token: write`), never with a stored token."""
    if not isinstance(doc, dict):
        return
    jobs = doc.get("jobs")
    if not isinstance(jobs, dict):
        return
    for job_name, job in jobs.items():
        if not isinstance(job, dict):
            continue
        steps = job.get("steps")
        if not isinstance(steps, list):
            continue
        if "npm publish" not in _node_text(steps):
            continue
        permissions = job.get("permissions")
        if permissions is None:
            permissions = doc.get("permissions")
        job_line = locs.get(("jobs", str(job_name)), 0)
        line = job_line + doc_start - 1 if job_line else doc_start
        if not isinstance(permissions, dict):
            findings.append(
                Finding(rule_id, "job %r publishes to npm without an `id-token: write` grant; trusted publishing (§3.2) uses the OIDC trust relationship" % job_name, rel, line)
            )
        elif permissions.get("id-token") != "write":
            line = _element_line(locs, doc_start, "jobs", str(job_name), "permissions")
            findings.append(
                Finding(rule_id, "job %r publishes to npm but grants no `id-token: write`; trusted publishing (§3.2) needs the OIDC grant" % job_name, rel, line)
            )


def _npm_no_publish_tokens(rule_id: str, doc, locs, doc_start, rel: str, findings: List[Finding]) -> None:
    """§3.2 / §13 No long-lived npm tokens: NODE_AUTH_TOKEN / NPM_TOKEN must
    not appear in CI; they exist only to bypass the stronger OIDC path."""
    if not isinstance(doc, dict):
        return
    for path, node in _walk_lines(doc):
        if isinstance(node, dict):
            for key, value in node.items():
                if isinstance(value, str) and TOKEN_KEY_RE.search(key):
                    line = _element_line(locs, doc_start, *_flat_path(path, str(key)))
                    findings.append(
                        Finding(rule_id, "env var %s is a stored npm token; publishing rides the OIDC trust relationship, no tokens in CI (§3.2, §13)" % key, rel, line)
                    )
                elif isinstance(value, str) and re.search(r"secrets\.(?:NODE_AUTH_TOKEN|NPM_TOKEN)", value):
                    line = _element_line(locs, doc_start, *_flat_path(path, str(key)))
                    findings.append(
                        Finding(rule_id, "%s references a stored npm token secret; no long-lived publish tokens in CI (§3.2, §13)" % key, rel, line)
                    )


def _release_attested(rule_id: str, doc, locs, doc_start, rel: str, findings: List[Finding]) -> None:
    """§4 / §5.1 A release workflow that publishes assets carries checksums
    and a signature; every artifact is signed and users can verify it."""
    if not isinstance(doc, dict):
        return
    release_marks = ("gh release create", "gh release upload", "softprops/action-gh-release")
    for path, node in _walk_lines(doc):
        if not isinstance(node, dict):
            continue
        step_text = _node_text(node)
        if not any(mark in step_text for mark in release_marks):
            continue
        whole = _node_text(doc)
        line = _element_line(locs, doc_start, *path)
        if not any(mark in whole.lower() for mark in SHA_MARKS):
            findings.append(
                Finding(rule_id, "the release step publishes assets without checksums; checksums.sha256 ships with every artifact set (§2.2, §4)", rel, line)
            )
        if not any(mark in whole.lower() for mark in SIG_MARKS):
            findings.append(
                Finding(rule_id, "the release step publishes assets without a signature or attestation step (§4: cosign keyless signatures and gh artifact attestations)", rel, line)
            )
        return


def _update_manifest_signed(rule_id: str, doc, locs, doc_start, rel: str, findings: List[Finding]) -> None:
    """§6 / preamble rule 5 An update channel manifest is signed and gated:
    minSupportedVersion, a signature, and a staged rollout percentage."""
    if not isinstance(doc, dict):
        return
    keys = set(doc.keys())
    if not ("platforms" in keys and "version" in keys):
        return
    checks = (
        ("minSupportedVersion", "the channel manifest declares no minSupportedVersion; the min-supported gate of §6 cannot work"),
        ("signature", "the channel manifest carries no signature; an update manifest must be signed (§6: an Ed25519 signature over the manifest)"),
    )
    for key, message in checks:
        if doc.get(key) in (None, ""):
            line = _element_line(locs, doc_start, key)
            findings.append(Finding(rule_id, message, rel, line))
    rollout = doc.get("rollout")
    if isinstance(rollout, dict):
        percent = rollout.get("percent")
        line = _element_line(locs, doc_start, "rollout")
        if percent in (None, ""):
            findings.append(
                Finding(rule_id, "the rollout block carries no percentage; progressive delivery (§6) is staged by cohort", rel, line)
            )
    elif rollout in (None, "") and doc.get("rollout_percent") in (None, ""):
        line = _element_line(locs, doc_start, "rollout")
        findings.append(
            Finding(rule_id, "the channel manifest declares no rollout percentage; progressive delivery (§6) is staged by cohort", rel, line)
        )


def _workflow_hardened(rule_id: str, doc, locs, doc_start, rel: str, findings: List[Finding]) -> None:
    """§10 Workflow hardening: default-deny permissions, SHA-pinned actions,
    no pull_request_target."""
    if not isinstance(doc, dict):
        return
    if "jobs" not in doc:
        return
    trigger = None
    for key, value in doc.items():
        if key in ("on", True, False):
            trigger = (key, value)
            break
    if trigger is not None:
        tkey, tvalue = trigger
        tname = "on" if tkey in (True, False) else str(tkey)
        if isinstance(tvalue, dict):
            for name in tvalue.keys():
                if "pull_request_target" in str(name):
                    line = _element_line(locs, doc_start, tname, str(name))
                    findings.append(
                        Finding(rule_id, "trigger %s is pull_request_target; workflow hardening (§10) forbids it" % name, rel, line)
                    )
        elif isinstance(tvalue, list):
            for name in tvalue:
                if isinstance(name, str) and "pull_request_target" in name:
                    line = _element_line(locs, doc_start, tname)
                    findings.append(
                        Finding(rule_id, "trigger %s is pull_request_target; workflow hardening (§10) forbids it" % name, rel, line)
                    )
    if doc.get("permissions") is None:
        findings.append(
            Finding(rule_id, "the workflow declares no permissions block; §10 hardening wants default-deny (`permissions: {}`) with grants per job", rel, doc_start)
        )
    for path, node in _walk_lines(doc):
        if isinstance(node, dict) and "uses" in node:
            uses = node.get("uses")
            if not isinstance(uses, str):
                continue
            if uses.startswith("./") or uses.startswith("docker://"):
                continue
            line = _element_line(locs, doc_start, *path, "uses")
            if "@sha256:" in uses:
                continue
            if "@" not in uses:
                findings.append(
                    Finding(rule_id, "action %r is not pinned; §10 workflow hardening pins actions by SHA" % uses, rel, line)
                )
            elif not SHA_PIN_RE.search(uses):
                findings.append(
                    Finding(rule_id, "action %r is pinned to a tag; §10 workflow hardening pins actions by SHA" % uses, rel, line)
                )


def _promotion_gated(rule_id: str, doc, locs, doc_start, rel: str, findings: List[Finding]) -> None:
    """§7 / §13 A promote workflow moves `latest`/`stable` only after
    post-publish verification (install from each channel on clean runners)."""
    if not isinstance(doc, dict):
        return
    whole = _node_text(doc).lower()
    for path, node in _walk_lines(doc):
        if not isinstance(node, dict):
            continue
        step_text = _node_text(node)
        if PROMOTE_RE.search(step_text) and ("latest" in step_text or "stable" in step_text):
            line = _element_line(locs, doc_start, *path)
            if not any(mark in whole for mark in VERIFY_MARKS):
                findings.append(
                    Finding(rule_id, "the promote step moves a channel pointer without a post-publish verification stage (§7: `latest`/`stable` move only after verification; §13 rejects promoting unverified channels)", rel, line)
                )
            return


DOCUMENT_CHECKS: List[Tuple[str, Callable[[str, Any, Any, int, str, List[Finding]], None]]] = [
    ("npm-oidc-publishing", _npm_oidc_publishing),
    ("npm-no-publish-tokens", _npm_no_publish_tokens),
    ("release-attested", _release_attested),
    ("update-manifest-signed", _update_manifest_signed),
    ("workflow-hardened", _workflow_hardened),
    ("promotion-gated", _promotion_gated),
]


# Text checks over flat files -------------------------------------------------

INSTALL_SCRIPT_RE = re.compile(r"\"((?:pre|post)?install)\"\s*:")
RC_WRITE_RE = re.compile(
    r"^[^#\n]*(>>|\btee\b)[^\n]*\.(?:bashrc|zshrc|bash_profile)\b[^#\n]*$|"
    r"^[^#\n]*(>>|\btee\b)[^\n]*(?:~/|/home/|\$HOME/)[^\n]*(?:\.profile|\.bashrc|\.zshrc|\.bash_profile)[^#\n]*$",
    re.IGNORECASE | re.MULTILINE,
)
DOWNLOAD_RE = re.compile(r"\b(?:curl|wget|Invoke-WebRequest)\b")
INSTALLER_VERIFY_MARKS = ("sha256sum", "shasum", "checksums", "cosign", "minisign", "gpg --verify", "Get-AuthenticodeSignature", "$checksum")

USER_RE = re.compile(r"(?mi)^\s*USER\s+(\S+)")


def scan_json(text: str, rel: str) -> List[Finding]:
    """npm package manifest rules (§3.1, §3.3): no install scripts, a files
    allowlist, and provenance declared for publishing."""
    findings: List[Finding] = []
    for match in INSTALL_SCRIPT_RE.finditer(text):
        findings.append(
            Finding("npm-no-install-scripts", "the package declares a %r install script; packages contain exactly what we ship (§3.1: no install scripts, no downloads at install time)" % match.group(1), rel, _line_of(text, match.start()))
        )
    files_match = re.search(r"\"files\"\s*:\s*\[", text)
    if files_match is None:
        findings.append(
            Finding("npm-files-allowlist", "the package declares no files allowlist; a package contains an allowlisted file set (§3.1)", rel, 1)
        )
    elif re.match(r"\"files\"\s*:\s*\[\s*\]", text[files_match.start() :]):
        findings.append(
            Finding("npm-files-allowlist", "the files allowlist is empty; the package would ship nothing (§3.1)", rel, _line_of(text, files_match.start()))
        )
    return findings


def scan_installer(text: str, rel: str) -> List[Finding]:
    """Installer script rules (§5.6, preamble rule 7, §13): no sudo, no
    silent rc edits, and every download is verified before it is executed."""
    findings: List[Finding] = []
    sudo = re.search(r"(?im)(?:^|[\s;&|(])sudo\s", text)
    if sudo:
        findings.append(
            Finding("installer-user-safe", "the installer uses sudo; installers install to a user-writable directory and never need root (§5.6)", rel, _line_of(text, sudo.start()))
        )
    rc = RC_WRITE_RE.search(text)
    if rc:
        findings.append(
            Finding("installer-user-safe", "the installer edits a shell startup file; print PATH instructions instead, rc files are never edited silently (§5.6)", rel, _line_of(text, rc.start()))
        )
    download = DOWNLOAD_RE.search(text)
    if download and not any(mark in text.lower() for mark in INSTALLER_VERIFY_MARKS):
        findings.append(
            Finding("installer-user-safe", "the installer downloads an artifact without verifying it; verify the SHA-256 and the cosign/minisign signature before extracting (§5.6, §13: `curl | sh` without verification)", rel, _line_of(text, download.start()))
        )
    return findings


def scan_dockerfile(text: str, rel: str) -> List[Finding]:
    """Docker image rules (§5.5): the CLI image runs non-root."""
    findings: List[Finding] = []
    users = list(USER_RE.finditer(text))
    if not users:
        findings.append(
            Finding("docker-nonroot", "the image declares no USER; the CLI image (§5.5) is non-root", rel, 1)
        )
    else:
        user = users[-1].group(1)
        if user in ("root", "0", "0:0"):
            findings.append(
                Finding("docker-nonroot", "the image runs as %r; the CLI image (§5.5) is non-root" % user, rel, _line_of(text, users[-1].start()))
            )
    return findings


def _line_of(text: str, offset: int) -> int:
    return text[:offset].count("\n") + 1


# Scanning --------------------------------------------------------------------


def _iter_yaml_docs(text: str) -> Iterator[Tuple[int, str]]:
    """Split a multi-document YAML file into (start line, body) pairs."""
    lines = text.splitlines()
    start: Optional[int] = None
    body: List[str] = []
    for number, line in enumerate(lines, 1):
        if re.fullmatch(r"---\s*", line) or re.fullmatch(r"\.\.\.\s*", line):
            if start is not None:
                yield start, "\n".join(body)
            start, body = None, []
            continue
        if start is None:
            if not line.strip():
                continue
            start = number
        body.append(line)
    if start is not None:
        yield start, "\n".join(body)


def _yaml_docs(text: str, rel: str) -> Tuple[List[Tuple[str, int, Any, Dict[Tuple[str, ...], int]]], List[Finding]]:
    """Parse one file's YAML documents into (rel, start, value, locs) rows."""
    docs: List[Tuple[str, int, Any, Dict[Tuple[str, ...], int]]] = []
    parse_errors: List[Finding] = []
    for doc_start, body in _iter_yaml_docs(text):
        if not body.strip():
            continue
        try:
            value, locs = parse_yaml(body)
        except Exception as exc:
            parse_errors.append(
                Finding("yaml-parse", "YAML: %s" % (getattr(exc, "message", str(exc))), rel, doc_start)
            )
            continue
        docs.append((rel, doc_start, value, locs))
    return docs, parse_errors


def _check_docs(
    docs: Sequence[Tuple[str, int, Any, Dict[Tuple[str, ...], int]]],
) -> List[Finding]:
    findings: List[Finding] = []
    for rel, doc_start, doc, locs in docs:
        for rule_id, check in DOCUMENT_CHECKS:
            check(rule_id, doc, locs, doc_start, rel, findings)
    return findings


def scan_text(text: str, rel: str) -> List[Finding]:
    """Scan YAML text (one fixture file or one example block)."""
    docs, findings = _yaml_docs(text, rel)
    findings.extend(_check_docs(docs))
    return findings


RULES = [
    Rule(
        id="npm-no-install-scripts",
        section="DEVOPS_CLI §3.1, §13",
        summary="an npm package declares no preinstall/install/postinstall scripts",
    ),
    Rule(
        id="npm-files-allowlist",
        section="DEVOPS_CLI §3.1, §3.3",
        summary="every npm package pins a non-empty files allowlist; CI diffs the published tarball against it",
    ),
    Rule(
        id="npm-oidc-publishing",
        section="DEVOPS_CLI §3.2",
        summary="the job that runs npm publish grants id-token: write (trusted publishing, provenance)",
    ),
    Rule(
        id="npm-no-publish-tokens",
        section="DEVOPS_CLI §3.2, §13",
        summary="no NODE_AUTH_TOKEN / NPM_TOKEN anywhere in CI; tokens bypass the OIDC path",
    ),
    Rule(
        id="release-attested",
        section="DEVOPS_CLI §2.2, §4, §5.1",
        summary="a release that uploads assets also produces checksums and signatures/attestations",
    ),
    Rule(
        id="update-manifest-signed",
        section="DEVOPS_CLI §6",
        summary="a channel update manifest carries minSupportedVersion, a signature and a rollout percentage",
    ),
    Rule(
        id="installer-user-safe",
        section="DEVOPS_CLI §5.6, §13",
        summary="installers verify downloads, install without sudo, and never edit rc files",
    ),
    Rule(
        id="docker-nonroot",
        section="DEVOPS_CLI §5.5",
        summary="the released CLI image declares a non-root USER",
    ),
    Rule(
        id="workflow-hardened",
        section="DEVOPS_CLI §10",
        summary="release workflows pin actions by SHA, default-deny permissions, and use no pull_request_target",
    ),
    Rule(
        id="promotion-gated",
        section="DEVOPS_CLI §7, §13",
        summary="a workflow that moves latest/stable runs post-publish verification first",
    ),
]

RULE_BY_ID: Dict[str, Rule] = {rule.id: rule for rule in RULES}


def _fixture_rel(label: str, path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return "%s/%s" % (label, path.name)


# Only these file types carry policy surface; everything else (.md, .js,
# .py, generated state, editor noise) is ignored in directory scans.
YAML_SUFFIXES = (".yaml", ".yml")


def _policy_file(path: Path) -> bool:
    if path.name == "package.json":
        return True
    if path.name == "Dockerfile":
        return True
    if path.suffix in YAML_SUFFIXES:
        return True
    if path.suffix in (".sh", ".ps1"):
        return True
    return False


def scan_paths(paths: Sequence[Path], rel_label: str = "scan") -> List[Finding]:
    """Scan one tree: per-document rules over every parsed YAML doc and
    per-file text rules over the JSON, installer and Dockerfile surface."""
    docs: List[Tuple[str, int, Any, Dict[Tuple[str, ...], int]]] = []
    findings: List[Finding] = []
    for path in sorted(paths):
        if not path.is_file():
            continue
        rel = _fixture_rel(rel_label, path)
        text = path.read_text(encoding="utf-8")
        if path.name == "Dockerfile":
            findings.extend(scan_dockerfile(text, rel))
            continue
        if path.suffix in (".sh", ".ps1"):
            findings.extend(scan_installer(text, rel))
            continue
        if path.name == "package.json":
            findings.extend(scan_json(text, rel))
            continue
        file_docs, parse_errors = _yaml_docs(text, rel)
        docs.extend(file_docs)
        findings.extend(parse_errors)
    findings.extend(_check_docs(docs))
    return findings


def scan_path(path: Path, rel_label: str = "scan") -> List[Finding]:
    """Scan a file or directory. Directories only read policy files."""
    if path.is_dir():
        return scan_paths([p for p in sorted(path.rglob("*")) if p.is_file() and _policy_file(p)], rel_label)
    if not _policy_file(path):
        return []
    return scan_paths([path], rel_label)


def selftest(fixtures_root: Path) -> Tuple[List[str], List[str]]:
    """Run the fixture matrix. Return (table lines, failure messages)."""
    rows: List[Dict[str, str]] = []
    failures: List[str] = []
    for rule in RULES:
        for label, must_fire in (("failing", True), ("passing", False)):
            directory = fixtures_root / rule.id / label
            if not directory.is_dir():
                rows.append({"rule": rule.id, "section": rule.section, "fixture": label, "status": "MISSING"})
                failures.append("%s/%s: fixtures missing" % (rule.id, label))
                continue
            findings = scan_path(directory, rule.id)
            bad = [f for f in findings if f.rule == "yaml-parse"]
            for f in bad:
                failures.append("%s/%s: %s" % (rule.id, label, format_finding(f)))
            hit = any(f.rule == rule.id for f in findings)
            if must_fire and not hit:
                rows.append({"rule": rule.id, "section": rule.section, "fixture": label, "status": "MISSING"})
                failures.append("%s/%s: rule did not fire" % (rule.id, label))
            elif not must_fire and hit:
                rows.append({"rule": rule.id, "section": rule.section, "fixture": label, "status": "FIRED ON PASSING"})
                failures.append("%s/%s: rule fired on the passing fixture" % (rule.id, label))
            else:
                rows.append({"rule": rule.id, "section": rule.section, "fixture": label, "status": "ok"})
    w_rule = max([10] + [len(r["rule"]) for r in rows])
    w_section = max([7] + [len(r["section"]) for r in rows])
    w_fixture = max([7] + [len(r["fixture"]) for r in rows])
    lines = [
        "%s  %s  %s  status" % ("rule".ljust(w_rule), "section".ljust(w_section), "fixture".ljust(w_fixture)),
        "%s  %s  %s  ------" % ("-" * w_rule, "-" * w_section, "-" * w_fixture),
    ]
    lines.extend(
        "%s  %s  %s  %s" % (r["rule"].ljust(w_rule), r["section"].ljust(w_section), r["fixture"].ljust(w_fixture), r["status"])
        for r in rows
    )
    return lines, failures


def format_finding(f: Finding) -> str:
    return "%s:%d: [%s] %s" % (f.path, f.line or 1, f.rule, f.message)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="beautiful-devops-cli policy engine")
    parser.add_argument("paths", nargs="*", type=Path, help="files or directories to scan")
    parser.add_argument("--selftest", action="store_true", help="run the fixture matrix")
    args = parser.parse_args(argv)
    if args.selftest:
        lines, failures = selftest(REPO_ROOT / "lints" / "fixtures")
        sys.stdout.write("\n".join(lines) + "\n")
        if failures:
            for failure in failures:
                sys.stderr.write("check-lints: %s\n" % failure)
            return 1
        sys.stdout.write("\n%d rules fire on failing and stay silent on passing\n" % len(RULES))
        return 0
    findings: List[Finding] = []
    files: List[Path] = []
    for path in args.paths:
        if path.is_dir():
            files.extend(sorted(p for p in path.rglob("*") if p.is_file()))
        else:
            files.append(path)
    for path in files:
        findings.extend(scan_path(path))
    for f in findings:
        sys.stdout.write(format_finding(f) + "\n")
    sys.stdout.write("\n%d findings across %d files\n" % (len(findings), len(files)))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
