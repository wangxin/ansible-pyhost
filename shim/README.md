# ansible-host (deprecated)

This package was renamed to **[ansible-pyhost](https://pypi.org/project/ansible-pyhost/)**.

```bash
pip install --upgrade ansible-pyhost
```

```python
# Before
from ansible_host import AnsibleHost, AnsibleHosts, AnsibleLocalhost

# After
from ansible_pyhost import AnsibleHost, AnsibleHosts, AnsibleLocalhost
```

`ansible-host` 0.2.x is a compatibility shim: it depends on `ansible-pyhost` and
re-exports the same public API under the old import name, emitting a
`DeprecationWarning`. It will not be updated beyond the 0.2 series.
