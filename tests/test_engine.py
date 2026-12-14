#!/usr/bin/env python3
"""Tests for lints/engine.py — the policy engine."""

from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "lints" / "engine.py"


def load_engine():
    spec = importlib.util.spec_from_file_location("cli_engine", SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load %s" % SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["cli_engine"] = mod
    spec.loader.exec_module(mod)
    return mod


engine = load_engine()

WORKFLOW = """\
name: publish-npm
on: { workflow_dispatch: {} }
permissions: {}
jobs:
  publish:
    runs-on: ubuntu-latest
    environment: npm-publish
    permissions: { contents: read, id-token: write }
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683
      - run: ./scripts/audit-package-contents.sh
      - run: npm publish packages/meta --provenance --access public --tag next
"""

MANIFEST = """\
channel: stable
version: 1.9.0
notes: "Patch release."
minSupportedVersion: 1.7.0
signature: ed25519:sig
rollout:
  percent: 10
platforms:
  linux-x64:
    url: https://dl.example/cli/1.9.0/cli-1.9.0-linux-x64.tar.gz
    sha256: aa
"""

CLEAN_PACKAGE = """\
{
  "name": "@acme/cli",
  "version": "1.9.0",
  "bin": { "tfc": "bin/tfc.js" },
  "files": ["bin/tfc.js", "LICENSE", "README.md"]
}
"""

BASELINE_RULES = {
    "npm-no-install-scripts",
    "npm-files-allowlist",
    "npm-oidc-publishing",
    "npm-no-publish-tokens",
    "release-attested",
    "update-manifest-signed",
    "installer-user-safe",
    "docker-nonroot",
    "workflow-hardened",
    "promotion-gated",
}


def findings_for(text: str) -> list:
    return engine.scan_text(text, "test.yaml")


def rules_hit(text: str) -> set:
    return {f.rule for f in findings_for(text)}


class RuleTableTest(unittest.TestCase):
    def test_every_rule_has_id_section_and_fixtures(self):
        ids = [r.id for r in engine.RULES]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids), BASELINE_RULES)
        for rule in engine.RULES:
            self.assertTrue(rule.section.startswith("DEVOPS_CLI"))
            self.assertTrue(rule.summary.strip())
            for label in ("failing", "passing"):
                fixtures = REPO_ROOT / "lints" / "fixtures" / rule.id / label
                self.assertTrue(
                    fixtures.is_dir(), "%s/%s missing" % (rule.id, label)
                )

    def test_findings_carry_rule_id_path_and_line(self):
        findings = findings_for("name: workflow\njobs: {}\n" + WORKFLOW)
        for finding in findings:
            self.assertIn(finding.rule, BASELINE_RULES | {"yaml-parse"})
            self.assertTrue(finding.path)
            self.assertGreaterEqual(finding.line, 1)


class PublishingRulesTest(unittest.TestCase):
    def test_tokens_fire_and_oidc_is_clean(self):
        with_tokens = WORKFLOW.replace(
            "permissions: {}",
            "permissions: {}\nenv:\n  NODE_AUTH_TOKEN: ${{ secrets.NPM_TOKEN }}",
        )
        self.assertIn("npm-no-publish-tokens", rules_hit(with_tokens))
        self.assertNotIn("npm-no-publish-tokens", rules_hit(WORKFLOW))

    def test_publish_without_oidc_grant_fires(self):
        no_grant = WORKFLOW.replace(
            "permissions: { contents: read, id-token: write }",
            "permissions: { contents: read }",
        )
        self.assertIn("npm-oidc-publishing", rules_hit(no_grant))
        self.assertNotIn("npm-oidc-publishing", rules_hit(WORKFLOW))

    def test_publish_without_any_permissions_fires(self):
        none = WORKFLOW.replace(
            "permissions: { contents: read, id-token: write }", "permissions: { contents: read }"
        ).replace("permissions: {}\n", "permissions: { contents: read }\n")
        self.assertIn("npm-oidc-publishing", rules_hit(none))

    def test_package_install_scripts_and_allowlist(self):
        text = CLEAN_PACKAGE.replace(
            '"files": ["bin/tfc.js", "LICENSE", "README.md"]',
            '"scripts": {"postinstall": "node dl.js"}',
        )
        self.assertIn("npm-no-install-scripts", [f.rule for f in engine.scan_json(text, "package.json")])
        self.assertIn("npm-files-allowlist", [f.rule for f in engine.scan_json("{}", "package.json")])
        self.assertNotIn("npm-no-install-scripts", [f.rule for f in engine.scan_json(CLEAN_PACKAGE, "package.json")])
        self.assertEqual(engine.scan_json(CLEAN_PACKAGE, "data.json"), [])

    def test_unpinned_or_empty_allowlist_fires(self):
        empty = CLEAN_PACKAGE.replace(
            '["bin/tfc.js", "LICENSE", "README.md"]', "[]"
        )
        self.assertIn("npm-files-allowlist", [f.rule for f in engine.scan_json(empty, "package.json")])


