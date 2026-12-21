# Reproducing the public release

The code is MIT. Review [the rights notice](../NOTICE.md) before reusing brand assets, educational publications, fonts or third-party datasets. This release offers local analysis, a static lesson and a Codex skill. It does not host client data or connect external accounts.

## Build from a clean checkout

Use Python 3.11+ with an IANA timezone database. No deployment credentials are used by the build.

```sh
export PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -v
python3 scripts/build.py dist/candidate --site
cd dist/candidate
shasum -a 256 -c SHA256SUMS
python3 -m zipfile -e ads-decision.zip extracted
python3 -I -B extracted/ads-decision/scripts/analyze.py doctor
python3 -m http.server 8080 --bind 127.0.0.1 --directory public
```

Open the localhost preview. The static ZIP has index.html at its root. Only public/ belongs on a static web host. The site includes the exact downloadable packages, credits, checksums and two workbook and report samples. The separate project ZIP includes the built project-local skill and source. The browser never calls advertising services. A static host can still record ordinary network access.

The file `release.files` lists reviewed source files and their SHA-256 digests. The builder rejects changed or linked sources and omits all unlisted files. When maintaining the project, separately inspect the changes and review new paths before adding them to the inventory. `python3 scripts/build.py --review` prints proposed digests for existing paths only. Review the diff before replacing the inventory. Rebuild any generated skill from source. Use a fresh output directory. Never place private material in release trees. Hashes verify equality to reviewed bytes, not trust in an unknown publisher.

The CI workflow runs with read-only permissions. It verifies checksums, runs standard-library tests and builds the packages. No publishing is automated. The full suite needs the optional Excel and PDF dependencies. [Installation](installation.md) · [Tests](test-execution.md) · [Release contents](capabilities.md).
