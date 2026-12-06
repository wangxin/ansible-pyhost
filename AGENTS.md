# AGENTS.md

Guidance for AI coding agents working in this repository.

Read [README.md](README.md) for the user-facing API and
[CONTRIBUTING.md](CONTRIBUTING.md) for the human contributor workflow. This file
covers the things you cannot infer quickly from either: architecture, invariants
that are easy to break, and how to verify a change.

## What this project is

`ansible-pyhost` lets Python code call Ansible modules as methods on host
objects, with structured `dict` results. It is **not** a reimplementation of
Ansible: it drives Ansible's own executor (`TaskQueueManager`, inventory,
variable manager, connection plugins, modules) in-process. There is no
`ansible-playbook` or `ansible-runner` subprocess.

| Fact | Value |
| --- | --- |
| Distribution | `ansible-pyhost` (PyPI) |
| Import | `ansible_pyhost` |
| Version source | `pyproject.toml` `[project].version` (currently 0.2.1) |
| Python | `>=3.10` |
| Runtime dependency | `ansible-core>=2.16` (no upper bound) |
| Dev dependencies | `pytest>=7`, `ruff>=0.6` |
| Tests | pytest, under `tests/` |
| Lint | ruff (`line-length = 120`, `target-version = "py310"`) |
| Legacy alias | `shim/` publishes `ansible-host` 0.2.x, re-exporting this API |

## Prerequisites: tools the human must provide

Agents must check these before starting and must **not** install system packages
or authenticate accounts on the human's behalf. If a required tool is missing or
unauthenticated, stop and ask the human to prepare it — do not work around it by
skipping tests, committing directly to `main`, or using another account.

| Tool | Needed for | Check and, if missing, prompt the human to |
| --- | --- | --- |
| `git` | every change | `git --version`, and `git config user.name` / `user.email` are set. Install and configure git. |
| `gh` | opening PRs | `gh --version` succeeds **and** `gh auth status` shows a logged-in `github.com` account with push/PR access. Install the GitHub CLI, then run `gh auth login`. |
| `uv` | preferred env and commands | `uv --version`. If absent, the supported fallback is Python 3.10+ with `venv` + `pip` (see Commands); installing `uv` is optional but preferred. |
| Python 3.10+ | running anything | `python3 --version`; install a suitable Python if it is missing or older than 3.10. |
| Docker + Compose | Tier-2 SSH tests only | `docker compose version`; needed only when touching `tests/ssh/` or the SSH transport. |

At the start of a task that will need a PR, explicitly remind the human to make
sure `gh` is installed and authenticated. Re-check with `gh auth status` before
opening the PR; an unauthenticated `gh` fails at the last step, after all the
work is done.

## Contribution workflow: pull requests only

**Never push directly to `main`.** Every change — including a one-line fix or a
docs-only edit — must land through a pull request that a human reviews, approves,
and merges. Direct pushes were used earlier in this project's history; that is
explicitly no longer the practice.

1. Start from an up-to-date `main` and create a topic branch, e.g.
   `git switch -c fix/unreachable-result` (or `docs/...`, `feat/...`).
2. Make the change and run lint plus the test suite locally.
3. Commit and push the **branch**: `git push -u origin <branch>`.
4. Open a PR against `main` (`gh pr create --fill` or the web UI). This requires
   an installed and authenticated `gh` — confirm `gh auth status` first, and ask
   the human to install/authenticate it if that check fails. State what changed,
   why, and the test evidence; note which ansible-core versions you exercised if
   the change touches compatibility.
5. Wait for CI and a human review. Address feedback with additional commits;
   do not rewrite pushed history unless a reviewer asks.
6. A human approves and merges. Agents must not merge their own PR, enable
   auto-merge, force-push `main`, or push release tags.

If you lack permission to push a branch — or `gh` is missing or not
authenticated — leave the changes committed locally and report the branch name,
commit SHA, and the exact missing prerequisite for a human to resolve.

## Commands

`.venv/` is gitignored and is **not** part of a fresh clone. An existing `.venv`
only means a previous agent or session created one; never assume it is present,
writable, or correctly installed. Check it (or create it) before relying on it.

### Setup

```bash
# Preferred: uv (matches CONTRIBUTING.md)
uv venv
uv pip install -e ".[dev]"
```

