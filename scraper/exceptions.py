"""
scraper/exceptions.py
---------------------
Custom exception classes for the StudentPortal scraper.

Provides a clear, typed exception hierarchy so that callers can handle
portal-specific errors distinctly from generic Python exceptions.
"""


class PortalError(Exception):
    """Base class for all StudentPortal scraper errors."""

    def __init__(self, message: str = "An unexpected portal error occurred."):
        super().__init__(message)
        self.message = message

    def __str__(self) -> str:
        return f"[{self.__class__.__name__}] {self.message}"


class LoginError(PortalError):
    """
    Raised when the interactive SSO login flow fails or is aborted.

    Examples:
        - The headed browser timed out waiting for the user to log in.
        - The user closed the browser window before completing authentication.
        - The portal responded with an error page after credential submission.
    """

    def __init__(self, message: str = "Login failed or was aborted by the user."):
        super().__init__(message)


class SessionExpired(PortalError):
    """
    Raised when a stored session is no longer valid and the portal
    redirects the headless browser back to the SSO login page.

    This typically means the PHPSESSID cookie has expired server-side.
    The caller should prompt the user to re-authenticate.
    """

    def __init__(self, message: str = "Portal session has expired. Please re-authenticate."):
        super().__init__(message)


class ParseError(PortalError):
    """
    Raised when a parser cannot extract expected data from a page's HTML.

    This usually indicates that the portal's HTML structure has changed,
    or that the page returned is not the expected data page (e.g., an
    intermediate redirect or an error page from the portal).

    Attributes:
        page_url: The URL that was being parsed when the error occurred.
        raw_hint: Optional snippet of the unexpected HTML for debugging.
    """

    def __init__(
        self,
        message: str = "Failed to parse expected data from the portal HTML.",
        page_url: str = "",
        raw_hint: str = "",
    ):
        super().__init__(message)
        self.page_url = page_url
        self.raw_hint = raw_hint

    def __str__(self) -> str:
        base = super().__str__()
        if self.page_url:
            base += f" | URL: {self.page_url}"
        if self.raw_hint:
            snippet = self.raw_hint[:120].replace("\n", " ")
            base += f" | HTML snippet: {snippet}..."
        return base


class CacheError(PortalError):
    """
    Raised when the cache layer cannot read from or write to disk.

    This can happen due to permission issues, corrupted JSON, or a full disk.
    """

    def __init__(self, message: str = "Cache read/write operation failed.", path: str = ""):
        super().__init__(message)
        self.path = path

    def __str__(self) -> str:
        base = super().__str__()
        if self.path:
            base += f" | Path: {self.path}"
        return base
