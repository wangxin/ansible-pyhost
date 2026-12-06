"""Tier-1 coverage of the four ways to run an Ansible module.

The library exposes the same executor through four entry points:

1. a method call on the host object (``host.ping()``),
2. the explicit ``host.run_module(...)``,
3. a deferred batch via ``with host:``,
4. a deferred batch via ``load_module`` + ``run_loaded_modules``.

The other Tier-1 suites lean on ``run_module`` because it is the canonical
explicit API. This file pins the *equivalence* of the styles and the behaviors
that only the dynamic/context-manager paths exercise (notably the multi-host
``hosts.ping()`` example from the README), so a regression in one entry point
cannot hide behind coverage of another.

Everything runs over Ansible's ``local`` connection: no SSH or Docker.
"""

from __future__ import annotations

import json
import logging

import pytest

from ansible_pyhost import (
    AnsibleHosts,
    AnsibleLocalhost,
    AnsibleModuleFailed,
)

LOGGER_NAME = "ansible_pyhost"
ENV_VAR = "ANSIBLE_PYHOST_VERBOSITY"
LEGACY_ENV_VAR = "ANSIBLE_HOST_VERBOSITY"


@pytest.fixture
def host():
    return AnsibleLocalhost()


def _short_action(result: dict) -> str:
    """Return the module name without its collection prefix."""
    return result["_task_fields"]["action"].rsplit(".", 1)[-1]


@pytest.fixture
def multi_host_inventory(tmp_path):
    """Two inventory aliases, both backed by the local connection plugin."""
    inv = tmp_path / "hosts.ini"
    inv.write_text(
        "[localpool]\n"
        "node1 ansible_connection=local\n"
        "node2 ansible_connection=local\n"
    )
    return str(inv)


@pytest.fixture
def hosts(multi_host_inventory):
    return AnsibleHosts(inventory=multi_host_inventory, pattern="all")


@pytest.fixture(autouse=True)
def _clear_verbosity_env(monkeypatch):
    """Keep the logger contract deterministic regardless of the caller's env."""
    monkeypatch.delenv(ENV_VAR, raising=False)
    monkeypatch.delenv(LEGACY_ENV_VAR, raising=False)


# ---------------------------------------------------------------------------
# Single host: the four styles agree
# ---------------------------------------------------------------------------


def test_direct_call_matches_run_module_for_ping(host):
    direct = host.ping()
    explicit = host.run_module("ansible.builtin.ping")

    assert direct.get("ping") == explicit.get("ping") == "pong"
    assert direct.get("failed") is False
    assert explicit.get("failed") is False
    # Both entry points must produce the same result contract, not just the
    # module's own keys.
    assert set(direct) == set(explicit)
    # _task_fields.action preserves the name as supplied: the dynamic shorthand
    # passes "ping", while run_module passes the FQCN. Ansible resolves both.
    assert direct["_task_fields"]["action"] == "ping"
    assert explicit["_task_fields"]["action"] == "ansible.builtin.ping"


def test_direct_call_matches_run_module_for_command_stdout(host):
    direct = host.command("echo invocation-style")
    explicit = host.run_module("ansible.builtin.command", args=["echo invocation-style"])

    assert direct.get("rc") == explicit.get("rc") == 0
    assert direct["stdout"].strip() == explicit["stdout"].strip() == "invocation-style"
    assert set(direct) == set(explicit)


def test_with_block_matches_run_loaded_modules_for_same_tasks(host):
    with host:
        host.command("echo batch-equivalence")
        host.ping()
    batch_results = host.results

    host.load_module("ansible.builtin.command", args=["echo batch-equivalence"])
    host.load_module("ansible.builtin.ping")
    queue_results = host.run_loaded_modules()

    assert isinstance(batch_results, list)
    assert isinstance(queue_results, list)
    assert len(batch_results) == len(queue_results) == 2
    # The action name is whatever was supplied: dynamic dispatch used the short
    # "command"/"ping", load_module used the FQCN. Normalize before comparing.
    assert [_short_action(r) for r in batch_results] == [_short_action(r) for r in queue_results]
    assert batch_results[0]["stdout"].strip() == queue_results[0]["stdout"].strip()
    assert batch_results[1].get("ping") == queue_results[1].get("ping") == "pong"


# ---------------------------------------------------------------------------
# Multi host: the README's headline examples and batch shapes
# ---------------------------------------------------------------------------


def test_multi_host_direct_group_call_returns_host_keyed_dict(hosts):
    """README headline: ``hosts.ping()`` on a group returns ``{hostname: dict}``."""
    results = hosts.ping()

    assert isinstance(results, dict)
    assert set(results) == {"node1", "node2"}
    for res in results.values():
        assert isinstance(res, dict)
        assert res.get("ping") == "pong"


