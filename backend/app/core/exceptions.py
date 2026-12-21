from __future__ import annotations

from typing import Any, Optional


class AppBaseException(Exception):
    """Base domain exception mapped to structured JSON error responses."""

    def __init__(
        self,
        message: str,
        code: str = "APP_ERROR",
        status_code: int = 400,
        details: Optional[Any] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details


class NotFoundError(AppBaseException):
    def __init__(self, resource: str, identifier: str) -> None:
        super().__init__(
            message=f"{resource} '{identifier}' was not found.",
            code="NOT_FOUND",
            status_code=404,
        )


class ScopeViolationError(AppBaseException):
    def __init__(self, message: str, details: Optional[Any] = None) -> None:
        super().__init__(
            message=message,
            code="SCOPE_VIOLATION",
            status_code=403,
            details=details,
        )


class AuthorizationRequiredError(AppBaseException):
    def __init__(self, message: str = "Explicit target authorization is required.") -> None:
        super().__init__(
            message=message,
            code="AUTHORIZATION_REQUIRED",
            status_code=400,
        )


class PrivacyPolicyError(AppBaseException):
    def __init__(self, message: str) -> None:
        super().__init__(
            message=message,
            code="PRIVACY_POLICY_BLOCKED",
            status_code=403,
        )


class AuthenticationError(AppBaseException):
    def __init__(self, message: str = "Invalid credentials or expired token.") -> None:
        super().__init__(
            message=message,
            code="AUTHENTICATION_ERROR",
            status_code=401,
        )


class PermissionDeniedError(AppBaseException):
    def __init__(self, message: str = "Insufficient permissions for this action.") -> None:
        super().__init__(
            message=message,
            code="PERMISSION_DENIED",
            status_code=403,
        )


class ConflictError(AppBaseException):
    def __init__(self, message: str) -> None:
        super().__init__(
            message=message,
            code="CONFLICT",
            status_code=409,
        )


class RateLimitError(AppBaseException):
    def __init__(
        self,
        message: str = "Too many authentication attempts. Please try again later.",
        retry_after_seconds: int = 300,
    ) -> None:
        super().__init__(
            message=message,
            code="RATE_LIMITED",
            status_code=429,
            details={"retry_after_seconds": retry_after_seconds},
        )
