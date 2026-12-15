# ansible-pyhost

[![CI](https://github.com/wangxin/ansible-pyhost/actions/workflows/ci.yml/badge.svg)](https://github.com/wangxin/ansible-pyhost/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/ansible-pyhost.svg)](https://pypi.org/project/ansible-pyhost/)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://github.com/wangxin/ansible-pyhost/blob/main/LICENSE)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

**Ansible hosts become Python objects. Ansible modules become methods. Results come back as plain dicts.**

`ansible-pyhost` runs Ansible modules by calling methods of ordinary Python
objects that represent Ansible hosts — no playbook, no stdout parsing. Create
a host object from your existing inventory, then call `host.ping()` for one host or
`hosts.service(name="ssh", state="started")` for a group, and get structured
dicts back.

> **Status: beta (0.2.1).** Built from a working internal implementation; API is
> stable in shape but may shift in details before 1.0.

## What it looks like

```python
from ansible_pyhost import AnsibleLocalhost

host = AnsibleLocalhost()
result = host.ping()
assert result["ping"] == "pong"

result = host.command("uname -a")
print(result)
```

`print(result)` shows the module's own keys plus the library's host and failure
metadata. A trimmed result looks like this (timing keys `start`, `end`, and
`delta` vary per run and are omitted here):

```python
{
    "hostname": "localhost",
    "reachable": True,
    "failed": False,
    "changed": True,
    "msg": "",
    "rc": 0,
    "stdout": "Linux host 6.8.0-generic #1 SMP ... x86_64 GNU/Linux",
    "stderr": "",
    "cmd": ["uname", "-a"],
    "stdout_lines": ["Linux host 6.8.0-generic #1 SMP ... x86_64 GNU/Linux"],
    "stderr_lines": [],
    "_task_fields": {
        "action": "command",
        "become": None,
        "become_method": "sudo",
        "become_user": None,
        "connection": "ansible.builtin.local",
        "ignore_errors": False,
        "ignore_unreachable": False,
        "register": None,
        "retries": None,
        "timeout": 0,
    },
}
```

That runs in-process on the current machine: no inventory, no SSH, no setup.

## Why this exists

Ansible's executor and module ecosystem are excellent; its Python access paths
are not built for "call one module, look at the result". This library is not a
reimplementation: it drives Ansible's own executor — the same modules,
connection plugins, task directives, inventory and variable resolution a
playbook would use — so you keep Ansible's capabilities and add Python's:
functions, loops, `try`/`except`, and type hints.

- **You already have an inventory.** Use it as-is; you do not need a playbook
  for a one-off check.
- **You want the result, not the log.** Every task returns a dict with the
  module's own keys plus host/failure metadata.
- **You want Ansible's modules, not another plugin ecosystem.** Nornir-style
  tools run their own task plugins; here `host.<module_name>(...)` is the real
  module, with Ansible's connection plugins, `become`, `no_log`, `when`, etc.

| | `pytest-ansible` | `ansible-runner` | Nornir | `ansible-pyhost` |
| --- | --- | --- | --- | --- |
| Best for | driving Ansible from a pytest suite | job-style runs (AWX-style) | Python automation with Nornir's plugin ecosystem | calling Ansible modules from ordinary Python |
| API style | pytest fixtures | Python API over a subprocess + event stream | host objects + task functions | host objects; module = method |
| Runs real Ansible modules | yes | yes | no (its own plugins) | yes |
| Results | strings / runner JSON | event stream | whatever the plugin returns | plain dicts per host and task |

"in-process" means your code drives Ansible's executor directly — there is no
`ansible-playbook`/`ansible-runner` subprocess around it. Ansible still forks its
usual worker processes per task batch.

**When not to use this:** multi-play orchestration with roles, handlers, and
templates → use `ansible-playbook`. Long-running or asynchronous job management
→ use AWX or `ansible-runner`. A promise that Ansible's Python internals will
never change → see [Compatibility](#compatibility).

## Install

```bash
pip install ansible-pyhost
```

Requires Python 3.10+ and `ansible-core>=2.16`. Note that ansible-core 2.22+
itself requires Python 3.13+. The **control node** (where this library and
Ansible run) must be POSIX: Linux, macOS, or WSL. It is not supported on native
Windows. **Managed nodes** can be anything Ansible supports.

## Quickstart

### Four ways to run a module

Every style drives the same executor and returns the same result shape. Pick one
by how you want to express the call:

| Style | Example | Returns | Use when |
| --- | --- | --- | --- |
| Method call | `host.ping()` | `dict` (single host) / `{host: dict}` (group) | Default. The module name is a valid attribute. |
| Explicit | `host.run_module("ansible.builtin.ping")` | same as method call | You need the FQCN, the name collides with an attribute, or you prefer an explicit `args=[...]` list. |
| Context manager | `with host: host.shell(...)` | `list[dict]` / `{host: list[dict]}` | Tasks are known in one lexical block and should run together. |
| Explicit queue | `host.load_module(...)` then `host.run_loaded_modules()` | same as context manager | Tasks are assembled across functions or conditionals. |

The context manager and the explicit queue are the same deferred batch: tasks
are queued, then executed once when the batch is closed. A batch that queues
exactly one task collapses to the single-task shape. See
[Batch several tasks](#batch-several-tasks) for examples and
[Style gotchas](#style-gotchas) for the sharp edges.

### One host from an inventory

Given an inventory file:

```ini
# inventory.ini
[switches]
sw-01 ansible_host=10.0.0.1 ansible_user=admin
```

```python
from ansible_pyhost import AnsibleHost

host = AnsibleHost(inventory="inventory.ini", pattern="sw-01")
result = host.shell("show version")
print(result["stdout"])
```

### Many hosts

```python
from ansible_pyhost import AnsibleHosts

hosts = AnsibleHosts(
    inventory="inventory.ini",
    pattern="switches",
    options={"forks": 10},          # Ansible's parallelism setting
)
results = hosts.ping()
for hostname, r in results.items():
    print(hostname, r["ping"], r["failed"])
```

`AnsibleHosts` behaves like a container, and indexing returns a single-host object:

```python
print(len(hosts), hosts.hostnames)
first = hosts[0]                    # -> AnsibleHost
by_name = hosts["sw-01"]            # -> AnsibleHost
for h in hosts:
    print(h.hostname)
```

### Any module, as a method

Call the module's short name as a method. Positional arguments become the
module's free-form input; keyword arguments are module parameters.

```python
host.ping()
host.copy(src="/etc/hosts", dest="/tmp/hosts.bak")
host.command("rm /tmp/maybe-missing", task_directives={"ignore_errors": True})
host.shell("echo $TOKEN", task_directives={"no_log": True})
```

Common `task_directives`: `ignore_errors`, `no_log`, `when`, `failed_when`,
`changed_when`, `become`.

Use `run_module()` when the shorthand does not fit: fully-qualified collection
names (`community.general.foo`), module names that collide with an existing
attribute (`host.results`, `host.host_vars`), or an explicit argument list.

```python
host.run_module("ansible.builtin.ping")
host.run_module("community.general.ufw", args=["allow", "ssh"])
```

> Dynamic dispatch reserves `task_directives`, `options`, and `gather_facts` as
> its own keyword arguments. A module parameter with one of those names must go
> through `run_module(..., kwargs={...})`.

### Batch several tasks

Both batch styles queue tasks and execute them once, in order, against the
matched hosts. For two or more tasks, a single host returns `list[dict]` and a
group returns `{hostname: list[dict]}`. A batch that queues exactly one task
collapses to the single-task shape instead (`dict` / `{hostname: dict}`).

```python
with host:
    host.shell("uptime")
    host.shell("df -h")
    host.shell("free -m")
results = host.results             # list[dict] for a single host

with hosts:
    hosts.ping()
    hosts.shell("uptime")
results = hosts.results            # {hostname: list[dict]}
```

`with host:` is lexically scoped. To assemble a batch across functions, use the
explicit queue, which returns its results directly instead of via `.results`:

```python
host.load_module("ansible.builtin.command", args=["uptime"])
host.load_module("ansible.builtin.command", args=["df -h"])
results = host.run_loaded_modules()
```

Batch mode is deferred: nothing runs until the block exits or
`run_loaded_modules()` is called.

### What a result contains

Every result is a plain dict:

| Key | Meaning |
| --- | --- |
| `hostname` | host the result belongs to |
| `reachable` | `False` if Ansible could not connect |
| `failed` | `True` if the task failed on this host |
| `_task_fields` | resolved task attributes (`action`, `become`, `ignore_errors`, ...); `action` is the module name string. Informational; underscore-prefixed and not a stable API |
| `invocation` | module invocation details; `invocation.module_name` is added by the library |
| *module keys* | everything the module returned (`ping`, `stdout`, `changed`, `rc`, ...) |

Shapes:

|              | single task             | batch (`with` or `load_module`/`run_loaded_modules`) |
| ------------ | ----------------------- | ---------------------------------------------------- |
| single host  | `dict`                  | `list[dict]`                                         |
| multi host   | `{hostname: dict}`      | `{hostname: list[dict]}`                             |

A batch that queues exactly one task collapses to the single-task row, so
`with host: host.ping()` yields a `dict`, not a `list[dict]`.

### Style gotchas

- **`run_module()` is the escape hatch.** Use it for fully-qualified collection
  names and for module names that collide with attributes such as `results`,
  `host_vars`, `options`, or `extra_vars`.
- **Reserved keyword names.** Dynamic dispatch (`host.<module>(...)`) takes
  `task_directives`, `options`, and `gather_facts` for itself. Pass module
  parameters with those names through `run_module(..., kwargs={...})`.
- **The recorded action preserves the supplied name.** `_task_fields["action"]`
  is `ping` after `host.ping()` and `ansible.builtin.ping` after
  `host.run_module("ansible.builtin.ping")`. Ansible resolves both; the field is
  informational.
- **Batch mode is deferred.** Inside `with ...:` nothing runs until the block
  exits. Per-call `gather_facts` is ignored there; set `options` on the host
  object, or call `run_loaded_modules(options=..., gather_facts=...)`.
- **Batch cleanup is opinionated.** `__exit__` executes queued tasks even if the
  body raised, `host.results` clears itself after being read, and
  `run_loaded_modules()` clears the queue even on failure so tasks are not run
  twice.

### Reading variables without running a module

```python
host = AnsibleHost(inventory="inventory.ini", pattern="sw-01")

# Variables defined directly on the host (raw — Jinja2 templates not rendered):
host.get_host_var("ansible_user")          # -> "admin"
host.host_vars                             # -> dict of host-scoped vars

# Fully-resolved view the host can see (host + group + extra vars), with
# Jinja2 templates rendered:
host.get_visible_var("some_group_var")
host.get_visible_var("missing", "default")
host.visible_vars                          # -> dict of all resolved vars

# Runtime overrides (highest precedence):
host.update_extra_vars({"feature_flag": True})
host.extra_vars
```

`AnsibleHosts` exposes the host-keyed form: `hosts.get_host_var("sw-01", "ansible_user")`
and `hosts.get_visible_var("sw-01", "some_var")`.

### Failures

A failing module raises `AnsibleModuleFailed`:

```python
from ansible_pyhost import AnsibleModuleFailed

try:
    host.command("false")
except AnsibleModuleFailed as e:
    print("module failed:", e)

# Or suppress the raise and inspect the result:
result = host.command("false", task_directives={"ignore_errors": True})
assert result["failed"] is True
```

An unreachable host raises the same exception; set `ignore_unreachable` to
suppress it (the result keeps `reachable=False` and `unreachable=True`).

### More examples

The test suite doubles as documentation:

- [`tests/test_local_integration.py`](tests/test_local_integration.py) — ping,
  command, shell, batch mode, dynamic dispatch, `no_log`, `forks`, multi-host
  fanout, per-host failure aggregation, container protocol.
- [`tests/test_invocation_styles.py`](tests/test_invocation_styles.py) — all
  four invocation styles side by side, single- and multi-host result shapes,
  and the style-specific gotchas.
- [`tests/test_host_vars.py`](tests/test_host_vars.py) — host/group/extra
  variables and precedence.
- [`tests/test_execution_edge_cases.py`](tests/test_execution_edge_cases.py) —
  error contracts, failure aggregation, unreachable hosts, `gather_facts`.

## Concurrency and compatibility

**Concurrency.** Ansible's `ansible.context` is process-global, so a single
`AnsibleHost`/`AnsibleHosts` instance is meant for **sequential** use. Running
instances concurrently in threads races on that global state. For parallelism:

- inside one call, raise Ansible's `forks` option
  (`AnsibleHosts(..., options={"forks": 10})`);
- across calls, use separate **processes** — e.g. `pytest-xdist -n auto`.

**Compatibility.** This library drives Ansible's internal Python API
(`TaskQueueManager`, `InventoryManager`, `VariableManager`, `Play`,
`DataLoader`). Those are not officially stable across `ansible-core` releases,
so occasional updates are expected when `ansible-core` changes them. The
supported range is `ansible-core>=2.16` with no upper bound, and is tested in CI
across Python 3.10–3.13 × `ansible-core` 2.16–2.22, plus an informational job
against `ansible-core` `devel` (2.23). Tasks use the current string `action`
form, which replaced the mapping form removed in `ansible-core` 2.23.

## Development

```bash
uv venv && uv pip install -e ".[dev]"
uv run pytest -q                  # Tier-1: in-process, no SSH
uv run ruff check src tests shim
```

Testing tiers, the Docker-based SSH suite, and the release process are in
[`CONTRIBUTING.md`](CONTRIBUTING.md).

## Renamed from `ansible-host`

Up to 0.1.0 this project was published as `ansible-host`. Since 0.2.0 the
distribution is **`ansible-pyhost`** and the import is **`ansible_pyhost`**.

```bash
pip install --upgrade ansible-pyhost
```

```python
from ansible_pyhost import AnsibleHost, AnsibleHosts, AnsibleLocalhost
```

Existing `import ansible_host` code keeps working on 0.2.x: `ansible-host` 0.2.0
is a small shim that depends on `ansible-pyhost` and re-exports the same API with
a `DeprecationWarning`. It will not be updated beyond the 0.2 series.

## Reference implementation

A real-world use of this pattern lives in
[sonic-mgmt's `tbng` branch](https://github.com/wangxin/sonic-mgmt/blob/tbng/ansible/testbed/base/ansible_hosts.py)
— `ansible-pyhost` is the cleaned-up, packaged version of that code.

This is a community project; it is not affiliated with or endorsed by Red Hat.

## License

Apache License 2.0. See [LICENSE](LICENSE).
