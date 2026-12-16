# Why `ansible-pyhost`?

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

## When not to use this

- Multi-play orchestration with roles, handlers, and templates → use
  `ansible-playbook`.
- Long-running or asynchronous job management → use AWX or `ansible-runner`.
- A promise that Ansible's Python internals will never change → see
  [Compatibility](compatibility.md).

A real-world use of this pattern lives in
[sonic-mgmt's `tbng` branch](https://github.com/wangxin/sonic-mgmt/blob/tbng/ansible/testbed/base/ansible_hosts.py)
— `ansible-pyhost` is the cleaned-up, packaged version of that code.
