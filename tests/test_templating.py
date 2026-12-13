"""Regression tests for caller-supplied templates on ansible-core 2.19+.

ansible-core 2.19 introduced a trusted-template boundary: strings reach
``Play.load()`` untrusted unless explicitly tagged, so Jinja expressions in
module arguments were left unrendered and string conditionals failed with
"Encountered untrusted template or expression". The library now tags the
strings it receives from Python callers via ``build_task()``.

These tests exercise the behavior end to end over the ``local`` connection.
They pass on ansible-core 2.16-2.18 (where strings were always trusted) and
fail on 2.19+ without the fix.
"""

from __future__ import annotations

import pytest

from ansible_pyhost import AnsibleLocalhost


@pytest.fixture
def host():
    return AnsibleLocalhost()


def test_templated_kwarg_is_rendered(host):
    result = host.run_module("ansible.builtin.debug", kwargs={"msg": "{{ 1 + 1 }}"})
    assert str(result.get("msg")) == "2"


def test_templated_raw_params_are_rendered(host):
    result = host.run_module("ansible.builtin.command", args=["echo {{ 1 + 1 }}"])
    assert result.get("stdout", "").strip() == "2"


def test_nested_templated_kwarg_is_rendered(host):
    """Strings nested inside lists/dicts must be tagged too, not just top-level."""
    result = host.run_module(
        "ansible.builtin.command",
        kwargs={"argv": ["echo", "{{ 1 + 1 }}"]},
    )
    assert result.get("stdout", "").strip() == "2"


def test_when_accepts_string_expression(host):
    result = host.run_module(
        "ansible.builtin.ping",
        task_directives={"when": "1 + 1 == 2"},
    )
    assert result.get("ping") == "pong"


def test_failed_when_accepts_string_expression(host):
    result = host.run_module(
        "ansible.builtin.command",
        args=["false"],
        task_directives={"failed_when": "1 == 2"},
    )
    assert result.get("rc") == 1
    assert result.get("failed") is False


def test_changed_when_accepts_string_expression(host):
    result = host.run_module(
        "ansible.builtin.command",
        args=["true"],
        task_directives={"changed_when": "1 == 1"},
    )
    assert result.get("changed") is True
