import logging
import sys

import structlog
from structlog.contextvars import bind_contextvars, merge_contextvars, unbind_contextvars
from structlog.processors import (
	CallsiteParameter,
	CallsiteParameterAdder,
	StackInfoRenderer,
	TimeStamper,
	UnicodeDecoder,
	dict_tracebacks,
	format_exc_info,
)
from structlog.stdlib import (
	BoundLogger,
	PositionalArgumentsFormatter,
	ProcessorFormatter,
	add_log_level,
	add_logger_name,
)
from structlog.typing import EventDict, WrappedLogger

from vox_signal.core.config import settings


def _add_trace_id(
	_logger: WrappedLogger,
	_method_name: str,
	event_dict: EventDict,
) -> EventDict:
	"""
	Structlog processor that adds trace ID to log entries.

	This processor retrieves the trace ID from contextvars and adds it
	to every log entry, enabling request correlation across all logs.
	"""
	# Import here to avoid circular imports
	from vox_signal.core.middlewares.trace import get_trace_id  # noqa: PLC0415

	trace_id = get_trace_id()
	if trace_id:
		event_dict["trace_id"] = trace_id

	return event_dict


class LoggingConfig:
	"""
	Logging configuration manager.

	Configures structlog with:
	- Timestamp in UTC
	- Log level
	- Logger name
	- Callsite information (module, function, line)
	- Stack traces
	- Trace ID injection
	- Console rendering with colors (development)
	"""

	@staticmethod
	def configure_logging() -> None:
		"""Configure structlog and Python logging. Call once at startup."""
		timestamper = TimeStamper(fmt="%Y-%m-%d %H:%M:%S", utc=True)

		# Common processors for all log entries
		# Type annotation omitted to allow structlog's duck-typed processors
		common_processors = [
			merge_contextvars,
			add_logger_name,
			add_log_level,
			PositionalArgumentsFormatter(),
			timestamper,
			_add_trace_id,  # Add trace ID to all logs
			CallsiteParameterAdder(
				parameters=[
					CallsiteParameter.MODULE,
					CallsiteParameter.FUNC_NAME,
					CallsiteParameter.LINENO,
				],
			),
			StackInfoRenderer(),
			format_exc_info,
			UnicodeDecoder(),
			dict_tracebacks,
		]

		# Console formatter for human-readable output
		console_formatter = ProcessorFormatter(
			foreign_pre_chain=common_processors,  # type: ignore[arg-type]
			processor=structlog.dev.ConsoleRenderer(colors=True),
		)

		# Configure root logger
		handler = logging.StreamHandler(sys.stdout)
		handler.setFormatter(console_formatter)

		root = logging.getLogger()
		root.handlers.clear()
		root.addHandler(handler)
		root.setLevel(settings.log.LEVEL)

		# Configure structlog
		structlog.configure(
			processors=[
				structlog.stdlib.filter_by_level,
				*common_processors,  # type: ignore[list-item]
				ProcessorFormatter.wrap_for_formatter,
			],
			context_class=dict,
			logger_factory=structlog.stdlib.LoggerFactory(),
			wrapper_class=BoundLogger,
			cache_logger_on_first_use=True,
		)


def bind_log_context(**kwargs: object) -> None:
	"""
	Bind additional context to all subsequent log entries in the current context.

	Useful for adding request-specific information that should appear in all logs.

	Args:
		**kwargs: Key-value pairs to add to log context

	Example:
		bind_log_context(user_id="user:123", call_sid="CA456")
		logger.info("Processing")  # Will include user_id and call_sid

	"""
	bind_contextvars(**kwargs)


def unbind_log_context(*keys: str) -> None:
	"""
	Remove keys from the log context.

	Args:
		*keys: Keys to remove from context

	Example:
		unbind_log_context("user_id", "call_sid")

	"""
	unbind_contextvars(*keys)


# Pre-configured loggers
logger: BoundLogger = structlog.get_logger().bind()
stage_logger: BoundLogger = structlog.get_logger().bind(stage="STAGE")
end_stage_logger: BoundLogger = structlog.get_logger().bind(stage="END STAGE")
