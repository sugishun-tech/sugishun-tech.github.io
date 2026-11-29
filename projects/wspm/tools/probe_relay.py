#!/usr/bin/env python3
"""Read-only Nostr relay probe; never sends EVENT or AUTH.

Python 3.10+; optional dependency for WebSocket inspection:
    python -m pip install 'websockets>=14,<17'
The successful research probe used websockets 16.0. HTTPS metadata inspection
uses the standard library. No post content, event IDs, public keys, or signatures
are printed. Timeouts apply to each network stage; no retries are performed.
"""

import argparse
import asyncio
import datetime
import hashlib
import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request


MAX_BYTES = 262144
MAX_MESSAGES = 5


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def endpoint(value):
    parsed = urllib.parse.urlsplit(value)
    if (
        parsed.scheme != "wss"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise argparse.ArgumentTypeError(
            "Use a wss:// URL without credentials, a query, or a fragment"
        )
    return value


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read_nip11(url, timeout):
    parsed = urllib.parse.urlsplit(url)
    https_url = urllib.parse.urlunsplit(
        ("https", parsed.netloc, parsed.path or "/", "", "")
    )
    result = {"http_status": None, "json_valid": False}
    request = urllib.request.Request(
        https_url,
        headers={
            "Accept": "application/nostr+json",
            "User-Agent": "WSPM-readonly-probe/2.0",
        },
    )
    try:
        opener = urllib.request.build_opener(NoRedirect())
        with opener.open(request, timeout=timeout) as response:
            result["http_status"] = response.status
            data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            result["error_type"] = "ResponseTooLarge"
            return result
        info = json.loads(data)
        if not isinstance(info, dict):
            result["error_type"] = "UnexpectedJSONType"
            return result
        result["json_valid"] = True
        # An allowlist prevents accidental publication of operator contact keys.
        for key in ("software", "version"):
            value = info.get(key)
            if isinstance(value, str):
                result[key] = value[:256]
        nips = info.get("supported_nips")
        if isinstance(nips, list):
            result["supported_nips"] = [
                n for n in nips[:128] if type(n) is int and n >= 0
            ]
        limits = info.get("limitation")
        if isinstance(limits, dict):
            result["limits"] = {
                key: limits[key]
                for key in ("max_limit", "max_message_length", "max_subscriptions")
                if type(limits.get(key)) is int
            }
        result["retention_field_present"] = "retention" in info
        result["terms_of_service_field_present"] = "terms_of_service" in info
    except urllib.error.HTTPError as exc:
        result["http_status"] = exc.code
        result["error_type"] = type(exc).__name__
    except Exception as exc:
        result["error_type"] = type(exc).__name__
    return result


def event_id_matches(event):
    if not isinstance(event, dict):
        return False
    try:
        payload = [
            0,
            event["pubkey"],
            event["created_at"],
            event["kind"],
            event["tags"],
            event["content"],
        ]
        serialized = json.dumps(
            payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        return hashlib.sha256(serialized).hexdigest() == event["id"]
    except (KeyError, TypeError, ValueError, UnicodeError):
        return False


async def read_one_event(url, timeout):
    result = {
        "connected": False,
        "req_sent": False,
        "events_received": 0,
        "eose_received": False,
        "subscription_close_sent": False,
        "event_id_hash_matches": None,
        "schnorr_signature_verified": False,
        "event_publish_sent": False,
        "auth_sent": False,
    }
    try:
        import websockets
    except ImportError:
        result["error_type"] = "OptionalWebsocketsDependencyMissing"
        return result
    subscription = "wspm-readonly"
    result["started_at"] = utc_now()
    try:
        async with websockets.connect(
            url,
            open_timeout=timeout,
            close_timeout=min(timeout, 3),
            ping_interval=None,
            max_size=MAX_BYTES,
            max_queue=2,
        ) as websocket:
            result["connected"] = True
            request = [
                "REQ", subscription,
                {"kinds": [1], "limit": 1, "until": int(time.time())},
            ]
            try:
                await asyncio.wait_for(
                    websocket.send(json.dumps(request, separators=(",", ":"))),
                    timeout=timeout,
                )
                result["req_sent"] = True
                deadline = time.monotonic() + timeout
                for _ in range(MAX_MESSAGES):
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        result["error_type"] = "ReadDeadlineExceeded"
                        break
                    raw = await asyncio.wait_for(websocket.recv(), remaining)
                    message = json.loads(raw)
                    if not isinstance(message, list) or not message:
                        result["error_type"] = "UnexpectedMessage"
                        break
                    kind = message[0]
                    if kind in ("EVENT", "EOSE", "CLOSED"):
                        if len(message) < 2 or message[1] != subscription:
                            result["error_type"] = "SubscriptionMismatch"
                            break
                    if kind == "EVENT":
                        result["events_received"] += 1
                        if result["events_received"] > 1 or len(message) < 3:
                            result["error_type"] = "UnexpectedEventCountOrShape"
                            break
                        result["event_id_hash_matches"] = event_id_matches(message[2])
                    elif kind == "EOSE":
                        result["eose_received"] = True
                        break
                    elif kind in ("AUTH", "CLOSED"):
                        result["server_auth_or_closed"] = kind
                        break
                else:
                    result["error_type"] = "MessageLimitReached"
            finally:
                if result["req_sent"]:
                    try:
                        await asyncio.wait_for(
                            websocket.send(json.dumps(["CLOSE", subscription])),
                            timeout=min(timeout, 3),
                        )
                        result["subscription_close_sent"] = True
                    except Exception as exc:
                        result["close_error_type"] = type(exc).__name__
    except Exception as exc:
        # Do not echo server-provided error text or message bodies.
        result["error_type"] = type(exc).__name__
        response = getattr(exc, "response", None)
        if response is not None:
            result["handshake_http_status"] = getattr(response, "status_code", None)
    result["finished_at"] = utc_now()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", type=endpoint, help="Public relay wss:// URL")
    parser.add_argument(
        "--timeout", type=float, default=15,
        help="Timeout in seconds per network stage, between 0 and 30 (default: 15)",
    )
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or not 0 < args.timeout <= 30:
        parser.error("--timeout must be finite and greater than 0, at most 30")
    result = {"endpoint": args.url, "started_at": utc_now(), "read_only": True}
    result["nip11"] = read_nip11(args.url, args.timeout)
    result["websocket"] = asyncio.run(read_one_event(args.url, args.timeout))
    result["finished_at"] = utc_now()
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
