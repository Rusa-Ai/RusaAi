#!/usr/bin/env python3
"""Send a signed RUSA-AI A2A callback to the local callback inbox."""
import argparse
import hashlib
import hmac
import ipaddress
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from receiver import validate_callback


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject redirects so callback payloads cannot leave the validated local endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _open_no_redirect(request, timeout):
    opener = urllib.request.build_opener(_NoRedirectHandler())
    return opener.open(request, timeout=timeout)


def _validate_local_endpoint(endpoint):
    if not isinstance(endpoint, str) or not endpoint:
        raise ValueError("endpoint must be a non-empty loopback HTTP base URL")
    parsed = urllib.parse.urlsplit(endpoint)
    if (
        parsed.scheme != "http"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path not in ("", "/")
    ):
        raise ValueError("endpoint must be a plain HTTP loopback base URL without credentials, query, fragment, or path")
    hostname = parsed.hostname.lower()
    is_loopback = hostname == "localhost"
    if not is_loopback:
        try:
            is_loopback = ipaddress.ip_address(hostname).is_loopback
        except ValueError:
            is_loopback = False
    if not is_loopback:
        raise ValueError("endpoint host must be localhost or a loopback IP address")


def send_callback(endpoint, payload, secret, now=None, timeout=10):
    _validate_local_endpoint(endpoint)
    if len(secret) < 32:
        raise ValueError("HMAC secret must contain at least 32 characters")
    validate_callback(payload)
    raw_body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    timestamp = str(int(time.time() if now is None else now))
    signed = timestamp.encode("ascii") + b"." + raw_body
    signature = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
    request = urllib.request.Request(
        endpoint.rstrip("/") + "/v1/callbacks",
        data=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-RUSA-Timestamp": timestamp,
            "X-RUSA-Signature": signature,
            "User-Agent": "rusa-ai-a2a-callback-sender/0.1",
        },
        method="POST",
    )
    try:
        with _open_no_redirect(request, timeout=timeout) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Callback endpoint returned HTTP {error.code}: {detail}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Callback endpoint unavailable: {error.reason}") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", required=True, help="Base URL of the callback inbox")
    parser.add_argument("--input", default="-", help="Callback JSON file; default stdin")
    args = parser.parse_args()
    secret = os.environ.get("RUSA_CALLBACK_HMAC_SECRET", "")
    if len(secret) < 32:
        parser.error("Set RUSA_CALLBACK_HMAC_SECRET (32+ chars) in the environment")
    try:
        raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
        payload = json.loads(raw)
        result = send_callback(args.endpoint, payload, secret)
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, RuntimeError, json.JSONDecodeError) as error:
        print(f"A2A callback sender error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
