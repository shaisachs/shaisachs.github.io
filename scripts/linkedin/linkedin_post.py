#!/usr/bin/env python3
"""Publish text, link, and image posts to LinkedIn.

The publishing calls follow LinkedIn's "Share on LinkedIn" guide:
https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/share-on-linkedin

LinkedIn's API has no scheduled-publish field. When you pass --at, this script
waits until that time and then publishes. For long or unattended schedules,
prefer running the script from cron at the target time instead of leaving a
container asleep.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import os
import secrets
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import webbrowser
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, quote, urlencode, urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import requests

API_BASE = "https://api.linkedin.com"
OAUTH_AUTHORIZE_URL = "https://www.linkedin.com/oauth/v2/authorization"
OAUTH_TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
DEFAULT_REDIRECT_URI = "https://localhost:8765/callback"
DEFAULT_SCOPES = "openid profile w_member_social"
MAX_TEXT_CHARS = 3000
MAX_IMAGE_BYTES = 5 * 1024 * 1024
DEFAULT_STATE_FILE = ".linkedin-post-state.json"


class LinkedInError(Exception):
    """An error we can show to the user without a traceback."""


def log(message: str) -> None:
    print(message, flush=True)


def env(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name)
    return value if value not in (None, "") else default


def require(value: str | None, label: str) -> str:
    if not value:
        raise LinkedInError(f"{label} is required. Set it in .env or pass it as an argument.")
    return value


def api_headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }


def api_error(action: str, response: requests.Response) -> LinkedInError:
    detail = response.text.strip()
    hints = {
        401: "The access token is missing, expired, or invalid. Run `auth` again or generate a new token.",
        403: "The token lacks a required scope. Add `w_member_social` (Share on LinkedIn) and, "
        "for automatic author lookup, `openid profile` (Sign In with LinkedIn using OpenID Connect).",
        422: "LinkedIn rejected the post payload. Check the text length, URL, and image.",
        429: "LinkedIn rate limit reached (150 member posts per day). Try again later.",
    }
    hint = hints.get(response.status_code)
    message = f"{action} failed with HTTP {response.status_code}"
    if detail:
        message += f": {detail}"
    if hint:
        message += f"\nHint: {hint}"
    return LinkedInError(message)


def read_text(args: argparse.Namespace) -> str:
    if (args.text is None) == (args.text_file is None):
        raise LinkedInError("Provide exactly one of --text or --text-file (use --text - for stdin).")

    if args.text_file:
        try:
            text = args.text_file.read_text(encoding="utf-8")
        except OSError as exc:
            raise LinkedInError(f"Could not read {args.text_file}: {exc}") from exc
    elif args.text == "-":
        text = sys.stdin.read()
    else:
        text = args.text

    text = text.replace("\r\n", "\n").strip()
    if not text:
        raise LinkedInError("The post text is empty.")
    if len(text) > MAX_TEXT_CHARS:
        raise LinkedInError(
            f"The post is {len(text)} characters; LinkedIn allows at most {MAX_TEXT_CHARS}."
        )
    return text


def build_payload(
    author: str,
    text: str,
    visibility: str = "PUBLIC",
    *,
    url: str | None = None,
    title: str | None = None,
    description: str | None = None,
    image_asset: str | None = None,
    image_title: str | None = None,
    image_description: str | None = None,
) -> dict[str, Any]:
    if url and image_asset:
        raise LinkedInError("A post can have a link preview or an uploaded image, not both.")

    content: dict[str, Any] = {
        "shareCommentary": {"text": text},
        "shareMediaCategory": "NONE",
    }

    if image_asset:
        media: dict[str, Any] = {"status": "READY", "media": image_asset}
        if image_title:
            media["title"] = {"text": image_title}
        if image_description:
            media["description"] = {"text": image_description}
        content["shareMediaCategory"] = "IMAGE"
        content["media"] = [media]
    elif url:
        media = {"status": "READY", "originalUrl": url}
        if title:
            media["title"] = {"text": title}
        if description:
            media["description"] = {"text": description}
        content["shareMediaCategory"] = "ARTICLE"
        content["media"] = [media]

    return {
        "author": author,
        "lifecycleState": "PUBLISHED",
        "specificContent": {"com.linkedin.ugc.ShareContent": content},
        "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": visibility},
    }


def get_userinfo(token: str, timeout: float) -> dict[str, Any]:
    try:
        response = requests.get(
            f"{API_BASE}/v2/userinfo",
            headers={"Authorization": f"Bearer {token}"},
            timeout=timeout,
        )
    except requests.RequestException as exc:
        raise LinkedInError(f"Could not reach LinkedIn: {exc}") from exc

    if response.status_code != 200:
        raise api_error("Look up the LinkedIn member", response)

    data = response.json()
    if not data.get("sub"):
        raise LinkedInError(
            "LinkedIn did not return a member id. Set LINKEDIN_PERSON_URN manually "
            "(it looks like urn:li:person:abc123)."
        )
    return data


def resolve_author(token: str, timeout: float) -> str:
    data = get_userinfo(token, timeout)
    return f"urn:li:person:{data['sub']}"


def upload_image(
    token: str, author: str, image_path: Path, timeout: float
) -> str:
    try:
        size = image_path.stat().st_size
    except OSError as exc:
        raise LinkedInError(f"Could not read image {image_path}: {exc}") from exc

    if size > MAX_IMAGE_BYTES:
        raise LinkedInError(
            f"{image_path} is {size / 1024 / 1024:.1f} MB; LinkedIn's limit is 5 MB."
        )

    register_body = {
        "registerUploadRequest": {
            "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
            "owner": author,
            "serviceRelationships": [
                {
                    "relationshipType": "OWNER",
                    "identifier": "urn:li:userGeneratedContent",
                }
            ],
        }
    }

    try:
        response = requests.post(
            f"{API_BASE}/v2/assets?action=registerUpload",
            headers=api_headers(token),
            json=register_body,
            timeout=timeout,
        )
    except requests.RequestException as exc:
        raise LinkedInError(f"Could not reach LinkedIn: {exc}") from exc

    if response.status_code != 200:
        raise api_error("Register the image upload", response)

    value = response.json().get("value", {})
    upload_mechanism = value.get("uploadMechanism", {}).get(
        "com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest", {}
    )
    upload_url = upload_mechanism.get("uploadUrl")
    asset = value.get("asset")
    if not upload_url or not asset:
        raise LinkedInError(
            "LinkedIn's registerUpload response did not include an upload URL and asset."
        )

    upload_headers = dict(upload_mechanism.get("headers") or {})
    upload_headers["Authorization"] = f"Bearer {token}"
    if "Content-Type" not in upload_headers:
        guessed_type, _ = mimetypes.guess_type(image_path.name)
        upload_headers["Content-Type"] = guessed_type or "application/octet-stream"

    try:
        with image_path.open("rb") as image_file:
            response = requests.put(
                upload_url,
                headers=upload_headers,
                data=image_file,
                timeout=timeout,
            )
    except OSError as exc:
        raise LinkedInError(f"Could not read image {image_path}: {exc}") from exc
    except requests.RequestException as exc:
        raise LinkedInError(f"Could not upload the image: {exc}") from exc

    if response.status_code not in (200, 201, 202, 204):
        raise api_error("Upload the image", response)

    log(f"Uploaded image {image_path} ({size / 1024:.0f} KB).")
    return asset


def create_post(token: str, payload: dict[str, Any], timeout: float) -> str | None:
    try:
        response = requests.post(
            f"{API_BASE}/v2/ugcPosts",
            headers=api_headers(token),
            json=payload,
            timeout=timeout,
        )
    except requests.RequestException as exc:
        raise LinkedInError(f"Could not reach LinkedIn: {exc}") from exc

    if response.status_code != 201:
        raise api_error("Create the LinkedIn post", response)

    post_id = response.headers.get("X-RestLi-Id") or response.headers.get("X-Restli-Id")
    if not post_id:
        try:
            post_id = response.json().get("id")
        except ValueError:
            post_id = None
    return post_id


def parse_when(value: str, timezone_name: str | None) -> datetime:
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"

    try:
        target = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise LinkedInError(
            f"Could not parse --at {value!r}. Use ISO 8601, for example "
            "'2026-07-14 09:30' or '2026-07-14T09:30:00-04:00'."
        ) from exc

    if target.tzinfo is None:
        if timezone_name:
            try:
                tz = ZoneInfo(timezone_name)
            except ZoneInfoNotFoundError as exc:
                raise LinkedInError(
                    f"Unknown timezone {timezone_name!r}. Use an IANA name such as America/New_York."
                ) from exc
        else:
            tz = datetime.now().astimezone().tzinfo
        target = target.replace(tzinfo=tz)

    return target


def wait_until(target: datetime) -> None:
    now = datetime.now(UTC)
    remaining = (target - now).total_seconds()
    if remaining <= 0:
        log(f"Scheduled time {target.isoformat()} is in the past; publishing now.")
        return

    log(f"Scheduled for {target.isoformat()} (in {format_duration(remaining)}).")
    last_notice = time.monotonic()
    while True:
        remaining = (target - datetime.now(UTC)).total_seconds()
        if remaining <= 0:
            break
        time.sleep(min(remaining, 60))
        if time.monotonic() - last_notice >= 300:
            remaining = (target - datetime.now(UTC)).total_seconds()
            log(f"Still waiting; publishing in {format_duration(max(remaining, 0))}.")
            last_notice = time.monotonic()


def format_duration(seconds: float) -> str:
    seconds = int(max(seconds, 0))
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours}h {minutes}m"
    if minutes:
        return f"{minutes}m {seconds}s"
    return f"{seconds}s"


def schedule_key(text: str, image_path: Path | None, target: datetime) -> str:
    digest = hashlib.sha256()
    digest.update(text.encode("utf-8"))
    digest.update(b"\0")
    digest.update(str(image_path.resolve()).encode("utf-8") if image_path else b"")
    digest.update(b"\0")
    digest.update(target.astimezone(UTC).isoformat().encode("ascii"))
    return digest.hexdigest()


def load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        log(f"Warning: could not read state file {path}: {exc}")
        return {}
    return data if isinstance(data, dict) else {}


def save_state(path: Path, state: dict[str, Any]) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except OSError as exc:
        log(f"Warning: could not write state file {path}: {exc}")


def post_url(post_id: str | None) -> str | None:
    if not post_id:
        return None
    if post_id.startswith("urn:li:"):
        return f"https://www.linkedin.com/feed/update/{post_id}"
    return None


def cmd_publish(args: argparse.Namespace) -> int:
    text = read_text(args)
    if args.image and args.url:
        raise LinkedInError("A post can have a link preview or an uploaded image, not both.")
    visibility = (args.visibility or env("LINKEDIN_VISIBILITY", "PUBLIC")).upper()
    if visibility not in ("PUBLIC", "CONNECTIONS"):
        raise LinkedInError("--visibility must be PUBLIC or CONNECTIONS.")

    token = args.access_token or env("LINKEDIN_ACCESS_TOKEN")
    author = args.author or env("LINKEDIN_PERSON_URN")

    target = parse_when(args.at, args.timezone or env("TZ")) if args.at else None
    key = None
    if target and not args.no_state:
        key = schedule_key(text, args.image, target)
        state = load_state(args.state_file)
        if key in state and not args.dry_run:
            log(
                f"Already published this scheduled post at "
                f"{state[key].get('published_at', 'an earlier run')}; skipping."
            )
            return 0

    if not author:
        if token:
            author = resolve_author(token, args.timeout)
            log(f"Using author {author}.")
        elif args.dry_run:
            author = "urn:li:person:DRY_RUN"
        else:
            raise LinkedInError(
                "LINKEDIN_ACCESS_TOKEN is required. Set it in .env or pass --access-token."
            )

    if not token and not args.dry_run:
        raise LinkedInError(
            "LINKEDIN_ACCESS_TOKEN is required. Set it in .env or pass --access-token."
        )

    if target:
        wait_until(target)

    payload = build_payload(
        author,
        text,
        visibility,
        url=args.url,
        title=args.title,
        description=args.description,
        image_asset="urn:li:digitalmediaAsset:DRY_RUN" if (args.image and args.dry_run) else None,
        image_title=args.image_title,
        image_description=args.image_description,
    )

    if args.image and not args.dry_run:
        payload = build_payload(
            author,
            text,
            visibility,
            image_asset=upload_image(token, author, args.image, args.timeout),
            image_title=args.image_title,
            image_description=args.image_description,
        )

    if args.dry_run:
        log("Dry run: no request was sent to LinkedIn.")
        log(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    post_id = create_post(token, payload, args.timeout)
    log(f"Published as {post_id or 'a LinkedIn post'}.")
    url = post_url(post_id)
    if url:
        log(url)

    if target and key and not args.no_state:
        state = load_state(args.state_file)
        state[key] = {
            "post_id": post_id,
            "published_at": datetime.now(UTC).isoformat(),
            "scheduled_for": target.astimezone(UTC).isoformat(),
        }
        save_state(args.state_file, state)

    return 0


def exchange_code(
    client_id: str,
    client_secret: str,
    redirect_uri: str,
    code: str,
    timeout: float,
) -> dict[str, Any]:
    try:
        response = requests.post(
            OAUTH_TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": redirect_uri,
            },
            timeout=timeout,
        )
    except requests.RequestException as exc:
        raise LinkedInError(f"Could not reach LinkedIn: {exc}") from exc

    if response.status_code != 200:
        raise LinkedInError(
            f"Token exchange failed with HTTP {response.status_code}: {response.text.strip()}\n"
            "Hint: the code must be used within 30 minutes and the redirect URI must "
            "exactly match the one registered in the Developer Portal."
        )
    return response.json()


def exchange_refresh_token(
    client_id: str,
    client_secret: str,
    refresh_token: str,
    timeout: float,
) -> dict[str, Any]:
    try:
        response = requests.post(
            OAUTH_TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": client_id,
                "client_secret": client_secret,
            },
            timeout=timeout,
        )
    except requests.RequestException as exc:
        raise LinkedInError(f"Could not reach LinkedIn: {exc}") from exc

    if response.status_code != 200:
        raise LinkedInError(
            f"Refresh failed with HTTP {response.status_code}: {response.text.strip()}\n"
            "Hint: programmatic refresh tokens are only available to approved partners; "
            "otherwise run `auth` again."
        )
    return response.json()


def update_env_file(path: Path, updates: dict[str, str]) -> None:
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    seen: set[str] = set()
    output: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            name = stripped.split("=", 1)[0].strip()
            if name in updates:
                output.append(f"{name}={updates[name]}")
                seen.add(name)
                continue
        output.append(line)

    for name, value in updates.items():
        if name not in seen:
            output.append(f"{name}={value}")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(output).rstrip() + "\n", encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass


def auth_summary(data: dict[str, Any], token: str, timeout: float) -> tuple[str | None, dict[str, str]]:
    person_urn = None
    updates: dict[str, str] = {"LINKEDIN_ACCESS_TOKEN": token}

    try:
        info = get_userinfo(token, timeout)
        person_urn = f"urn:li:person:{info['sub']}"
        updates["LINKEDIN_PERSON_URN"] = person_urn
    except LinkedInError as exc:
        log(f"Warning: could not look up the member: {exc}")
        log("Set LINKEDIN_PERSON_URN in .env instead.")

    if data.get("refresh_token"):
        updates["LINKEDIN_REFRESH_TOKEN"] = data["refresh_token"]

    log("")
    log(f"Access token: {token}")
    if data.get("refresh_token"):
        log(f"Refresh token: {data['refresh_token']}")
    if person_urn:
        log(f"Person URN: {person_urn}")
    if data.get("expires_in"):
        log(f"Access token expires in {format_duration(float(data['expires_in']))}.")
    if data.get("scope"):
        log(f"Granted scopes: {data['scope']}")

    return person_urn, updates


def finish_auth(
    args: argparse.Namespace,
    client_id: str,
    client_secret: str,
    redirect_uri: str,
    code: str,
) -> int:
    data = exchange_code(client_id, client_secret, redirect_uri, code, args.timeout)
    token = data.get("access_token")
    if not token:
        raise LinkedInError("LinkedIn's token response did not include an access token.")

    _, updates = auth_summary(data, token, args.timeout)

    if args.write_env:
        updates.update(
            {
                "LINKEDIN_CLIENT_ID": client_id,
                "LINKEDIN_CLIENT_SECRET": client_secret,
                "LINKEDIN_REDIRECT_URI": redirect_uri,
            }
        )
        update_env_file(args.write_env, updates)
        log(f"Wrote credentials to {args.write_env}.")

    return 0


def make_self_signed_cert() -> tuple[Path, Path]:
    if not shutil.which("openssl"):
        raise LinkedInError(
            "openssl is required to create a local HTTPS certificate. "
            "Install it, pass --cert and --key, or use --no-tls behind a tunnel."
        )

    directory = Path(tempfile.mkdtemp(prefix="linkedin-oauth-"))
    cert = directory / "cert.pem"
    key = directory / "key.pem"
    try:
        subprocess.run(
            [
                "openssl",
                "req",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-nodes",
                "-keyout",
                str(key),
                "-out",
                str(cert),
                "-days",
                "1",
                "-subj",
                "/CN=localhost",
                "-addext",
                "subjectAltName=DNS:localhost,IP:127.0.0.1",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.decode("utf-8", "replace").strip()
        raise LinkedInError(f"Could not create a self-signed certificate: {detail}") from exc
    return cert, key


def cmd_auth(args: argparse.Namespace) -> int:
    client_id = require(args.client_id or env("LINKEDIN_CLIENT_ID"), "LINKEDIN_CLIENT_ID")
    client_secret = require(
        args.client_secret or env("LINKEDIN_CLIENT_SECRET"), "LINKEDIN_CLIENT_SECRET"
    )
    redirect_uri = (
        args.redirect_uri or env("LINKEDIN_REDIRECT_URI") or DEFAULT_REDIRECT_URI
    )

    if args.code:
        return finish_auth(args, client_id, client_secret, redirect_uri, args.code)

    scope = args.scope or env("LINKEDIN_SCOPES", DEFAULT_SCOPES)
    parsed = urlparse(redirect_uri)
    if parsed.scheme not in ("http", "https"):
        raise LinkedInError("The redirect URI must start with http:// or https://.")

    callback_path = parsed.path or "/"
    port = args.listen_port or parsed.port or (443 if parsed.scheme == "https" else 80)
    state = secrets.token_urlsafe(24)
    result: dict[str, str] = {}

    class CallbackHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            request = urlparse(self.path)
            if request.path != callback_path:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"Not found")
                return

            query = parse_qs(request.query)
            if "error" in query:
                result["error"] = query.get("error_description", query["error"])[0]
            elif "code" not in query:
                result["error"] = "LinkedIn did not return an authorization code."
            elif query.get("state", [""])[0] != state:
                result["error"] = "State mismatch; possible CSRF. Please try again."
            else:
                result["code"] = query["code"][0]

            message = (
                "Authorization received. You can close this window."
                if "code" in result
                else "Authorization failed. You can close this window."
            )
            body = f"<!doctype html><html><body><h1>{message}</h1></body></html>".encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: Any) -> None:
            return

    tls = parsed.scheme == "https" and not args.no_tls
    cert = key = None
    if tls:
        if args.cert or args.key:
            if not (args.cert and args.key):
                raise LinkedInError("Pass both --cert and --key, or neither.")
            cert, key = args.cert, args.key
        else:
            cert, key = make_self_signed_cert()

    try:
        server = HTTPServer((args.listen_host, port), CallbackHandler)
    except OSError as exc:
        raise LinkedInError(
            f"Could not listen on {args.listen_host}:{port}: {exc}\n"
            "Another process may be using the port, or try --listen-port."
        ) from exc
    server.timeout = 1.0
    if tls:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(certfile=str(cert), keyfile=str(key))
        server.socket = context.wrap_socket(server.socket, server_side=True)

    authorization_url = OAUTH_AUTHORIZE_URL + "?" + urlencode(
        {
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "state": state,
            "scope": scope,
        },
        quote_via=quote,
    )

    log("Open this URL in your browser and approve the request:")
    log(authorization_url)
    if tls and not (args.cert and args.key):
        log("")
        log("The local callback uses a self-signed certificate. Your browser will warn;")
        log("choose Advanced / Proceed to continue to localhost.")
    log("")
    log(f"Waiting for the callback on {args.listen_host}:{port}{callback_path} ...")

    if not args.no_browser:
        try:
            webbrowser.open(authorization_url)
        except (webbrowser.Error, OSError) as exc:
            log(f"Could not open a browser automatically: {exc}")

    deadline = time.monotonic() + args.timeout
    try:
        while "code" not in result and "error" not in result and time.monotonic() < deadline:
            server.handle_request()
    finally:
        server.server_close()

    if "error" in result:
        raise LinkedInError(result["error"])
    if "code" not in result:
        raise LinkedInError(
            "Timed out waiting for the OAuth callback. Register the exact redirect URI "
            f"({redirect_uri}) in the Developer Portal, or use `auth --code` to paste a code."
        )

    return finish_auth(args, client_id, client_secret, redirect_uri, result["code"])


def cmd_refresh(args: argparse.Namespace) -> int:
    client_id = require(args.client_id or env("LINKEDIN_CLIENT_ID"), "LINKEDIN_CLIENT_ID")
    client_secret = require(
        args.client_secret or env("LINKEDIN_CLIENT_SECRET"), "LINKEDIN_CLIENT_SECRET"
    )
    refresh_token = require(
        args.refresh_token or env("LINKEDIN_REFRESH_TOKEN"), "LINKEDIN_REFRESH_TOKEN"
    )

    data = exchange_refresh_token(client_id, client_secret, refresh_token, args.timeout)
    token = data.get("access_token")
    if not token:
        raise LinkedInError("LinkedIn's refresh response did not include an access token.")

    _, updates = auth_summary(data, token, args.timeout)
    updates.setdefault("LINKEDIN_REFRESH_TOKEN", refresh_token)

    if args.write_env:
        update_env_file(args.write_env, updates)
        log(f"Wrote refreshed credentials to {args.write_env}.")

    return 0


def cmd_whoami(args: argparse.Namespace) -> int:
    token = require(args.access_token or env("LINKEDIN_ACCESS_TOKEN"), "LINKEDIN_ACCESS_TOKEN")
    info = get_userinfo(token, args.timeout)
    log(json.dumps(info, indent=2, ensure_ascii=False))
    log(f"Person URN: urn:li:person:{info['sub']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="linkedin-post",
        description="Publish text, link, and image posts to LinkedIn.",
    )
    subparsers = parser.add_subparsers(dest="command")

    publish = subparsers.add_parser("publish", help="Create a LinkedIn post.")
    publish.add_argument("--text", help="Post text, or - to read from stdin.")
    publish.add_argument("--text-file", type=Path, help="Read the post text from a UTF-8 file.")
    publish.add_argument("--image", type=Path, help="Upload and attach a local image (max 5 MB).")
    publish.add_argument("--image-title", help="Optional title for an image post.")
    publish.add_argument("--image-description", help="Optional description for an image post.")
    publish.add_argument("--url", help="Share a link instead of an image.")
    publish.add_argument("--title", help="Optional title for a link share.")
    publish.add_argument("--description", help="Optional description for a link share.")
    publish.add_argument(
        "--visibility",
        choices=["PUBLIC", "CONNECTIONS"],
        help="Who can see the post (default: PUBLIC).",
    )
    publish.add_argument("--author", help="Person URN, for example urn:li:person:abc123.")
    publish.add_argument("--access-token", help="LinkedIn access token.")
    publish.add_argument(
        "--at",
        help="Publish at this future time. ISO 8601, e.g. '2026-07-14 09:30' or "
        "'2026-07-14T09:30:00-04:00'. LinkedIn has no native scheduled-publish field, "
        "so the script waits locally.",
    )
    publish.add_argument(
        "--timezone",
        help="IANA timezone for a naive --at value (default: container local time).",
    )
    publish.add_argument("--dry-run", action="store_true", help="Print the payload without posting.")
    publish.add_argument(
        "--state-file",
        type=Path,
        default=Path(env("LINKEDIN_STATE_FILE", DEFAULT_STATE_FILE)),
        help="Where to remember successful scheduled posts (default: .linkedin-post-state.json).",
    )
    publish.add_argument(
        "--no-state",
        action="store_true",
        help="Do not read or write the scheduled-post state file.",
    )
    publish.add_argument("--timeout", type=float, default=30.0, help="HTTP timeout in seconds.")
    publish.set_defaults(func=cmd_publish)

    auth = subparsers.add_parser("auth", help="Get an access token with the OAuth 2.0 flow.")
    auth.add_argument("--client-id", help="LinkedIn app Client ID.")
    auth.add_argument("--client-secret", help="LinkedIn app Client Secret.")
    auth.add_argument(
        "--redirect-uri",
        help=f"Redirect URI registered in the Developer Portal (default: {DEFAULT_REDIRECT_URI}).",
    )
    auth.add_argument(
        "--scope",
        help=f"Space-delimited OAuth scopes (default: {DEFAULT_SCOPES}).",
    )
    auth.add_argument("--listen-host", default="0.0.0.0", help="Callback server bind address.")
    auth.add_argument("--listen-port", type=int, help="Callback server port (default: from redirect URI).")
    auth.add_argument("--no-tls", action="store_true", help="Serve the callback over HTTP.")
    auth.add_argument("--cert", type=Path, help="TLS certificate for the callback server.")
    auth.add_argument("--key", type=Path, help="TLS private key for the callback server.")
    auth.add_argument("--no-browser", action="store_true", help="Only print the authorization URL.")
    auth.add_argument("--code", help="Exchange an authorization code you already have.")
    auth.add_argument("--write-env", type=Path, help="Write the tokens and URN to an env file.")
    auth.add_argument("--timeout", type=float, default=300.0, help="Callback/exchange timeout in seconds.")
    auth.set_defaults(func=cmd_auth)

    refresh = subparsers.add_parser("refresh", help="Exchange a refresh token for a new access token.")
    refresh.add_argument("--refresh-token", help="LinkedIn programmatic refresh token.")
    refresh.add_argument("--client-id", help="LinkedIn app Client ID.")
    refresh.add_argument("--client-secret", help="LinkedIn app Client Secret.")
    refresh.add_argument("--write-env", type=Path, help="Write the new token to an env file.")
    refresh.add_argument("--timeout", type=float, default=30.0, help="HTTP timeout in seconds.")
    refresh.set_defaults(func=cmd_refresh)

    whoami = subparsers.add_parser("whoami", help="Show the member behind the access token.")
    whoami.add_argument("--access-token", help="LinkedIn access token.")
    whoami.add_argument("--timeout", type=float, default=30.0, help="HTTP timeout in seconds.")
    whoami.set_defaults(func=cmd_whoami)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not getattr(args, "command", None):
        parser.print_help()
        return 2

    try:
        return args.func(args)
    except LinkedInError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
