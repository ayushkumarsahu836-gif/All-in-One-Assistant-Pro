"""The one module taken from another project, and the licence that travels with it."""
import pathlib
import unittest
from unittest import mock

from assistant import ai
from assistant.thirdparty import freefall_redact

ROOT = pathlib.Path(__file__).resolve().parent.parent


class LicenceTests(unittest.TestCase):
    def test_the_licence_text_is_here_and_is_the_mit_one(self):
        text = (ROOT / "third_party" / "freefall" / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", text)
        self.assertIn("Freefall contributors", text)
        self.assertIn("The above copyright notice and this permission notice shall be included", text)

    def test_the_notice_names_where_the_code_came_from(self):
        notice = (ROOT / "third_party" / "freefall" / "NOTICE.md").read_text(encoding="utf-8")
        self.assertIn("github.com/walidboulanouar/freefall", notice)
        self.assertIn("assistant/thirdparty/freefall_redact.py", notice)
        self.assertIn("MIT", notice)

    def test_the_vendored_module_says_where_it_came_from(self):
        text = (ROOT / "assistant" / "thirdparty" / "freefall_redact.py").read_text(encoding="utf-8")
        self.assertIn("Freefall is MIT licensed", text)
        self.assertIn("third_party/freefall/NOTICE.md", text)
        self.assertIn("Copyright (c) 2026 Freefall contributors", text)


class ScrubbingTests(unittest.TestCase):
    def test_a_bearer_token_is_taken_out(self):
        text = "Authorization: Bearer sk-live-abcdefghijklmnop"
        self.assertNotIn("abcdefghijklmnop", freefall_redact.redact(text))

    def test_a_password_inside_a_url_is_taken_out(self):
        text = "could not connect to http://user:hunter2@proxy.example:8080"
        scrubbed = freefall_redact.redact(text)
        self.assertNotIn("hunter2", scrubbed)
        self.assertIn("proxy.example", scrubbed)

    def test_a_key_the_caller_names_is_taken_out(self):
        key = "AIzaSyTestKeyValue1234567890"
        self.assertNotIn(key, freefall_redact.redact("bad key " + key, [key]))

    def test_plain_words_are_left_alone(self):
        text = "the provider answered with code 503: high demand"
        self.assertEqual(freefall_redact.redact(text), text)


class UsedWhereTheProviderAnswersTests(unittest.TestCase):
    def test_a_provider_echoing_the_key_does_not_get_it_into_the_message(self):
        key = "sk-or-v1-0123456789abcdef0123456789abcdef"
        body = ('{"error":{"message":"invalid request, key sk-or-v1-0123456789abcdef0123456789abcdef"}}')
        error = ai.urllib.error.HTTPError(
            "https://example.invalid", 400, "bad request", {}, io_bytes(body))
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(ai.AIError) as caught:
                ai._request("https://example.invalid/chat/completions",
                            {"model": "m"}, 5, key)
        message = str(caught.exception)
        self.assertIn("400", message)
        self.assertNotIn("0123456789abcdef", message)


def io_bytes(text):
    import io
    return io.BytesIO(text.encode("utf-8"))


if __name__ == "__main__":
    unittest.main()
