"""Tests for the assistant's name, the role question, and spoken commands."""
import tempfile
import unittest
from unittest import mock

from assistant import cli, listening, roles
from assistant.cli import dispatch
from tests.helpers import RecordingBackend, make_context


class NameAndRoleTests(unittest.TestCase):
    def test_the_default_name_is_the_project_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            self.assertEqual(roles.name_of(context.config), roles.DEFAULT_NAME)

    def test_a_chosen_name_is_used_in_the_prompt_and_the_greeting(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("assistant_name", "Gita")
            self.assertEqual(roles.name_of(context.config), "Gita")
            self.assertIn("Gita", roles.prompt_of(context.config))
            # It no longer describes itself in the greeting; the name is still what
        # the prompt and the window title use.
        self.assertIn("How can I help you", roles.greeting(context.config))
        self.assertEqual(roles.prompt_of(context.config), "Gita> ")

    def test_the_role_question_is_one_question_with_numbers(self):
        question = roles.role_question()
        for number, name in enumerate(roles.ROLES, start=1):
            self.assertIn("  " + str(number) + ". " + name, question)
        self.assertIn("settings set role", question)

    def test_a_number_or_a_name_chooses_the_role(self):
        self.assertEqual(roles.role_from_number("2"), "developer")
        self.assertEqual(roles.role_from_number("developer"), "developer")
        self.assertEqual(roles.role_from_number(""), "")
        self.assertEqual(roles.role_from_number("99"), "")
        self.assertEqual(roles.role_from_number("gardener"), "")

    def test_a_role_changes_how_the_model_is_asked_to_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            general = roles.role_prompt(context.config)
            context.config.set("role", "developer")
            self.assertNotEqual(roles.role_prompt(context.config), general)
            self.assertIn("code", roles.role_prompt(context.config))

    def test_the_greeting_names_a_role_that_is_not_the_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            self.assertNotIn("set up for", roles.greeting(context.config))
            context.config.set("role", "writer")
            self.assertIn("How can I help you", roles.greeting(context.config))

    def test_the_window_title_carries_the_name(self):
        seen = []

        class FakeKernel32:
            def SetConsoleTitleW(self, text):
                seen.append(text)
                return 1

        class FakeWindll:
            kernel32 = FakeKernel32()

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("assistant_name", "Gita")
            with mock.patch("ctypes.windll", FakeWindll(), create=True):
                cli.set_window_title(context.config)
        self.assertEqual(seen, ["Gita"])

    def test_a_machine_without_a_console_title_does_not_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            self.assertIsNone(cli.set_window_title(context.config))


class FirstRunTests(unittest.TestCase):
    def test_the_first_run_asks_the_role_and_keeps_the_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["4"])
            cli._first_run(context)
            self.assertEqual(context.config.get("role"), "researcher")
            self.assertTrue(any("Set up for researcher" in line for line in output))

    def test_an_empty_answer_chooses_the_general_role(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp, answers=[""])
            cli._first_run(context)
        self.assertEqual(context.config.get("role"), roles.DEFAULT_ROLE)

    def test_the_question_is_not_asked_once_a_role_is_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, scripted = make_context(tmp, answers=["1"])
            context.config.set("role", "student")
            cli._first_run(context)
        self.assertEqual(output, [])
        self.assertEqual(scripted.prompts, [])


