"""Offline release builder. Only reviewed paths and verified bytes enter an archive."""

import argparse
import hashlib
import io
import re
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
LIST = "release.files"
VERSION = "0.2.1"
FORBIDDEN = {
    ".git",
    ".env",
    "node_modules",
    ".venv",
    "__pycache__",
    "private",
    "exports",
    "credentials",
    "review",
    "reports",
}


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def verified(root=ROOT, refresh=False):
    """refresh returns proposed hashes for manual review and adds no path."""
    root = Path(root).resolve()
    entry = root / LIST
    if entry.is_symlink() or not entry.is_file():
        raise ValueError("Missing or linked inventory")
    items = {}
    keys = set()
    lines = []
    for line in entry.read_text(encoding="utf-8").splitlines():
        m = re.fullmatch(r"([0-9a-f]{64})  ([a-zA-Z0-9_./-]+)", line)
        if not m:
            raise ValueError("Invalid manifest entry")
        expected, name = m.groups()
        p = PurePosixPath(name)
        if (
            p.is_absolute()
            or str(p) != name
            or name.casefold() in keys
            or ".." in p.parts
            or set(x.casefold() for x in p.parts) & FORBIDDEN
            or name == LIST
            or name.startswith(".agents/")
            or p.suffix.lower() in {".pem", ".key", ".db", ".sqlite", ".zip", ".log"}
        ):
            raise ValueError("Unsafe release path")
        keys.add(name.casefold())
        loc = root / name
        if loc.resolve() != loc or not loc.is_file() or loc.stat().st_size > 8 * 1024 * 1024:
            raise ValueError("Invalid source " + name)
        body = loc.read_bytes()
        digest = sha(body)
        if not refresh and digest != expected:
            raise ValueError("Review change before packaging " + name)
        if any(
            s in body
            for s in (
                b"/Use" + b"rs/",
                b"/priv" + b"ate/tmp/",
                b"BEGIN RSA " + b"PRIVATE KEY",
                b"BEGIN OPENSSH " + b"PRIVATE KEY",
            )
        ):
            raise ValueError("Private content or path in " + name)
        lines.append(digest + "  " + name)
        items[name] = body
    for name in (
        "skill/SKILL.md.in",
        "skill/scripts/analyze.py",
        "field_lab.py",
        "practice.py",
        "src/aidefine_ads/cli.py",
        "src/aidefine_ads/__init__.py",
        "LICENSE",
        "NOTICE.md",
        "pyproject.toml",
        "docs/licences.md",
    ):
        if name not in items:
            raise ValueError("Missing " + name)
    if refresh:
        return "\n".join(lines) + "\n"
    items[LIST] = entry.read_bytes()
    return items


def skill_tree(items):
    output = {}
    for name, body in items.items():
        # Only the complete .agents package should be discoverable by skill installers.
        if name == "skill/SKILL.md.in":
            dest = "SKILL.md"
        elif name.startswith("skill/"):
            dest = name[6:]
        elif name.startswith("src/aidefine_ads/") and name.endswith((".py", ".json")):
            dest = "scripts/" + name[4:]
        elif name.startswith("fixtures/"):
            dest = name
        elif name in ("field_lab.py", "practice.py"):
            dest = "scripts/" + name
        elif name in ("docs/licences.md", "docs/bitstream-vera-license.txt"):
            dest = "references/" + name[5:]
        elif name in (
            "data/synthetic/demo.json",
            "data/synthetic/policy.json",
            "data/synthetic/history.json",
            "data/synthetic/plan.json",
        ):
            dest = "demo/" + name.rsplit("/", 1)[1]
        elif name in ("LICENSE", "NOTICE.md"):
            dest = name
        else:
            continue
        if dest in output:
            raise ValueError("Conflicting skill file")
        output[dest] = body
    return output


def archive(top, items):
    """Stable bytes across reruns in the same Python/zlib environment."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, body in sorted(items.items()):
            info = zipfile.ZipInfo((top + "/" if top else "") + name, (2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, body, compress_type=zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def sums(files):
    return "".join(
        sha(body) + "  " + name + "\n" for name, body in sorted(files.items())
    ).encode()


def save(folder, files):
    folder = Path(folder)
    if (
        folder.is_symlink()
        or folder.exists()
        and (not folder.is_dir() or any(folder.iterdir()))
    ):
        raise ValueError("Choose a new or empty destination")
    folder.mkdir(parents=True, exist_ok=True)
    for name, body in files.items():
        if PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts:
            raise ValueError("Invalid output")
        dest = folder / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as f:
            f.write(body)


def build(out, only=False, site=False):
    items = verified()
    skill = skill_tree(items)
    outputs = {"ads-decision.zip": archive("ads-decision", skill)}
    if not only:
        full = {**items, **{".agents/skills/ads-decision/" + n: b for n, b in skill.items()}}
        outputs["aidefine-ads-intelligence.zip"] = archive("aidefine-ads-intelligence", full)
    if site:
        if only:
            raise ValueError("Site requires both downloads")
        from render_site import render

        page = render(items, outputs, VERSION)
        outputs["aidefine-site.zip"] = archive("", page)
        outputs.update({"public/" + name: body for name, body in page.items()})
    if not only:
        outputs[f"aidefine-ads-intelligence-v{VERSION}.zip"] = outputs[
            "aidefine-ads-intelligence.zip"
        ]
    outputs["SHA256SUMS"] = sums(
        {n: b for n, b in outputs.items() if n.endswith(".zip") and "/" not in n}
    )
    save(out, outputs)
    print(outputs["SHA256SUMS"].decode().strip())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out", nargs="?", type=Path)
    p.add_argument("--skill-only", action="store_true")
    p.add_argument("--site", action="store_true")
    p.add_argument(
        "--review", action="store_true", help="Print proposed existing-path hashes only"
    )
    args = p.parse_args()
    if args.review:
        print(verified(refresh=True), end="")
    elif args.out is None:
        p.error("Output directory required")
    else:
        build(args.out, args.skill_only, args.site)
