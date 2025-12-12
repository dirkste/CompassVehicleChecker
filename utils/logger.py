"""
Logger utility module.

Provides a centralized logger instance for the application.
"""

import logging

# Create logger instances
# app_log: For technical/operational logs (errors, warnings, debugging)
app_log = logging.getLogger("application")

# audit_log: For data validation checks and results only
audit_log = logging.getLogger("audit")
