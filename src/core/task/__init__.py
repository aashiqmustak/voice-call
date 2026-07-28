from abc import ABC
from queue import Queue
from typing import Any, ParamSpec, TypeVar

from pydantic import BaseModel

# Type variables for input and output models that must be Struct instances from msgspec
TInput = TypeVar("TInput", bound=BaseModel)
TOutput = TypeVar("TOutput", bound=BaseModel)

# Generic type variables for use in utility classes
T = TypeVar("T")
P = ParamSpec("P")


class Streamable[T](BaseModel):
	"""
	A wrapper class that indicates if a value should be streamed.

	Attributes:
		value (T): The wrapped value of generic type T.
		streaming (bool): Flag indicating whether the value should be streamed.
			Defaults to False.

	"""

	value: T
	streaming: bool = False


class Fallible[T](BaseModel):
	"""
	A wrapper class that represents a result which might contain an error.
	Used to handle task execution failures gracefully.

	Attributes:
		error (dict[str, str] | None): Error details if an error occurred, None otherwise.
		value (T | None): The result value if execution was successful, None otherwise.

	"""

	error: dict[str, str] | None = None
	value: T | None = None


class Task[TInput: BaseModel, TOutput: BaseModel](ABC):
	"""
	Abstract base class for defining asynchronous tasks with typed inputs and outputs.

	This class provides a framework for creating tasks that can:
	- Execute asynchronously
	- Run in the background using FastAPI's background task system
	- Handle errors gracefully with the Fallible response pattern

	Type Parameters:
		TInput: Type of the input argument, must be a msgspec Struct.
		TOutput: Type of the result must be a msgspec Struct.

	Attributes:
		result (TOutput): Stores the final result of the task execution.
		_queue (Queue[TOutput]): Internal queue for managing task outputs.

	"""

	result: TOutput
	_queue: Queue[TOutput]

	def __init__(self, **kwargs: Any) -> None:
		"""
		Initialize a new Task instance.

		Args:
			**kwargs: Arbitrary keyword arguments that will be set as attributes
						on the task instance.

		"""
		# Initialize the internal queue for managing outputs
		self._queue = Queue()

		# Set all provided kwargs as attributes on the instance
		for key, value in kwargs.items():
			setattr(self, key, value)

	async def run(self, args: TInput) -> TOutput:  # pyright: ignore[reportUnusedParameter]
		"""
		Execute the task with the provided arguments.

		This is an abstract method that subclasses must implement.

		Args:
			args (TInput): The input arguments for the task.

		Returns:
			TOutput: The result of the task execution.

		Raises:
			NotImplementedError: If the subclass does not override this method.
			TaskException: May be raised by implementations to indicate task-specific errors.

		"""
		raise NotImplementedError
