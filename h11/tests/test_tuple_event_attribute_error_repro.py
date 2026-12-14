"""
Regression test: invalid transitions involving tuple event keys in
ConnectionState._fire_event_triggered_transitions (such as (Request, CLIENT),
(InformationalResponse, _SWITCH_UPGRADE), or (Response, _SWITCH_CONNECT)) must
raise LocalProtocolError / RemoteProtocolError, never AttributeError.
"""
import pytest

import h11


def test_remote_request_after_server_send_failed_raises_remote_protocol_error() -> None:
    server = h11.Connection(h11.SERVER)
    server.send_failed()
    assert server.states == {h11.CLIENT: h11.IDLE, h11.SERVER: h11.ERROR}

    server.receive_data(b"GET / HTTP/1.1\r\nHost: example.com\r\n\r\n")
    with pytest.raises(h11.RemoteProtocolError):
        server.next_event()


def test_client_request_when_server_in_error_raises_local_protocol_error() -> None:
    client = h11.Connection(h11.CLIENT)
    client.receive_data(b"NOT_HTTP\r\n\r\n")
    with pytest.raises(h11.RemoteProtocolError):
        client.next_event()
    assert client.states == {h11.CLIENT: h11.IDLE, h11.SERVER: h11.ERROR}

    with pytest.raises(h11.LocalProtocolError):
        client.send(
            h11.Request(
                method=b"GET",
                target=b"/",
                headers=[(b"host", b"example.com")],
            )
        )


def test_duplicate_101_upgrade_raises_local_protocol_error() -> None:
    server = h11.Connection(h11.SERVER)
    server.receive_data(
        b"GET / HTTP/1.1\r\nHost: example.com\r\nUpgrade: ws\r\nConnection: upgrade\r\n\r\n"
    )
    server.next_event()
    server.next_event()
    server.send(
        h11.InformationalResponse(
            status_code=101,
            headers=[(b"upgrade", b"ws"), (b"connection", b"upgrade")],
        )
    )
    with pytest.raises(h11.LocalProtocolError):
        server.send(
            h11.InformationalResponse(
                status_code=101,
                headers=[(b"upgrade", b"ws"), (b"connection", b"upgrade")],
            )
        )


def test_duplicate_connect_200_raises_local_protocol_error() -> None:
    server = h11.Connection(h11.SERVER)
    server.receive_data(b"CONNECT example.com:443 HTTP/1.1\r\nHost: example.com:443\r\n\r\n")
    server.next_event()
    server.next_event()
    server.send(h11.Response(status_code=200, headers=[]))
    with pytest.raises(h11.LocalProtocolError):
        server.send(h11.Response(status_code=200, headers=[]))
