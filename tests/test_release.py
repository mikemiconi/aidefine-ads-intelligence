"""Distribution tests use only authorized fixtures and local temporary directories."""

import hashlib
import io
import json
import re
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import build
import render_site

from aidefine_ads import __version__
from aidefine_ads.engine import analyze
from aidefine_ads.health import check


class SiteLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()
        self.solutions = []
        self.remote_resources = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "article":
            self.solutions.append(a["data-solution"])
        for key in ("href", "src"):
            if not a.get(key):
                continue
            val = a[key]
            if val.startswith("https://") and tag == "a":
                continue
            if "://" in val or val.startswith(("/", "//")):
                self.remote_resources.append(val)
            self.links.append(val)


class Distribution(unittest.TestCase):
    sources: dict[str, bytes]
    runtime: dict[str, bytes]

    @classmethod
    def setUpClass(cls):
        cls.sources = build.verified()
        cls.runtime = build.skill_tree(cls.sources)

    def test_selfcheck(self):
        r = check()
        self.assertTrue(r["ok"])
        self.assertEqual(r["version"], __version__)
        with patch("aidefine_ads.health.find_spec", return_value=None):
            self.assertTrue(check()["ok"])
        self.assertEqual(build.VERSION.replace("-rc.", "rc"), __version__)
        self.assertIn(f'version = "{__version__}"', self.sources["pyproject.toml"].decode())

    def test_demo_cannot_set_client_thresholds(self):
        for name in ("policy", "plan"):
            cfg = json.loads(self.runtime[f"demo/{name}.json"])
            self.assertIs(cfg["synthetic_only"], True)
            campaign = json.loads(self.runtime["demo/demo.json"])[0]
            for origin in (
                None,
                "observational",
                "anonymized_client",
                "model_generated",
                "unclassified",
            ):
                result = analyze(
                    [campaign, {**campaign, "campaign_id": "x", "provenance": origin}], cfg
                )
                self.assertFalse(result["validation"]["valid"])
                self.assertEqual(result["groups"], [])
            with self.assertRaises(ValueError):
                analyze([campaign], {**cfg, "defaults": {"provenance": "synthetic"}})

    def test_inventory_excludes_unreviewed_content(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            for name, body in self.sources.items():
                dest = folder / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(body)
            for foldername in (
                "data",
                "website/assets",
                "skill/references",
                "examples/it",
                "src/aidefine_ads",
            ):
                (folder / foldername / "unlisted.json").write_text("private")
            self.assertEqual(self.sources, build.verified(folder))
            changed = folder / "examples/it/report.csv"
            changed.write_text("changed")
            with self.assertRaises(ValueError):
                build.verified(folder)
            changed.unlink()
            with self.assertRaises(ValueError):
                build.verified(folder)

    def test_manifest_paths(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            for bad in [
                "../out",
                "/tmp/file.pem",
                ".env",
                "private/x.txt",
                "secret.key",
                "missing.txt",
                "./README.md",
            ]:
                (folder / build.LIST).write_text("0" * 64 + "  " + bad + "\n")
                with self.assertRaises(ValueError):
                    build.verified(folder, refresh=True)
            link = folder / "link.py"
            try:
                link.symlink_to(ROOT / "field_lab.py")
            except OSError:
                self.skipTest("Host disallows links")
            (folder / build.LIST).write_text("0" * 64 + "  link.py\n")
            with self.assertRaises(ValueError):
                build.verified(folder, refresh=True)

    def test_single_installable_skill_matches_release(self):
        # A partial source template named SKILL.md shadows the usable package in skills.sh.
        self.assertFalse(any(Path(p).name == "SKILL.md" for p in self.sources))
        self.assertFalse((ROOT / "skill" / "SKILL.md").exists())
        package = ROOT / ".agents" / "skills" / "ads-decision"
        for path, data in self.runtime.items():
            with self.subTest(path=path):
                self.assertEqual((package / path).read_bytes(), data)
        for path in ("SKILL.md", "scripts/practice.py", "scripts/aidefine_ads/cli.py"):
            self.assertIn(path, self.runtime)

    def test_isolated_skill_and_legacy(self):
        with tempfile.TemporaryDirectory() as d:
            with zipfile.ZipFile(io.BytesIO(build.archive("ads-decision", self.runtime))) as z:
                self.assertIsNone(z.testzip())
                for item in z.infolist():
                    self.assertFalse(stat.S_ISLNK(item.external_attr >> 16))
                    self.assertTrue(item.filename.startswith("ads-decision/"))
                    self.assertNotIn("..", Path(item.filename).parts)
                    self.assertFalse(item.filename.startswith("ads-decision/data/"))
                z.extractall(d)
            root = Path(d) / "ads-decision"

            def run(script, *args):
                return subprocess.run(
                    [sys.executable, "-I", "-B", str(root / "scripts" / script), *args],
                    check=True,
                    text=True,
                    cwd=d,
                    capture_output=True,
                    timeout=20,
                ).stdout

            self.assertTrue(json.loads(run("analyze.py", "doctor"))["ok"])
            self.assertIn(__version__, run("analyze.py", "--version"))
            files = [str(root / "demo/demo.json"), "--config", str(root / "demo/policy.json")]
            result = json.loads(run("analyze.py", "analyze", *files))
            self.assertEqual(
                [x["decision"]["decision"] for x in result["groups"]],
                ["BOUNDED_TEST", "FIX_TRACKING", "HOLD"],
            )
            for case, expected in [
                ("missing", "MEASURE FIRST"),
                ("verified", "BOUNDED TEST"),
                ("zero", "HOLD"),
                ("mismatch", "INVESTIGATE"),
            ]:
                self.assertEqual(
                    run(
                        "field_lab.py", str(root / f"fixtures/measurement_{case}.json")
                    ).splitlines()[0],
                    "# Decision: " + expected,
                )

    def test_distribution_identity(self):
        for n, b in self.runtime.items():
            self.assertFalse(n.endswith(".pyc"))
            self.assertNotIn("..", Path(n).parts)
            if n.startswith("scripts/aidefine_ads/"):
                self.assertEqual(b, self.sources["src/" + n[8:]])
        for name in ("SKILL.md", "references/lab.md", "references/workflows.md"):
            for rel in re.findall(r"\]\(([^)#]+)", self.runtime[name].decode()):
                if "://" not in rel:
                    self.assertIn(str(Path(name).parent / rel), self.runtime)

    def test_static_site(self):
        outputs = {"ads-decision.zip": b"package", "aidefine-ads-intelligence.zip": b"source"}
        files = render_site.render(self.sources, outputs, build.VERSION)
        for page in ("index.html", "en.html"):
            parser = SiteLinks()
            parser.feed(files[page].decode())
            self.assertEqual(parser.solutions, ["2", "1", "3", "0"])
            self.assertFalse(parser.remote_resources)
            for link in parser.links:
                if link.startswith("#"):
                    self.assertIn(link[1:], parser.ids)
                else:
                    self.assertIn(link, files)
            self.assertNotIn(b"{{", files[page])
        self.assertIn(b"20", files["index.html"])
        self.assertFalse(any(f.endswith((".py", ".env", ".db")) for f in files))
        self.assertNotIn(b"fetch(", files["assets/site.js"])
        self.assertIn("assets/chatgpt-ads.png", files)
        for language in ("index.html", "en.html"):
            cards = files[language].decode().split('<article class="case"')[1:]
            self.assertEqual(len(cards), 4)
            self.assertEqual(sum('class="save-lab"' in card for card in cards), 1)
            closing = cards[-1].split("<template>")[1].split("</template>")[0]
            self.assertIn('class="save-lab"', closing)
            self.assertIn("Star", closing)
            self.assertIn('href="https://github.com/mikemiconi/aidefine-ads-intelligence"', closing)
            self.assertIn('target="_blank" rel="noopener noreferrer"', closing)
        self.assertLess(
            sum(
                len(v)
                for k, v in files.items()
                if k.split(".")[-1] in ("css", "js", "woff2", "webp", "svg", "html")
            ),
            450000,
        )

    def test_repeatable_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a", Path(d) / "b"
            from contextlib import redirect_stdout

            with redirect_stdout(io.StringIO()):
                build.build(a, site=True)
                build.build(b, site=True)
                with self.assertRaises(ValueError):
                    build.build(a, site=True)
            self.assertEqual((a / "SHA256SUMS").read_bytes(), (b / "SHA256SUMS").read_bytes())
            for line in (a / "SHA256SUMS").read_text().splitlines():
                sha, n = line.split("  ")
                self.assertEqual(sha, hashlib.sha256((a / n).read_bytes()).hexdigest())
            with zipfile.ZipFile(a / "aidefine-site.zip") as z:
                self.assertIn("index.html", z.namelist())
                self.assertEqual(
                    z.read("downloads/ads-decision.zip"), (a / "ads-decision.zip").read_bytes()
                )
                for n in z.namelist():
                    self.assertEqual(z.read(n), (a / "public" / n).read_bytes())
            with zipfile.ZipFile(a / "aidefine-ads-intelligence.zip") as z:
                prefix = "aidefine-ads-intelligence/.agents/skills/ads-decision/"
                self.assertEqual(z.read(prefix + "SKILL.md"), self.runtime["SKILL.md"])
                self.assertFalse(any("/.git/" in n for n in z.namelist()))