class ReleaseRulesTest(unittest.TestCase):
    def test_unattested_release_fires_clean_is_silent(self):
        bare = WORKFLOW.replace(
            "      - run: ./scripts/audit-package-contents.sh",
            """
      - run: gh release create v1.9.0 --draft --generate-notes
      - run: gh release upload v1.9.0 dist/*.tar.gz
""",
        )
        self.assertIn("release-attested", rules_hit(bare))
        clean = WORKFLOW.replace(
            "      - run: ./scripts/audit-package-contents.sh",
            """
      - run: sha256sum dist/* | tee checksums.sha256
      - run: cosign sign-blob --yes --bundle dist/a.sig dist/a.tar.gz
      - run: gh release upload v1.9.0 checksums.sha256 dist/*.tar.gz
""",
        )
        self.assertNotIn("release-attested", rules_hit(clean))

    def test_manifest_gaps_fire_full_is_silent(self):
        self.assertIn("update-manifest-signed", rules_hit(MANIFEST.replace("minSupportedVersion: 1.7.0\n", "")))
        self.assertIn("update-manifest-signed", rules_hit(MANIFEST.replace("signature: ed25519:sig\n", "")))
        self.assertIn("update-manifest-signed", rules_hit(MANIFEST.replace("  percent: 10\n", "")))
        self.assertNotIn("update-manifest-signed", rules_hit(MANIFEST))

    def test_manifest_detection_scopes_to_channel_manifests(self):
        self.assertEqual(rules_hit("platforms:\n  linux-x64:\n    sha256: a\n"), set())

    def test_sudo_and_unverified_installer_fire(self):
        bad = "#!/bin/sh\ncurl -fsSL https://dl.example/x.tgz | tar -xz\nsudo mv x /usr/local/bin\n"
        self.assertIn("installer-user-safe", [f.rule for f in engine.scan_installer(bad, "install.sh")])
        good = "#!/bin/sh\ncurl -fsSL $u -o t.tgz\nsha256sum -c checksums.sha256\ncosign verify-blob --bundle s.sig t.tgz\n"
        self.assertEqual(engine.scan_installer(good, "install.sh"), [])
        rc = '#!/bin/sh\necho "export PATH=$DIR:$PATH" >> ~/.bashrc\n'
        self.assertIn("installer-user-safe", [f.rule for f in engine.scan_installer(rc, "install.sh")])

    def test_dockerfile_nonroot(self):
        self.assertIn("docker-nonroot", [f.rule for f in engine.scan_dockerfile("FROM scratch\nCOPY h /bin/h\n", "Dockerfile")])
        self.assertIn("docker-nonroot", [f.rule for f in engine.scan_dockerfile("FROM scratch\nUSER root\n", "Dockerfile")])
        self.assertEqual(engine.scan_dockerfile("FROM scratch\nUSER 65532\n", "Dockerfile"), [])


class HardeningTest(unittest.TestCase):
    def test_unpinned_actions_missing_permissions_and_prt_fire(self):
        bad = """\
name: publish
on: [push, pull_request_target]
jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
"""
        hits = rules_hit(bad)
        self.assertIn("workflow-hardened", hits)
        findings = findings_for(bad)
        self.assertTrue(any("pins actions by SHA" in f.message for f in findings if f.rule == "workflow-hardened"))
        self.assertTrue(any("pull_request_target" in f.message for f in findings if f.rule == "workflow-hardened"))
        self.assertTrue(any("no permissions block" in f.message for f in findings if f.rule == "workflow-hardened"))

    def test_sha_pinned_clean_workflow_is_silent(self):
        self.assertNotIn("workflow-hardened", rules_hit(WORKFLOW))

    def test_promote_without_verification_fires(self):
        promote = WORKFLOW.replace(
            "      - run: ./scripts/audit-package-contents.sh",
            "      - run: npm dist-tag add @acme/cli@1.9.0 latest",
        )
        self.assertIn("promotion-gated", rules_hit(promote))
        gated = promote + "  verify:\n    runs-on: ubuntu-latest\n    steps:\n      - run: ./scripts/verify-channels.sh\n"
        self.assertNotIn("promotion-gated", rules_hit(gated))


class FixtureMatrixTest(unittest.TestCase):
    """The selftest table must be green for every rule in the pack."""

    def test_selftest_table_green(self):
        lines, failures = engine.selftest(REPO_ROOT / "lints" / "fixtures")
        self.assertEqual(failures, [])
        self.assertEqual(len(lines), 2 + 2 * len(engine.RULES))

    def test_scan_path_dispatches_installer_files(self):
        findings = engine.scan_path(
            REPO_ROOT / "lints" / "fixtures" / "installer-user-safe" / "failing"
        )
        self.assertTrue(any(f.rule == "installer-user-safe" for f in findings))

    def test_scan_path_dispatches_dockerfile(self):
        findings = engine.scan_path(
            REPO_ROOT / "lints" / "fixtures" / "docker-nonroot" / "failing"
        )
        self.assertTrue(any(f.rule == "docker-nonroot" for f in findings))


