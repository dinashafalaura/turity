"""Map Homepage keyboard input to controller actions."""

from typing import Optional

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


def get_shortcut_action(key: str, state: str) -> Optional[str]:
    """Return a Homepage action for a normalized key, or None if inactive."""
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
    """Map a caught KeyboardInterrupt to a scan-cancel or app-exit action."""
    if state not in _VALID_STATES:
        raise ValueError(f"Unsupported Homepage state: {state}")
    if state == STATE_SCANNING:
        return ACTION_CANCEL_SCAN
    return ACTION_EXIT_APPLICATION