If `uv` is not installed, create and populate the venv with pip instead
(Python 3.10+ is required):

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e ".[dev]"
```

### Run

```bash
# Fast, offline test tier (the default gate)
uv run pytest -q

# Single test / file
uv run pytest -q tests/test_local_integration.py::test_ping_returns_pong
uv run pytest -q tests/test_execution_edge_cases.py

# Lint (CI runs exactly this)
uv run ruff check src tests shim

# Build artifacts (dist/ is gitignored)
uv build
```

Without `uv`, use the venv created above:

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check src tests shim
```

### Sandboxes with a read-only `$HOME`

`ansible-core` creates `~/.ansible/tmp`, `~/.ansible/cp`, etc. at import/run
time. If `$HOME` is read-only (agent sandbox, restrictive container), redirect
those directories before running tests:

```bash
mkdir -p /tmp/ah-ansible-home
ANSIBLE_HOME=/tmp/ah-ansible-home \
ANSIBLE_REMOTE_TEMP=/tmp/ah-ansible-home \
ANSIBLE_SSH_CONTROL_PATH_DIR=/tmp/ah-ansible-home \
    .venv/bin/python -m pytest -q
```

Without this, tests fail with errors like
`Unable to create local directories '/home/<user>/.ansible/tmp': ... Read-only file system`.
The example assumes the venv created in Setup exists; prefix the same three
variables to `uv run pytest -q` if you use `uv` instead.

## Repository map

| Path | Purpose |
| --- | --- |
| `src/ansible_pyhost/__init__.py` | The entire library. Intentionally one module (see [CONTRIBUTING.md](CONTRIBUTING.md)); do not split it without an explicit request. |
| `tests/test_smoke.py` | Import surface, version/metadata consistency, `__getattr__` dunder guard. |
| `tests/test_local_integration.py` | Tier-1 end-to-end over Ansible's `local` connection: dispatch, batch mode, `no_log`, `forks`, multi-host fanout, container protocol. |
| `tests/test_execution_edge_cases.py` | Error contracts, failure aggregation, unreachable hosts, `build_task`, `gather_facts`, collector logging. |
| `tests/test_host_vars.py` | Variable precedence and template rendering (`host_vars` vs `visible_vars`). |
| `tests/test_logging_and_verbosity.py` | Logger/env-var ladder and `display.verbosity` save/restore. |
| `tests/test_ssh_integration.py` | Tier-2, real SSH transport; `ssh` marker, auto-skips without `AH_SSH_*`. |
| `tests/ssh/` | Dockerized sshd used by the Tier-2 tests and the CI `test-ssh` job. |
| `shim/` | Deprecated `ansible-host` alias distribution (independent `pyproject.toml`). |
| `.github/workflows/ci.yml` | Lint, Python × ansible-core matrix, Tier-2 SSH, informational `devel` job. |
| `.github/workflows/publish.yml` | PyPI Trusted Publishing (tag `v*` or manual dispatch). |
| `dist/`, `shim/dist/`, `.venv/`, `uv.lock` | Ignored/untracked; never commit. |

## Architecture in one pass

`AnsibleHostsBase` is the engine; `AnsibleHosts`, `AnsibleHost`, and
`AnsibleLocalhost` are thin specializations.

1. `AnsibleHostsBase.__init__` builds `DataLoader` → `InventoryManager` →
   matched hosts (`self.ans_inv_hosts`, `hostnames`, `ips`) → `VariableManager`.
   It constructs `HostVars(...)` specifically to force template rendering of
   host variables. Defaults come from `ansible.constants as C` so `ansible.cfg`
   and `ANSIBLE_*` env vars are honored; `options=` overrides them.
2. `run_module()` (or dynamic `host.<module>(...)`) calls `build_task()`, then
   `_run(tasks=[task])` unless batch mode is active.
3. `_run()` deep-copies options, initializes Ansible's process-global CLI
   context, logs the tasks, saves and later restores `display.verbosity`, loads
   a `Play` with the **string** `action` form, constructs a `TaskQueueManager`,
   strips its stdout callbacks, attaches `_JsonResultsCallback`, runs, and
   normalizes the result shape. Cleanup (`tqm.cleanup()`,
   `loader.cleanup_all_tmp_files()`, verbosity restore) is in `finally`.
