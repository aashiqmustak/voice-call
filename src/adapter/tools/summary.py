from ollama import Client, chat  # pyright: ignore[reportUnknownVariableType]

from vox_signal.adapter.tools.transcript import TranscriptHandler
from vox_signal.core.config.base import settings
from vox_signal.core.utils.logging import logger
from vox_signal.exceptions.base import VoxSignalException

SUMMARY_PROMPT = (
	"You are a call summarization engine. "
	"Summarize the conversation concisely and factually. "
	"Do not invent information. "
	"Do not use emojis, markdown, or any formatting. "
	"Provide only plain text."
)


class Summarizer:
	@staticmethod
	def summarize() -> str | None:
		"""
		Summarize the current transcript using the configured LLM.

		Returns:
			The summary text if successful, None if no transcript or error.

		"""
		transcript_handler = TranscriptHandler()
		transcript = transcript_handler.transcript()

		if not transcript.strip():
			logger.warning("No transcript available for summarization")
			return None

		try:
			model = "glm-4.6:cloud"
			messages = [
				{"role": "system", "content": SUMMARY_PROMPT},
				{"role": "user", "content": transcript},
			]

			if settings.bot.OLLAMA_API_KEY:
				client = Client(
					host=settings.bot.OLLAMA_BASE_URL,
					headers={
						"Authorization": f"Bearer {settings.bot.OLLAMA_API_KEY}",
					},
				)
				response = client.chat(  # pyright: ignore[reportUnknownMemberType]
					model=model,
					messages=messages,
				)
			else:
				response = chat(
					model=model,
					messages=messages,
				)

			if response and response.message and response.message.content:
				summary = response.message.content.strip()
				logger.info("Transcript summarized successfully", summary_length=len(summary))
				return summary
			logger.error("No content in LLM response")
			return None

		except Exception as exception:
			logger.error("Failed to summarize transcript", error=str(exception))
			raise VoxSignalException(f"Summarization failed: {exception}") from exception


# TODO: @janani - integrate with webhook data-vault to upload the call summary
