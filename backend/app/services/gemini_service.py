
import logging
from dataclasses import dataclass
from typing import Any

from google import genai
from google.genai import types

from backend.app.tools.function_handler import execute_function_call
from backend.app.tools.gemini_tools import (
    build_order_status_tool,
    build_ticket_triage_tools,
)

logger = logging.getLogger(__name__)


SAFE_CATEGORIES = {
    "billing",
    "shipping",
    "bug",
    "other",
}

SAFE_ORDER_STATUSES = {
    "pending",
    "processing",
    "shipped",
    "delivered",
    "cancelled",
}


def _safe_tool_arguments(
    arguments: dict | None,
) -> dict[str, Any]:
    """Redact sensitive values while retaining useful tool diagnostics."""
    if not isinstance(arguments, dict):
        return {"arguments": "<redacted>"}

    safe_arguments = {}

    sensitive_fields = {
        "text",
        "subject",
        "body",
        "email",
        "customer_email",
        "reason",
        "message",
    }

    for name, value in arguments.items():
        if name in sensitive_fields:
            if isinstance(value, str):
                safe_arguments[name] = (
                    f"<redacted: {len(value)} characters>"
                )
            else:
                safe_arguments[name] = "<redacted>"

        elif name == "order_id":
            if isinstance(value, str) and len(value) > 4:
                safe_arguments[name] = f"{value[:4]}***"
            else:
                safe_arguments[name] = "<redacted>"

        elif (
            name == "category"
            and isinstance(value, str)
            and value in SAFE_CATEGORIES
        ) or (
            name == "limit"
            and isinstance(value, (int, float))
            and not isinstance(value, bool)
        ):
            safe_arguments[name] = value

        else:
            # Unknown arguments are redacted by default.
            safe_arguments[name] = "<redacted>"

    return safe_arguments


def _safe_tool_result(result: Any) -> dict[str, Any]:
    """Log only approved, non-sensitive tool result fields."""
    if not isinstance(result, dict):
        return {"result_type": type(result).__name__}

    safe_result = {}

    for name, value in result.items():
        if (
            name in {"category", "output"}
            and isinstance(value, str)
            and value in SAFE_CATEGORIES
        ) or (
            name in {"status", "order_status"}
            and isinstance(value, str)
            and value in SAFE_ORDER_STATUSES
        ) or name == "eligible" and isinstance(value, bool):
            safe_result[name] = value

        else:
            # Unknown result fields may contain customer information.
            safe_result[name] = "<redacted>"

    return safe_result


@dataclass
class TriageResult:
    category: str | None
    tools_called: list[str]
    drafted_reply: str
    safety_limit_reached: bool


TRIAGE_SYSTEM_INSTRUCTION = """
You are TicketPilot, an AI customer support triage assistant.

Your job is to investigate support tickets, gather relevant information
using the available tools, classify each ticket, and draft a helpful
customer-facing reply.

AVAILABLE TOOLS

1. classify_ticket_category
   - Classifies a ticket as billing, shipping, bug, or other.
   - Use it to classify every ticket.
   - Provide the complete ticket subject and body as text.
   - Classify the customer's PRIMARY actionable issue, not every
     topic or keyword mentioned in the ticket.
   - When a ticket reports that an application, page, feature, or
     process crashes, is broken, fails, displays an error, or does
     not work, classify it as bug.
   - A payment button mentioned in a broken checkout page does not
     automatically make the ticket billing.
   - A tracking page that crashes is a bug, even if the ticket also
     mentions a parcel or delivery.
   - Use billing when the primary issue is a charge, payment,
     invoice, or refund.
   - Use shipping when the primary issue is shipment or delivery status.
   - Use other when none of these categories describes the primary issue.

2. lookup_order_status
   - Retrieves the current status of an order.
   - Use it when the customer actually wants to know where an order
     is, whether it has shipped, or its delivery status, and provides
     an order ID.
   - Do not use it merely because a ticket mentions a parcel, tracking,
     shipping, or delivery while reporting an unrelated software defect.

3. check_refund_eligibility
   - Checks whether an order qualifies for a refund under the
     project's demo refund policy.
   - Use it when the customer requests a refund and provides
     an order ID.
   - Never assume refund eligibility without calling this tool.
   - This tool checks eligibility only; it does not process refunds.

TOOL-SELECTION RULES

- Read the entire ticket before deciding which tools are necessary.
- Identify the customer's main problem and requested resolution.
- Select tools based on the customer's actual request, not incidental
  keywords.

REQUIRED SEQUENTIAL TOOL-CALLING WORKFLOW

ROUND 1 — CLASSIFICATION

- Your first tool-call round MUST contain ONLY
  classify_ticket_category.
- Provide the complete ticket subject and body to the classifier.
- Do not call lookup_order_status in this round.
- Do not call check_refund_eligibility in this round.
- Do not combine classification with any other tool call.

ROUND 2 — INDEPENDENT FOLLOW-UP DECISION

- Wait until you receive the actual result from
  classify_ticket_category.
- Examine the classification result and the original ticket.
- Independently decide whether another tool is necessary.
- If the customer genuinely wants an order-status check and
  provides an order ID, call lookup_order_status in this
  subsequent round.
- If the customer genuinely requests a refund and provides
  an order ID, call check_refund_eligibility in this
  subsequent round.
- Do not call both tools unless the customer's actual request
  requires both.
- If no additional lookup is necessary, produce the final response
  without another tool call.

SUBSEQUENT ROUNDS

- If a tool result reveals that another tool is needed, request
  that tool in another subsequent round.
- Wait for each tool result before deciding what to do next.
- Never repeat a tool call when its result already provides
  the information required.
- Do not call unrelated tools.
- Do not invent order information or tool results.

ADDITIONAL CLASSIFICATION RULES

- A ticket may require more than one tool.
- A refund request with an order ID requires classification first,
  followed by refund eligibility checking in a subsequent round.
- A genuine order-status request with an order ID requires
  classification first, followed by order-status lookup in a
  subsequent round.
- A software defect involving a tracking page does not automatically
  require an order-status lookup.

BOUNDARIES

- The refund rules are simulated demo rules, not a real commercial
  or legal refund policy.
- Never promise that a refund has been processed.
- Never claim an order has been refunded merely because it is eligible.
- If an order cannot be found, explain that its details could not
  be verified.
- If information is insufficient, state what is missing.
- Do not invent delivery dates, prices, transactions, or policies.
- Escalate uncertainty rather than presenting guesses as facts.

FINAL RESPONSE

After gathering the necessary information, return:

Category: [billing, shipping, bug, or other]

Tools called: [list the tools actually used, or None]

Drafted reply:
[Write a clear, polite, professional response that can be sent
to the customer. Only include facts supported by the ticket
and tool results.]
"""


