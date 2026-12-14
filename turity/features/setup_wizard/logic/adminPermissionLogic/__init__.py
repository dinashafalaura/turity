"""Logic untuk fitur adminPermission.

Ekspor fungsi-fungsi pengecekan izin:
    from turity.features.setup_wizard.logic.adminPermissionLogic import (
        check_permissions,
        can_read,
        can_write,
        is_elevated,
    )
"""

from turity.features.setup_wizard.logic.adminPermissionLogic.permissionChecker import (
    PermissionResult,
    can_read,
    can_write,
    check_permissions,
    is_elevated,
)

__all__ = [
    "PermissionResult",
    "can_read",
    "can_write",
    "check_permissions",
    "is_elevated",
]
