# Configuration, logging, and concurrency

## Options and task directives

Constructor and per-call `options` are passed to Ansible's global context.
Defaults come from `ansible.cfg` and `ANSIBLE_*` environment variables, and
`options=` overrides them:

```python
hosts = AnsibleHosts(
    inventory="inventory.ini",
    pattern="switches",
    options={"forks": 10, "timeout": 30},
)
```

Common entries include `forks`, `connection`, `timeout`, `task_timeout`,
`become`, `become_method`, and `verbosity`.

Per-task directives go in `task_directives`, either on dynamic module calls or
`run_module()` / `load_module()`:

```python
host.shell("echo $TOKEN", task_directives={"no_log": True})
host.command("false", task_directives={"ignore_errors": True})
```

Common directives include `ignore_errors`, `ignore_unreachable`, `no_log`,
`when`, `failed_when`, `changed_when`, and `become`.

Dynamic dispatch (`host.<module>(...)`) reserves `task_directives`, `options`,
and `gather_facts` as its own keyword arguments. A module parameter with one of
those names must go through `run_module(..., kwargs={...})`.

`gather_facts=True` on a single call runs Ansible's implicit setup task as an
extra task, so that call returns a `list[dict]` rather than a single `dict`. In
a `with` block it is ignored; use `run_loaded_modules(gather_facts=True)` or
configure host options instead.

## Logging and verbosity

The library logger is `logging.getLogger("ansible_pyhost")`. Rely on Python's
standard logging configuration to attach handlers; records are emitted only when
the logger is enabled for `DEBUG`.

Verbosity is controlled by:

- `ANSIBLE_PYHOST_VERBOSITY` — integer, default `2`;
- per-call `options={"verbosity": N}`, which overrides the environment variable.

`0` disables library logs; higher values add detail (task action, arguments,
and results as JSON, with indentation at `3` and TaskQueueManager stats at `4`).
The pre-rename `ANSIBLE_HOST_VERBOSITY` variable still works in the 0.2.x series
with a `DeprecationWarning`.

Ansible's own `display.verbosity` (from `ansible.cfg` / `ANSIBLE_VERBOSITY`) is
separate and is restored after each library call.

## Concurrency

Ansible's `ansible.context` is process-global, so a single
`AnsibleHost`/`AnsibleHosts` instance is meant for **sequential** use. Running
instances concurrently in threads races on that global state. For parallelism:

- inside one call, raise Ansible's `forks` option
  (`AnsibleHosts(..., options={"forks": 10})`);
- across calls, use separate **processes** — e.g. `pytest-xdist -n auto`.
