"""Tests for the update check. No test ever touches the network."""
import os
import tempfile
import unittest
import urllib.error
from unittest import mock

from assistant import __version__, updates, whatsnew
from assistant.cli import dispatch
from assistant.updates import UpdateError
from tests.helpers import make_context


def offline(url, timeout=1.0):
    raise UpdateError("the network could not be reached")


def release(tag, url="https://example.invalid/release"):
    return lambda target, timeout=1.0: {"tag_name": tag, "html_url": url}


class VersionTests(unittest.TestCase):
    def test_versions_are_compared_as_numbers(self):
        self.assertEqual(updates.version_tuple("v1.2.3"), (1, 2, 3))
        self.assertEqual(updates.version_tuple("1.2"), (1, 2, 0))
        self.assertTrue(updates.is_newer("v1.2.0", "1.1.0"))
        self.assertFalse(updates.is_newer("v1.1.0", "1.1.0"))
        self.assertFalse(updates.is_newer("1.0.9", "1.1.0"))

    def test_ten_beats_nine(self):
        self.assertTrue(updates.is_newer("1.10.0", "1.9.0"))


class CheckTests(unittest.TestCase):
    def test_offline_says_it_could_not_check(self):
        message = updates.check(offline)
        self.assertIn("could not check", message)
        self.assertIn(__version__, message)

    def test_a_newer_version_comes_with_its_link(self):
        message = updates.check(release("v9.9.9", "https://example.invalid/new"))
        self.assertIn("newer version", message)
        self.assertIn("9.9.9", message)
        self.assertIn("https://example.invalid/new", message)

    def test_a_newer_version_opens_the_release_page(self):
        opened = []

        def opener(url):
            opened.append(url)
            return True, "Opening " + url

        message = updates.check(release("v9.9.9", "https://example.invalid/new"), opener)
        self.assertEqual(opened, ["https://example.invalid/new"])
        self.assertIn("release page is open", message)

    def test_a_browser_that_will_not_open_is_still_told_plainly(self):
        message = updates.check(release("v9.9.9", "https://example.invalid/new"),
                                lambda url: (False, "no browser here"))
        self.assertIn("browser did not open it", message)
        self.assertIn("https://example.invalid/new", message)

    def test_installing_over_the_old_one_keeps_the_settings(self):
        message = updates.check(release("v9.9.9"))
        self.assertIn("keeps your settings", message)

    def test_nothing_is_opened_when_this_is_the_newest(self):
        opened = []
        updates.check(release("v" + __version__), lambda url: opened.append(url) or (True, ""))
        self.assertEqual(opened, [])

    def test_the_newest_version_says_so(self):
        message = updates.check(release("v" + __version__))
        self.assertIn("newest version", message)

    def test_it_never_says_it_will_install_anything(self):
        for message in (updates.check(offline), updates.check(release("v9.9.9"))):
            self.assertIn("until you say yes", message)

    def test_tags_are_used_when_there_is_no_release(self):
        def fetch(url, timeout=1.0):
            if url == updates.RELEASES_URL:
                raise UpdateError("the project has no published release yet")
            return [{"name": "v1.0.0"}, {"name": "v9.0.0"}]

        message = updates.check(fetch)
        self.assertIn("9.0.0", message)

    def test_no_release_and_no_tag_is_explained(self):
        def fetch(url, timeout=1.0):
            if url == updates.RELEASES_URL:
                raise UpdateError("the project has no published release yet")
            return []

        message = updates.check(fetch)
        self.assertIn("no published release yet", message)

    def test_a_broken_answer_is_not_a_crash(self):
        self.assertIn("could not check", updates.check(lambda url, timeout=1.0: "not a dictionary"))


