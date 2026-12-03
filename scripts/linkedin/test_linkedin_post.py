from __future__ import annotations

import sys
import tempfile
import unittest
from argparse import Namespace
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent))

import linkedin_post as lp


class FakeResponse:
    def __init__(
        self,
        status_code: int = 200,
        json_data: dict | None = None,
        text: str = "",
        headers: dict | None = None,
    ) -> None:
        self.status_code = status_code
        self._json = json_data or {}
        self.text = text
        self.headers = headers or {}

    def json(self) -> dict:
        return self._json


class PayloadTests(unittest.TestCase):
    def test_text_payload(self) -> None:
        payload = lp.build_payload("urn:li:person:123", "Hello")
        content = payload["specificContent"]["com.linkedin.ugc.ShareContent"]
        self.assertEqual(payload["author"], "urn:li:person:123")
        self.assertEqual(payload["lifecycleState"], "PUBLISHED")
        self.assertEqual(content["shareCommentary"], {"text": "Hello"})
        self.assertEqual(content["shareMediaCategory"], "NONE")
        self.assertNotIn("media", content)
        self.assertEqual(
            payload["visibility"]["com.linkedin.ugc.MemberNetworkVisibility"], "PUBLIC"
        )

    def test_article_payload(self) -> None:
        payload = lp.build_payload(
            "urn:li:person:123",
            "Read this",
            "CONNECTIONS",
            url="https://example.com/post",
            title="A title",
            description="A description",
        )
        content = payload["specificContent"]["com.linkedin.ugc.ShareContent"]
        self.assertEqual(content["shareMediaCategory"], "ARTICLE")
        self.assertEqual(
            content["media"],
            [
                {
                    "status": "READY",
                    "originalUrl": "https://example.com/post",
                    "title": {"text": "A title"},
                    "description": {"text": "A description"},
                }
            ],
        )
        self.assertEqual(
            payload["visibility"]["com.linkedin.ugc.MemberNetworkVisibility"],
            "CONNECTIONS",
        )

    def test_image_payload(self) -> None:
        payload = lp.build_payload(
            "urn:li:person:123",
            "Look at this",
            image_asset="urn:li:digitalmediaAsset:abc",
            image_title="Image title",
            image_description="Image description",
        )
        content = payload["specificContent"]["com.linkedin.ugc.ShareContent"]
        self.assertEqual(content["shareMediaCategory"], "IMAGE")
        self.assertEqual(
            content["media"],
            [
                {
                    "status": "READY",
                    "media": "urn:li:digitalmediaAsset:abc",
                    "title": {"text": "Image title"},
                    "description": {"text": "Image description"},
                }
            ],
        )

    def test_image_and_url_are_mutually_exclusive(self) -> None:
        with self.assertRaises(lp.LinkedInError):
            lp.build_payload(
                "urn:li:person:123",
                "Both",
                url="https://example.com",
                image_asset="urn:li:digitalmediaAsset:abc",
            )


class TextTests(unittest.TestCase):
    def test_read_text_rejects_both_inputs(self) -> None:
        args = Namespace(text="Hello", text_file=Path("post.txt"))
        with self.assertRaises(lp.LinkedInError):
            lp.read_text(args)

    def test_read_text_rejects_neither_input(self) -> None:
        args = Namespace(text=None, text_file=None)
        with self.assertRaises(lp.LinkedInError):
            lp.read_text(args)

    def test_read_text_normalizes_and_trims(self) -> None:
        args = Namespace(text="  Hello\r\nworld  ", text_file=None)
        self.assertEqual(lp.read_text(args), "Hello\nworld")

    def test_read_text_enforces_limit(self) -> None:
        args = Namespace(text="x" * 3001, text_file=None)
        with self.assertRaises(lp.LinkedInError):
            lp.read_text(args)