4. Single-task batches are collapsed from `{host: [result]}` to
   `{host: result}`; single-host objects then return `results[self.hostname]`.
5. `_check_failed_results()` raises `AnsibleModuleFailed` unless the failing
   result has `_task_fields["ignore_errors"]` set.
6. `AnsibleHosts.__getitem__` / `__iter__` call `_make_single_host()`, which
   creates an `AnsibleHost` with `__new__` and shares `loader`, `im`, and `vm`
   instead of re-parsing inventory.

Result shape contract (also in README):

| | single task | batch |
| --- | --- | --- |
| single host | `dict` | `list[dict]` |
| multi host | `{hostname: dict}` | `{hostname: list[dict]}` |

A batch that queues exactly one task collapses to the single-task row (see
architecture point 4): `with host: host.ping()` yields a `dict`, and
`with hosts: hosts.ping()` yields `{hostname: dict}`. Only batches of two or
more tasks return the `list[dict]` column.

Every result carries `hostname`, `reachable`, `failed`, the module's own keys,
and the informational `_task_fields`. Successful results normally also include
`invocation` (`invocation.module_name` is added by the library); unreachable
results do not.

## Invariants and sharp edges

These are the regressions most likely to be introduced by a well-meaning
change. Preserve them unless the task explicitly asks otherwise, and update the
relevant test if behavior genuinely changes.

1. **Sequential use only.** `_run` calls
   `context._init_global_context(ImmutableDict(**_options))`, which mutates
   process-global Ansible state. Do not "fix" thread-safety by adding locks;
   parallelism is Ansible `forks` inside one call or separate processes. The
   constraint is documented in README.
2. **Per-instance extra vars.** `self.vm._extra_vars = dict(self.vm._extra_vars)`
   in `__init__` prevents `VariableManager` from sharing Ansible's memoized
   `load_extra_vars()` dict across instances. Removing it reintroduces a
   cross-instance leak pinned by tests in `tests/test_host_vars.py`.
3. **Restore `display.verbosity`.** `_run` sets it from `C.DEFAULT_VERBOSITY`
   and must restore the previous value in `finally`. The test
   `test_display_verbosity_is_restored_after_run` guards this.
4. **Callback plumbing is deliberate.** The collector is constructed directly,
   not loaded via Ansible's plugin loader. Two non-obvious requirements:
   stdout callbacks must be evicted from `tqm._callback_plugins` (otherwise
   Ansible prints task output), and `_init_callback_methods()` must be called
   manually (otherwise `TQM.send_callback` silently drops every event). Keep
   `CALLBACK_TYPE = "notification"`, not `"stdout"`.
5. **Version branches use `_ansible_version_at_least(major, minor)`.**
   ansible-core 2.19 changed result internals (`result.task` / `result.host` /
   `result.result` and `Task.dump_attrs()`) and the `TaskQueueManager` keyword
   (`stdout_callback_name` vs `stdout_callback`). Never compare version strings
   directly. The supported floor is 2.16; the ceiling is whatever CI tests
   (currently 2.22, plus `devel` for 2.23).
6. **Keep the string `action` task form.** `build_task()` returns
   `{"action": "<module>", "args": {...}}`. The mapping form was deprecated and
   is removed in ansible-core 2.23. Positional `args` are joined into
   `args["_raw_params"]`; `kwargs` are deep-copied.
7. **`module_ignore_errors` uses `is True`.** This legacy kwarg intentionally
   accepts only the literal bool (`1` and other truthy values must not opt in).
   Do not replace the identity check with truthiness or `==`.
8. **`_make_single_host()` bypasses both `__init__`s.** Any new per-instance
   state added to `AnsibleHostsBase.__init__` or `AnsibleHost.__init__` must
   also be initialized there, or objects obtained via `hosts[0]` / iteration
   will be partially constructed.
9. **`__getattr__` turns unknown non-dunder names into module lookups.** A typo
   in an internal attribute name becomes a confusing `UnsupportedAnsibleModule`
   instead of `AttributeError`. Dunders are explicitly rejected so `copy`,
   `pickle`, and debuggers work. Avoid `hasattr()` on host instances; check
   `type(obj)` or known attributes instead.
