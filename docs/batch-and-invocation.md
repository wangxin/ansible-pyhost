# Batch mode and invocation styles

## Batch several tasks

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

## Style gotchas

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

## Four ways to run a module

| Style | Example | Returns | Use when |
| --- | --- | --- | --- |
| Method call | `host.ping()` | `dict` (single host) / `{host: dict}` (group) | Default. The module name is a valid attribute. |
| Explicit | `host.run_module("ansible.builtin.ping")` | same as method call | You need the FQCN, the name collides with an attribute, or you prefer an explicit `args=[...]` list. |
| Context manager | `with host: host.shell(...)` | `list[dict]` / `{host: list[dict]}` | Tasks are known in one lexical block and should run together. |
| Explicit queue | `host.load_module(...)` then `host.run_loaded_modules()` | same as context manager | Tasks are assembled across functions or conditionals. |

See [Results and errors](results-and-errors.md) for the result shapes and
[Configuration](configuration.md) for options, task directives, and logging.
