"""Expected failures raised by the summarizer."""


class SummarizerError(Exception):
    """Base class for errors the CLI reports without a traceback."""


class MissingApiKeyError(SummarizerError):
    """XAI_API_KEY is unset."""


class EmptyInputError(SummarizerError):
    """The source text is empty after stripping whitespace."""


class SourceError(SummarizerError):
    """A file, URL, or stdin stream could not be read."""


class ApiError(SummarizerError):
    """The xAI API request failed or returned no summary text."""
