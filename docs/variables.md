# Variables

Read inventory, group, and extra variables without running a module.

```python
from ansible_pyhost import AnsibleHost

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

`AnsibleHosts`, `AnsibleHost`, and `AnsibleLocalhost` all expose the same
concepts:

- `AnsibleHosts` uses host-keyed methods:
  `hosts.get_host_var("sw-01", "ansible_user")` and
  `hosts.get_visible_var("sw-01", "some_var")`.
- `AnsibleHost` and `AnsibleLocalhost` use the single-host forms shown above.
- Extra vars may also be supplied at construction time via `hostvars={...}`,
  which is equivalent to setting extra vars before the first task.
- Invalid hostnames raise `KeyError` and list the matched hosts in the error
  message.

## Precedence and rendering

`host_vars` / `get_host_var()` expose only variables defined directly for the
host and return them raw. `visible_vars` / `get_visible_var()` return the
fully-resolved view Ansible computes for the host, including inventory, group,
and extra variables, with Jinja2 templates rendered. Runtime overrides added
through `update_extra_vars()` have the highest precedence.