def test_multi_host_direct_call_matches_run_module(hosts):
    direct = hosts.ping()
    explicit = hosts.run_module("ansible.builtin.ping")

    assert set(direct) == set(explicit) == {"node1", "node2"}
    for hostname in direct:
        assert direct[hostname]["ping"] == explicit[hostname]["ping"] == "pong"


def test_multi_host_with_block_returns_host_keyed_lists(hosts):
    with hosts:
        hosts.ping()
        hosts.command("echo multi-batch")
    results = hosts.results

    assert isinstance(results, dict)
    assert set(results) == {"node1", "node2"}
    for per_host in results.values():
        assert isinstance(per_host, list)
        assert len(per_host) == 2
        assert per_host[0].get("ping") == "pong"
        assert per_host[1]["stdout"].strip() == "multi-batch"


def test_multi_host_run_loaded_modules_returns_host_keyed_lists(hosts):
    hosts.load_module("ansible.builtin.ping")
    hosts.load_module("ansible.builtin.command", args=["echo multi-loaded"])
    results = hosts.run_loaded_modules()

    assert isinstance(results, dict)
    assert set(results) == {"node1", "node2"}
    for per_host in results.values():
        assert isinstance(per_host, list)
        assert len(per_host) == 2
        assert per_host[0].get("ping") == "pong"
        assert per_host[1]["stdout"].strip() == "multi-loaded"


def test_multi_host_with_block_failure_aggregates_per_host(hosts):
    with hosts:
        hosts.ping()
        hosts.command("false", task_directives={"ignore_errors": True})
    results = hosts.results

    assert set(results) == {"node1", "node2"}
    for per_host in results.values():
        assert len(per_host) == 2
        assert per_host[1].get("failed") is True


# ---------------------------------------------------------------------------
# Direct dispatch behavior parity with run_module
# ---------------------------------------------------------------------------


def test_direct_call_failure_raises(host):
    with pytest.raises(AnsibleModuleFailed):
        host.command("false")


def test_direct_call_ignore_errors_does_not_raise(host):
    result = host.command("false", task_directives={"ignore_errors": True})

    assert result.get("failed") is True
    assert result.get("rc") != 0


def test_direct_call_no_log_censors_invocation(host):
    secret = "direct-dispatch-secret-xyz-123"
    result = host.command(f"echo {secret}", task_directives={"no_log": True})

    invocation = result.get("invocation") or {}
    assert secret not in json.dumps(invocation, default=str), (
        "no_log=True must censor invocation args on the dynamic-dispatch path; "
        f"got: {invocation!r}"
    )


def test_direct_call_gather_facts_returns_list_including_ping(host):
    result = host.ping(gather_facts=True)

    assert isinstance(result, list)
    assert any(item.get("ping") == "pong" for item in result)


def test_direct_call_options_verbosity_is_honored(host, caplog):
    """``options=`` is a wrapper kwarg, not a module arg; v=0 silences the logger."""
    with caplog.at_level(logging.DEBUG, logger=LOGGER_NAME):
        host.ping(options={"verbosity": 0})

    records = [r for r in caplog.records if r.name == LOGGER_NAME]
    assert not records, f"options={{'verbosity': 0}} should suppress logs, got: {records!r}"


# ---------------------------------------------------------------------------
# Style-specific contracts (deferred batch + result lifecycle)
# ---------------------------------------------------------------------------


def test_with_block_runs_tasks_when_body_raises(host):
    """``__exit__`` executes the queue even if the block body raised."""
    with pytest.raises(RuntimeError, match="boom"):
        with host:
            host.ping()
            raise RuntimeError("boom")

    results = host.results
    # A one-task batch collapses to the single-task shape.
    assert isinstance(results, dict)
    assert results.get("ping") == "pong"


def test_results_property_clears_after_read(host):
    with host:
        host.ping()

    assert host.results
    assert host.results == {}


def test_batch_mode_ignores_options_and_gather_facts(host, caplog):
    """Inside a ``with`` block tasks are only queued: no setup task, no options."""
    with caplog.at_level(logging.DEBUG, logger=LOGGER_NAME):
        with host:
            queued = host.ping(gather_facts=True, options={"verbosity": 0})

    assert queued is None
    results = host.results
    # One queued task collapses to a dict. If batch mode honored
    # gather_facts=True there would be an implicit setup task and the result
    # would be a list of two.
    assert isinstance(results, dict)
    assert results.get("ping") == "pong"
    # options={"verbosity": 0} was ignored too: the deferred run at __exit__
    # used the default verbosity and logged.
    records = [r for r in caplog.records if r.name == LOGGER_NAME]
    assert records, "batch mode should ignore per-call options"