class FetchTests(unittest.TestCase):
    def test_a_missing_release_becomes_a_plain_message(self):
        error = urllib.error.HTTPError(updates.RELEASES_URL, 404, "Not Found", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(UpdateError) as caught:
                updates.fetch_json(updates.RELEASES_URL)
        self.assertIn("no published release", str(caught.exception))

    def test_a_server_error_is_reported_with_its_code(self):
        error = urllib.error.HTTPError(updates.TAGS_URL, 500, "Server Error", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(UpdateError) as caught:
                updates.fetch_json(updates.TAGS_URL)
        self.assertIn("500", str(caught.exception))

    def test_no_network_is_reported(self):
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("down")):
            with self.assertRaises(UpdateError) as caught:
                updates.fetch_json(updates.RELEASES_URL)
        self.assertIn("network could not be reached", str(caught.exception))

    def test_rubbish_is_reported(self):
        response = mock.MagicMock()
        response.read.return_value = b"not json"
        response.__enter__ = lambda self: self
        response.__exit__ = lambda self, *args: False
        with mock.patch("urllib.request.urlopen", return_value=response):
            with self.assertRaises(UpdateError):
                updates.fetch_json(updates.RELEASES_URL)


class UpdateCommandTests(unittest.TestCase):
    def tearDown(self):
        whatsnew.forget()

    def test_the_command_uses_the_context_fetch(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("update", [], context)
        self.assertTrue(result.ok, result.text)
        self.assertIn("could not check", result.text)

    def test_the_command_reports_a_newer_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, fetch=release("v9.9.9", "https://example.invalid/x"),
                                                      answers=["2"])
            result = dispatch("update", [], context)
        joined = "\n".join(output)
        self.assertIn("9.9.9", joined)
        self.assertIn("https://example.invalid/x", joined)
        self.assertTrue(result.ok)
        self.assertIn("notice is closed", result.text)



CHANGELOG_TEXT = """# Changelog

## 9.9.9 - 2026-12-21

### Added

- A spoken notice that says what changed.
- A copy of the notes on the clipboard.

## 9.9.8 - 2026-12-20

- An older change that must not appear.
"""


def read_notes(url, timeout=1.0):
    return CHANGELOG_TEXT


class WhatsNewTests(unittest.TestCase):
    def tearDown(self):
        whatsnew.forget()

    def test_the_notes_come_from_that_versions_changelog_section(self):
        text = whatsnew.notes_for("v9.9.9", "9.9.9", read_notes)
        self.assertIn("A spoken notice that says what changed", text)
        self.assertNotIn("An older change", text)

    def test_the_changelog_is_read_at_the_release_tag(self):
        asked = []

        def reader(url, timeout=1.0):
            asked.append(url)
            return CHANGELOG_TEXT

        whatsnew.notes_for("v9.9.9", "9.9.9", reader)
        self.assertIn("/v9.9.9/CHANGELOG.md", asked[0])

    def test_markdown_is_turned_into_words(self):
        lines = whatsnew.notes("## 1.0.0\n- A `code` word and a [link](https://example.invalid)\n", "1.0.0")
        self.assertEqual(lines, ["A code word and a link"])

    def test_notes_that_cannot_be_read_say_so(self):
        def broken(url, timeout=1.0):
            raise UpdateError("the network could not be reached")

        text = whatsnew.notes_for("v9.9.9", "9.9.9", broken)
        self.assertIn("could not be read", text)
        self.assertIn("release page", text)

    def test_a_release_with_no_entry_says_so(self):
        text = whatsnew.notes_for("v9.9.9", "9.9.9", lambda url, timeout=1.0: "## 1.0.0\n- old\n")
        self.assertIn("no changelog entry", text)

    def test_a_dismissed_notice_does_not_come_back_in_the_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(
                tmp, fetch=release("v9.9.9", "https://example.invalid/x"),
                fetch_text=read_notes, answers=["2"])
            dispatch("update", [], context)
            first = "\n".join(output)
            del output[:]
            again = dispatch("update", [], context)
        self.assertIn("What is new in 9.9.9", first)
        self.assertIn("earlier in this session", again.text)
        self.assertEqual(output, [])

    def test_update_notes_shows_it_again_when_asked(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(
                tmp, fetch=release("v9.9.9", "https://example.invalid/x"),
                fetch_text=read_notes, answers=["2", "2"])
            dispatch("update", [], context)
            del output[:]
            dispatch("update", ["notes"], context)
        self.assertIn("What is new in 9.9.9", "\n".join(output))

    def test_the_notice_offers_three_choices_and_installs_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(
                tmp, fetch=release("v9.9.9", "https://example.invalid/x"),
                fetch_text=read_notes, answers=["2"])
            result = dispatch("update", [], context)
        joined = "\n".join(output)
        for choice in ("1. Copy these notes", "2. Close the notice", "3. Open the download page"):
            self.assertIn(choice, joined)
        self.assertIn("Nothing was downloaded", result.text)
        self.assertIn("Nothing is downloaded or installed unless you choose it", joined)

    def test_the_notes_can_be_copied(self):
        copied = []

        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(
                tmp, fetch=release("v9.9.9", "https://example.invalid/x"),
                fetch_text=read_notes, answers=["1"])
            with mock.patch("assistant.winutil.copy_text",
                            side_effect=lambda text: copied.append(text) or (True, "copied")):
                result = dispatch("update", [], context)
        self.assertTrue(copied)
        self.assertIn("What is new in 9.9.9", copied[0])
        self.assertIn("on the clipboard", result.text)

    def test_a_copy_that_fails_says_so_and_keeps_the_words_on_screen(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(
                tmp, fetch=release("v9.9.9", "https://example.invalid/x"),
                fetch_text=read_notes, answers=["1"])
            with mock.patch("assistant.winutil.copy_text", return_value=(False, "no clipboard program")):
                result = dispatch("update", [], context)
        self.assertIn("could not be put on the clipboard", result.text)
        self.assertIn("on the screen above", result.text)

    def test_the_download_page_opens_only_when_chosen(self):
        opened = []

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(
                tmp, fetch=release("v9.9.9", "https://example.invalid/x"),
                fetch_text=read_notes, answers=["3"])
            with mock.patch("assistant.winutil.open_target",
                            side_effect=lambda url: opened.append(url) or (True, "Opening " + url)):
                result = dispatch("update", [], context)
        self.assertEqual(opened, ["https://example.invalid/x"])
        self.assertIn("Nothing was installed", result.text)

    def test_an_empty_answer_closes_the_notice(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(
                tmp, fetch=release("v9.9.9", "https://example.invalid/x"),
                fetch_text=read_notes, answers=[""])
            result = dispatch("update", [], context)
        self.assertIn("notice is closed", result.text)


if __name__ == "__main__":
    unittest.main()


def full_release(tag="v9.9.9"):
    """A release shaped like the real one: every platform attached."""
    files = [
        ("All-in-One-Assistant-Pro-9.9.9-x64-setup.exe", 141553064),
        ("All-in-One-Assistant-Pro-9.9.9-x64-setup-slim.exe", 51701837),
        ("All-in-One-Assistant-Pro-9.9.9-macos-arm64", 28811360),
        ("All-in-One-Assistant-Pro-9.9.9-macos-universal", 57622720),
        ("All-in-One-Assistant-Pro-9.9.9-linux-x64", 125379288),
        ("all-in-one-assistant-pro_9.9.9_amd64.deb", 121340548),
        ("All-in-One-Assistant-Pro-9.9.9-android.apk", 46084606),
    ]
    assets = [{"name": name,
               "size": size,
               "browser_download_url": "https://example.invalid/" + name}
              for name, size in files]
    return lambda target, timeout=1.0: {"tag_name": tag, "html_url": "https://example.invalid/rel",
                                        "assets": assets}


class WhichFileTests(unittest.TestCase):
    """Each platform must be handed the file it can actually run."""

    def test_windows_gets_the_setup_file(self):
        tag, name, url, size = updates.file_for_this_machine(full_release(), name="win32")
        self.assertEqual(name, "All-in-One-Assistant-Pro-9.9.9-x64-setup.exe")
        self.assertEqual(size, 141553064)
        self.assertTrue(url.endswith(name))

    def test_a_mac_gets_the_mac_build_and_never_the_exe(self):
        tag, name, url, size = updates.file_for_this_machine(
            full_release(), name="darwin", machine="arm64")
        self.assertEqual(name, "All-in-One-Assistant-Pro-9.9.9-macos-universal")
        self.assertFalse(name.endswith(".exe"))

    def test_one_universal_file_is_offered_to_both_kinds_of_mac(self):
        # The universal build runs on Apple silicon and on Intel alike, so both
        # are handed the same file rather than the older split builds.
        for chip in ("arm64", "x86_64"):
            tag, name, url, size = updates.file_for_this_machine(
                full_release(), name="darwin", machine=chip)
            self.assertEqual(name, "All-in-One-Assistant-Pro-9.9.9-macos-universal", chip)
            self.assertIn("macos", name)

    def test_linux_gets_the_linux_build_and_never_the_exe(self):
        tag, name, url, size = updates.file_for_this_machine(full_release(), name="linux")
        self.assertEqual(name, "All-in-One-Assistant-Pro-9.9.9-linux-x64")
        self.assertFalse(name.endswith(".exe"))

    def test_the_slim_setup_is_never_chosen_by_itself(self):
        # The full setup is the one with the hearing engine inside it; the slim
        # one is for sending to someone, not for the update button.
        tag, name, url, size = updates.file_for_this_machine(full_release(), name="win64")
        self.assertNotIn("slim", name)

    def test_an_intel_mac_is_told_there_is_no_file_for_it(self):
        # A release built only for Apple silicon still says so plainly to an
        # Intel Mac instead of handing it a file that will not run.
        arm_only = lambda target, timeout=1.0: {
            "tag_name": "v9.9.9",
            "assets": [{"name": "All-in-One-Assistant-Pro-9.9.9-macos-arm64", "size": 1,
                        "browser_download_url": "https://example.invalid/mac"}]}
        with self.assertRaises(updates.NoInstaller) as caught:
            updates.file_for_this_machine(arm_only, name="darwin", machine="x86_64")
        self.assertIn("Intel Mac", str(caught.exception))

    def test_an_intel_mac_gets_the_split_x64_build_when_there_is_no_universal(self):
        split = lambda target, timeout=1.0: {
            "tag_name": "v9.9.9",
            "assets": [{"name": "All-in-One-Assistant-Pro-9.9.9-macos-arm64", "size": 1,
                        "browser_download_url": "https://example.invalid/arm"},
                       {"name": "All-in-One-Assistant-Pro-9.9.9-macos-x64", "size": 2,
                        "browser_download_url": "https://example.invalid/intel"}]}
        tag, name, url, size = updates.file_for_this_machine(
            split, name="darwin", machine="x86_64")
        self.assertEqual(name, "All-in-One-Assistant-Pro-9.9.9-macos-x64")
        self.assertEqual(size, 2)

    def test_a_release_without_this_platform_says_which_one(self):
        only_windows = lambda target, timeout=1.0: {
            "tag_name": "v9.9.9",
            "assets": [{"name": "All-in-One-Assistant-Pro-9.9.9-x64-setup.exe", "size": 1,
                        "browser_download_url": "https://example.invalid/x.exe"}]}
        with self.assertRaises(updates.NoInstaller) as caught:
            updates.file_for_this_machine(only_windows, name="darwin", machine="arm64")
        self.assertIn("Mac", str(caught.exception))

    def test_only_windows_can_install_over_itself(self):
        self.assertTrue(updates.can_install_here("win32"))
        self.assertFalse(updates.can_install_here("darwin"))
        self.assertFalse(updates.can_install_here("linux"))

    def test_installing_on_a_mac_or_linux_says_which_copy_it_is(self):
        for name, word in (("darwin", "Mac"), ("linux", "Linux")):
            with mock.patch.object(updates.sys, "platform", name):
                with self.assertRaises(UpdateError) as caught:
                    updates.install("/tmp/whatever")
            message = str(caught.exception)
            self.assertIn(word, message)
            self.assertIn(updates.RELEASES_PAGE, message)
            self.assertNotIn("only be run on Windows", message)


#: The names the project actually publishes, as they are on the release page.
PUBLISHED_FILES = (
    "All-in-One-Assistant-Pro-6.6.6-x64-setup.exe",
    "All-in-One-Assistant-Pro-6.6.6-x64-setup-slim.exe",
    "All-in-One-Assistant-Pro-6.6.6-macos-arm64",
    "All-in-One-Assistant-Pro-6.6.6-linux-x64",
    "all-in-one-assistant-pro_6.6.6_amd64.deb",
    "All-in-One-Assistant-Pro-6.6.6-android.apk",
)


class AssetNamingTests(unittest.TestCase):
    """No computer may ever be handed a file that belongs to another machine."""

    def test_every_published_name_belongs_to_a_known_kind(self):
        known = {"windows", "macos", "linux", "android", ""}
        for name in PUBLISHED_FILES:
            self.assertIn(updates.platform_of_asset(name), known, name)

    def test_the_computer_files_are_named_for_their_own_machine(self):
        self.assertEqual(updates.platform_of_asset(PUBLISHED_FILES[0]), "windows")
        self.assertEqual(updates.platform_of_asset(PUBLISHED_FILES[2]), "macos")
        self.assertEqual(updates.platform_of_asset(PUBLISHED_FILES[3]), "linux")
        self.assertEqual(updates.platform_of_asset(PUBLISHED_FILES[4]), "linux")
        self.assertEqual(updates.platform_of_asset(PUBLISHED_FILES[5]), "android")

    def test_no_platform_is_handed_another_platforms_file(self):
        for platform_name, machine in (("win32", ""), ("darwin", "arm64"), ("linux", "")):
            chosen = updates.file_for_this_machine(full_release(), name=platform_name,
                                                   machine=machine)[1]
            self.assertEqual(updates.platform_of_asset(chosen),
                             updates.this_platform(platform_name), chosen)

    def test_a_phone_build_is_never_offered_to_a_computer(self):
        for platform_name, machine in (("win32", ""), ("darwin", "arm64"), ("linux", "")):
            chosen = updates.file_for_this_machine(full_release(), name=platform_name,
                                                   machine=machine)[1]
            self.assertFalse(chosen.endswith(".apk"), chosen)

    def test_linux_is_offered_the_plain_build_before_the_package(self):
        chosen = updates.file_for_this_machine(full_release(), name="linux")[1]
        self.assertFalse(chosen.endswith(".deb"))
        self.assertTrue(chosen.endswith("-linux-x64"))

    def test_an_unknown_file_is_never_picked(self):
        odd = lambda target, timeout=1.0: {
            "tag_name": "v9.9.9",
            "assets": [{"name": "notes.txt", "size": 3,
                        "browser_download_url": "https://example.invalid/notes.txt"}]}
        with self.assertRaises(updates.NoInstaller):
            updates.file_for_this_machine(odd, name="linux")


class UpdateLaunchTests(unittest.TestCase):
    """The step that runs the setup: the part that made the button do nothing."""

    def test_the_setup_is_started_from_a_command_file(self):
        with tempfile.TemporaryDirectory() as folder:
            script = updates.write_update_script(
                folder, r"C:\Temp\aio update\setup.exe", r"C:\Program Files\App\App.exe")
            self.assertTrue(script.endswith(".cmd"))
            with open(script, "r", encoding="utf-8", newline="") as handle:
                text = handle.read()
        lines = [line for line in text.split("\r\n") if line.strip()]
        self.assertEqual(lines[0], "@echo off")
        # One path per line, so no pair of quotes can be stripped or misread.
        self.assertEqual(len(lines), 3)
        self.assertIn('"C:\\Temp\\aio update\\setup.exe"', lines[1])
        self.assertIn("/SILENT", lines[1])
        # The forced close, not the polite one: a packaged copy does not answer
        # Restart Manager's request, and the setup then waits on a message box
        # nobody can see.
        self.assertIn("/FORCECLOSEAPPLICATIONS", lines[1])
        self.assertNotIn("/CLOSEAPPLICATIONS", lines[1])
        # The setup is waited for, so the app comes back only once it is done.
        self.assertIn("/wait", lines[1])
        self.assertIn('"C:\\Program Files\\App\\App.exe"', lines[2])
        self.assertTrue(lines[2].startswith("start "))

    def test_a_file_that_is_not_a_windows_program_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            page = os.path.join(folder, "setup.exe")
            with open(page, "w", encoding="utf-8") as handle:
                handle.write("<html>not found</html>")
            self.assertFalse(updates.is_windows_program(page))
            program = os.path.join(folder, "real.exe")
            with open(program, "wb") as handle:
                handle.write(b"MZ" + b"\0" * 10)
            self.assertTrue(updates.is_windows_program(program))

    def test_the_install_never_runs_a_download_that_is_not_a_program(self):
        with tempfile.TemporaryDirectory():
            launched = []

            def downloader(_url, target, _size, progress=None):
                with open(target, "w", encoding="utf-8") as handle:
                    handle.write("<html>not found</html>")
                return target

            with mock.patch.object(updates, "can_install_here", return_value=True), \
                    mock.patch.object(updates, "restart_target",
                                      return_value=r"C:\Program Files\App\App.exe"):
                with self.assertRaises(UpdateError) as caught:
                    updates.apply_update("https://example.invalid/x.exe", "x.exe", 10,
                                         launcher=launched.append, downloader=downloader)
            self.assertIn("not a Windows setup file", str(caught.exception))
            self.assertEqual(launched, [])

    def test_the_launcher_is_given_the_command_file(self):
        with tempfile.TemporaryDirectory():
            launched = []

            def downloader(_url, target, _size, progress=None):
                with open(target, "wb") as handle:
                    handle.write(b"MZ" + b"\0" * 10)
                return target

            with mock.patch.object(updates, "can_install_here", return_value=True), \
                    mock.patch.object(updates, "restart_target",
                                      return_value=r"C:\Program Files\App\App.exe"):
                said = updates.apply_update("https://example.invalid/x.exe", "x.exe", 12,
                                            launcher=launched.append, downloader=downloader)
            self.assertEqual(len(launched), 1)
            self.assertTrue(launched[0].endswith(".cmd"))
            self.assertTrue(os.path.exists(launched[0]))
            self.assertIn("installing now", said)