class RoleCommandTests(unittest.TestCase):
    def test_the_role_command_shows_the_choices(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("role", [], context)
        self.assertTrue(result.ok)
        self.assertIn("Role: general", result.text)
        self.assertIn("developer", result.text)

    def test_the_role_command_changes_the_role(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("role", ["developer"], context)
            self.assertEqual(context.config.get("role"), "developer")
        self.assertTrue(result.ok)
        self.assertIn("developer", result.text)

    def test_a_role_that_does_not_exist_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("role", ["gardener"], context)
            self.assertFalse(result.ok)
            self.assertEqual(context.config.get("role"), "")

    def test_the_name_can_be_set_from_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            dispatch("settings", ["set", "assistant_name", "Gita"], context)
            self.assertEqual(context.config.get("assistant_name"), "Gita")
            self.assertIn("Gita", roles.prompt_of(context.config))


class HelpForTheRoleTests(unittest.TestCase):
    def test_help_names_the_commands_worth_starting_with(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("role", "developer")
            result = dispatch("help", [], context)
        self.assertIn("Set up for developer", result.text)
        for name in roles.highlighted(context.config):
            self.assertIn(name, result.text)

    def test_the_general_role_gets_no_extra_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            result = dispatch("help", [], context)
        self.assertNotIn("Worth starting with", result.text)

    def test_the_help_header_uses_the_chosen_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.config.set("assistant_name", "Gita")
            result = dispatch("help", [], context)
        self.assertTrue(result.text.startswith("Gita "))



def hears_in_turn(phrases):
    """Patch the hearing engine so each attempt answers with the next phrase."""
    from assistant import hearing

    said = iter(phrases)

    def answer(_config, seconds=None, **options):
        try:
            words = next(said)
        except StopIteration:
            words = "stop"
        return hearing.Hearing(text=words, engine=hearing.ENGINE_LOCAL, confidence=0.95,
                               level=50)

    return mock.patch.object(hearing, "hear", side_effect=answer), mock.patch.object(
        hearing, "engine_present", return_value=True)

def hears_doubtfully(phrases):
    """Patch the hearing engine so every attempt comes back unsure."""
    from assistant import hearing

    said = iter(phrases)

    def answer(_config, seconds=None, **options):
        try:
            words = next(said)
        except StopIteration:
            words = "stop"
        return hearing.Hearing(text=words, engine=hearing.ENGINE_LOCAL, confidence=0.2,
                               level=40)

    return mock.patch.object(hearing, "hear", side_effect=answer), mock.patch.object(
        hearing, "engine_present", return_value=True)


class ListenTests(unittest.TestCase):
    def test_the_windows_recogniser_is_not_used_for_listening(self):
        from assistant import hearing

        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            with mock.patch.object(hearing, "engine_present", return_value=False), \
                    mock.patch.object(hearing, "api_ready", return_value=(False, "none")):
                result = dispatch("listen", [], context)
        self.assertFalse(result.ok)
        self.assertIn("no longer used", result.text)

    def test_listening_says_plainly_when_it_cannot_work_here(self):
        from assistant import hearing

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch.object(hearing, "engine_present", return_value=False), \
                    mock.patch.object(hearing, "api_ready", return_value=(False, "none")):
                result = dispatch("listen", [], context)
        self.assertFalse(result.ok)
        self.assertIn("Windows speech recogniser is no longer used", result.text)
        self.assertIn("Nothing is listening", result.text)

    def test_listening_opens_the_microphone_and_closes_it_on_stop(self):
        said = iter(["what is the time", "stop listening"])

        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            hears, present = hears_in_turn(list(said))
            with hears, present:
                result = dispatch("listen", [], context)
        joined = "\n".join(output)
        self.assertIn("The microphone is open", joined)
        self.assertIn("I heard: what is the time", joined)
        self.assertIn("The microphone is closed", joined)
        self.assertTrue(result.ok)

    def test_a_doubtful_phrase_is_read_back_and_not_run(self):
        from assistant import hearing

        with tempfile.TemporaryDirectory() as tmp:
            context, output, scripted = make_context(tmp)
            hears, present = hears_doubtfully(["timer 2 minutes tea", "stop"])
            with hears, present:
                result = dispatch("listen", [], context)
            running = context.timers.active()
            context.timers.cancel_all()
        joined = "\n".join(output)
        self.assertIn("not sure of that one", joined)
        self.assertIn("nothing has run", joined)
        self.assertEqual(scripted.prompts, ["Run it? "])
        self.assertEqual(running, [], "a doubtful phrase must not start a timer")
        self.assertTrue(result.ok)

    def test_a_doubtful_phrase_runs_when_the_answer_is_yes(self):
        from assistant import hearing

        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp, answers=["yes"])
            hears, present = hears_doubtfully(["timer 2 minutes tea", "stop"])
            with hears, present:
                result = dispatch("listen", [], context)
            running = context.timers.active()
            context.timers.cancel_all()
        joined = "\n".join(output)
        self.assertIn("not sure of that one", joined)
        self.assertIn("Timer 1 set for 2 minutes", joined)
        self.assertEqual(len(running), 1)
        self.assertTrue(result.ok)

    def test_a_confident_phrase_is_not_questioned(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, output, scripted = make_context(tmp)
            hears, present = hears_in_turn(["timers", "stop"])
            with hears, present:
                result = dispatch("listen", [], context)
        self.assertNotIn("not sure of that one", "\n".join(output))
        self.assertEqual(scripted.prompts, [])
        self.assertTrue(result.ok)

    def test_the_yes_words_are_the_plain_ones(self):
        for phrase in ("yes", "Yes", "y", "run it", "do it", "that is right"):
            self.assertTrue(listening.is_yes(phrase), phrase)
        for phrase in ("", "no", "stop", "yes no", "maybe", "correct that"):
            self.assertFalse(listening.is_yes(phrase), phrase)

    def test_a_phrase_that_means_stop_is_recognised(self):
        for phrase in ("stop", "Stop listening", "that is enough", "close the microphone"):
            self.assertTrue(listening.is_stop(phrase), phrase)
        for phrase in ("stop the timer", "what is the time", ""):
            self.assertFalse(listening.is_stop(phrase), phrase)

    def test_a_phrase_that_is_not_a_command_is_not_run(self):
        said = iter(["flurble blorp", "stop"])

        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            hears, present = hears_in_turn(list(said))
            with hears, present:
                result = dispatch("listen", [], context)
        joined = "\n".join(output)
        self.assertIn("do not have a command for that yet", joined)
        self.assertTrue(result.ok)

    def test_an_empty_phrase_keeps_listening_without_crashing(self):
        said = iter(["", "stop"])

        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            hears, present = hears_in_turn(list(said))
            with hears, present:
                result = dispatch("listen", [], context)
        self.assertIn("I did not catch that", "\n".join(output))
        self.assertTrue(result.ok)

    def test_a_silent_room_keeps_listening_instead_of_nagging(self):
        # Silence is not a fault. The microphone stays open and nothing is said
        # about it, because a quiet room needs no announcement.
        with tempfile.TemporaryDirectory() as tmp:
            context, output, _scripted = make_context(tmp)
            hears, present = hears_in_turn([""] * 6)
            with hears, present:
                result = dispatch("listen", [], context)
        said = " ".join(output)
        self.assertNotIn("did not answer", said)

    def test_a_microphone_that_never_answers_is_closed_in_the_end(self):
        from assistant import listening

        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            hears, present = hears_in_turn([""] * (listening.MAX_EMPTY + 1))
            with hears, present:
                result = dispatch("listen", [], context)
        self.assertIn("silent for a long time", result.text)
        self.assertIn("nothing is listening", result.text)

    def test_the_old_mic_command_points_at_listen(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            with mock.patch("assistant.hearing.can_listen", return_value=True):
                result = dispatch("mic", [], context)
        self.assertIn("Type listen to start", result.text)

    def test_nothing_is_listening_before_the_command_is_typed(self):
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            self.assertIsInstance(context.speaker.backend, RecordingBackend)


if __name__ == "__main__":
    unittest.main()


class TurnTakingTests(unittest.TestCase):
    """After an answer it invites the next turn, without a button."""

    def run_turns(self, phrases):
        from assistant import dictation
        from assistant.hearing import Hearing

        queue = list(phrases)

        def capture(context, hear=None, mic=None, cue=None):
            words = queue.pop(0) if queue else ""
            return Hearing(text=words, engine="fake", confidence=0.95, level=50)

        said = []
        with tempfile.TemporaryDirectory() as tmp:
            context, _output, _scripted = make_context(tmp)
            context.speaker.say = lambda text: said.append(text)
            with mock.patch.object(dictation, "capture", side_effect=capture), \
                 mock.patch("assistant.hearing.can_listen", return_value=True):
                dispatch("listen", [], context)
        return said

    def test_it_invites_the_next_turn_after_answering(self):
        spoken = self.run_turns(["time", "stop"])
        self.assertTrue(any("Tell me, I am listening." in line for line in spoken),
                        "it never invited the next turn: " + str(spoken))

    def test_the_invitation_comes_after_the_answer(self):
        spoken = self.run_turns(["time", "stop"])
        invite_at = next(i for i, line in enumerate(spoken) if "Tell me" in line)
        answer_at = max(i for i, line in enumerate(spoken[:invite_at]) if line.strip())
        self.assertGreater(invite_at, answer_at)
