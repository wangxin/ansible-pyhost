# Results and errors

## What a result contains

Every result is a plain `dict`:

| Key | Meaning |
| --- | --- |
| `hostname` | host the result belongs to |
| `reachable` | `False` if Ansible could not connect |
| `failed` | `True` if the task failed on this host |
| `_task_fields` | resolved task attributes (`action`, `become`, `ignore_errors`, ...); `action` is the module name string. Informational; underscore-prefixed and not a stable API |
| `invocation` | module invocation details; `invocation.module_name` is added by the library |
| *module keys* | everything the module returned (`ping`, `stdout`, `changed`, `rc`, ...) |

A trimmed example result (timing keys `start`, `end`, and `delta` vary per run
and are omitted here):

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

## Result shapes

|              | single task             | batch (`with` or `load_module`/`run_loaded_modules`) |
| ------------ | ----------------------- | ---------------------------------------------------- |
| single host  | `dict`                  | `list[dict]`                                         |
| multi host   | `{hostname: dict}`      | `{hostname: list[dict]}`                             |

A batch that queues exactly one task collapses to the single-task row, so
`with host: host.ping()` yields a `dict`, not a `list[dict]`.

## Failures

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

Skipped tasks (for example `task_directives={"when": False}`) are recorded in
the results with `skipped: True` rather than disappearing.

## Group and batch failures

For multiple hosts, failure aggregation raises `AnsibleModuleFailed` if any
non-ignored task failed on any host. Use `ignore_errors` to inspect a failure's
result instead of raising, or `ignore_unreachable` for unreachable hosts.