10. **Failure aggregation dispatches on concrete class.** `_check_failed_results`
    branches on `isinstance(self, (AnsibleHost, AnsibleLocalhost))` vs
    `isinstance(self, AnsibleHosts)`. A new subclass of `AnsibleHostsBase` would
    silently never raise; extend this method if you add one.
11. **Batch mode defers and can mask.** Inside `with host:`, `run_module` /
    dynamic dispatch only queue tasks and return `None`; `options` and
    `gather_facts` are ignored. `__exit__` runs the queue even if the body
    raised, and an empty block raises `NoTasksError`. A one-task batch collapses
    to the single-task shape. `results` clears itself after being read.
12. **Python 3.10 compatibility.** Do not use 3.11+ only syntax or stdlib APIs
    (`typing.Self`, `ExceptionGroup`, `tomllib`, `asyncio.TaskGroup`, ...).
13. **Two independent verbosity systems.** The library logger is
    `logging.getLogger("ansible_pyhost")`, configured by
    `ANSIBLE_PYHOST_VERBOSITY` (default `2`) or per-call `options={"verbosity": N}`
    and only emits when the logger is enabled for `DEBUG`. Ansible's
    `display.verbosity` separately gates the per-result line in
    `_JsonResultsCallback._log_res`. `no_log` redacts the pre-run task log line
    only; Ansible itself is responsible for censoring module results.
14. **Package identity is load-bearing.** Distribution `ansible-pyhost`, import
    `ansible_pyhost`, logger `ansible_pyhost`, env var
    `ANSIBLE_PYHOST_VERBOSITY`. The old `ansible-host` / `ANSIBLE_HOST_VERBOSITY`
    names exist only as 0.2.x deprecations; the shim is not developed past 0.2.
15. **`__version__` comes from installed metadata**, not a hardcoded string.
    `tests/test_smoke.py` asserts it equals `importlib.metadata.version(...)`.
    After editing `[project].version`, reinstall editable
    (`uv pip install -e .`) or that test fails on stale metadata.

## Testing rules

- **Tier-1 must stay offline.** Default tests use Ansible's `local` connection
  and temporary inventories under `tmp_path`; no SSH, Docker, or external hosts.
  If you need a multi-host fixture, write an INI inventory with
  `ansible_connection=local` (see `multi_host_inventory`).
- **Tier-2 is opt-in.** Tests marked `ssh` live in
  `tests/test_ssh_integration.py` and skip unless `AH_SSH_KEY` and a reachable
  target are configured. Run them only when touching the SSH transport:

  ```bash
  ssh-keygen -t ed25519 -N '' -f /tmp/ah_ssh_key
  export AH_SSH_PUBLIC_KEY="$(cat /tmp/ah_ssh_key.pub)"
  docker compose -f tests/ssh/docker-compose.yml up -d --build
  AH_SSH_HOST=127.0.0.1 AH_SSH_PORT=2222 AH_SSH_USER=ansible \
      AH_SSH_KEY=/tmp/ah_ssh_key uv run pytest -m ssh -v
  docker compose -f tests/ssh/docker-compose.yml down -v
  ```

- **Pin contracts, not implementation.** Tests assert public behavior and
  documented error types. It is fine to pin a specific branch or message when
  that *is* the contract (e.g. "`args` must be a list"); avoid asserting
  incidental formatting.
- **Do not mock Ansible internals.** The suite runs the real executor. The
  established exception is `monkeypatch` on constants/env vars (see the
  verbosity tests).
- Tests double as documentation and are linked from README. Keep names
  descriptive (`test_<behavior>_<expectation>`) and each test focused.
- Add a regression test for every bug fix, especially around global state,
  result shapes, and version-specific branches.

## Style and API conventions

- Run `uv run ruff check src tests shim`; CI enforces it. Import order is
  enforced (`I` rules). `E501` is ignored because the formatter handles length.
- Every module starts with `from __future__ import annotations`; use PEP 604
  unions (`str | None`) and built-in generics (`list[str]`, `dict[str, Any]`).
- Public methods get type hints and Google-style docstrings (`Args:`,
  `Returns:`, `Raises:`). Private helpers are `_`-prefixed; the result callback
  `_JsonResultsCallback` is intentionally package-private.
