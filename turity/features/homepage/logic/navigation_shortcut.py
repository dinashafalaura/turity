"""Map Homepage keyboard input to controller actions."""

from __future__ import annotations

from turity.shared.ui import keys

STATE_INPUT = "input"
STATE_READY = "ready"
STATE_SCANNING = "scanning"

ACTION_START_SCAN = "start_scan"
ACTION_OPEN_HISTORY = "open_history"
ACTION_OPEN_SETTINGS = "open_settings"
ACTION_CANCEL_SCAN = "cancel_scan"
ACTION_EXIT_APPLICATION = "exit_application"

_VALID_STATES = (STATE_INPUT, STATE_READY, STATE_SCANNING)


def get_shortcut_action(key: str, state: str) -> str | None:
    """Return a Homepage action for a normalized key, or ``None`` if inactive.

    Only ``STATE_READY`` maps shortcut keys to actions; other states return
    ``None``.

    Args:
        key: Normalized key constant or character from ``keys.read_key()``.
        state: Current Homepage controller state.

    Returns:
        Action constant string, or ``None`` when inactive or unbound.
    """
    if state not in _VALID_STATES:
        raise ValueError(f"Unsupported Homepage state: {state}")
    if state != STATE_READY:
        return None

    if key == keys.ENTER:
        return ACTION_START_SCAN
    if key == "h":
        return ACTION_OPEN_HISTORY
    if key == "?":
        return ACTION_OPEN_SETTINGS
    return None


def get_interrupt_action(state: str) -> str:
    """Map a caught ``KeyboardInterrupt`` to a scan-cancel or app-exit action.

    Args:
        state: Current Homepage controller state.

    Returns:
        ``ACTION_CANCEL_SCAN`` when ``state == STATE_SCANNING``, otherwise
        ``ACTION_EXIT_APPLICATION``.
    """
    if state not in _VALID_STATES:
        raise ValueError(f"Unsupported Homepage state: {state}")
    if state == STATE_SCANNING:
        return ACTION_CANCEL_SCAN
    return ACTION_EXIT_APPLICATION
