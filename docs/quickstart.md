# Quickstart

## Install

```bash
pip install ansible-pyhost
```

Requires Python 3.10+ and `ansible-core>=2.16`. Note that `ansible-core` 2.22+
itself requires Python 3.13+. The **control node** (where this library and
Ansible run) must be POSIX: Linux, macOS, or WSL. It is not supported on native
Windows. **Managed nodes** can be anything Ansible supports.

## One localhost, no setup

```python
from ansible_pyhost import AnsibleLocalhost

host = AnsibleLocalhost()
result = host.ping()
assert result["ping"] == "pong"

result = host.command("uname -a")
print(result)
```

The first call runs entirely in-process on the current machine: no inventory,
no SSH, no setup.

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

See [Results and errors](results-and-errors.md) for the full result contract.

## One host from an inventory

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

## Many hosts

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

`AnsibleHosts` behaves like a container, and indexing returns a single-host
object:

```python
print(len(hosts), hosts.hostnames)
first = hosts[0]                    # -> AnsibleHost
by_name = hosts["sw-01"]            # -> AnsibleHost
for h in hosts:
    print(h.hostname)
```

## Any module, as a method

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

## Four ways to run a module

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
[Batch mode and invocation styles](batch-and-invocation.md) for examples and the
sharp edges.

## Next steps

- [Batch mode and invocation styles](batch-and-invocation.md) — deferred batches
  and style gotchas.
- [Results and errors](results-and-errors.md) — result keys, shapes, failures,
  and `ignore_errors`.
- [Variables](variables.md) — `host_vars`, `visible_vars`, and extra vars.
- [Configuration, logging, and concurrency](configuration.md) — options, task
  directives, verbosity, and forks.
