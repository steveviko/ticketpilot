
import json

from scripts.run_ticket_triage import (
    DEFAULT_DATASET,
    MockTriageService,
    build_ticket_message,
    load_tickets,
    run_batch,
)


def test_load_tickets_returns_dataset(tmp_path):
    dataset = [
        {
            "id": "TKT-001",
            "subject": "Payment issue",
            "body": "I was charged twice.",
            "customer_email": "customer@example.com",
            "order_id": "ORD-1002",
        }
    ]

    dataset_path = tmp_path / "tickets.json"
    dataset_path.write_text(
        json.dumps(dataset),
        encoding="utf-8",
    )

    tickets = load_tickets(dataset_path)

    assert tickets == dataset


def test_load_tickets_rejects_non_list_dataset(tmp_path):
    dataset_path = tmp_path / "tickets.json"
    dataset_path.write_text(
        json.dumps({"tickets": []}),
        encoding="utf-8",
    )

    try:
        load_tickets(dataset_path)
    except ValueError as error:
        assert "list" in str(error).lower()
    else:
        raise AssertionError("Expected ValueError")


def test_build_ticket_message_includes_available_fields():
    ticket = {
        "id": "TKT-001",
        "subject": "Refund request",
        "body": "Please refund my order.",
        "customer_email": "customer@example.com",
        "order_id": "ORD-1002",
    }

    message = build_ticket_message(ticket)

    assert "Refund request" in message
    assert "Please refund my order." in message
    assert "customer@example.com" in message
    assert "ORD-1002" in message


def test_build_ticket_message_omits_missing_optional_fields():
    ticket = {
        "id": "TKT-002",
        "subject": "Website problem",
        "body": "The page keeps crashing.",
        "customer_email": None,
        "order_id": None,
    }

    message = build_ticket_message(ticket)

    assert "Website problem" in message
    assert "The page keeps crashing." in message
    assert "Customer email:" not in message
    assert "Order ID:" not in message


def test_run_batch_processes_every_ticket():
    class FakeService:
        def __init__(self):
            self.messages = []

        def triage_ticket_result(self, message):
            self.messages.append(message)

            return type(
                "TriageResult",
                (),
                {
                    "category": "billing",
                    "tools_called": [
                        "classify_ticket_category"
                    ],
                    "drafted_reply": "We will review your payment.",
                    "safety_limit_reached": False,
                },
            )()

    tickets = [
        {
            "id": "TKT-001",
            "subject": "Payment issue",
            "body": "I was charged twice.",
            "customer_email": "one@example.com",
            "order_id": "ORD-1002",
        },
        {
            "id": "TKT-002",
            "subject": "Another payment issue",
            "body": "Please investigate my charge.",
            "customer_email": "two@example.com",
            "order_id": None,
        },
    ]

    service = FakeService()

    results = run_batch(tickets, service)

    assert len(results) == 2
    assert len(service.messages) == 2
    assert results[0]["ticket_id"] == "TKT-001"
    assert results[1]["ticket_id"] == "TKT-002"
    assert results[0]["category"] == "billing"
    assert results[0]["drafted_reply"] == (
        "We will review your payment."
    )


def test_tkt_005_looks_up_order_status():
    tickets = load_tickets(DEFAULT_DATASET)
    service = MockTriageService()

    ticket = next(
        ticket
        for ticket in tickets
        if ticket["id"] == "TKT-005"
    )

    result = service.triage_ticket_result(
        build_ticket_message(ticket)
    )

    assert result.category == "shipping"
    assert "classify_ticket_category" in result.tools_called
    assert "lookup_order_status" in result.tools_called
    assert result.drafted_reply
    assert "ORD-1002" in result.drafted_reply


def test_tkt_012_does_not_look_up_order_status_for_software_bug():
    tickets = load_tickets(DEFAULT_DATASET)
    service = MockTriageService()

    ticket = next(
        ticket
        for ticket in tickets
        if ticket["id"] == "TKT-012"
    )

    result = service.triage_ticket_result(
        build_ticket_message(ticket)
    )

    assert result.category == "bug"
    assert "classify_ticket_category" in result.tools_called
    assert "lookup_order_status" not in result.tools_called
    assert result.drafted_reply


def test_mock_batch_classifies_all_sample_tickets_correctly():
    tickets = load_tickets(DEFAULT_DATASET)
    results = run_batch(tickets, MockTriageService())

    assert len(results) == 12

    for result in results:
        assert result["category"] == result["expected_category"], (
            f"{result['ticket_id']} was classified as "
            f"{result['category']}, expected "
            f"{result['expected_category']}"
        )
        assert result["drafted_reply"].strip()
        assert result["safety_limit_reached"] is False


def test_mock_batch_includes_a_ticket_requiring_multiple_tools():
    tickets = load_tickets(DEFAULT_DATASET)
    results = run_batch(tickets, MockTriageService())

    assert any(
        len(result["tools_called"]) >= 2
        for result in results
    )
