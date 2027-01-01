import argparse
import json
import logging
import re
import time
from pathlib import Path
from typing import Any

from backend.app.tools.orders import (
    check_refund_eligibility,
    lookup_order_status,
)
from backend.app.tools.triage import classify_ticket_category

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = PROJECT_ROOT / "data" / "tickets.json"

logger = logging.getLogger(__name__)


def load_tickets(dataset_path: Path) -> list[dict[str, Any]]:
    """Load and validate the sample ticket dataset."""
    with dataset_path.open("r", encoding="utf-8") as file:
        tickets = json.load(file)

    if not isinstance(tickets, list):
        raise ValueError("The ticket dataset must be a JSON list.")

    required_fields = {"id", "subject", "body", "customer_email", "order_id"}

    for index, ticket in enumerate(tickets):
        if not isinstance(ticket, dict):
            raise ValueError(f"Ticket at index {index} must be a JSON object.")

        missing_fields = required_fields - ticket.keys()
        if missing_fields:
            raise ValueError(
                f"Ticket at index {index} is missing fields: "
                f"{', '.join(sorted(missing_fields))}"
            )

        if not isinstance(ticket["subject"], str) or not ticket["subject"].strip():
            raise ValueError(f"Ticket at index {index} has an invalid subject.")

        if not isinstance(ticket["body"], str) or not ticket["body"].strip():
            raise ValueError(f"Ticket at index {index} has an invalid body.")

    return tickets


def build_ticket_message(ticket: dict[str, Any]) -> str:
    """Build the text passed to the triage agent."""
    message_parts = [
        f"Ticket subject: {ticket['subject']}",
        f"Ticket body: {ticket['body']}",
    ]

    if ticket.get("customer_email"):
        message_parts.append(f"Customer email: {ticket['customer_email']}")

    if ticket.get("order_id"):
        message_parts.append(f"Order ID: {ticket['order_id']}")

    return "\n".join(message_parts)


def requires_order_status_lookup(category: str, message: str) -> bool:
    """Check whether a shipping ticket needs an order-status lookup."""
    if category != "shipping":
        return False

    lowered_message = message.lower()

    status_phrases = (
        "where is my order",
        "where is my package",
        "where is my parcel",
        "order status",
        "shipping status",
        "delivery status",
        "tracking status",
        "has my order shipped",
        "has not arrived",
        "hasn't arrived",
        "not arrived",
        "still being processed",
        "check its status",
        "check the status",
        "when will it arrive",
        "when will my order arrive",
    )

    return any(phrase in lowered_message for phrase in status_phrases)


class MockTriageService:
    """Deterministic offline implementation for testing the batch workflow."""

    def triage_ticket_result(self, message: str):
        category = classify_ticket_category(message)
        tools_called = ["classify_ticket_category"]

        order_match = re.search(
            r"\bORD-\d+\b",
            message,
            flags=re.IGNORECASE,
        )
        order_id = order_match.group(0).upper() if order_match else None

        lowered_message = message.lower()
        refund_requested = any(
            phrase in lowered_message
            for phrase in ("refund", "money back", "reimburse")
        )

        if order_id and refund_requested:
            refund_result = check_refund_eligibility(order_id)
            tools_called.append("check_refund_eligibility")

            if not refund_result["found"]:
                reply = (
                    f"We could not verify order {order_id}. "
                    "Please check the order ID and contact our support team."
                )
            elif refund_result["eligible"]:
                reply = (
                    f"Order {order_id} qualifies under our demo refund policy. "
                    "This is an eligibility result only; no refund has been processed."
                )
            else:
                reply = (
                    f"Order {order_id} does not qualify under our demo refund policy. "
                    "Our support team can review the case."
                )

        elif order_id and requires_order_status_lookup(category, message):
            order_result = lookup_order_status(order_id)
            tools_called.append("lookup_order_status")

            if order_result["found"]:
                reply = (
                    f"Order {order_id} is currently {order_result['status']}. "
                    "Please contact support if you need further assistance."
                )
            else:
                reply = f"We could not find order {order_id}. Please verify the order ID."

        else:
            reply = (
                "Thank you for contacting TicketPilot support. "
                "We have reviewed your ticket and our support team will follow up with you."
            )

        return type(
            "TriageResult",
            (),
            {
                "category": category,
                "tools_called": tools_called,
                "drafted_reply": reply,
                "safety_limit_reached": False,
            },
        )()


