from enum import StrEnum


class StatusEnum(StrEnum):
	"""
	API response status enumeration.

	Values:
		SUCCESS: Operation completed successfully
		FAILURE: Operation failed (use for error responses)
		PENDING: Operation is in progress/pending
		ERROR: Legacy alias for FAILURE (deprecated, use FAILURE instead)

	"""

	SUCCESS = "success"
	FAILURE = "failure"
	PENDING = "pending"
