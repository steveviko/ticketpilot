
import argparse
import json
import logging
import re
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

    required_fields = {
        "id",
        "subject",
        "body",
        "customer_email",
        "order_id",
    }

    for index, ticket in enumerate(tickets):
        if not isinstance(ticket, dict):
            raise ValueError(
                f"Ticket at index {index} must be a JSON object."
            )

        missing_fields = required_fields - ticket.keys()

        if missing_fields:
            raise ValueError(
                f"Ticket at index {index} is missing fields: "
                f"{', '.join(sorted(missing_fields))}"
            )

        if (
            not isinstance(ticket["subject"], str)
            or not ticket["subject"].strip()
        ):
            raise ValueError(
                f"Ticket at index {index} has an invalid subject."
            )

        if (
            not isinstance(ticket["body"], str)
            or not ticket["body"].strip()
        ):
            raise ValueError(
                f"Ticket at index {index} has an invalid body."
            )

    return tickets


def build_ticket_message(ticket: dict[str, Any]) -> str:
    """Build the text passed to the triage agent."""

    message_parts = [
        f"Ticket subject: {ticket['subject']}",
        f"Ticket body: {ticket['body']}",
    ]

    if ticket.get("customer_email"):
        message_parts.append(
            f"Customer email: {ticket['customer_email']}"
        )

    if ticket.get("order_id"):
        message_parts.append(
            f"Order ID: {ticket['order_id']}"
        )

    return "\n".join(message_parts)


def requires_order_status_lookup(
    category: str,
    message: str,
) -> bool:
    """
    Determine whether a ticket requires an order-status lookup.

    The primary category must be shipping, and the customer must
    actually be asking about an order's shipment or delivery status.

    Software defects mentioning tracking or parcels must not trigger
    an unrelated order lookup.
    """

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

    return any(
        phrase in lowered_message
        for phrase in status_phrases
    )


class MockTriageService:
    """Deterministic offline implementation for testing the batch workflow."""

    def triage_ticket_result(self, message: str):
        category = classify_ticket_category(message)

        tools_called = [
            "classify_ticket_category"
        ]

        order_match = re.search(
            r"\bORD-\d+\b",
            message,
            flags=re.IGNORECASE,
        )

        order_id = (
            order_match.group(0).upper()
            if order_match
            else None
        )

        lowered_message = message.lower()

        refund_requested = any(
            phrase in lowered_message
            for phrase in (
                "refund",
                "money back",
                "reimburse",
            )
        )

        if order_id and refund_requested:
            refund_result = check_refund_eligibility(order_id)

            tools_called.append(
                "check_refund_eligibility"
            )

            if not refund_result["found"]:
                reply = (
                    f"We could not verify order {order_id}. "
                    "Please check the order ID and contact our "
                    "support team."
                )

            elif refund_result["eligible"]:
                reply = (
                    f"Order {order_id} qualifies under our demo "
                    "refund policy. This is an eligibility result "
                    "only; no refund has been processed."
                )

            else:
                reply = (
                    f"Order {order_id} does not qualify under our "
                    "demo refund policy. Our support team can "
                    "review the case."
                )

        elif (
            order_id
            and requires_order_status_lookup(
                category,
                message,
            )
        ):
            order_result = lookup_order_status(order_id)

            tools_called.append(
                "lookup_order_status"
            )

            if order_result["found"]:
                reply = (
                    f"Order {order_id} is currently "
                    f"{order_result['status']}. "
                    "Please contact support if you need "
                    "further assistance."
                )

            else:
                reply = (
                    f"We could not find order {order_id}. "
                    "Please verify the order ID."
                )

        else:
            reply = (
                "Thank you for contacting TicketPilot support. "
                "We have reviewed your ticket and our support team "
                "will follow up with you."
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
) -> list[dict[str, Any]]:
    """Run the triage service over every ticket and collect results."""

    results = []

    for ticket in tickets:
        message = build_ticket_message(ticket)

        triage_result = service.triage_ticket_result(
            message
        )

        results.append(
            {
                "ticket_id": ticket["id"],
                "subject": ticket["subject"],
                "expected_category": ticket.get(
                    "expected_category"
                ),
                "category": triage_result.category,
                "tools_called": triage_result.tools_called,
                "drafted_reply": triage_result.drafted_reply,
                "safety_limit_reached": (
                    triage_result.safety_limit_reached
                ),
            }
        )

    return results


def print_results(results: list[dict[str, Any]]) -> None:
    """Print a readable summary of the batch execution."""

    for result in results:
        print("\n" + "=" * 72)

        print(f"Ticket: {result['ticket_id']}")
        print(f"Subject: {result['subject']}")

        print(
            "Expected category: "
            f"{result['expected_category'] or 'Not specified'}"
        )

        print(
            "Actual category: "
            f"{result['category'] or 'Not classified'}"
        )

        print(
            "Tools called: "
            + (
                ", ".join(result["tools_called"])
                if result["tools_called"]
                else "None"
            )
        )

        print(
            "Safety limit reached: "
            f"{result['safety_limit_reached']}"
        )

        print("\nDrafted reply:")
        print(result["drafted_reply"])

    print("\n" + "=" * 72)

    print(f"Tickets processed: {len(results)}")

    print(
        "Tickets requiring manual review: "
        f"{sum(result['safety_limit_reached'] for result in results)}"
    )

    classified = [
        result
        for result in results
        if result["category"]
    ]

    correct = [
        result
        for result in classified
        if result["category"] == result["expected_category"]
    ]

    print(
        "Classification accuracy: "
        f"{len(correct)}/{len(results)}"
    )

    print(
        "Tickets with drafted replies: "
        f"{sum(bool(result['drafted_reply'].strip()) for result in results)}"
        f"/{len(results)}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Run TicketPilot triage over sample support tickets."
        )
    )

    parser.add_argument(
        "--mode",
        choices=("mock", "live"),
        default="mock",
        help=(
            "Use deterministic local tools or the live Gemini API."
        ),
    )

    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET,
        help="Path to the JSON ticket dataset.",
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO
    )

    tickets = load_tickets(args.dataset)

    if args.mode == "mock":
        service = MockTriageService()

        print(
            "Running offline mock triage. "
            "No Gemini API calls will be made."
        )

    else:
        from backend.app.config import Settings
        from backend.app.services.gemini_client import (
            create_gemini_client,
        )
        from backend.app.services.gemini_service import (
            GeminiService,
        )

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
    )

    print_results(results)


if __name__ == "__main__":
    main()
