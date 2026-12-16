# Compatibility

## Platform requirements

- Python 3.10+.
- `ansible-core>=2.16` with no upper bound in the dependency metadata.
- The **control node** (where this library and Ansible run) must be POSIX:
  Linux, macOS, or WSL. Native Windows is not supported.
- **Managed nodes** can be anything Ansible supports.

Note that newer `ansible-core` releases may impose newer Python requirements of
their own (for example, `ansible-core` 2.22+ requires Python 3.13+).

## Tested versions

CI tests Python 3.10–3.13 × `ansible-core` 2.16–2.22, plus an informational job
against `ansible-core` `devel` (2.23).

This library drives Ansible's internal Python API (`TaskQueueManager`,
`InventoryManager`, `VariableManager`, `Play`, `DataLoader`). Those are not
officially stable across `ansible-core` releases, so occasional updates are
expected when `ansible-core` changes them. Tasks use the current string
`action` form, which replaced the mapping form removed in `ansible-core` 2.23.
