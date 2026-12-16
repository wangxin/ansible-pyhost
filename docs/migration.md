# Migration from `ansible-host`

Up to 0.1.0 this project was published as `ansible-host`. Since 0.2.0 the
distribution is **`ansible-pyhost`** and the import is **`ansible_pyhost`**.
Class, method, and result shapes did not change.

```bash
pip install --upgrade ansible-pyhost
```

```python
from ansible_pyhost import AnsibleHost, AnsibleHosts, AnsibleLocalhost
```

## Compatibility shims in 0.2.x

- The distribution `ansible-host` 0.2.x is a small shim that depends on
  `ansible-pyhost` and re-exports the same API under the old `ansible_host`
  import name with a `DeprecationWarning`. It will not be updated beyond the
  0.2 series, so migrate imports to `ansible_pyhost`.
- The logger was renamed from `ansible_host` to `ansible_pyhost`.
- The verbosity environment variable is now `ANSIBLE_PYHOST_VERBOSITY`. The old
  `ANSIBLE_HOST_VERBOSITY` still works on 0.2.x with a `DeprecationWarning` and
  will be removed in 0.3.

See [`CHANGELOG.md`](../CHANGELOG.md) for the full release history.