class ScheduleTests(unittest.TestCase):
    def test_naive_time_uses_named_timezone(self) -> None:
        target = lp.parse_when("2026-07-14 09:30", "America/New_York")
        self.assertEqual(target.utcoffset().total_seconds(), -4 * 3600)
        self.assertEqual((target.hour, target.minute), (9, 30))

    def test_explicit_offset_is_preserved(self) -> None:
        target = lp.parse_when("2026-07-14T09:30:00-04:00", None)
        self.assertEqual(target.utcoffset().total_seconds(), -4 * 3600)

    def test_invalid_time_is_rejected(self) -> None:
        with self.assertRaises(lp.LinkedInError):
            lp.parse_when("next Tuesday", None)

    def test_schedule_key_is_stable_and_sensitive(self) -> None:
        target = datetime(2026, 7, 14, 13, 30, tzinfo=UTC)
        first = lp.schedule_key("Hello", None, target)
        second = lp.schedule_key("Hello", None, target)
        third = lp.schedule_key("Hello again", None, target)
        self.assertEqual(first, second)
        self.assertNotEqual(first, third)

    def test_schedule_key_with_image_path(self) -> None:
        target = datetime(2026, 7, 14, 13, 30, tzinfo=UTC)
        key = lp.schedule_key("Hello", Path("image.jpg"), target)
        self.assertEqual(len(key), 64)


class EnvFileTests(unittest.TestCase):
    def test_update_env_file_preserves_comments_and_other_values(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            path.write_text(
                "# comment\nLINKEDIN_CLIENT_ID=old\nOTHER=value\nLINKEDIN_ACCESS_TOKEN=\n",
                encoding="utf-8",
            )
            lp.update_env_file(
                path,
                {
                    "LINKEDIN_CLIENT_ID": "new",
                    "LINKEDIN_ACCESS_TOKEN": "token",
                    "LINKEDIN_PERSON_URN": "urn:li:person:123",
                },
            )
            text = path.read_text(encoding="utf-8")
            self.assertIn("# comment", text)
            self.assertIn("LINKEDIN_CLIENT_ID=new", text)
            self.assertIn("OTHER=value", text)
            self.assertIn("LINKEDIN_ACCESS_TOKEN=token", text)
            self.assertIn("LINKEDIN_PERSON_URN=urn:li:person:123", text)


class ApiTests(unittest.TestCase):
    def test_resolve_author_uses_userinfo_sub(self) -> None:
        response = FakeResponse(200, {"sub": "abc123", "name": "Test Member"})
        with patch.object(lp.requests, "get", return_value=response):
            author = lp.resolve_author("token", 5)
        self.assertEqual(author, "urn:li:person:abc123")

    def test_create_post_returns_header_id(self) -> None:
        response = FakeResponse(201, headers={"X-RestLi-Id": "urn:li:share:123"})
        with patch.object(lp.requests, "post", return_value=response) as post:
            post_id = lp.create_post("token", {"author": "urn:li:person:123"}, 5)
        self.assertEqual(post_id, "urn:li:share:123")
        args, kwargs = post.call_args
        self.assertEqual(args[0], "https://api.linkedin.com/v2/ugcPosts")
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer token")
        self.assertEqual(kwargs["headers"]["X-Restli-Protocol-Version"], "2.0.0")

    def test_upload_image_registers_and_uploads(self) -> None:
        register = FakeResponse(
            200,
            {
                "value": {
                    "uploadMechanism": {
                        "com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest": {
                            "headers": {},
                            "uploadUrl": "https://upload.example/asset",
                        }
                    },
                    "asset": "urn:li:digitalmediaAsset:abc",
                }
            },
        )

        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "image.jpg"
            image.write_bytes(b"fake image bytes")
            with (
                patch.object(lp.requests, "post", return_value=register) as post,
                patch.object(lp.requests, "put", return_value=FakeResponse(201)) as put,
            ):
                asset = lp.upload_image(
                    "token", "urn:li:person:123", image, 5
                )

        self.assertEqual(asset, "urn:li:digitalmediaAsset:abc")
        self.assertIn("registerUpload", post.call_args[0][0])
        self.assertEqual(put.call_args[0][0], "https://upload.example/asset")
        self.assertEqual(put.call_args[1]["headers"]["Authorization"], "Bearer token")


class UrlTests(unittest.TestCase):
    def test_post_url_for_urn(self) -> None:
        self.assertEqual(
            lp.post_url("urn:li:share:123"),
            "https://www.linkedin.com/feed/update/urn:li:share:123",
        )

    def test_post_url_for_missing_id(self) -> None:
        self.assertIsNone(lp.post_url(None))


if __name__ == "__main__":
    unittest.main()
