"""Tests for the HeartbeatMonitor wiring (issue #33).

The controller loop pings the heartbeat on every scheduler tick (SCLogger handles the
frequency checks), and ThreadManager calls its before_exit hook after a fatal thread crash
so main.py can send a failure ping before the process exits.
"""
from __future__ import annotations

import threading
from typing import Any
from unittest.mock import MagicMock

import pytest

import controller as controller_module
import main as main_module
import thread_manager as thread_manager_module
from controller import AppController
from thread_manager import ThreadManager


def _config_get(_section: str, _key: str, default: Any = None) -> Any:
    """Stand-in for SCConfigManager.get() that always returns the default.

    Returns:
        The default value passed in.
    """
    return default


@pytest.fixture
def logger() -> MagicMock:
    """A mock SCLogger.

    Returns:
        The mock logger.
    """
    mock_logger = MagicMock()
    mock_logger.get_fatal_error.return_value = False
    return mock_logger


def test_scheduler_tick_pings_heartbeat(monkeypatch: pytest.MonkeyPatch, logger: MagicMock) -> None:
    """Each scheduler tick pings the heartbeat monitor."""
    monkeypatch.setattr(controller_module, "DataManager", MagicMock())
    config = MagicMock()
    config.get.side_effect = _config_get
    config.check_for_config_changes.return_value = None
    app = AppController(config, logger, threading.Event())

    app._run_scheduler_tick()  # noqa: SLF001

    logger.ping_heartbeat.assert_called_once_with()


def test_report_fatal_heartbeat_sends_failure_ping(logger: MagicMock) -> None:
    """report_fatal_heartbeat() sends a failure ping."""
    main_module.report_fatal_heartbeat(logger)

    logger.ping_heartbeat.assert_called_once_with(is_fail=True)


def test_fatal_crash_calls_before_exit(monkeypatch: pytest.MonkeyPatch, logger: MagicMock) -> None:
    """A fatal crash logs the error without exiting, calls before_exit, then exits."""
    calls: list[str] = []
    logger.log_fatal_error.side_effect = lambda *_a, **_k: calls.append("log_fatal_error")
    monkeypatch.setattr(thread_manager_module.time, "sleep", lambda _s: None)
    monkeypatch.setattr(thread_manager_module.os, "_exit", lambda code: calls.append(f"exit:{code}"))

    tm = ThreadManager(logger, before_exit=lambda: calls.append("before_exit"))
    tm._handle_fatal_crash("worker")  # noqa: SLF001

    assert calls == ["log_fatal_error", "before_exit", "exit:1"]
    assert logger.log_fatal_error.call_args.kwargs["exit_app"] is False


def test_fatal_crash_still_exits_if_before_exit_fails(monkeypatch: pytest.MonkeyPatch, logger: MagicMock) -> None:
    """An exception in before_exit is logged and the process still exits."""
    exit_codes: list[int] = []
    monkeypatch.setattr(thread_manager_module.time, "sleep", lambda _s: None)
    monkeypatch.setattr(thread_manager_module.os, "_exit", exit_codes.append)

    def _boom() -> None:
        msg = "network down"
        raise RuntimeError(msg)

    tm = ThreadManager(logger, before_exit=_boom)
    tm._handle_fatal_crash("worker")  # noqa: SLF001

    assert exit_codes == [1]
    assert any("before_exit hook failed" in str(c.args[0]) for c in logger.log_message.call_args_list)
