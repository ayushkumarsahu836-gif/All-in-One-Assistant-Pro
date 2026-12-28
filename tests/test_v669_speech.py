"""The way it speaks: title, greeting, acknowledgement, completion, news, update."""
import pathlib
import tempfile
import unittest
from datetime import datetime
from unittest import mock

from assistant import news, roles, style, updates
from assistant.config import Config
from assistant.cli import dispatch, run_line
from tests.helpers import make_context


class TitleAndGreetingTests(unittest.TestCase):
    def test_the_title_follows_the_gender_setting(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            self.assertEqual(style.title_for(context.config), "sir")
            context.config.set("assistant_gender", "female")
            self.assertEqual(style.title_for(context.config), "ma'am")

    def test_the_wake_line_is_the_name_the_line_and_him(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Config.load(str(pathlib.Path(tmp) / "config.json"))
            said = style.wake_line(config)
        self.assertIn(roles.name_of(config), said)
        self.assertIn("Active. What is your command, sir?", said)

    def test_the_wake_line_is_the_same_with_a_local_model(self):
        # He said it must behave the same when the model is on his machine. The
        # line is fixed text, so it cannot depend on which model answers.
        with tempfile.TemporaryDirectory() as tmp:
            config = Config.load(str(pathlib.Path(tmp) / "config.json"))
            config.set("ai_provider", "ollama")
            local = style.wake_line(config)
            config.set("ai_provider", "openai")
            hosted = style.wake_line(config)
        self.assertEqual(local, hosted)

    def test_the_wake_line_needs_no_network_at_all(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Config.load(str(pathlib.Path(tmp) / "config.json"))
            with mock.patch("urllib.request.urlopen", side_effect=OSError("no network")):
                said = style.wake_line(config)
        self.assertIn("What is your command", said)

    def test_the_short_and_silent_modes(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Config.load(str(pathlib.Path(tmp) / "config.json"))
            self.assertEqual(style.wake_line(config, mode="short"), "Active.")
            self.assertEqual(style.wake_line(config, mode="silent"), "")
            config.set("wake_line", "silent")
            self.assertEqual(style.wake_line(config), "")

    def test_the_name_he_gave_it_is_the_name_it_says(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Config.load(str(pathlib.Path(tmp) / "config.json"))
            config.set("assistant_name", "Jarvis")
            config.set("user_title", "Sir")
            said = style.wake_line(config)
        self.assertTrue(said.startswith("Jarvis. "), said)
        self.assertIn("command, Sir?", said)

    def test_the_greeting_follows_the_clock(self):
        morning = datetime(2026, 12, 22, 7, 0)
        evening = datetime(2026, 12, 22, 21, 0)
        self.assertTrue(style.part_of_day(morning).startswith("Good morning"))
        self.assertTrue(style.part_of_day(evening).startswith("Good evening"))

    def test_the_startup_greeting_uses_the_clock_and_the_title(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            said = roles.greeting(context.config)
        self.assertIn("Good ", said)
        self.assertIn("sir", said)
        self.assertIn("How can I help you", said)
        self.assertNotIn("is ready", said)

    def test_the_acknowledgement_is_one_short_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            said = style.acknowledge(context.config, "opening Notepad")
        self.assertEqual(said, "OK sir, opening Notepad.")

    def test_the_completion_line_is_one_short_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            self.assertEqual(style.completed(context.config), "It is done, sir.")
            self.assertEqual(style.completed(context.config, "Notepad is open"),
                             "Notepad is open, sir.")


class IntroductionTests(unittest.TestCase):
    def test_it_does_not_describe_itself(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            said = dispatch("intro", [], context).text
        self.assertEqual(said.strip(), "How can I help you, sir?")


class NewsTests(unittest.TestCase):
    FEED = ("<rss><channel>"
            "<item><title>First headline - Source</title></item>"
            "<item><title>Second headline - Source</title></item>"
            "</channel></rss>")

    def test_headlines_drop_the_source_suffix(self):
        titles = news.headlines(reader=lambda url: self.FEED, count=2)
        self.assertEqual(titles, ["First headline", "Second headline"])

    def test_news_is_off_until_he_turns_it_on(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            said = dispatch("news", [], context).text
        self.assertIn("News is off", said)
        self.assertIn("news_enabled", said)

    def test_when_it_is_on_it_reads_headlines(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            context.config.set("news_enabled", True)
            with mock.patch.object(news, "say", return_value="Headlines. One. Two."):
                said = dispatch("news", [], context).text
        self.assertIn("Headlines", said)

    def test_a_feed_that_fails_says_so(self):
        def broken(url):
            raise news.NewsError("the network could not be reached")

        with self.assertRaises(news.NewsError):
            news.headlines(reader=broken)


class SelfUpdateTests(unittest.TestCase):
    """The whole update: download, check, install silently, come back."""

    def setUp(self):
        self.downloaded = {}

    def downloader(self, url, target, size=0, progress=None):
        # A real download is a Windows program, so the stand-in starts with MZ
        # the way one does; anything else is refused before it can be run.
        with open(target, "wb") as handle:
            handle.write(b"MZ" + b"x" * 98)
        self.downloaded["url"] = url
        if progress:
            progress(50, 100)
            progress(100, 100)
        return target

    def test_it_downloads_then_starts_the_installer_and_the_new_copy(self):
        launched = {}
        with mock.patch.object(updates, "can_install_here", return_value=True), \
             mock.patch.object(updates, "restart_target", return_value="C:/App/app.exe"):
            said = updates.apply_update("https://x/setup.exe", "setup.exe", 100,
                                        launcher=lambda command: launched.setdefault("c", command),
                                        downloader=self.downloader)
        self.assertIn("installing", said)
        script = launched["c"]
        self.assertTrue(script.endswith(".cmd"))
        with open(script, "r", encoding="utf-8") as handle:
            command = handle.read()
        self.assertIn("/SILENT", command)
        self.assertIn("/FORCECLOSEAPPLICATIONS", command)
        self.assertIn("C:/App/app.exe", command)

    def test_progress_reaches_the_window(self):
        seen = []
        with mock.patch.object(updates, "can_install_here", return_value=True), \
             mock.patch.object(updates, "restart_target", return_value="C:/App/app.exe"):
            updates.apply_update("https://x/setup.exe", "setup.exe", 100,
                                 launcher=lambda command: None,
                                 progress=lambda done, total: seen.append((done, total)),
                                 downloader=self.downloader)
        self.assertIn((50, 100), seen)
        self.assertIn((100, 100), seen)

    def test_a_copy_that_cannot_restart_says_so_instead(self):
        with mock.patch.object(updates, "can_install_here", return_value=True), \
             mock.patch.object(updates, "restart_target", return_value=""):
            with self.assertRaises(updates.UpdateError) as caught:
                updates.apply_update("https://x/setup.exe", "setup.exe", 100,
                                     downloader=self.downloader)
        self.assertIn("cannot start the new one again", str(caught.exception))

    def test_a_download_that_fails_says_which_step_failed(self):
        def broken(url, target, size=0, progress=None):
            raise updates.UpdateError("the download did not finish: no network")

        with mock.patch.object(updates, "can_install_here", return_value=True), \
             mock.patch.object(updates, "restart_target", return_value="C:/App/app.exe"):
            with self.assertRaises(updates.UpdateError) as caught:
                updates.apply_update("https://x/setup.exe", "setup.exe", 100,
                                     downloader=broken)
        self.assertIn("download", str(caught.exception))

    def test_an_install_that_cannot_start_says_so(self):
        def boom(command):
            raise OSError("no permission")

        with mock.patch.object(updates, "can_install_here", return_value=True), \
             mock.patch.object(updates, "restart_target", return_value="C:/App/app.exe"):
            with self.assertRaises(updates.UpdateError) as caught:
                updates.apply_update("https://x/setup.exe", "setup.exe", 100,
                                     launcher=boom, downloader=self.downloader)
        self.assertIn("could not start", str(caught.exception))


if __name__ == "__main__":
    unittest.main()


class TwoAnnouncementsTests(unittest.TestCase):
    """A task speaks twice: once as it starts, once when it is done."""

    def spoken_for(self, line):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            said = []
            context.speaker.say = lambda text: said.append(text)
            run_line(line, context)
        return said

    def test_work_says_it_is_starting_and_then_that_it_is_done(self):
        said = self.spoken_for("update")
        self.assertEqual(said[0], "OK sir, checking for updates.")
        self.assertIn("The update check is done, sir.", said)

    def test_a_quick_answer_says_neither(self):
        said = self.spoken_for("time")
        self.assertEqual(said, [], "a quick answer does not need two extra sentences")

    def test_the_title_follows_the_gender_setting_in_both_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            context = make_context(tmp)[0]
            context.config.set("assistant_gender", "female")
            said = []
            context.speaker.say = lambda text: said.append(text)
            run_line("update", context)
        self.assertIn("ma'am", said[0])
        self.assertTrue(any("ma'am" in line for line in said))


class TheMicrophoneSequenceTests(unittest.TestCase):
    """Hold, hear, convert, hold the words, tell him it heard, then act."""

    class Mic:
        def __init__(self, log):
            self.log = log

        def stop_listening(self):
            self.log.append("mic closed")

    def run_capture(self, text, log):
        from assistant import dictation
        from assistant.hearing import Hearing

        speaker = mock.Mock()
        speaker.enabled = True
        context = mock.Mock()
        context.speaker = speaker
        context.config = {}
        cue_calls = []

        def hear(config):
            log.append("hearing with voice " + ("on" if speaker.enabled else "off"))
            return Hearing(text=text, engine="fake")

        result = dictation.capture(context, hear=hear, mic=self.Mic(log),
                                   cue=lambda: log.append("cue"))
        return result, speaker, cue_calls

    def test_the_microphone_is_closed_before_and_after_and_the_voice_is_off(self):
        log = []
        self.run_capture("open notepad", log)
        self.assertEqual(log[0], "mic closed", "the microphone was not held before hearing")
        self.assertIn("hearing with voice off", log)
        # Closed again before anything is done with the words, and the cue
        # comes after the microphone is shut, never while it is open.
        self.assertEqual(log[-2], "mic closed", "the microphone was left open afterwards")
        self.assertEqual(log[-1], "cue")

    def test_the_voice_comes_back_afterwards(self):
        result, speaker, _ = self.run_capture("open notepad", [])
        self.assertTrue(speaker.enabled)
        self.assertEqual(result.text, "open notepad")

    def test_it_tells_him_it_heard_with_one_short_cue(self):
        log = []
        self.run_capture("open notepad", log)
        self.assertEqual(log.count("cue"), 1)

    def test_no_cue_when_nothing_was_heard(self):
        log = []
        self.run_capture("   ", log)
        self.assertEqual(log.count("cue"), 0, "it should stay quiet when it heard nothing")