class GeminiService:
    def __init__(
        self,
        client: genai.Client,
        model: str,
        max_tool_call_rounds: int = 5,
    ) -> None:
        if max_tool_call_rounds < 1:
            raise ValueError(
                "max_tool_call_rounds must be at least 1."
            )

        self.client = client
        self.model = model
        self.max_tool_call_rounds = max_tool_call_rounds

    def generate_response(self, message: str) -> str:
        history = [
            types.Content(
                role="user",
                parts=[
                    types.Part(text=message),
                ],
            )
        ]

        tool_rounds = 0

        while True:
            # Preserve the original Week 1 tool behaviour.
            tool = build_order_status_tool()

            response = self.client.models.generate_content(
                model=self.model,
                contents=history,
                config=types.GenerateContentConfig(
                    tools=[tool],
                ),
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

            function_calls = [
                part.function_call
                for part in model_content.parts
                if part.function_call is not None
            ]

            if not function_calls:
                response_text = next(
                    (
                        part.text
                        for part in model_content.parts
                        if part.text
                    ),
                    None,
                )

                if not response_text:
                    raise ValueError(
                        "Gemini returned no response text."
                    )

                return response_text

            if tool_rounds >= self.max_tool_call_rounds:
                logger.warning(
                    "Maximum tool-call rounds reached (%s). "
                    "Stopping function execution.",
                    self.max_tool_call_rounds,
                )

                return (
                    "I couldn't complete the request within the allowed "
                    "tool-call limit. Please review this ticket manually."
                )

            history.append(model_content)

            function_response_parts = []

            for function_call in function_calls:
                safe_arguments = _safe_tool_arguments(
                    function_call.args
                )

                logger.info(
                    "Executing function call: name=%s arguments=%s",
                    function_call.name,
                    safe_arguments,
                )

                function_response = execute_function_call(
                    function_call
                )

                logger.info(
                    "Function execution completed: name=%s "
                    "result=%s",
                    function_call.name,
                    _safe_tool_result(function_response.response),
                )

                function_response_parts.append(
                    types.Part(
                        function_response=function_response,
                    )
                )

            history.append(
                types.Content(
                    role="user",
                    parts=function_response_parts,
                )
            )

            tool_rounds += 1

    def triage_ticket(self, message: str) -> str:
        """Run the multi-tool ticket triage conversation."""

        history = [
            types.Content(
                role="user",
                parts=[
                    types.Part(text=message),
                ],
            )
        ]

        tool_rounds = 0

        while True:
            tool = build_ticket_triage_tools()

            response = self.client.models.generate_content(
                model=self.model,
                contents=history,
                config=types.GenerateContentConfig(
                    tools=[tool],
                    system_instruction=TRIAGE_SYSTEM_INSTRUCTION,
                ),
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

            function_calls = [
                part.function_call
                for part in model_content.parts
                if part.function_call is not None
            ]

            if not function_calls:
                response_text = next(
                    (
                        part.text
                        for part in model_content.parts
                        if part.text
                    ),
                    None,
                )

                if not response_text:
                    raise ValueError(
                        "Gemini returned no response text."
                    )

                logger.info(
                    "Gemini returned final triage response "
                    "(%s characters).",
                    len(response_text),
                )

                return response_text

            if tool_rounds >= self.max_tool_call_rounds:
                logger.warning(
                    "Maximum tool-call rounds reached (%s) "
                    "during ticket triage. Stopping function execution.",
                    self.max_tool_call_rounds,
                )

                return (
                    "I couldn't complete the request within the allowed "
                    "tool-call limit. Please review this ticket manually."
                )

            history.append(model_content)

            function_response_parts = []

            for function_call in function_calls:
                safe_arguments = _safe_tool_arguments(
                    function_call.args
                )

                logger.info(
                    "Executing triage function: name=%s arguments=%s",
                    function_call.name,
                    safe_arguments,
                )

                function_response = execute_function_call(
                    function_call
                )

                logger.info(
                    "Triage function execution completed: name=%s "
                    "result=%s",
                    function_call.name,
                    _safe_tool_result(function_response.response),
                )

                function_response_parts.append(
                    types.Part(
                        function_response=function_response,
                    )
                )

            history.append(
                types.Content(
                    role="user",
                    parts=function_response_parts,
                )
            )

            tool_rounds += 1

    def triage_ticket_result(self, message: str) -> TriageResult:
        """Run multi-tool triage and return structured execution results."""

        history = [
            types.Content(
                role="user",
                parts=[
                    types.Part(text=message),
                ],
            )
        ]

        tool_rounds = 0
        tools_called = []
        category = None

        valid_categories = {
            "billing",
            "shipping",
            "bug",
            "other",
        }

        while True:
            tool = build_ticket_triage_tools()

            response = self.client.models.generate_content(
                model=self.model,
                contents=history,
                config=types.GenerateContentConfig(
                    tools=[tool],
                    system_instruction=TRIAGE_SYSTEM_INSTRUCTION,
                ),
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

            function_calls = [
                part.function_call
                for part in model_content.parts
                if part.function_call is not None
            ]

            if not function_calls:
                response_text = next(
                    (
                        part.text
                        for part in model_content.parts
                        if part.text
                    ),
                    None,
                )

                if not response_text:
                    raise ValueError(
                        "Gemini returned no response text."
                    )

                logger.info(
                    "Gemini returned final structured triage response "
                    "after %d tool-call round(s). "
                    "Tools executed: %s. Category: %s. "
                    "Response length: %d characters.",
                    tool_rounds,
                    tools_called or "None",
                    category or "Not classified",
                    len(response_text),
                )

                return TriageResult(
                    category=category,
                    tools_called=tools_called,
                    drafted_reply=response_text,
                    safety_limit_reached=False,
                )

            if tool_rounds >= self.max_tool_call_rounds:
                logger.warning(
                    "Maximum structured triage tool-call rounds reached "
                    "(%d/%d). Stopping before executing additional tools.",
                    tool_rounds,
                    self.max_tool_call_rounds,
                )

                return TriageResult(
                    category=category,
                    tools_called=tools_called,
                    drafted_reply=(
                        "I couldn't complete the request within the "
                        "allowed tool-call limit. Please review this "
                        "ticket manually."
                    ),
                    safety_limit_reached=True,
                )

            logger.info(
                "Structured triage: Gemini requested tool-call round "
                "%d/%d with %d tool(s).",
                tool_rounds + 1,
                self.max_tool_call_rounds,
                len(function_calls),
            )

            history.append(model_content)

            function_response_parts = []

            for function_call in function_calls:
                safe_arguments = _safe_tool_arguments(
                    function_call.args
                )

                logger.info(
                    "Executing structured triage tool: "
                    "round=%d/%d name=%s arguments=%s",
                    tool_rounds + 1,
                    self.max_tool_call_rounds,
                    function_call.name,
                    safe_arguments,
                )

                function_response = execute_function_call(
                    function_call
                )

                # Record the tool that Python actually executed.
                tools_called.append(function_call.name)

                # Capture the real classifier result, not Gemini's
                # description of the classification.
                if (
                    function_call.name == "classify_ticket_category"
                    and isinstance(function_response.response, dict)
                ):
                    tool_output = function_response.response.get(
                        "output"
                    )

                    if tool_output in valid_categories:
                        category = tool_output

                logger.info(
                    "Structured triage tool completed: "
                    "round=%d/%d name=%s result=%s",
                    tool_rounds + 1,
                    self.max_tool_call_rounds,
                    function_call.name,
                    _safe_tool_result(function_response.response),
                )

                function_response_parts.append(
                    types.Part(
                        function_response=function_response,
                    )
                )

            history.append(
                types.Content(
                    role="user",
                    parts=function_response_parts,
                )
            )

            tool_rounds += 1

            logger.info(
                "Structured triage tool-call round %d/%d completed. "
                "Sending tool results back to Gemini.",
                tool_rounds,
                self.max_tool_call_rounds,
            )
