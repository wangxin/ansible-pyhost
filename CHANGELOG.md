# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.3] — 2026-12-16

### Changed
- `pyproject.toml`'s package description now matches the README tagline, so the
  PyPI summary and the project page agree. Metadata only; no code change.

## [0.2.2] — 2026-12-16

### Added
- `tests/test_invocation_styles.py`, pinning all four ways to run a module
  (method call, `run_module`, `with` block, `load_module` +
  `run_loaded_modules`), including multi-host result shapes and the
  style-specific gotchas.

### Changed
- README now documents the four invocation styles in one place, explains that
  the context manager and explicit queue are equivalent deferred batches, and
  lists the style gotchas (reserved keyword names, attribute shadowing,
  deferred execution, and batch cleanup). No behavior change.
- Reorganized README into a concise PyPI landing page (one-sentence pitch,
  install, quickstart, feature bullets, docs links) and moved detailed usage
  into `docs/` with absolute links so they work on PyPI. No behavior change.

### Fixed
- Skipped tasks (`when: false`, an empty `loop`, ...) are now recorded by the
  result collector. Previously a skipped task on a single host raised
  `KeyError('<hostname>')`, and skipped hosts or tasks silently disappeared
  from group and batch results.
- Restore Jinja rendering of module arguments and evaluation of string
  conditionals (`when`, `failed_when`, `changed_when`) on `ansible-core` 2.19+.
- A non-numeric `ANSIBLE_PYHOST_VERBOSITY` (or legacy `ANSIBLE_HOST_VERBOSITY`)
  now raises a `ValueError` naming the variable instead of an
  `UnboundLocalError` from `_run`'s `finally` block.
- Ansible no longer prints `host | SUCCESS => {...}` to stdout on ansible-core
  2.16-2.18. Those versions keep the stdout callback in
  `TaskQueueManager._stdout_callback`, so it is now replaced with a no-op
  callback instead of relying on `_callback_plugins` eviction alone.