def run_batch(
    tickets: list[dict[str, Any]],
    service: Any,
    delay_seconds: float = 12,
) -> list[dict[str, Any]]:
    """Run ticket triage and preserve results when individual tickets fail."""
    results = []

    for index, ticket in enumerate(tickets):
        message = build_ticket_message(ticket)

        print(f"\nProcessing ticket {index + 1}/{len(tickets)}: {ticket['id']}")

        try:
            triage_result = service.triage_ticket_result(message)

            results.append(
                {
                    "ticket_id": ticket["id"],
                    "subject": ticket["subject"],
                    "expected_category": ticket.get("expected_category"),
                    "category": triage_result.category,
                    "tools_called": triage_result.tools_called,
                    "drafted_reply": triage_result.drafted_reply,
                    "safety_limit_reached": triage_result.safety_limit_reached,
                    "status": "completed",
                }
            )

        except Exception as error:
            error_message = str(error)
            quota_error = (
                "429" in error_message
                or "RESOURCE_EXHAUSTED" in error_message
            )

            status = "quota_exceeded" if quota_error else "failed"

            logger.exception("Triage failed for ticket %s", ticket["id"])

            results.append(
                {
                    "ticket_id": ticket["id"],
                    "subject": ticket["subject"],
                    "expected_category": ticket.get("expected_category"),
                    "category": None,
                    "tools_called": [],
                    "drafted_reply": "",
                    "safety_limit_reached": False,
                    "status": status,
                    "error": error_message,
                }
            )

            if quota_error:
                print(
                    "\nGemini API quota exceeded. "
                    "Stopping the batch to avoid repeated failures."
                )
                break

        if (
            delay_seconds > 0
            and index < len(tickets) - 1
            and results[-1]["status"] == "completed"
        ):
            print(f"Waiting {delay_seconds:g} seconds before the next ticket...")
            time.sleep(delay_seconds)

    return results


def print_results(results: list[dict[str, Any]]) -> None:
    """Print a readable summary of the batch execution."""
    for result in results:
        print("\n" + "=" * 72)
        print(f"Ticket: {result['ticket_id']}")
        print(f"Subject: {result['subject']}")
        print(f"Expected category: {result['expected_category'] or 'Not specified'}")
        print(f"Actual category: {result['category'] or 'Not classified'}")

        print(
            "Tools called: "
            + (
                ", ".join(result["tools_called"])
                if result["tools_called"]
                else "None"
            )
        )

        print(f"Status: {result['status']}")
        print(f"Safety limit reached: {result['safety_limit_reached']}")

        if result.get("error"):
            print(f"Error: {result['error']}")

        print("\nDrafted reply:")
        print(result["drafted_reply"] or "No reply generated.")

    completed = [r for r in results if r["status"] == "completed"]
    failed = [r for r in results if r["status"] == "failed"]
    quota_exceeded = [r for r in results if r["status"] == "quota_exceeded"]

    classified = [
        r for r in completed
        if r["category"] and r["expected_category"]
    ]
    correct = [
        r for r in classified
        if r["category"] == r["expected_category"]
    ]

    print("\n" + "=" * 72)
    print(f"Tickets processed: {len(results)}")
    print(f"Completed: {len(completed)}")
    print(f"Failed: {len(failed)}")
    print(f"Quota exceeded: {len(quota_exceeded)}")

    print(
        "Tickets requiring manual review: "
        f"{sum(r['safety_limit_reached'] for r in results)}"
    )

    if classified:
        accuracy = len(correct) / len(classified) * 100
        print(
            f"Classification accuracy: {len(correct)}/{len(classified)} "
            f"({accuracy:.1f}%)"
        )
    else:
        print("Classification accuracy: Not available")

    print(
        "Tickets with drafted replies: "
        f"{sum(bool(r['drafted_reply'].strip()) for r in completed)}"
        f"/{len(completed)}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run TicketPilot triage over sample support tickets."
    )

    parser.add_argument(
        "--mode",
        choices=("mock", "live"),
        default="mock",
        help="Use deterministic local tools or the live Gemini API.",
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET,
        help="Path to the JSON ticket dataset.",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=None,
        help="Optional path for exporting triage results as JSON.",
    )
    parser.add_argument(
        "--ticket-ids",
        nargs="+",
        default=None,
        help="Optional ticket IDs to process, e.g. TKT-001 TKT-002.",
    )
    parser.add_argument(
        "--delay-seconds",
        type=float,
        default=12,
        help="Delay between tickets in live mode. Default: 12 seconds.",
    )

    args = parser.parse_args()

    if args.delay_seconds < 0:
        parser.error("--delay-seconds cannot be negative.")

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    tickets = load_tickets(args.dataset)

    if args.ticket_ids:
        requested_ids = set(args.ticket_ids)
        available_ids = {ticket["id"] for ticket in tickets}
        unknown_ids = requested_ids - available_ids

        if unknown_ids:
            parser.error("Unknown ticket IDs: " + ", ".join(sorted(unknown_ids)))

        tickets = [
            ticket for ticket in tickets
            if ticket["id"] in requested_ids
        ]

    if not tickets:
        parser.error("No tickets were selected.")

    if args.mode == "mock":
        service = MockTriageService()
        print(
            "Running offline mock triage. "
            "No Gemini API calls will be made."
        )
    else:
        from backend.app.config import Settings
        from backend.app.services.gemini_client import create_gemini_client
        from backend.app.services.gemini_service import GeminiService

        settings = Settings()
        client = create_gemini_client(settings)

        service = GeminiService(
            client=client,
            model=settings.gemini_model,
        )

        print(
            "Running live Gemini triage using model: "
            f"{settings.gemini_model}"
        )

    results = run_batch(
        tickets,
        service,
        delay_seconds=args.delay_seconds if args.mode == "live" else 0,
    )

    print_results(results)

    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)

        with args.output_json.open("w", encoding="utf-8") as file:
            json.dump(
                results,
                file,
                indent=4,
                ensure_ascii=False,
            )

        print(f"\nJSON results saved to: {args.output_json}")


if __name__ == "__main__":
    main()
