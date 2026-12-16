# Documentation

- [Quickstart](quickstart.md) — install, localhost, inventory, multi-host, and
  the four ways to run a module.
- [Batch mode and invocation styles](batch-and-invocation.md) — contexts,
  deferred queues, and style-specific gotchas.
- [Results and errors](results-and-errors.md) — result keys, shapes, failure
  handling, and skipped/unreachable tasks.
- [Variables](variables.md) — host variables, visible variables, extra vars, and
  template rendering.
- [Configuration, logging, and concurrency](configuration.md) — options,
  task directives, verbosity, and the sequential-use constraint.
- [Compatibility](compatibility.md) — supported versions and Ansible internals.
- [How it compares](comparison.md) — `ansible-pyhost` versus other tools.
- [Migration from `ansible-host`](migration.md) — renamed package and shim.

## Runnable examples

The test suite doubles as documentation. Useful starting points:

- [`tests/test_local_integration.py`](https://github.com/wangxin/ansible-pyhost/blob/main/tests/test_local_integration.py)
  — ping, command, shell, batch mode, dynamic dispatch, `no_log`, `forks`,
  multi-host fanout, per-host failure aggregation.
- [`tests/test_invocation_styles.py`](https://github.com/wangxin/ansible-pyhost/blob/main/tests/test_invocation_styles.py)
  — all four invocation styles side by side, single- and multi-host result
  shapes, and style-specific gotchas.
- [`tests/test_host_vars.py`](https://github.com/wangxin/ansible-pyhost/blob/main/tests/test_host_vars.py)
  — host/group/extra variables and precedence.
- [`tests/test_execution_edge_cases.py`](https://github.com/wangxin/ansible-pyhost/blob/main/tests/test_execution_edge_cases.py)
  — error contracts, failure aggregation, unreachable hosts, `gather_facts`.

See the repository [`README.md`](../README.md) for the short overview.
