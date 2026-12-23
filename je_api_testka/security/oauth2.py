"""
Fetch an OAuth 2.0 access token from a token endpoint (RFC 6749).

The token is returned, never recorded or logged, and never written to a cassette: while a cassette is only
replayed there is nothing to log in to, so a placeholder token is returned.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional
from urllib.parse import quote_plus, urlsplit

import requests

from je_api_testka.connection.cassette_session import active_cassette
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.logging.loggin_instance import apitestka_logger
from je_api_testka.utils.logging.redaction import REDACTED, describe_error, scrub

CLIENT_CREDENTIALS: str = "client_credentials"
BASIC: str = "basic"
BODY: str = "body"
AUTH_STYLES = (BASIC, BODY)
DEFAULT_TOKEN_TIMEOUT_SECONDS: float = 30
_GRANT_TYPE: str = "grant_type"
_ACCESS_TOKEN: str = "access_token"  # nosec B105 - a field name


def _token_request(client_id: str, client_secret: Optional[str], grant: Mapping[str, str], auth_style: str) -> dict:
    """The form, and for ``basic`` the credentials, of the token request."""
    form: Dict[str, str] = {_GRANT_TYPE: CLIENT_CREDENTIALS, **grant}
    if client_secret is not None and auth_style == BASIC:
        # RFC 6749 section 2.3.1: both are form-encoded before they are joined.
        return {"data": form, "auth": (quote_plus(client_id), quote_plus(client_secret))}
    form["client_id"] = client_id
    if client_secret is not None:
        form["client_secret"] = client_secret
    return {"data": form}


def _refusal(status_code: int, answer: Any) -> APITesterException:
    """What the endpoint said, without the body it said it in."""
    details = [str(answer[key]) for key in ("error", "error_description")
               if isinstance(answer, dict) and answer.get(key)]
    return APITesterException(scrub(f"the token endpoint answered {status_code} without a token"
                                    + (f": {': '.join(details)}" if details else "")))


def fetch_oauth2_token(
    token_url: str,
    client_id: str,
    client_secret: Optional[str] = None,
    grant: Optional[Mapping[str, str]] = None,
    auth_style: str = BASIC,
    timeout: float = DEFAULT_TOKEN_TIMEOUT_SECONDS,
) -> dict:
    """
    Return the token endpoint's answer: ``access_token`` and what else it sent (``expires_in``...).

    :param client_secret: leave it out for a public client, whose ``client_id`` goes in the form.
    :param grant: the form fields of the grant, for example ``{"scope": "read"}``, ``{"grant_type": "password",
                  "username": ..., "password": ...}`` or ``{"grant_type": "refresh_token", "refresh_token": ...}``.
                  Without a ``grant_type`` it is ``client_credentials``.
    :param auth_style: ``basic`` sends the client credentials in the ``Authorization`` header, ``body`` in the form.
    :raises APITesterException: when the endpoint cannot be reached or gives no token.
    """
    if auth_style not in AUTH_STYLES:
        raise APITesterException(f"auth_style must be one of {AUTH_STYLES}, not {auth_style!r}")
    if urlsplit(token_url).scheme not in ("https", "http"):
        raise APITesterException("the token URL must start with https:// or http://")
    cassette = active_cassette()
    if cassette is not None and not cassette.sends:
        return {_ACCESS_TOKEN: REDACTED, "token_type": "Bearer"}  # nosec B105 - the name of a token type
    apitestka_logger.info(f"oauth2 fetch_oauth2_token token_url: {scrub(token_url)} auth_style: {auth_style}")
    try:
        response = requests.post(token_url, headers={"Accept": "application/json"}, timeout=timeout,
                                 allow_redirects=False,  # the credentials are for this address only
                                 **_token_request(client_id, client_secret, grant or {}, auth_style))
    except requests.RequestException as error:
        raise APITesterException(f"the token endpoint cannot be reached: {describe_error(error)}") from error
    try:
        answer = response.json()
    except ValueError:
        answer = None
    if not response.ok or not isinstance(answer, dict) or not answer.get(_ACCESS_TOKEN):
        raise _refusal(response.status_code, answer)
    return answer
