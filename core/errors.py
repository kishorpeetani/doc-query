"""Safe errors that can be displayed without leaking raw provider responses."""


class AppError(RuntimeError):
    pass


def remote_error(operation: str, exc: Exception) -> AppError:
    status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    if not isinstance(status, (int, str)) or not str(status).isdigit():
        status = None
    hint = {
        "400": "Check the request, model and database schema.",
        "401": "Check the relevant API key.",
        "403": "Check database permissions or model access.",
        "404": "Check the model ID or database function.",
        "429": "Provider rate limit reached; wait before retrying.",
        "503": "Service unavailable; retry later.",
    }.get(str(status), "Check credentials, connection and service availability.")
    suffix = f" (status {status})" if status is not None else ""
    return AppError(f"{operation} failed{suffix}. {hint}")
