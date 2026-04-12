# CI/CD and Docker Release Tooling Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Set up GitHub Actions CI/CD, Docker containerization, and Dependabot for wick-formatter

**Architecture:** Two workflows (ci.yml for testing, release.yml for publishing), multi-stage Dockerfile for MCP server, Dependabot for automated dependency updates

**Tech Stack:** GitHub Actions, Docker (multi-arch), GHCR, PyPI OIDC, Codecov, Trivy

**Spec:** `docs/superpowers/specs/2026-04-12-ci-cd-docker-design.md`

---

## File Structure

| File | Action | Purpose |
|------|--------|---------|
| `.github/workflows/ci.yml` | Create | CI workflow - test matrix on push/PR |
| `.github/workflows/release.yml` | Create | Release workflow - PyPI + Docker on tags |
| `.github/dependabot.yml` | Create | Automated dependency updates |
| `Dockerfile` | Create | Multi-stage build for MCP server |
| `README.md` | Modify | Add status badges |
| `Makefile` | Modify | Add docker-build and docker-run targets |

---

## Pinned Dependencies

### GitHub Actions (SHA-pinned)

| Action | Version | SHA |
|--------|---------|-----|
| actions/checkout | v6.0.2 | de0fac2e4500dabe0009e67214ff5f5447ce83dd |
| actions/setup-python | v6.2.0 | a309ff8b426b58ec0e2a45f0f869d46889d02405 |
| astral-sh/setup-uv | v8.0.0 | cec208311dfd045dd5311c1add060b2062131d57 |
| codecov/codecov-action | v6.0.0 | 57e3a136b779b570ffcdbf80b3bdc90e7fab3de2 |
| pypa/gh-action-pypi-publish | v1.14.0 | cef221092ed1bacb1cc03d23a2d87d1d172e277b |
| actions/attest-build-provenance | v4.1.0 | a2bbfa25375fe432b6a289bc6b6cd05ecd0c4c32 |
| docker/setup-qemu-action | v4.0.0 | ce360397dd3f832beb865e1373c09c0e9f86d70a |
| docker/setup-buildx-action | v4.0.0 | 4d04d5d9486b7bd6fa91e7baf45bbb4f8b9deedd |
| docker/login-action | v4.1.0 | 4907a6ddec9925e35a0a9e82d7399ccc52663121 |
| docker/metadata-action | v6.0.0 | 030e881283bb7a6894de51c315a6bfe6a94e05cf |
| docker/build-push-action | v7.1.0 | bcafcacb16a39f128d818304e6c9c0c18556b85f |
| aquasecurity/trivy-action | 0.35.0 | 57a97c7e7821a5776cebc9bb87c984fa69cba8f1 |

### Docker Images (SHA256-pinned)

| Image | Digest |
|-------|--------|
| python:3.12-slim | sha256:804ddf3251a60bbf9c92e73b7566c40428d54d0e79d3428194edf40da6521286 |
| ghcr.io/astral-sh/uv | sha256:b1e699368d24c57cda93c338a57a8c5a119009ba809305cc8e86986d4a006754 |

---

## Task 1: Create GitHub directory structure

**Files:**
- Create: `.github/workflows/` (directory)

- [ ] **Step 1: Create .github/workflows directory**

```bash
mkdir -p .github/workflows
```

- [ ] **Step 2: Verify directory exists**

```bash
ls -la .github/
```

Expected: `workflows` directory listed

---

## Task 2: Create CI workflow

**Files:**
- Create: `.github/workflows/ci.yml`

- [ ] **Step 1: Create ci.yml with complete workflow**

Create `.github/workflows/ci.yml`:

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

