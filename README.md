# ansible-pyhost

[![CI](https://github.com/wangxin/ansible-pyhost/actions/workflows/ci.yml/badge.svg)](https://github.com/wangxin/ansible-pyhost/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/ansible-pyhost.svg)](https://pypi.org/project/ansible-pyhost/)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://github.com/wangxin/ansible-pyhost/blob/main/LICENSE)

**Run Ansible modules from Python as methods on host objects and get plain dict results.**

`ansible-pyhost` drives Ansible's real executor in-process — the same modules,
inventory, connection plugins, task directives, and variable resolution a
playbook uses — without playbook YAML or stdout parsing.

## Install

```bash
pip install ansible-pyhost
```

Requires Python 3.10+ and `ansible-core>=2.16`. Note that `ansible-core` 2.22+
itself requires Python 3.13+. The **control node** (where this library and
Ansible run) must be POSIX: Linux, macOS, or WSL. It is not supported on native
Windows. **Managed nodes** can be anything Ansible supports.

## Quickstart

### Run a module on localhost

```python
from ansible_pyhost import AnsibleLocalhost

host = AnsibleLocalhost()
result = host.ping()
assert result["ping"] == "pong"
print(result)
```

`print(result)` shows the module's own keys plus the library's metadata. A
trimmed result looks like this:

```python
{
    "hostname": "localhost",
    "reachable": True,
    "failed": False,
    "ping": "pong",
    # ... module output, invocation details, and _task_fields
}
```

That runs in-process on the current machine: no inventory, no SSH, no setup.

### Use your existing inventory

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

Connection and authentication come from your inventory and Ansible
configuration, as usual.

### Run against many hosts at once

```python
from ansible_pyhost import AnsibleHosts

hosts = AnsibleHosts(
    inventory="inventory.ini",
    pattern="switches",
    options={"forks": 10},          # Ansible's parallelism setting
)
results = hosts.ping()
for hostname, result in results.items():
    print(hostname, result["ping"], result["failed"])
```

`AnsibleHosts` behaves like a container: `len(hosts)`, `hosts[0]`,
`hosts["sw-01"]` (returning an `AnsibleHost`), and iteration over hosts all work.

> **Status: beta (0.2.1).** Built from a working internal implementation; the
> API is stable in shape but may shift in details before 1.0.

## What you get

- **Real Ansible modules as Python methods.** `host.ping()`, `host.copy(...)`,
  `host.shell(...)` — plus `run_module()` for fully-qualified collection names
  or names that collide with attributes.
- **Your existing inventory, as-is.** No playbook needed for a one-off check,
  and variables are resolved and rendered the way Ansible does.
- **Structured results.** Every task returns a plain `dict` with the module's
  own keys plus `hostname`, `reachable`, and `failed`. Inspect, loop over, or
  assert on results instead of parsing stdout.
- **Batch tasks.** Queue several tasks with `with host:` or `load_module()` and
  run them together against one host or a whole group.
- **Python control flow.** Use functions, loops, `try`/`except`, and type hints
  around real Ansible modules, connection plugins, `become`, `no_log`, `when`,
  and task directives.
- **No subprocess wrapper.** Your code drives Ansible's executor directly;
  there is no `ansible-playbook` or `ansible-runner` subprocess around it.
  Ansible still forks its usual worker processes per task batch.

## When not to use this

- Multi-play orchestration with roles, handlers, and templates → use
  `ansible-playbook`.
- Long-running or asynchronous job management → use AWX or `ansible-runner`.
- A guarantee that Ansible's Python internals will never change → see
  [Compatibility](https://github.com/wangxin/ansible-pyhost/blob/main/docs/compatibility.md).

## Learn more

Detailed documentation lives in [`docs/`](https://github.com/wangxin/ansible-pyhost/tree/main/docs):

- [Quickstart and invocation styles](https://github.com/wangxin/ansible-pyhost/blob/main/docs/quickstart.md)
- [Batch mode and style gotchas](https://github.com/wangxin/ansible-pyhost/blob/main/docs/batch-and-invocation.md)
- [Results and failure handling](https://github.com/wangxin/ansible-pyhost/blob/main/docs/results-and-errors.md)
- [Variables](https://github.com/wangxin/ansible-pyhost/blob/main/docs/variables.md)
- [Configuration, logging, and concurrency](https://github.com/wangxin/ansible-pyhost/blob/main/docs/configuration.md)
- [Compatibility](https://github.com/wangxin/ansible-pyhost/blob/main/docs/compatibility.md)
- [How it compares with other tools](https://github.com/wangxin/ansible-pyhost/blob/main/docs/comparison.md)
- [Migration from `ansible-host`](https://github.com/wangxin/ansible-pyhost/blob/main/docs/migration.md)

The test suite doubles as runnable examples; see
[`tests/`](https://github.com/wangxin/ansible-pyhost/tree/main/tests). For
development setup, testing tiers, and the release process, see
[`CONTRIBUTING.md`](https://github.com/wangxin/ansible-pyhost/blob/main/CONTRIBUTING.md).

## License

This is a community project; it is not affiliated with or endorsed by Red Hat.
Apache License 2.0. See
[LICENSE](https://github.com/wangxin/ansible-pyhost/blob/main/LICENSE).
