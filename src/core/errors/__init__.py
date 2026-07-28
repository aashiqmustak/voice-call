"""
Error handling utilities for VoxSignal.

This module provides centralized error handling infrastructure including:
- ErrorCodes: Registry of all error codes with user-friendly messages
- Error utilities for creating and handling errors consistently

Usage:
	from vox_signal.core.errors import ErrorCodes

	# Access a specific error code
	error = ErrorCodes.AGENT_NOT_FOUND
	print(error.code)           # "AGENT_NOT_FOUND"
	print(error.user_message)   # "The requested agent is not available."
	print(error.status_code)    # 404

	# Look up by string
	error = ErrorCodes.get("AGENT_NOT_FOUND")

"""

from vox_signal.core.errors.codes import ErrorCode, ErrorCodes

__all__ = [
	"ErrorCode",
	"ErrorCodes",
]