- Exceptions derive from `ansible.errors.AnsibleError` (or an existing
  `ansible_pyhost` subclass). Put actionable remediation in the message.
- No new runtime dependencies beyond `ansible-core` without discussion; the
  value proposition is a thin layer. Dev-only tools go in the `dev` extra.
- Keep `__all__` and README in sync when adding or renaming public names.
- `_task_fields` is underscore-prefixed and informational. Do not promote it to
  a stable API or build user-facing behavior on its internal fields beyond the
  documented `action` / `ignore_errors` use.

## Change recipes

**Adding a public method or class**

1. Implement it in `src/ansible_pyhost/__init__.py`.
2. Export it in `__all__` and document it in README if user-facing.
3. Add tests (Tier-1 unless it requires SSH).
4. Add a `CHANGELOG.md` entry under `## [Unreleased]`.

**Supporting a new ansible-core release**

1. Reproduce with a pinned local install (`uv pip install "ansible-core==X.Y.*"`).
2. Add the version to the CI matrix in `.github/workflows/ci.yml` and adjust the
   Python-version exclusions for that release's requirements.
3. Update the supported range in README, `CHANGELOG.md`, and the `devel` job
   comment when the new version reaches GA.
4. Run the Tier-1 suite against at least the oldest supported (2.16) and the
   newest version before finishing; version branches are the main risk.

**Changing version / releasing**

1. Bump `[project].version` in `pyproject.toml` and add a dated
   `CHANGELOG.md` section. Keep `shim/pyproject.toml` in the same 0.2.x series
   and never bump the shim beyond 0.2.
2. Reinstall editable so `__version__` metadata matches
   (`uv pip install -e .`), then run the version test.
3. Open a release PR (version bump + changelog) and wait for a human to review
   and merge it. After the merge, a maintainer tags `vX.Y.Z` and pushes the tag;
   the publish workflow rejects a tag that does not exactly match
   `pyproject.toml`. Agents must not push tags.
4. Publishing uses PyPI Trusted Publishing/OIDC, not tokens. The GitHub repo
   must remain named `ansible-pyhost` because that name is part of the OIDC
   identity. The shim is published separately, once per series, via
   `workflow_dispatch` with `publish_shim=true`.

## Definition of done

Before reporting a change as complete:

- [ ] `uv run ruff check src tests shim` passes (or
      `.venv/bin/python -m ruff check src tests shim` when using pip).
- [ ] `uv run pytest -q` passes (or `.venv/bin/python -m pytest -q`);
      Tier-2 skips are expected without SSH.
- [ ] New/changed behavior has tests and a `CHANGELOG.md` entry under
      `[Unreleased]`.
- [ ] User-facing changes are reflected in README; compatibility claims still
      match the CI matrix.
- [ ] No new non-dev dependency, no split of the single module, no committed
      build artifacts.
- [ ] If the change touches SSH, `tests/ssh/`, or connection options, the
      `-m ssh` suite was run against the Docker target.
- [ ] The work is on a topic branch, pushed, and a PR against `main` is open with
      CI green (docs-only PRs may legitimately show no checks). Ask a human to
      review and approve; do not merge it yourself.
- [ ] `gh auth status` succeeded before opening the PR, or the missing/
      unauthenticated `gh` was reported to the human with the branch and SHA.

## Things that will confuse you

- CI is path-filtered to `src/`, `tests/`, `pyproject.toml`, and the workflow
  file. A docs-only change (README/CHANGELOG/AGENTS) gets no CI run; that is
  expected, not a broken trigger. Such a PR still requires human review and
  approval before merge.
- A `.venv/` may exist in a working copy because an earlier agent created it.
  It is gitignored, absent from fresh clones, and must never be assumed present.
- `uv.lock` exists on disk but is gitignored and untracked. Do not treat it as
  the source of truth or commit it.
- `tests/test_smoke.py` constructs a host with `__new__` rather than parsing an
  inventory. That is intentional: the test targets `__getattr__`, not the
  constructor.
- The unreachable-host test connects to `127.0.0.1:1` and expects an
  unreachable result. Network restrictions or a read-only `$HOME` can change
  the failure mode; fix the environment first (see the sandbox note above)
  before treating it as a library regression.
