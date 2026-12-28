import logging

from google import genai
from google.genai import types

from backend.app.tools.function_handler import execute_function_call
from backend.app.tools.gemini_tools import build_order_status_tool

logger = logging.getLogger(__name__)

class GeminiService:
    def __init__(
        self,
        client: genai.Client,
        model: str,
    ) -> None:
        self.client = client
        self.model = model

    def generate_response(self, message: str) -> str:
        tool = build_order_status_tool()

        response = self.client.models.generate_content(
            model=self.model,
            contents=message,
            config=types.GenerateContentConfig(
                tools=[tool],
            ),
        )

        logger.info(
            "Raw Gemini response: %s",
            response,
        )
        if not response.candidates:
            raise ValueError(
                "Gemini returned no response candidates."
            )

        candidate = response.candidates[0]
        model_content = candidate.content

        if model_content is None:
            raise ValueError(
                "Gemini returned no response content."
            )

        if not model_content.parts:
            raise ValueError(
                "Gemini returned no response parts."
            )

        function_call = next(
            (
                part.function_call
                for part in model_content.parts
                if part.function_call is not None
            ),
            None,
        )

        if function_call is None:
            response_text = model_content.parts[0].text

            if not response_text:
                raise ValueError(
                    "Gemini returned no response text."
                )

            return response_text

        logger.info(
            "Gemini requested function call: %s with arguments: %s",
            function_call.name,
            function_call.args,
        )

        function_response = execute_function_call(function_call)

        logger.info(
            "Function execution result: %s",
            function_response.response,
        )
        follow_up_content = types.Content(
            role="user",
            parts=[
                types.Part(
                    function_response=function_response,
                )
            ],
        )

        final_response = self.client.models.generate_content(
            model=self.model,
            contents=[
                types.Content(
                    role="user",
                    parts=[
                        types.Part(text=message),
                    ],
                ),
                model_content,
                follow_up_content,
            ],
            config=types.GenerateContentConfig(
                tools=[tool],
            ),
        )

        if not final_response.candidates:
            raise ValueError(
                "Gemini returned no response candidates."
            )

        final_candidate = final_response.candidates[0]
        final_content = final_candidate.content

        if final_content is None:
            raise ValueError(
                "Gemini returned no response content."
            )

        if not final_content.parts:
            raise ValueError(
                "Gemini returned no response parts."
            )

        final_text = final_content.parts[0].text

        if not final_text:
            raise ValueError(
                "Gemini returned no response text."
            )

        logger.info("Gemini final response: %s", final_text)

        return final_text
