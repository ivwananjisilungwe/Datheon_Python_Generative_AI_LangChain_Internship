"""Document input processing (Task 1 Phase 3).

Supports:
- Direct text input
- TXT files
- PDF files (when pypdf is available)

Handles:
- Safe file handling with path traversal protection
- File-size limits
- Supported extension validation
- Empty-document detection
- Encoding handling
- Whitespace normalization
- Clear handling of scanned PDFs without extractable text
"""

import importlib.util
import re
from pathlib import Path

from datheon.config.settings import Settings, get_settings
from datheon.security.paths import resolve_safe_path

# Check if pypdf is available without importing it
_PYPdf_AVAILABLE = importlib.util.find_spec("pypdf") is not None


class InputProcessor:
    """Processes various input types into normalized text for extraction."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self._pypdf_available = _PYPdf_AVAILABLE

    @property
    def supports_pdf(self) -> bool:
        """Whether PDF processing is available."""
        return _PYPdf_AVAILABLE

    def validate_input(self, text: str) -> tuple[bool, str | None]:
        """Validate input text for extraction.

        Returns:
            Tuple of (is_valid, error_message).
        """
        if not text or not text.strip():
            return False, "Input document is empty or contains only whitespace"

        # Check length (configurable via settings)
        max_chars = 100_000  # Reasonable default
        if len(text) > max_chars:
            return False, f"Input exceeds maximum length of {max_chars} characters"

        return True, None

    def normalize_text(self, text: str) -> str:
        """Normalize text for extraction.

        - Normalize line endings
        - Collapse excessive whitespace
        - Preserve meaningful structure (paragraphs, lists)
        """
        # Normalize line endings
        text = text.replace("\r\n", "\n").replace("\r", "\n")

        # Collapse excessive blank lines (more than 2 consecutive)
        text = re.sub(r"\n{3,}", "\n\n", text)

        # Strip trailing whitespace from lines
        lines = [line.rstrip() for line in text.split("\n")]
        text = "\n".join(lines)

        return text.strip()

    def load_text(self, text: str) -> str:
        """Load and normalize direct text input."""
        is_valid, error = self.validate_input(text)
        if not is_valid:
            raise ValueError(error)
        return self.normalize_text(text)

    def load_txt_file(self, file_path: str) -> str:
        """Load text from a TXT file."""
        resolved_path = resolve_safe_path(file_path, self.settings.PERMITTED_DIRS)

        # Check extension
        if resolved_path.suffix.lower() not in {".txt", ".md"}:
            raise ValueError(f"File must be a text file (.txt, .md), got {resolved_path.suffix}")

        # Check file size
        file_size = resolved_path.stat().st_size
        if file_size > self.settings.MAX_UPLOAD_SIZE:
            raise ValueError(f"File size {file_size} exceeds maximum {self.settings.MAX_UPLOAD_SIZE}")

        # Read with encoding handling
        try:
            text = resolved_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            # Fallback to latin-1 which never fails
            text = resolved_path.read_text(encoding="latin-1")

        return self.load_text(text)

    def load_pdf_file(self, file_path: str) -> str:
        """Extract text from a PDF file.

        Raises:
            RuntimeError: If pypdf is not installed
            ValueError: If PDF has no extractable text
        """
        if not _PYPdf_AVAILABLE:
            raise RuntimeError(
                "PDF processing requires pypdf package. "
                "Install with: pip install pypdf"
            )

        from pypdf import PdfReader  # noqa: PLC0415

        resolved_path = resolve_safe_path(file_path, self.settings.PERMITTED_DIRS)

        if resolved_path.suffix.lower() != ".pdf":
            raise ValueError(f"File must be a PDF, got {resolved_path.suffix}")

        file_size = resolved_path.stat().st_size
        if file_size > self.settings.MAX_UPLOAD_SIZE:
            raise ValueError(f"File size {file_size} exceeds maximum {self.settings.MAX_UPLOAD_SIZE}")

        reader = PdfReader(resolved_path)
        text_parts = []

        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)

        if not text_parts:
            raise ValueError(
                "PDF contains no extractable text. "
                "This may be a scanned document without OCR."
            )

        full_text = "\n\n".join(text_parts)
        return self.load_text(full_text)

    def load_file(self, file_path: str) -> str:
        """Load any supported file type based on extension."""
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix in {".txt", ".md"}:
            return self.load_txt_file(file_path)
        if suffix == ".pdf":
            return self.load_pdf_file(file_path)
        raise ValueError(f"Unsupported file type: {suffix}. Supported: .txt, .md, .pdf")


def create_input_processor(settings: Settings | None = None) -> InputProcessor:
    """Factory function to create an InputProcessor."""
    return InputProcessor(settings)
