# Contributing

Thanks for taking a look. This project is a small library around Ansible's
executor; the most useful contributions are bug reports with a reproducer,
compatibility fixes for new `ansible-core` releases, and test coverage for
edge cases.

## Development setup

The recommended workflow uses [`uv`](https://docs.astral.sh/uv/) — it manages the
virtualenv directly, sidestepping the `python3-venv` split on Ubuntu and
installing dependencies an order of magnitude faster than pip.

```bash
# One-time: install uv (https://docs.astral.sh/uv/getting-started/installation/)
curl -LsSf https://astral.sh/uv/install.sh | sh

# In the repo
uv venv                        # creates .venv with the default Python
uv pip install -e ".[dev]"     # editable install + dev extras
uv run pytest                  # run the test suite
uv run ruff check src tests    # lint
```

To target a specific Python or `ansible-core` version (matches the CI matrix):

```bash
uv venv --python 3.12
uv pip install -e ".[dev]"
uv pip install "ansible-core==2.19.*"
uv run pytest
```

`pip` and a manually-managed venv still work — `uv` is just the convenience.

## Testing

The suite has two tiers:

- **Tier-1 (default)** — runs modules in-process over Ansible's `local`
  connection. No SSH or external host required; this is what `uv run pytest` and
  CI's matrix run.
- **Tier-2 (`ssh` marker)** — exercises Ansible's real SSH transport (connection
  options, remote module exec, `become`, multi-host fanout) against a throwaway
  containerized sshd in [`tests/ssh/`](tests/ssh/). These tests **auto-skip**
  unless an SSH target is configured, so the default run stays green without any
  SSH setup.

Run the SSH tier locally (requires Docker):

```bash
# Start a throwaway SSH target with an ephemeral key authorized on it
ssh-keygen -t ed25519 -N '' -f /tmp/ah_ssh_key
export AH_SSH_PUBLIC_KEY="$(cat /tmp/ah_ssh_key.pub)"
docker compose -f tests/ssh/docker-compose.yml up -d --build

# Point the ssh-marked tests at it
AH_SSH_HOST=127.0.0.1 AH_SSH_PORT=2222 AH_SSH_USER=ansible AH_SSH_KEY=/tmp/ah_ssh_key \
    uv run pytest -m ssh

# Tear down
docker compose -f tests/ssh/docker-compose.yml down -v
```

CI runs Tier-1 across the full Python × `ansible-core` matrix, plus a dedicated
`test-ssh` job that builds the container and runs the Tier-2 tests.

## Repository layout

- `src/ansible_pyhost/__init__.py` — the whole library, intentionally a single module.
- `tests/` — Tier-1 tests (pytest, no external hosts).
- `tests/ssh/` — Docker-based SSH target for the Tier-2 tests.
- `docs/` — detailed user documentation linked from the README.
- `shim/` — the deprecated `ansible-host` alias distribution (see below).

## Releasing

Releases use PyPI Trusted Publishing (OIDC); there are no API tokens in the repo.

1. Bump `version` in [`pyproject.toml`](pyproject.toml), keep `shim/pyproject.toml`
   in the same 0.2.x series, and update [`CHANGELOG.md`](CHANGELOG.md).
2. Merge to `main` with CI green. The GitHub repo must be named `ansible-pyhost`,
   because that name is part of the OIDC identity presented to PyPI.
3. Make sure the PyPI project has a (pending) trusted publisher for owner
   `wangxin`, repository `ansible-pyhost`, workflow `publish.yml`, environment
   `pypi` (and `testpypi` for the TestPyPI dry run).
4. Tag and push:

   ```bash
   git tag v0.2.0 && git push origin v0.2.0
   ```

   The `publish` workflow builds the sdist/wheel, checks them with `twine`, and
   publishes to PyPI.
5. Verify the PyPI page and `pip install ansible-pyhost` in a fresh venv.

The deprecated `ansible-host` alias is published separately and only once per
series: dispatch the `publish` workflow with `publish_shim=true` and
`test_pypi=false`. That publishes `shim/` from `shim/dist/`; the old project's
trusted publisher must point at repository `ansible-pyhost` for this to succeed.
