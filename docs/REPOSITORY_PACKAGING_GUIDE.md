# Repository Packaging Guide

This guide defines the release layout and verification sequence for the GitHub-ready Patent Braker 5.2.0 tree.

## Required archive shape

The release archive contains exactly one top-level directory:

```text
Patent_Braker.zip
└── Patent_Braker/
    ├── README.md
    ├── LICENSE
    ├── patent_braker/
    ├── tests/
    ├── docs/
    └── ...
```

Do not place a second wrapper directory above `Patent_Braker`. Do not package `.git`, a virtual environment, caches, logs, sessions, diagnostics, exports, build output, editor metadata, or a populated credential file.

## Credential rule

The tracked repository contains `OpenAI_API_Key.example`. The live `OpenAI_API_Key` path is ignored by Git and must never contain a real credential in an archive or commit.

For a direct downloadable release, an empty mode-`0600` `OpenAI_API_Key` placeholder may be included for launcher compatibility. It must be verified as empty immediately before packaging.

```bash
test ! -s OpenAI_API_Key
test "$(stat -c '%a' OpenAI_API_Key)" = 600
```

## Pre-package gates

From `Patent_Braker/`:

```bash
python3 -m venv .venv-dev
.venv-dev/bin/python -m pip install -r requirements-dev.txt

PYTHONDONTWRITEBYTECODE=1 \
XDG_CONFIG_HOME="$(mktemp -d)" \
XDG_DATA_HOME="$(mktemp -d)" \
.venv-dev/bin/python -m pytest -q -m 'not visual' -p no:cacheprovider

node --check patent_braker/web/app.js
for script in ./*.sh docs/tools/*.sh; do bash -n "$script"; done
python3 docs/tools/validate_documentation.py --root docs
python3 docs/tools/sdk_smoke_test.py --source .
```

Run rendered-browser tests in the controlled Ubuntu/Chromium environment when UI code, CSS, HTML, screenshots, focus behavior, or responsive contracts changed.

## Clean-tree inspection

Review the output of the following command; it should produce no release contamination:

```bash
find . \
  \( -name '.git' -o -name '.venv*' -o -name '__pycache__' \
     -o -name '.pytest_cache' -o -name '*.pyc' -o -name '*.pyo' \
     -o -name '*.log' -o -name '*.egg-info' -o -name build -o -name dist \
     -o -name '.DS_Store' \) -print
```

Check for symbolic links and special files:

```bash
find . -type l -print
find . ! -type d ! -type f -print
```

Every exception requires deliberate review before release.

## Manifests

`SHA256SUMS.txt` covers every packaged file except itself and the live credential path. `docs/DOCUMENTATION_MANIFEST_SHA256.txt` covers every documentation file except itself.

Regenerate manifests only after all content and permission changes are complete. Then verify them:

```bash
sha256sum -c SHA256SUMS.txt
(
  cd docs
  sha256sum -c DOCUMENTATION_MANIFEST_SHA256.txt
)
```

## Build the ZIP

Build from the directory containing `Patent_Braker/`, not from inside the project:

```bash
zip -X -r Patent_Braker.zip Patent_Braker \
  -x 'Patent_Braker/.git/*' \
     'Patent_Braker/.venv*/*' \
     'Patent_Braker/**/__pycache__/*' \
     'Patent_Braker/.pytest_cache/*'
```

`-X` omits extra file attributes that are not required for the release. The archive still carries the intended Unix executable modes where supported by the ZIP implementation.

## Archive safety inspection

```bash
unzip -t Patent_Braker.zip
zipinfo -1 Patent_Braker.zip
```

Reject any archive containing:

- An absolute path.
- `..` as a path component.
- More than one top-level directory.
- A symlink, device, FIFO, or socket.
- A populated credential.
- Runtime, build, version-control, editor, or customer-data artifacts.

## Independent extraction pass

```bash
verification_dir="$(mktemp -d)"
unzip -q Patent_Braker.zip -d "$verification_dir"
cd "$verification_dir/Patent_Braker"
sha256sum -c SHA256SUMS.txt
python3 docs/tools/validate_documentation.py --root docs
```

For a production release, install dependencies and rerun the deterministic suite against this independently extracted tree. Do not infer extraction correctness from the source tree's results.

## GitHub upload

1. Create the repository with no auto-generated README, license, or `.gitignore` so the prepared files are not conflicted.
2. Extract `Patent_Braker.zip`.
3. Initialize Git inside the extracted `Patent_Braker/` directory.
4. Confirm `git status --ignored` shows `OpenAI_API_Key` as ignored.
5. Inspect the staged file list before the first commit.
6. Enable private vulnerability reporting and repository secret scanning where available.
7. Configure branch protection and require the `Quality` workflow for protected branches.
8. Add the repository owner's actual security contact through GitHub settings or an authorized update to `SECURITY.md`.

Never use `git add -f OpenAI_API_Key`.
