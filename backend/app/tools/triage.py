def classify_ticket_category(text: str) -> str:
    """Classify a support ticket using keyword rules.

    Explicit software defects take priority over incidental billing
    or shipping references. Generic failure words are treated as
    software defects only when software context is present.
    """

    if not isinstance(text, str) or not text.strip():
        raise ValueError("text cannot be empty")

    normalized_text = text.lower()

    # These phrases explicitly describe software defects.
    explicit_bug_keywords = (
        "bug",
        "crash",
        "crashes",
        "crashing",
        "broken",
        "not working",
        "does not work",
        "doesn't work",
    )

    # These words need software context before they indicate a bug.
    contextual_failure_keywords = (
        "error",
        "failed",
        "failing",
        "fails",
        "failure",
        "unable to",
        "cannot",
        "can't",
    )

    software_context_keywords = (
        "app",
        "application",
        "website",
        "web site",
        "site",
        "page",
        "screen",
        "login",
        "log in",
        "checkout",
        "button",
        "portal",
        "system",
        "software",
        "feature",
        "password reset",
    )

    billing_keywords = (
        "payment",
        "charged",
        "charge",
        "refund",
        "billing",
        "invoice",
        "transaction",
        "deducted",
    )

    shipping_keywords = (
        "shipping",
        "shipped",
        "delivery",
        "delivered",
        "package",
        "parcel",
        "tracking",
        "arrived",
    )

    has_explicit_bug = any(
        keyword in normalized_text for keyword in explicit_bug_keywords
    )

    has_software_context = any(
        keyword in normalized_text for keyword in software_context_keywords
    )

    has_contextual_failure = has_software_context and any(
        keyword in normalized_text for keyword in contextual_failure_keywords
    )

    if has_explicit_bug or has_contextual_failure:
        return "bug"

    if any(keyword in normalized_text for keyword in billing_keywords):
        return "billing"

    if any(keyword in normalized_text for keyword in shipping_keywords):
        return "shipping"

    return "other"
