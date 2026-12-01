from unittest.mock import Mock, patch

import pytest
import requests

with patch("dotenv.load_dotenv", return_value=False):
    from src.ssi_api.client import (
        SSIReadOnlyClient,
        SSIDataError,
        BASE_URL,
        PATHS,
    )


def mock_response(status=200, payload=None):
    response = Mock(status_code=status)

    response.json.return_value = (
        payload if payload is not None
        else {"data": [{"symbol": "FPT"}]}
    )

    return response


@pytest.fixture
def client_session():
    auth = Mock()

    auth.authorization_headers.return_value = {
        "Authorization": "Bearer fake-test-token"
    }

    session = Mock()
    session.get.return_value = mock_response()

    client = SSIReadOnlyClient(
        auth=auth,
        session=session,
        timeout=15,
    )

    return client, auth, session


def test_securities_by_index(client_session):
    client, auth, session = client_session

    result = client.securities_by_index("VN30")

    assert result["data"][0]["symbol"] == "FPT"

    assert session.get.call_args.args[0] == (
        BASE_URL + PATHS["securities"]
    )

    assert session.get.call_args.kwargs["params"] == {
        "index": "VN30"
    }


def test_securities_by_board(client_session):
    client, auth, session = client_session

    client.securities_by_board("HOSE")

    assert session.get.call_args.kwargs["params"] == {
        "board": "HOSE"
    }


def test_securities_summary(client_session):
    client, auth, session = client_session

    client.securities_summary(
        "FPT",
        "2026-11-19",
        "2026-11-30",
        page_number=2,
        page_size=50,
    )

    assert session.get.call_args.args[0] == (
        BASE_URL + PATHS["summary"]
    )

    assert session.get.call_args.kwargs["params"] == {
        "symbol": "FPT",
        "from": "2026-11-19",
        "to": "2026-11-30",
        "pageNumber": 2,
        "pageSize": 50,
    }


def test_ohlc_parameters(client_session):
    client, auth, session = client_session

    client.ohlc(
        "FPT",
        "2026-11-19",
        "2026-11-30",
        timeframe="5m",
    )

    assert session.get.call_args.args[0] == (
        BASE_URL + PATHS["ohlc"]
    )

    assert session.get.call_args.kwargs["params"] == {
        "symbol": "FPT",
        "from": "2026-11-19",
        "to": "2026-11-30",
        "timeFrame": "5m",
    }


def test_index_list(client_session):
    client, auth, session = client_session

    client.index_list()

    assert session.get.call_args.args[0] == (
        BASE_URL + PATHS["indices"]
    )

    assert session.get.call_args.kwargs["params"] is None


def test_request_headers(client_session):
    client, auth, session = client_session

    client.securities_by_index()

    headers = session.get.call_args.kwargs["headers"]

    assert headers["Authorization"] == (
        "Bearer fake-test-token"
    )

    assert headers["Accept"] == "application/json"


def test_request_security(client_session):
    client, auth, session = client_session

    client.securities_by_index()

    assert BASE_URL == "https://api.ssi.com.vn"

    kwargs = session.get.call_args.kwargs

    assert kwargs["allow_redirects"] is False
    assert kwargs["timeout"] == 15

    session.post.assert_not_called()


@pytest.mark.parametrize(
    "endpoint",
    [
        "place_order",
        "https://example.com",
        "//example.com",
    ],
)
def test_rejects_unsupported_endpoint(
    client_session,
    endpoint,
):
    client, auth, session = client_session

    with pytest.raises(ValueError):
        client._get(endpoint)

    session.get.assert_not_called()


def test_rejects_invalid_timeframe(client_session):
    client, auth, session = client_session

    with pytest.raises(
        ValueError,
        match="Invalid OHLC timeframe",
    ):
        client.ohlc(
            "FPT",
            "2026-11-19",
            "2026-11-30",
            timeframe="99m",
        )

    session.get.assert_not_called()


def test_refresh_after_401(client_session):
    client, auth, session = client_session

    auth.authorization_headers.side_effect = [
        {"Authorization": "Bearer old-token"},
        {"Authorization": "Bearer new-token"},
    ]

    session.get.side_effect = [
        mock_response(401),
        mock_response(200),
    ]

    result = client.securities_by_index()

    assert result["data"][0]["symbol"] == "FPT"
    assert session.get.call_count == 2

    auth.invalidate.assert_called_once()

    first = session.get.call_args_list[0]
    second = session.get.call_args_list[1]

    assert first.kwargs["headers"]["Authorization"] == (
        "Bearer old-token"
    )

    assert second.kwargs["headers"]["Authorization"] == (
        "Bearer new-token"
    )


def test_stops_after_second_401(client_session):
    client, auth, session = client_session

    session.get.side_effect = [
        mock_response(401),
        mock_response(401),
    ]

    with pytest.raises(
        SSIDataError,
        match="HTTP 401",
    ):
        client.securities_by_index()

    assert session.get.call_count == 2

    auth.invalidate.assert_called_once()


@pytest.mark.parametrize(
    "status",
    [403, 404, 429, 500],
)
def test_http_error(client_session, status):
    client, auth, session = client_session

    session.get.return_value = mock_response(status)

    with pytest.raises(
        SSIDataError,
        match=f"HTTP {status}",
    ):
        client.securities_by_index()

    assert session.get.call_count == 1

    auth.invalidate.assert_not_called()


def test_network_timeout(client_session):
    client, auth, session = client_session

    session.get.side_effect = requests.Timeout(
        "Simulated network timeout"
    )

    with pytest.raises(
        SSIDataError,
        match="Cannot connect",
    ):
        client.securities_by_index()


def test_invalid_json(client_session):
    client, auth, session = client_session

    response = mock_response()

    response.json.side_effect = ValueError(
        "Invalid JSON"
    )

    session.get.return_value = response

    with pytest.raises(
        SSIDataError,
        match="invalid JSON",
    ):
        client.securities_by_index()


def test_empty_market_data(client_session):
    client, auth, session = client_session

    session.get.return_value = mock_response(
        payload={"data": []}
    )

    assert client.securities_by_index() == {
        "data": []
    }
