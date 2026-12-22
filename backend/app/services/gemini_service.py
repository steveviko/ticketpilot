from google import genai
from google.genai import types

from backend.app.tools.function_handler import execute_function_call
from backend.app.tools.gemini_tools import build_order_status_tool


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

        candidate = response.candidates[0]
        model_content = candidate.content

        function_call = next(
            (
                part.function_call
                for part in model_content.parts
                if part.function_call is not None
            ),
            None,
        )

        if function_call is None:
            return model_content.parts[0].text

        function_response = execute_function_call(function_call)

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

        return final_response.candidates[0].content.parts[0].text