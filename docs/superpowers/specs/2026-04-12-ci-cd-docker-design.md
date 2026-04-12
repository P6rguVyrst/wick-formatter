# CI/CD, Docker, and Release Tooling Design

**Date:** 2026-04-12  
**Status:** Approved  
**Reference:** https://github.com/P6rguVyrst/opensearch-fscrawler

## Overview

Set up CI/CD pipelines, Docker containerization, and release automation for wick-formatter, following the proven pattern from opensearch-fscrawler. Includes Dependabot for automated dependency updates.

## Target Configuration

- **GitHub repo:** `P6rguVyrst/wick-formatter`
- **Docker registry:** `ghcr.io/p6rguvyrst/wick-formatter`
- **PyPI:** `wick-formatter` (existing)
- **Docker entrypoint:** `wick-formatter-mcp` (MCP server)

## 1. CI Workflow

**File:** `.github/workflows/ci.yml`

**Triggers:**
- Push to `main`
- Pull requests targeting `main`

**Jobs:**

### test (matrix)

Runs on: `ubuntu-latest`  
Matrix: Python 3.11, 3.12, 3.13, 3.14

Steps:
1. `actions/checkout` — pinned by SHA
2. `actions/setup-python` — pinned by SHA, matrix Python version
3. `astral-sh/setup-uv` — pinned by SHA
4. `uv sync --frozen --all-extras`
5. `uv run pytest tests/ -q --cov=wick_formatter --cov-report=xml --ignore=tests/benchmarks/test_accuracy.py`
6. `codecov/codecov-action` — pinned by SHA (Python 3.12 only to avoid duplicate reports)

**Permissions:** `read-all`

**Secrets:** `CODECOV_TOKEN`

**Supply chain security:** All GitHub Actions pinned by full commit SHA with version comment:
```yaml
uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2
```

## 2. Release Workflow

**File:** `.github/workflows/release.yml`

**Trigger:** Push tags matching `v*.*.*`

**Jobs:**

### test

Same configuration as ci.yml test job. All release jobs depend on this passing.

### publish-pypi (needs: test)

Steps:
1. `actions/checkout` — pinned by SHA
2. `astral-sh/setup-uv` — pinned by SHA
3. `uv build` — creates sdist and wheel in `dist/`
4. `actions/attest-build-provenance` — pinned by SHA, SLSA provenance
5. `pypa/gh-action-pypi-publish` — pinned by SHA, OIDC trusted publishing

### publish-docker (needs: test)

Steps:
1. `actions/checkout` — pinned by SHA
2. `docker/setup-qemu-action` — pinned by SHA
3. `docker/setup-buildx-action` — pinned by SHA
4. `docker/login-action` — pinned by SHA, GHCR via `GITHUB_TOKEN`
5. `docker/metadata-action` — pinned by SHA, generates tags (`latest`, `X.Y.Z`, `X.Y`)
6. Build amd64 image locally for scanning
7. `aquasecurity/trivy-action` — pinned by SHA, fail on CRITICAL/HIGH vulnerabilities
8. `docker/build-push-action` — pinned by SHA, multi-arch (linux/amd64, linux/arm64), SBOM generation
9. `actions/attest-build-provenance` — pinned by SHA

**Permissions:**
- `contents: read`
- `packages: write` (GHCR)
- `id-token: write` (OIDC for PyPI)
- `attestations: write` (SLSA provenance)

## 3. Dockerfile

**File:** `Dockerfile`

Multi-stage build for minimal, secure runtime image.

### Stage 1: builder

```dockerfile
FROM python:3.12-slim@sha256:<pinned> AS builder

COPY --from=ghcr.io/astral-sh/uv:latest@sha256:<pinned> /uv /usr/local/bin/uv

ENV UV_SYSTEM_PYTHON=1

WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
COPY src/ src/

RUN uv export --frozen --no-dev > requirements.txt && \
    uv pip install --prefix=/install -r requirements.txt && \
    uv pip install --prefix=/install --no-deps .
```

### Stage 2: runtime

```dockerfile
FROM python:3.12-slim@sha256:<pinned>

RUN groupadd --gid 10001 wickformatter && \
    useradd --uid 10001 --gid wickformatter --shell /bin/false wickformatter

COPY --from=builder /install /usr/local

USER wickformatter

ENTRYPOINT ["wick-formatter-mcp"]
```

**Security features:**
- Base images pinned by SHA256 digest
- Non-root user execution (UID 10001)
- Exec form entrypoint (no shell)
- Minimal runtime image (no build tools)
- Frozen lockfile for reproducible builds

## 4. Dependabot Configuration

**File:** `.github/dependabot.yml`

```yaml
version: 2
updates:
  - package-ecosystem: "pip"
    directory: "/"
    schedule:
      interval: "weekly"
    groups:
      dev-dependencies:
        patterns: ["pytest*", "hypothesis"]

  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      interval: "weekly"

  - package-ecosystem: "docker"
    directory: "/"
    schedule:
      interval: "weekly"
```

**Ecosystems:**
- **pip:** Python dependencies, weekly, grouped dev deps
- **github-actions:** Workflow action SHAs, weekly
- **docker:** Base image SHA256 digests, weekly

## 5. README Badges

Add after title in `README.md`:

```markdown
[![CI](https://github.com/P6rguVyrst/wick-formatter/actions/workflows/ci.yml/badge.svg)](https://github.com/P6rguVyrst/wick-formatter/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/P6rguVyrst/wick-formatter/branch/main/graph/badge.svg)](https://codecov.io/gh/P6rguVyrst/wick-formatter)
[![PyPI version](https://img.shields.io/pypi/v/wick-formatter.svg)](https://pypi.org/project/wick-formatter/)
[![Docker](https://img.shields.io/badge/ghcr.io-wick--formatter-blue)](https://ghcr.io/p6rguvyrst/wick-formatter)
```

## 6. Makefile Additions

Add to `Makefile`:

```makefile
.PHONY: docker-build  ## Build Docker image locally
docker-build:
	docker build -t wick-formatter:local .

.PHONY: docker-run  ## Run MCP server in Docker (stdio)
docker-run: docker-build
	docker run -i --rm wick-formatter:local
```

## Files to Create/Modify

| File | Action |
|------|--------|
| `.github/workflows/ci.yml` | Create |
| `.github/workflows/release.yml` | Create |
| `.github/dependabot.yml` | Create |
| `Dockerfile` | Create |
| `README.md` | Modify (add badges) |
| `Makefile` | Modify (add docker targets) |

## Prerequisites (User Actions)

1. Create GitHub repo `P6rguVyrst/wick-formatter`
2. Set up `CODECOV_TOKEN` secret in repo settings
3. Configure PyPI trusted publishing for the repo (OIDC)
4. Enable GHCR for the repo

## Verification

After implementation:
- Push to main triggers CI, tests pass on all Python versions
- Tag `v0.1.0` triggers release workflow
- Docker image available at `ghcr.io/p6rguvyrst/wick-formatter:0.1.0`
- PyPI package updated with SLSA attestation
- Badges render correctly in README
