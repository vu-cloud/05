"""Domain-specific errors for the AI drafting package."""


class AIServiceError(Exception):
    """Base exception for AI drafting errors, compatible with Tech Lead's contract."""

    def __init__(
        self,
        error_code: str = "AI_SERVICE_ERROR",
        message: str = "Lỗi dịch vụ AI.",
        status_code: int = 503,
    ):
        self.error_code = error_code
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class AIConfigurationError(AIServiceError):
    def __init__(
        self,
        message: str = "Lỗi cấu hình kết nối dịch vụ AI.",
        error_code: str = "AI_CONFIG_ERROR",
        status_code: int = 500,
    ):
        super().__init__(error_code=error_code, message=message, status_code=status_code)


class AIProviderError(AIServiceError):
    def __init__(
        self,
        message: str = "Dịch vụ soạn thảo AI tạm thời gián đoạn.",
        error_code: str = "AI_UNAVAILABLE",
        status_code: int = 503,
    ):
        super().__init__(error_code=error_code, message=message, status_code=status_code)


class InvalidTemplateError(AIServiceError):
    def __init__(
        self,
        message: str = "Template không được hỗ trợ.",
        error_code: str = "INVALID_TEMPLATE",
        status_code: int = 400,
    ):
        super().__init__(error_code=error_code, message=message, status_code=status_code)


class InvalidInputError(AIServiceError):
    def __init__(
        self,
        message: str = "Dữ liệu đầu vào không hợp lệ.",
        error_code: str = "INVALID_INPUT",
        status_code: int = 400,
    ):
        super().__init__(error_code=error_code, message=message, status_code=status_code)


class TokenLimitExceededError(InvalidInputError):
    """Raised when input tokens exceed the strict maximum limit (6,000 tokens)."""

    def __init__(
        self,
        message: str = "Dữ liệu ngữ cảnh vượt quá giới hạn token đầu vào.",
        error_code: str = "TOKEN_LIMIT_EXCEEDED",
        status_code: int = 400,
        token_count: int | None = None,
        max_tokens: int | None = None,
    ):
        self.token_count = token_count
        self.max_tokens = max_tokens
        super().__init__(message=message, error_code=error_code, status_code=status_code)


class TokenizerError(AIProviderError):
    """Raised when token calculation fails unexpectedly."""

    def __init__(
        self,
        message: str = "Lỗi xử lý tokenizer.",
        error_code: str = "TOKENIZER_ERROR",
        status_code: int = 500,
    ):
        super().__init__(message=message, error_code=error_code, status_code=status_code)


