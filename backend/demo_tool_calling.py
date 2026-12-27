
import argparse
import logging

from google.genai.errors import APIError

from backend.app.config import Settings
from backend.app.services.gemini_client import create_gemini_client
from backend.app.services.gemini_service import GeminiService


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Demonstrate Gemini function calling with TicketPilot."
    )

    parser.add_argument(
        "order_id",
        help="The order ID to look up, e.g. ORD-1001.",
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    try:
        settings = Settings()

        client = create_gemini_client(settings)

        service = GeminiService(
            client=client,
            model=settings.gemini_model,
        )

        message = (
            f"What's the current status of order {args.order_id}? "
            "Use the order lookup tool. "
            "If the order is not found, clearly say so. "
            "Do not guess its status."
        )

        print("\nTicketPilot — Gemini Function Calling Demo")
        print("=" * 48)
        print(f"User: {message}\n")

        answer = service.generate_response(message)

        print("\nFinal Gemini Answer:")
        print("-" * 48)
        print(answer)

    except (ValueError, APIError) as error:
        print(f"\nDemo failed: {error}")


if __name__ == "__main__":
    main()