- Module output can no longer overwrite the library-owned `hostname`, `reachable`, and `failed` result keys.
- `task_directives={"ignore_unreachable": True}` now suppresses
  `AnsibleModuleFailed` for unreachable hosts, matching Ansible's own failure
  semantics (issue #16).

## [0.2.1] — 2026-12-05

Compatibility release for newer ansible-core; no public API changes.

### Added
- Support for `ansible-core` 2.22 and 2.23 (2.23 via an informational CI job
  against `devel`).
- CI coverage for Python 3.13 × `ansible-core` 2.22, and an SSH job on
  Python 3.13.
- A sample result dict in the README's first example.

### Changed
- Dependency range is now `ansible-core>=2.16` with no upper bound.
- `build_task()` returns the string-`action` form
  (`{"action": "<module>", "args": {...}}`) instead of the deprecated mapping
  form, which ansible-core removes in 2.23.
- README tagline and install/compatibility notes updated.

### Fixed
- `invocation.module_name` is now the module name string on ansible-core 2.19+,
  where it previously could be a `Task` object.

### Supported
- Python 3.10, 3.11, 3.12, 3.13
- ansible-core 2.16+ (tested through 2.22, plus `devel` for 2.23)
- POSIX systems (Linux, macOS, WSL); not supported on native Windows.

## [0.2.0] — 2026-12-05

Renamed release. No behavior changes beyond the names listed below.

### Changed
- **Renamed the package:** distribution `ansible-host` → `ansible-pyhost`, import
  `ansible_host` → `ansible_pyhost`. Class, method, and result shapes are
  unchanged.
- Logger renamed from `ansible_host` to `ansible_pyhost`; the verbosity
  environment variable is now `ANSIBLE_PYHOST_VERBOSITY`.
- Internal result callback name is now `ansible_pyhost._json_results`.

### Deprecated
- `ANSIBLE_HOST_VERBOSITY` still works on 0.2.x (with a `DeprecationWarning`)
  and will be removed in 0.3.
- `ansible-host` is now a shim: it depends on `ansible-pyhost` and re-exports
  the old import name. It will not be updated beyond the 0.2 series.

### Fixed
- README rewritten for accuracy: documents the result contract (`hostname`,
  `reachable`, `failed`, `_task_fields`), how `forks` is actually configured,
  and the control-node vs managed-node support split.

### Added
- `CONTRIBUTING.md` with development setup, testing tiers, and the release
  process.

### Migration
```bash
pip install --upgrade ansible-pyhost
```
```python
from ansible_pyhost import AnsibleHost, AnsibleHosts, AnsibleLocalhost
```
Existing `import ansible_host` code keeps working via the 0.2.x shim.

## [0.1.0] — 2026-06-12

First beta release.

### Fixed
- `extra_vars` no longer leak across instances. Ansible's `load_extra_vars()`
  memoizes its dict and `VariableManager` held it by reference, so
  `update_extra_vars` / the `hostvars=` constructor path mutated process-global
  state visible to every other instance. Each instance now copies its own
  `extra_vars`.
- `build_task` used `== True` for the legacy `module_ignore_errors` kwarg,
  which wrongly accepted truthy non-bools like `1` (since `1 == True`). It now
  uses `is True` so only the literal bool opts in.

### Changed
- `__version__` is now derived from installed package metadata via
  `importlib.metadata` instead of a hardcoded string, so it stays in sync
  with `pyproject.toml` automatically.
- `Operating System` classifier widened from `POSIX :: Linux` to `POSIX`
  to match the documented support range (Linux, macOS, WSL).
- Added `Changelog` URL to `[project.urls]` (linked from PyPI sidebar).

### Added
- Variable-access API documentation and tests: `get_host_var` /
  `get_visible_var`, `host_vars` / `visible_vars`, `extra_vars` /
  `update_extra_vars`, covering host/group/extra precedence and template
  rendering.
- Edge-case test suite: cardinality/inventory errors, multi-task and
  multi-host failure aggregation, unreachable hosts, `NoTasksError`, the
  legacy `module_ignore_errors` kwarg, string-args guidance, and
  `gather_facts`.
- Tier-2 integration tests over a real SSH transport (`ssh` marker) against a
  throwaway containerized sshd in `tests/ssh/`; auto-skips when no target is
  configured. New `test-ssh` CI job runs them.

## [0.1.0a0] — 2026-06-11

Initial alpha release.

### Added
- `AnsibleHost`, `AnsibleHosts`, `AnsibleLocalhost` classes for in-process
  Ansible module execution with structured results.
- Dynamic dispatch: any Ansible module is callable as a method
  (e.g. `host.ping()`, `host.command("uname -a")`).
- Batch execution via context manager (`with host:`) and via explicit
  `load_module` / `run_loaded_modules`.
- Container protocol on `AnsibleHosts` (`len`, `[]` by int or hostname,
  iteration).
- Per-host failure aggregation via `task_directives={"ignore_errors": True}`.
- Verbosity-controlled debug logging via the `ansible_host` logger and the
  `ANSIBLE_HOST_VERBOSITY` environment variable.
- Inline `_JsonResultsCallback` for result collection without a separate
  plugin file.
- Tier-1 integration test suite (30 tests) using Ansible's `local`
  connection — no SSH or Docker required.
- Tier-A logging/verbosity tests guarding `display.verbosity` save/restore
  and the verbosity ladder contract.

### Supported
- Python 3.10, 3.11, 3.12, 3.13
- ansible-core 2.16, 2.17, 2.18, 2.19, 2.20, 2.21
- POSIX systems (Linux, macOS, WSL); not supported on native Windows.

[Unreleased]: https://github.com/wangxin/ansible-pyhost/compare/v0.2.3...HEAD
[0.2.3]: https://github.com/wangxin/ansible-pyhost/compare/v0.2.2...v0.2.3
[0.2.2]: https://github.com/wangxin/ansible-pyhost/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/wangxin/ansible-pyhost/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/wangxin/ansible-pyhost/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/wangxin/ansible-pyhost/compare/v0.1.0a0...v0.1.0
[0.1.0a0]: https://github.com/wangxin/ansible-pyhost/releases/tag/v0.1.0a0