class ExitCodeTest(unittest.TestCase):
    def test_main_selftest_exits_zero(self):
        self.assertEqual(engine.main(["--selftest"]), 0)

    def test_main_scan_with_findings_exits_nonzero(self):
        self.assertEqual(engine.main([str(REPO_ROOT / "lints" / "fixtures" / "npm-no-publish-tokens" / "failing")]), 1)

    def test_main_scan_clean_exits_zero(self):
        self.assertEqual(engine.main([str(REPO_ROOT / "lints" / "fixtures" / "npm-files-allowlist" / "passing")]), 0)

    def test_main_with_no_paths_is_zero(self):
        self.assertEqual(engine.main([]), 0)


class YamlParseTest(unittest.TestCase):
    def test_inline_map_seq_entries_parse_as_maps(self):
        value, _ = engine.parse_yaml("steps:\n  - run: a\n      \n  - run: b\n")
        self.assertEqual(
            value,
            {"steps": [{"run": "a"}, {"run": "b"}]},
        )

    def test_multi_doc_splitter(self):
        docs = list(engine._iter_yaml_docs("a: 1\n---\nb: 2\n"))
        self.assertEqual(len(docs), 2)
        self.assertEqual(docs[0][0], 1)
        self.assertEqual(docs[1][0], 3)

    def test_invalid_yaml_is_a_parse_finding(self):
        findings = findings_for("a: 1\n b: 2\n")
        hit = [f for f in findings if f.rule == "yaml-parse"]
        self.assertTrue(hit)

    def test_non_workflow_docs_are_untouched(self):
        self.assertEqual(rules_hit("name: hello\nversion: 1\n"), set())


class ScanSurfaceTest(unittest.TestCase):
    """Directory scans read only policy files (YAML, package.json, shell,
    Dockerfile)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_non_policy_files_are_ignored(self):
        self.write("bad.yaml", WORKFLOW.replace("permissions: {}", "permissions: {}"))
        self.write("NOTES.md", "The pipeline has sudo in it, right here. { broken: [\n")
        self.write("run.sh", "#!/bin/sh\nkubectl apply -f .\n")
        self.write("data.json", '{"broken": [}')
        self.write("other.json", '{"no": "files key"}')
        findings = engine.scan_path(self.root)
        # only bad.yaml is a policy file; scan returns no findings for it
        self.assertCountEqual([f.rule for f in findings], [])

    def test_scan_picks_up_json_installer_and_dockerfile(self):
        self.write("package.json", CLEAN_PACKAGE)
        self.write("install.sh", "#!/bin/sh\nsudo true\n")
        self.write("Dockerfile", "FROM scratch\nCOPY h /bin/h\n")
        rules = {f.rule for f in engine.scan_path(self.root)}
        self.assertEqual(
            rules,
            {"docker-nonroot", "installer-user-safe"},
        )


class LineAnchoringTest(unittest.TestCase):
    """Findings point at the offending element's line, not the file start."""

    DOC = """\
name: publish
on: { workflow_dispatch: {} }
permissions: {}
jobs:
  publish:
    runs-on: ubuntu-latest
    permissions: { contents: read, id-token: write }
    steps:
      - uses: actions/checkout@v4
      - run: npm publish --access public
"""

    def line_of(self, text, needle):
        for i, line in enumerate(text.split("\n"), 1):
            if needle in line:
                return i
        raise AssertionError("needle not found: %s" % needle)

    def test_unpinned_action_line(self):
        findings = engine.scan_text(self.DOC, "doc.yml")
        hits = [f for f in findings if f.rule == "workflow-hardened" and "tag" in f.message]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].line, self.line_of(self.DOC, "actions/checkout@v4"))

    def test_token_env_line(self):
        doc = self.DOC.replace(
            "on: { workflow_dispatch: {} }",
            "on: { workflow_dispatch: {} }\nenv:\n  NODE_AUTH_TOKEN: ${{ secrets.NPM_TOKEN }}",
        )
        hits = [f for f in engine.scan_text(doc, "doc.yml") if f.rule == "npm-no-publish-tokens"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].line, self.line_of(doc, "NODE_AUTH_TOKEN:"))

    def test_missing_manifest_field_line(self):
        doc = MANIFEST.replace("minSupportedVersion: 1.7.0\n", "")
        hits = [f for f in engine.scan_text(doc, "manifest.yaml") if f.rule == "update-manifest-signed"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].line, 1)


class ScanTextRuleTest(unittest.TestCase):
    def test_engine_rules_table_is_complete(self):
        table, failures = engine.selftest(REPO_ROOT / "lints" / "fixtures")
        self.assertEqual(failures, [])
        for rule_id in BASELINE_RULES:
            self.assertTrue(any(rule_id in line.split()[0] for line in table[2:]))

    def test_rule_table_rendered(self):
        table, _ = engine.selftest(REPO_ROOT / "lints" / "fixtures")
        self.assertIn("rule", table[0])
        self.assertIn("section", table[0])


if __name__ == "__main__":
    unittest.main()
