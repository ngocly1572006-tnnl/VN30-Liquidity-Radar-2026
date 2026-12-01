from datetime import datetime, timezone
from unittest.mock import Mock, patch

import pytest
import requests

# Prevent loading the real .env during import.
with patch("dotenv.load_dotenv", return_value=False):
    from src.ssi_api.auth import (
        SSIAuthenticator,
        SSIAuthError,
        TOKEN_URL,
    )


def mock_response(
    token="test-token",
    status=200,
    milliseconds=True,
):
    expiry = (
        datetime.now(timezone.utc).timestamp()
        + 3600
    )

    if milliseconds:
        expiry *= 1000

    response = Mock(status_code=status)

    response.json.return_value = {
        "accessToken": token,
        "expiresAt": expiry,
    }

    return response


@pytest.fixture
def auth_session():
    session = Mock()
    session.post.return_value = mock_response()

    auth = SSIAuthenticator(
        api_key="fake-api-key",
        api_secret="fake-api-secret",
        session=session,
    )

    return auth, session


def test_login_and_token_cache(auth_session):
    auth, session = auth_session

    assert auth.get_access_token() == "test-token"
    assert auth.get_access_token() == "test-token"
    assert session.post.call_count == 1


def test_auth_request_configuration(auth_session):
    auth, session = auth_session

    auth.get_access_token()

    args = session.post.call_args.args
    kwargs = session.post.call_args.kwargs

    assert args[0] == TOKEN_URL
    assert TOKEN_URL == (
        "https://api.ssi.com.vn/api/v3/auth/token"
    )

    assert kwargs["json"] == {
        "apiKey": "fake-api-key",
        "apiSecret": "fake-api-secret",
    }

    assert kwargs["allow_redirects"] is False
    assert kwargs["timeout"] == 15

    assert kwargs["headers"] == {
        "Content-Type": "application/json"
    }


def test_force_refresh(auth_session):
    auth, session = auth_session

    session.post.side_effect = [
        mock_response("token-one"),
        mock_response("token-two"),
    ]

    assert auth.get_access_token() == "token-one"

    assert auth.get_access_token(
        force_refresh=True
    ) == "token-two"

    assert session.post.call_count == 2


def test_refresh_near_expiration(auth_session):
    auth, session = auth_session

    session.post.side_effect = [
        mock_response("token-one"),
        mock_response("token-two"),
    ]

    with patch(
        "src.ssi_api.auth.time.monotonic",
        return_value=1000,
    ):
        assert auth.get_access_token() == "token-one"

    with patch(
        "src.ssi_api.auth.time.monotonic",
        return_value=4550,
    ):
        assert auth.get_access_token() == "token-two"

    assert session.post.call_count == 2


def test_token_invalidation(auth_session):
    auth, session = auth_session

    session.post.side_effect = [
        mock_response("token-one"),
        mock_response("token-two"),
    ]

    assert auth.get_access_token() == "token-one"

    auth.invalidate()

    assert auth.get_access_token() == "token-two"
    assert session.post.call_count == 2


def test_authorization_headers(auth_session):
    auth, session = auth_session

    assert auth.authorization_headers() == {
        "Authorization": "Bearer test-token"
    }


def test_missing_api_key():
    session = Mock()

    auth = SSIAuthenticator(
        api_key="",
        api_secret="fake-secret",
        session=session,
    )

    with pytest.raises(SSIAuthError):
        auth.get_access_token()

    session.post.assert_not_called()


def test_missing_api_secret():
    session = Mock()

    auth = SSIAuthenticator(
        api_key="fake-key",
        api_secret="",
        session=session,
    )

    with pytest.raises(SSIAuthError):
        auth.get_access_token()

    session.post.assert_not_called()


def test_http_401_without_secret_leak(auth_session):
    auth, session = auth_session

    session.post.return_value = Mock(
        status_code=401,
        text="fake-api-key fake-api-secret",
    )

    with pytest.raises(SSIAuthError) as exc:
        auth.get_access_token()

    message = str(exc.value)

    assert "401" in message
    assert "fake-api-key" not in message
    assert "fake-api-secret" not in message


def test_http_500(auth_session):
    auth, session = auth_session

    session.post.return_value = Mock(
        status_code=500
    )

    with pytest.raises(
        SSIAuthError,
        match="HTTP 500",
    ):
        auth.get_access_token()


def test_network_timeout(auth_session):
    auth, session = auth_session

    session.post.side_effect = requests.Timeout(
        "fake-api-secret"
    )

    with pytest.raises(SSIAuthError) as exc:
        auth.get_access_token()

    assert "fake-api-secret" not in str(exc.value)


def test_invalid_json(auth_session):
    auth, session = auth_session

    response = Mock(status_code=200)
    response.json.side_effect = ValueError(
        "Invalid JSON"
    )

    session.post.return_value = response

    with pytest.raises(SSIAuthError):
        auth.get_access_token()


def test_missing_access_token(auth_session):
    auth, session = auth_session

    response = mock_response()

    response.json.return_value.pop(
        "accessToken"
    )

    session.post.return_value = response

    with pytest.raises(SSIAuthError):
        auth.get_access_token()


def test_expired_token(auth_session):
    auth, session = auth_session

    response = mock_response()

    response.json.return_value["expiresAt"] = (
        datetime.now(timezone.utc).timestamp()
        - 120
    )

    session.post.return_value = response

    with pytest.raises(SSIAuthError):
        auth.get_access_token()


def test_expiration_in_seconds(auth_session):
    auth, session = auth_session

    session.post.return_value = mock_response(
        milliseconds=False
    )

    assert auth.get_access_token() == "test-token"
