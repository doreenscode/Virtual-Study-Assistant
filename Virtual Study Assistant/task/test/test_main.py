import importlib.util
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import ModuleType
from unittest.mock import patch


MAIN_PATH = Path(__file__).resolve().parents[1] / "main.py"
SPEC = importlib.util.spec_from_file_location("main_under_test", MAIN_PATH)
main_module = importlib.util.module_from_spec(SPEC)
fake_huggingface_hub = ModuleType("huggingface_hub")
fake_huggingface_hub.InferenceClient = object
with patch.dict("sys.modules", {"huggingface_hub": fake_huggingface_hub}):
    SPEC.loader.exec_module(main_module)


class MainTests(unittest.TestCase):
    def run_app(self, inputs):
        output = StringIO()
        with (
            patch("builtins.input", side_effect=inputs),
            redirect_stdout(output),
            patch.object(main_module, "_generate_motivation") as generate_motivation,
        ):
            main_module.main()
        return output.getvalue(), generate_motivation

    def test_empty_plan_exits_without_motivation(self):
        output, generate_motivation = self.run_app([""])

        self.assertEqual(output, "")
        generate_motivation.assert_not_called()

    def test_invalid_times_are_reprompted_and_progress_is_calculated(self):
        output, generate_motivation = self.run_app(
            ["Math", "invalid", "90", "", "invalid", "45"]
        )

        self.assertIn("Math: 90 minutes", output)
        self.assertIn("You have completed 50.00% of your planned study time.", output)
        generate_motivation.assert_called_once_with({"Math": 90}, 50.0)

    def test_zero_planned_time_is_treated_as_complete(self):
        output, generate_motivation = self.run_app(["Math", "0", "", "0"])

        self.assertIn("You have completed 100.00% of your planned study time.", output)
        generate_motivation.assert_called_once_with({"Math": 0}, 100.0)

    def test_progress_is_capped_at_one_hundred_percent(self):
        output, generate_motivation = self.run_app(["Math", "90", "", "120"])

        self.assertIn("You have completed 100.00% of your planned study time.", output)
        generate_motivation.assert_called_once_with({"Math": 90}, 100.0)

    def test_exact_completion_is_one_hundred_percent(self):
        output, generate_motivation = self.run_app(["Math", "90", "", "90"])

        self.assertIn("You have completed 100.00% of your planned study time.", output)
        generate_motivation.assert_called_once_with({"Math": 90}, 100.0)

    def test_missing_api_key_skips_motivation_cleanly(self):
        output = StringIO()
        with (
            patch.object(main_module, "_read_api_key", return_value=None),
            patch.object(main_module, "InferenceClient") as inference_client,
            redirect_stdout(output),
        ):
            main_module._generate_motivation({"Math": 90}, 50.0)

        inference_client.assert_not_called()
        self.assertIn(".env", output.getvalue())

    def test_missing_huggingface_library_skips_motivation_cleanly(self):
        output = StringIO()
        with (
            patch.object(main_module, "_read_api_key", return_value="test-token"),
            patch.object(main_module, "InferenceClient", None),
            redirect_stdout(output),
        ):
            main_module._generate_motivation({"Math": 90}, 50.0)

        self.assertIn("huggingface_hub is not installed", output.getvalue())

    def test_motivation_uses_configured_api_key_and_parameters(self):
        with (
            patch.object(main_module, "_read_api_key", return_value="test-token"),
            patch.object(main_module, "InferenceClient") as inference_client,
            patch("builtins.print"),
        ):
            inference_client.return_value.text_generation.return_value = "Keep going!"

            main_module._generate_motivation({"Math": 90}, 50.0)

        inference_client.assert_called_once_with(token="test-token")
        inference_client.return_value.text_generation.assert_called_once()
        call = inference_client.return_value.text_generation.call_args.kwargs
        self.assertIn("Math", call["prompt"])
        self.assertIn("50.00%", call["prompt"])
        self.assertEqual(call["model"], "TinyLlama/TinyLlama-1.1B-Chat-v1.0")
        self.assertEqual(call["max_new_tokens"], 50)


if __name__ == "__main__":
    unittest.main()