permissions: read-all

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        python-version: ["3.11", "3.12", "3.13", "3.14"]

    steps:
      - name: Checkout
        uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6.0.2

      - name: Set up Python ${{ matrix.python-version }}
        uses: actions/setup-python@a309ff8b426b58ec0e2a45f0f869d46889d02405 # v6.2.0
        with:
          python-version: ${{ matrix.python-version }}

      - name: Install uv
        uses: astral-sh/setup-uv@cec208311dfd045dd5311c1add060b2062131d57 # v8.0.0

      - name: Install dependencies
        run: uv sync --frozen --all-extras

      - name: Run tests
        run: |
          uv run pytest tests/ -q --tb=short \
            --cov=wick_formatter \
            --cov-report=xml \
            --cov-report=term-missing \
            --ignore=tests/benchmarks/test_accuracy.py

      - name: Upload coverage to Codecov
        if: matrix.python-version == '3.12'
        uses: codecov/codecov-action@57e3a136b779b570ffcdbf80b3bdc90e7fab3de2 # v6.0.0
        with:
          token: ${{ secrets.CODECOV_TOKEN }}
          files: ./coverage.xml
          fail_ci_if_error: true
```

- [ ] **Step 2: Validate YAML syntax**

```bash
python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && echo "Valid YAML"
```

Expected: `Valid YAML`

- [ ] **Step 3: Commit CI workflow**

```bash
git add .github/workflows/ci.yml
git commit -m "Add CI workflow with Python 3.11-3.14 matrix

Tests on push/PR to main, uploads coverage to Codecov on 3.12.
All GitHub Actions pinned by SHA for supply chain security.

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>"
```

---

## Task 3: Create release workflow

**Files:**
- Create: `.github/workflows/release.yml`

- [ ] **Step 1: Create release.yml with complete workflow**

Create `.github/workflows/release.yml`:

```yaml
name: Release

on:
  push:
    tags:
      - "v*.*.*"

