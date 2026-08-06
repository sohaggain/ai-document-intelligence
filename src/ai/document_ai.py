"""Claude-powered structured extraction.

Uses Anthropic's tool-use feature to force the model to return data matching
a strict JSON schema, rather than free-form text. Output is still re-validated
against the Pydantic schema before it is trusted or persisted — the model's
tool call is treated as untrusted input, not as ground truth.
"""

from pathlib import Path

import anthropic
from pydantic import ValidationError
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from src.config import get_settings
from src.schemas import DocumentExtractionSchema
from src.utils.logger import get_logger

settings = get_settings()
logger = get_logger(__name__, settings.log_level)

_PROMPTS_DIR = Path(__file__).resolve().parent.parent.parent / "prompts"


class ExtractionError(Exception):
    """Raised when Claude's output cannot be validated into the target schema."""


def _load_prompt(name: str) -> str:
    return (_PROMPTS_DIR / name).read_text(encoding="utf-8")


def _build_extraction_tool() -> dict:
    """Build the Anthropic tool definition from the Pydantic schema."""
    schema = DocumentExtractionSchema.model_json_schema()
    # Anthropic tool schemas don't need the pydantic-specific "title"/"$defs" noise
    # stripped, but we do need to nest it correctly.
    return {
        "name": "record_extracted_document_data",
        "description": "Record the structured fields extracted from the document text.",
        "input_schema": schema,
    }


class DocumentAIExtractor:
    def __init__(self, api_key: str | None = None):
        self.client = anthropic.Anthropic(api_key=api_key or settings.anthropic_api_key)
        self.model = settings.claude_model
        self.max_tokens = settings.claude_max_tokens
        self.system_prompt = _load_prompt("system_prompt.txt")
        self.extraction_prompt_template = _load_prompt("extraction_prompt.txt")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((anthropic.APIConnectionError, anthropic.RateLimitError)),
        reraise=True,
    )
    def _call_claude(self, document_text: str) -> anthropic.types.Message:
        user_prompt = self.extraction_prompt_template.format(document_text=document_text)
        return self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=self.system_prompt,
            tools=[_build_extraction_tool()],
            tool_choice={"type": "tool", "name": "record_extracted_document_data"},
            messages=[{"role": "user", "content": user_prompt}],
        )

    def extract(self, document_text: str) -> tuple[DocumentExtractionSchema, dict]:
        """Run structured extraction on OCR'd document text.

        Returns:
            (validated_schema, usage_metadata)

        Raises:
            ExtractionError: if Claude's response cannot be validated.
        """
        if not document_text or not document_text.strip():
            raise ExtractionError("Cannot extract from empty document text.")

        response = self._call_claude(document_text)

        tool_use_block = next(
            (b for b in response.content if b.type == "tool_use"), None
        )
        if tool_use_block is None:
            raise ExtractionError("Claude did not return a tool_use block with extracted data.")

        try:
            validated = DocumentExtractionSchema.model_validate(tool_use_block.input)
        except ValidationError as exc:
            logger.error("extraction_validation_failed", extra={"errors": str(exc)})
            raise ExtractionError(f"Extracted data failed schema validation: {exc}") from exc

        usage = {
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
            "model": self.model,
        }
        logger.info("extraction_completed", extra=usage)
        return validated, usage
