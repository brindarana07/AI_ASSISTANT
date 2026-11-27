import unittest
from unittest.mock import Mock, patch

from flask import Flask
from google.genai import errors

from config import Config
from gemini_service import AIServiceError, generate_content
from routes import api_bp


class AIServiceTests(unittest.TestCase):
    def test_groq_provider_uses_groq_key_and_configured_model(self):
        response = Mock()
        response.json.return_value = {"choices": [{"message": {"content": "Generated text"}}]}
        with (
            patch.object(Config, "DEBUG", False),
            patch.object(Config, "AI_PROVIDER", "groq"),
            patch.object(Config, "GROQ_API_KEY", "test-groq-key"),
            patch.object(Config, "GROQ_MODEL", "openai/gpt-oss-120b"),
            patch("gemini_service._remove_unavailable_local_proxy"),
            patch("gemini_service.httpx.post", return_value=response) as post,
        ):
            result = generate_content("test prompt")

        self.assertEqual(result, "Generated text")
        self.assertEqual(
            post.call_args.args[0],
            "https://api.groq.com/openai/v1/chat/completions",
        )
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer test-groq-key")
        self.assertEqual(post.call_args.kwargs["json"]["model"], "openai/gpt-oss-120b")

    def test_503_is_reported_as_temporary_overload(self):
        provider_error = errors.ServerError(
            503,
            {
                "error": {
                    "code": 503,
                    "message": "Model is experiencing high demand.",
                    "status": "UNAVAILABLE",
                }
            },
        )
        with patch("gemini_service.genai.Client") as client_constructor:
            client_constructor.return_value.models.generate_content.side_effect = provider_error
            with (
                patch.object(Config, "DEBUG", False),
                patch.object(Config, "GEMINI_API_KEY", "test-key"),
                patch("gemini_service._remove_unavailable_local_proxy"),
            ):
                with self.assertRaises(AIServiceError) as raised:
                    generate_content("test prompt")

        self.assertEqual(raised.exception.status_code, 503)
        self.assertIn("temporarily overloaded", str(raised.exception))
        self.assertNotIn("UNAVAILABLE", str(raised.exception))

    def test_api_returns_503_for_temporary_gemini_failure(self):
        app = Flask(__name__)
        app.register_blueprint(api_bp)
        with patch(
            "routes.generate_content",
            side_effect=AIServiceError("Gemini is temporarily overloaded.", status_code=503),
        ):
            response = app.test_client().post(
                "/generate",
                json={"function": "question", "prompt_style": "brief", "user_input": "Help"},
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json()["error"], "Gemini is temporarily overloaded.")


if __name__ == "__main__":
    unittest.main()
