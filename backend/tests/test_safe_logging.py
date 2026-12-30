
from backend.app.services.gemini_service import (
    _safe_tool_arguments,
    _safe_tool_result,
)


def test_safe_tool_arguments_redacts_ticket_text():
    arguments = {"text": "My payment was deducted twice."}

    result = _safe_tool_arguments(arguments)

    assert result == {
        "text": "<redacted: 30 characters>",
    }
    assert "My payment was deducted twice." not in repr(result)


def test_safe_tool_arguments_redacts_customer_email():
    arguments = {"customer_email": "customer@example.com"}

    result = _safe_tool_arguments(arguments)

    assert result == {
        "customer_email": "<redacted: 20 characters>",
    }
    assert "customer@example.com" not in repr(result)


def test_safe_tool_arguments_masks_order_id():
    arguments = {"order_id": "ORD-1001"}

    result = _safe_tool_arguments(arguments)

    assert result == {"order_id": "ORD-***"}
    assert "1001" not in repr(result)


def test_safe_tool_arguments_preserves_approved_diagnostic_fields():
    arguments = {"category": "billing", "limit": 5}

    result = _safe_tool_arguments(arguments)

    assert result == {"category": "billing", "limit": 5}


def test_safe_tool_arguments_redacts_unknown_fields():
    arguments = {
        "customer_name": "Jane Doe",
        "account_number": "123456789",
    }

    result = _safe_tool_arguments(arguments)

    assert result == {
        "customer_name": "<redacted>",
        "account_number": "<redacted>",
    }
    assert "Jane Doe" not in repr(result)
    assert "123456789" not in repr(result)


def test_safe_tool_arguments_rejects_invalid_input():
    assert _safe_tool_arguments(None) == {
        "arguments": "<redacted>",
    }


def test_safe_tool_result_preserves_approved_fields():
    result = {
        "output": "billing",
        "status": "shipped",
        "eligible": True,
    }

    assert _safe_tool_result(result) == result


def test_safe_tool_result_redacts_sensitive_and_unknown_fields():
    result = {
        "output": "billing",
        "customer_email": "customer@example.com",
        "customer_name": "Jane Doe",
        "order_id": "ORD-1001",
        "transaction_reference": "TXN-98765",
    }

    safe_result = _safe_tool_result(result)

    assert safe_result == {
        "output": "billing",
        "customer_email": "<redacted>",
        "customer_name": "<redacted>",
        "order_id": "<redacted>",
        "transaction_reference": "<redacted>",
    }

    assert "customer@example.com" not in repr(safe_result)
    assert "Jane Doe" not in repr(safe_result)
    assert "ORD-1001" not in repr(safe_result)
    assert "TXN-98765" not in repr(safe_result)


def test_safe_tool_result_redacts_unapproved_category_and_status():
    result = {
        "output": "Jane Doe",
        "status": "customer-specific-status",
        "eligible": "yes",
    }

    assert _safe_tool_result(result) == {
        "output": "<redacted>",
        "status": "<redacted>",
        "eligible": "<redacted>",
    }


def test_safe_tool_result_handles_non_dictionary_input():
    safe_result = _safe_tool_result("private customer information")

    assert safe_result == {"result_type": "str"}
    assert "private customer information" not in repr(safe_result)
