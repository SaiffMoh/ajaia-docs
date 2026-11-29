from typing import Any


class AppError(Exception):
    status_code = 400
    code = "BAD_REQUEST"
    message = "Bad request"

    def __init__(self, message: str | None = None, details: dict[str, Any] | None = None):
        self.message = message or self.message
        self.details = details or {}
        super().__init__(self.message)


class Unauthorized(AppError):
    status_code, code, message = 401, "UNAUTHORIZED", "Authentication required"


class InvalidCredentials(AppError):
    status_code, code, message = 401, "INVALID_CREDENTIALS", "Invalid email or password"


class Forbidden(AppError):
    status_code, code, message = 403, "FORBIDDEN", "You do not have permission to do this"


class DocumentNotFound(AppError):
    status_code, code, message = 404, "DOCUMENT_NOT_FOUND", "Document not found"


class UserNotFound(AppError):
    status_code, code, message = 404, "USER_NOT_FOUND", "No user with that email"


class ShareNotFound(AppError):
    status_code, code, message = 404, "SHARE_NOT_FOUND", "Share not found"


class VersionConflict(AppError):
    status_code, code, message = 409, "VERSION_CONFLICT", "The document was changed by someone else"


class ContentTooLarge(AppError):
    status_code, code, message = 413, "CONTENT_TOO_LARGE", "Document content is too large"


class FileTooLarge(AppError):
    status_code, code, message = 413, "FILE_TOO_LARGE", "File is larger than 4 MB"


class UnsupportedFileType(AppError):
    status_code, code, message = 415, "UNSUPPORTED_FILE_TYPE", "Only .txt, .md and .docx files can be imported"


class EmptyFile(AppError):
    status_code, code, message = 422, "EMPTY_FILE", "The file is empty"


class ImportFailed(AppError):
    status_code, code, message = 422, "IMPORT_FAILED", "The file could not be converted"


class CannotShareWithSelf(AppError):
    status_code, code, message = 422, "CANNOT_SHARE_WITH_SELF", "You already own this document"


class AINotConfigured(AppError):
    status_code, code, message = 503, "AI_NOT_CONFIGURED", "AI features are not configured"


class AIUnavailable(AppError):
    status_code, code, message = (
        503,
        "AI_UNAVAILABLE",
        "AI assist is temporarily unavailable (provider limits or credits). Your document is unaffected.",
    )


class AIRateLimited(AppError):
    status_code, code, message = 429, "AI_RATE_LIMITED", "Too many AI requests. Please wait a minute and try again."


class AIInputTooLarge(AppError):
    status_code, code, message = 413, "AI_INPUT_TOO_LARGE", "The text is too long for AI assist"


class VersionNotFound(AppError):
    status_code, code, message = 404, "VERSION_NOT_FOUND", "Version not found"


class ProjectNotFound(AppError):
    status_code, code, message = 404, "PROJECT_NOT_FOUND", "Project not found"


class MemberNotFound(AppError):
    status_code, code, message = 404, "MEMBER_NOT_FOUND", "That user is not a member of this project"


class SignupDisabled(AppError):
    status_code, code, message = 403, "SIGNUP_DISABLED", "Sign-up is not enabled on this server"


class InvalidInviteCode(AppError):
    status_code, code, message = 403, "INVALID_INVITE_CODE", "That invite code is not valid"


class WeakPassword(AppError):
    status_code, code, message = (
        422,
        "WEAK_PASSWORD",
        "Password must be at least 10 characters and contain a letter and a digit",
    )


class EmailTaken(AppError):
    status_code, code, message = 409, "EMAIL_TAKEN", "An account with that email already exists"


class RateLimited(AppError):
    status_code, code, message = 429, "RATE_LIMITED", "Too many attempts. Please wait and try again."