permissions:
  contents: read
  packages: write
  id-token: write
  attestations: write

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        python-version: ["3.11", "3.12", "3.13", "3.14"]

    steps:
      - name: Checkout
        uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6.0.2

      - name: Set up Python ${{ matrix.python-version }}
        uses: actions/setup-python@a309ff8b426b58ec0e2a45f0f869d46889d02405 # v6.2.0
        with:
          python-version: ${{ matrix.python-version }}

      - name: Install uv
        uses: astral-sh/setup-uv@cec208311dfd045dd5311c1add060b2062131d57 # v8.0.0

      - name: Install dependencies
        run: uv sync --frozen --all-extras

      - name: Run tests
        run: |
          uv run pytest tests/ -q --tb=short \
            --cov=wick_formatter \
            --cov-report=term-missing \
            --ignore=tests/benchmarks/test_accuracy.py

  publish-pypi:
    needs: test
    runs-on: ubuntu-latest
    environment:
      name: pypi
      url: https://pypi.org/project/wick-formatter/

    steps:
      - name: Checkout
        uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6.0.2

      - name: Install uv
        uses: astral-sh/setup-uv@cec208311dfd045dd5311c1add060b2062131d57 # v8.0.0

      - name: Build distributions
        run: uv build

      - name: Attest build provenance
        uses: actions/attest-build-provenance@a2bbfa25375fe432b6a289bc6b6cd05ecd0c4c32 # v4.1.0
        with:
          subject-path: dist/*

      - name: Publish to PyPI
        uses: pypa/gh-action-pypi-publish@cef221092ed1bacb1cc03d23a2d87d1d172e277b # v1.14.0

  publish-docker:
    needs: test
    runs-on: ubuntu-latest

    steps:
      - name: Checkout
        uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6.0.2

      - name: Set up QEMU
        uses: docker/setup-qemu-action@ce360397dd3f832beb865e1373c09c0e9f86d70a # v4.0.0

      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@4d04d5d9486b7bd6fa91e7baf45bbb4f8b9deedd # v4.0.0

      - name: Log in to GHCR
        uses: docker/login-action@4907a6ddec9925e35a0a9e82d7399ccc52663121 # v4.1.0
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}

      - name: Extract metadata
        id: meta
        uses: docker/metadata-action@030e881283bb7a6894de51c315a6bfe6a94e05cf # v6.0.0
        with:
          images: ghcr.io/${{ github.repository }}
          tags: |
            type=semver,pattern={{version}}
            type=semver,pattern={{major}}.{{minor}}
            type=raw,value=latest

      - name: Build amd64 image for scanning
        uses: docker/build-push-action@bcafcacb16a39f128d818304e6c9c0c18556b85f # v7.1.0
        with:
          context: .
          platforms: linux/amd64
          load: true
          tags: wick-formatter:scan

      - name: Scan image with Trivy
        uses: aquasecurity/trivy-action@57a97c7e7821a5776cebc9bb87c984fa69cba8f1 # 0.35.0
        with:
          image-ref: wick-formatter:scan
          format: table
          exit-code: 1
          severity: CRITICAL,HIGH

      - name: Build and push multi-arch image
        id: build
        uses: docker/build-push-action@bcafcacb16a39f128d818304e6c9c0c18556b85f # v7.1.0
        with:
          context: .
          platforms: linux/amd64,linux/arm64
          push: true
          tags: ${{ steps.meta.outputs.tags }}
          labels: ${{ steps.meta.outputs.labels }}
          sbom: true
          provenance: true

      - name: Attest build provenance
        uses: actions/attest-build-provenance@a2bbfa25375fe432b6a289bc6b6cd05ecd0c4c32 # v4.1.0
        with:
          subject-name: ghcr.io/${{ github.repository }}
          subject-digest: ${{ steps.build.outputs.digest }}
          push-to-registry: true
```

- [ ] **Step 2: Validate YAML syntax**

```bash
python3 -c "import yaml; yaml.safe_load(open('.github/workflows/release.yml'))" && echo "Valid YAML"
```

Expected: `Valid YAML`

- [ ] **Step 3: Commit release workflow**

```bash
git add .github/workflows/release.yml
git commit -m "Add release workflow for PyPI and Docker

Triggered by v*.*.* tags. Publishes to PyPI via OIDC trusted
publishing and multi-arch Docker images to GHCR. Includes Trivy
scanning and SLSA provenance attestation.

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>"
```

---

## Task 4: Create Dependabot configuration

**Files:**
- Create: `.github/dependabot.yml`

- [ ] **Step 1: Create dependabot.yml**

Create `.github/dependabot.yml`:

```yaml
version: 2
updates:
  - package-ecosystem: "pip"
    directory: "/"
    schedule:
      interval: "weekly"
      day: "monday"
    groups:
      dev-dependencies:
        patterns:
          - "pytest*"
          - "hypothesis"
          - "coverage"

  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      interval: "weekly"
      day: "monday"

  - package-ecosystem: "docker"
    directory: "/"
    schedule:
      interval: "weekly"
      day: "monday"
```

- [ ] **Step 2: Validate YAML syntax**

```bash
python3 -c "import yaml; yaml.safe_load(open('.github/dependabot.yml'))" && echo "Valid YAML"
```

Expected: `Valid YAML`

- [ ] **Step 3: Commit Dependabot configuration**

```bash
git add .github/dependabot.yml
git commit -m "Add Dependabot configuration

Weekly updates for pip, GitHub Actions, and Docker dependencies.
Groups dev dependencies to reduce PR noise.

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>"
```

---

## Task 5: Create Dockerfile

**Files:**
- Create: `Dockerfile`

- [ ] **Step 1: Create multi-stage Dockerfile**

Create `Dockerfile`:

```dockerfile
# syntax=docker/dockerfile:1

# Stage 1: Builder
FROM python:3.12-slim@sha256:804ddf3251a60bbf9c92e73b7566c40428d54d0e79d3428194edf40da6521286 AS builder

# Install uv from official image
COPY --from=ghcr.io/astral-sh/uv@sha256:b1e699368d24c57cda93c338a57a8c5a119009ba809305cc8e86986d4a006754 /uv /usr/local/bin/uv

ENV UV_SYSTEM_PYTHON=1

WORKDIR /app

# Copy dependency files first for layer caching
COPY pyproject.toml uv.lock README.md ./
COPY src/ src/

# Export frozen requirements and install to isolated prefix
RUN uv export --frozen --no-dev > requirements.txt && \
    uv pip install --prefix=/install -r requirements.txt && \
    uv pip install --prefix=/install --no-deps .

# Stage 2: Runtime
FROM python:3.12-slim@sha256:804ddf3251a60bbf9c92e73b7566c40428d54d0e79d3428194edf40da6521286

# Create non-root user
RUN groupadd --gid 10001 wickformatter && \
    useradd --uid 10001 --gid wickformatter --shell /bin/false --no-create-home wickformatter

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Switch to non-root user
USER wickformatter

# MCP server entrypoint
ENTRYPOINT ["wick-formatter-mcp"]
```

- [ ] **Step 2: Build Docker image locally**

```bash
docker build -t wick-formatter:local .
```

Expected: Build succeeds without errors

- [ ] **Step 3: Verify entrypoint works**

```bash
echo '{"jsonrpc":"2.0","method":"initialize","id":1}' | timeout 2 docker run -i --rm wick-formatter:local 2>&1 | head -5 || true
```

Expected: MCP server responds or times out (indicating it started)

- [ ] **Step 4: Commit Dockerfile**

```bash
git add Dockerfile
git commit -m "Add multi-stage Dockerfile for MCP server

Multi-arch support (amd64/arm64), non-root user execution,
SHA256-pinned base images for supply chain security.

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>"
```

---

## Task 6: Update README with badges

**Files:**
- Modify: `README.md:1-5`

- [ ] **Step 1: Add badges after title**

Edit `README.md` to insert badges after line 1 (the title):

```markdown
# wick-formatter

[![CI](https://github.com/P6rguVyrst/wick-formatter/actions/workflows/ci.yml/badge.svg)](https://github.com/P6rguVyrst/wick-formatter/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/P6rguVyrst/wick-formatter/branch/main/graph/badge.svg)](https://codecov.io/gh/P6rguVyrst/wick-formatter)
[![PyPI version](https://img.shields.io/pypi/v/wick-formatter.svg)](https://pypi.org/project/wick-formatter/)
[![Docker](https://img.shields.io/badge/ghcr.io-wick--formatter-blue)](https://ghcr.io/p6rguvyrst/wick-formatter)

Compact text formats for feeding structured data into LLM contexts.
```

- [ ] **Step 2: Verify README renders correctly**

```bash
head -10 README.md
```

Expected: Title, blank line, four badge lines, blank line, description

- [ ] **Step 3: Commit README changes**

```bash
git add README.md
git commit -m "Add CI, coverage, PyPI, and Docker badges to README

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>"
```

---

## Task 7: Update Makefile with Docker targets

**Files:**
- Modify: `Makefile` (append at end)

- [ ] **Step 1: Add Docker targets to Makefile**

Append to `Makefile`:

```makefile

.PHONY: docker-build  ## Build Docker image locally
docker-build:
	docker build -t wick-formatter:local .

.PHONY: docker-run  ## Run MCP server in Docker (stdio)
docker-run: docker-build
	docker run -i --rm wick-formatter:local
```

- [ ] **Step 2: Verify make help shows new targets**

```bash
make help | grep docker
```

Expected: `docker-build` and `docker-run` listed with descriptions

- [ ] **Step 3: Commit Makefile changes**

```bash
git add Makefile
git commit -m "Add docker-build and docker-run Makefile targets

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>"
```

---

## Task 8: Final verification

**Files:**
- None (verification only)

- [ ] **Step 1: Verify all files exist**

```bash
ls -la .github/workflows/ci.yml .github/workflows/release.yml .github/dependabot.yml Dockerfile
```

Expected: All four files listed

- [ ] **Step 2: Run local tests to ensure nothing broke**

```bash
make test-unit
```

Expected: All tests pass

- [ ] **Step 3: Verify Docker build works**

```bash
make docker-build
```

Expected: Build succeeds

- [ ] **Step 4: Show git log summary**

```bash
git log --oneline -7
```

Expected: 6 new commits for CI/CD implementation

---

## Post-Implementation: User Actions Required

Before the workflows will function, the user must:

1. **Create GitHub repo** `P6rguVyrst/wick-formatter` and push this code
2. **Set up Codecov** at codecov.io and add `CODECOV_TOKEN` secret to repo
3. **Configure PyPI trusted publishing** at pypi.org for this repo (OIDC)
4. **Enable GHCR** for the repository (usually automatic)

To trigger the first release:
```bash
git tag v0.1.0
git push origin v0.1.0
```
