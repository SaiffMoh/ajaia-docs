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
    status_code, code, message = 413, "FILE_TOO_LARGE", "File is larger than 5 MB"


class UnsupportedFileType(AppError):
    status_code, code, message = 415, "UNSUPPORTED_FILE_TYPE", "Only .txt, .md and .docx files can be imported"


class EmptyFile(AppError):
    status_code, code, message = 422, "EMPTY_FILE", "The file is empty"


class ImportFailed(AppError):
    status_code, code, message = 422, "IMPORT_FAILED", "The file could not be converted"


class CannotShareWithSelf(AppError):
    status_code, code, message = 422, "CANNOT_SHARE_WITH_SELF", "You already own this document"
