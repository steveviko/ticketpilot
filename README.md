# TicketPilot — AI-Powered Customer Support Agent

[![TicketPilot CI](https://github.com/steveviko/ticketpilot/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/steveviko/ticketpilot/actions/workflows/ci.yml)
![Backend Tests](https://raw.githubusercontent.com/steveviko/ticketpilot/badges/backend-tests.svg)
![Frontend Tests](https://raw.githubusercontent.com/steveviko/ticketpilot/badges/frontend-tests.svg)
![Total Tests](https://raw.githubusercontent.com/steveviko/ticketpilot/badges/total-tests.svg)

TicketPilot is an AI-powered customer support application built to explore how Large Language Models (LLMs) can interact with application logic through function calling, retrieve structured information, and assist support agents with ticket triage.

The project combines a FastAPI backend, a React frontend, PostgreSQL persistence, JWT-based authentication, and Google Gemini function calling.

## Project Features

- Customer support ticket creation and management.
- Agent authentication and protected support dashboard.
- Customer registration, login, and customer portal.
- Ticket statuses, priorities, assignment, and message handling.
- Public customer messages and agent-only internal notes.
- Order-status lookup through application tools.
- AI-assisted ticket classification and response drafting.
- Multi-tool ticket triage with a bounded function-calling loop.

## Week 1: LLM Function Calling

The first milestone introduced Gemini function calling to connect a language model to application-side order information.

### Order lookup tool

The `lookup_order_status` tool retrieves the status of a sample order from application data.

| Order ID | Sample status |
|---|---|
| ORD-1001 | Shipped |
| ORD-1002 | Processing |
| ORD-1003 | Delivered |
| ORD-1004 | Pending |
| ORD-1005 | Cancelled |

The model can request the tool when a customer asks about an order. The backend executes the function and returns its result to the model so it can draft a grounded response.

The tool retrieves order information; it does not modify orders or initiate transactions.

## Week 2: Multi-Tool AI Ticket Triage

The second milestone extends the original function-calling workflow into a multi-tool ticket triage agent.

The objective is to move beyond a single function call and allow Gemini to decide which combination of tools is necessary to investigate a support ticket before drafting a response.

### Sample ticket dataset

The batch demonstration uses `data/tickets.json`, which contains 12 fictional support tickets.

Each ticket includes:

- Ticket ID
- Subject
- Message body
- Customer email
- Order ID, where relevant
- Expected category for evaluation

The tickets cover billing, shipping, software defects, and general enquiries.

### Available triage tools

| Tool | Purpose |
|---|---|
| `classify_ticket_category` | Classifies the primary issue as `billing`, `shipping`, `bug`, or `other` using keyword rules. |
| `lookup_order_status` | Retrieves the current sample status of an order. |
| `check_refund_eligibility` | Checks whether a sample order meets the demonstration refund policy. |

The refund tool only checks eligibility. It does not issue refunds or change order records.

### Agent system prompt

The triage agent uses a system prompt that defines:

- Its role as a customer support triage assistant.
- The available tools and their purposes.
- When each tool should and should not be used.
- How to identify the customer's primary actionable issue.
- The required sequence of tool calls.
- Boundaries against inventing order information or promising unverified refunds.
- The required final response format.

The prompt instructs Gemini to classify every ticket first, wait for the classification result, and independently decide whether an additional order-status lookup or refund-eligibility check is necessary.

### Tool selection and classification decisions

The classifier uses application-side keyword rules. The system prompt guides Gemini in deciding when to use the classifier and which additional tools are relevant.

Tool selection is based on the customer's primary problem and requested resolution rather than incidental keywords.

For example:

- A duplicate-payment complaint is a billing issue.
- A customer asking where their parcel is has a shipping issue.
- A tracking page that crashes is a software defect, even when the ticket mentions a parcel or delivery.

### Decision review and correction

During review of the classification and tool-selection behaviour, an important potential error was identified: a ticket reporting a broken tracking page could be treated as a shipping-status request simply because it contains words such as "parcel", "tracking", or "delivery".

The classification and tool-selection rules were refined to distinguish the actual software failure from incidental shipping references.

The correction includes:

- Explicit software-defect indicators such as `crash`, `broken`, and `not working` taking priority over incidental billing or shipping references.
- Generic failure terms such as `error`, `failed`, and `cannot` requiring software-related context before being classified as a bug.
- System prompt instructions identifying a crashing tracking page as a bug.
- Instructions not to call `lookup_order_status` merely because a ticket mentions shipping, tracking, or delivery while reporting an unrelated software defect.

The classification behaviour is covered by automated tests for both software defects and genuine shipping or billing requests.

The live Gemini demonstration for TKT-012 also verified the intended behaviour: Gemini classified the tracking-page crash as a bug and did not request an unnecessary order-status lookup.

### Multi-round tool-calling workflow

The triage service uses a multi-turn function-calling loop:

1. Receives the ticket content.
2. Sends the ticket and tool declarations to Gemini.
3. Gemini requests the classification tool.
4. The backend executes the requested function.
5. The backend sends the function result back to Gemini.
6. Gemini independently decides whether another tool is necessary.
7. The backend executes any additional requested tools and returns their results.
8. The conversation continues until Gemini produces a final response or the safety limit is reached.
9. The service returns the category, tools executed, and drafted reply.

The workflow supports multiple tool-call rounds rather than stopping after the first function call.

```text
Ticket
   |
   v
Gemini triage request
   |
   v
Classification tool requested
   |
   v
Backend executes classifier
   |
   v
Classification result returned
   |
   v
Gemini decides whether more context is needed
   |
   +------> Additional tool required?
   |                  |
   |                  v
   |          Backend executes tool
   |                  |
   |                  v
   |          Tool result returned
   |                  |
   |          Continue conversation
   |
   v
Final response
   |
   v
Category + tools called + drafted reply
```

### Safety limit

The multi-round loop has a configurable maximum number of tool-call rounds. The default limit is five.

If Gemini continues requesting tools after the limit is reached:

- The service stops executing additional tool calls.
- A warning is written to the application log.
- A manual-review response is returned.
- The structured result records that the safety limit was reached.

This prevents an uncontrolled function-calling cycle.

The safety-limit behaviour is covered by automated tests using mocked Gemini responses. These tests verify that the loop stops at the configured limit without requiring additional Gemini API requests.

### Batch demonstration

Run the offline batch demonstration from the repository root:

```cmd
python -m scripts.run_ticket_triage --mode mock
```

The mock mode processes all 12 sample tickets without making Gemini API requests.

It demonstrates:

- Dataset loading.
- Deterministic classification and tool-selection rules.
- Tool execution.
- Result formatting.
- Batch reporting and category evaluation.

The verified mock demonstration reported:

- 12 tickets processed.
- 12 categories produced.
- 12 draft replies produced.
- 12 out of 12 expected categories matched.
- No tickets left for manual review in that mock run.

Examples of tool selection in the mock demonstration include:

- `TKT-002` and `TKT-003`: classification followed by refund-eligibility checking.
- `TKT-005`: classification followed by order-status lookup.
- `TKT-012`: classified as a software defect without performing an unnecessary order-status lookup.

**Important:** These results are from offline mock mode. They demonstrate the local batch runner and deterministic tool-selection logic; they are not evidence of live Gemini reasoning over all 12 tickets.

### Live Gemini demonstrations

The batch runner also supports live Gemini execution:

```cmd
python -m scripts.run_ticket_triage --mode live
```

Live mode requires valid Gemini API configuration in the local environment and makes real API requests. It may incur API usage or charges depending on the configured account.

Two individual live demonstrations have been verified.

#### TKT-002 — Multi-round tool calling

The ticket concerned a refund request for order `ORD-1002`.

Gemini independently performed the following sequence:

1. Requested `classify_ticket_category`.
2. Received the classification result: `billing`.
3. Requested `check_refund_eligibility` in a subsequent round.
4. Received the refund-eligibility result.
5. Produced a final customer-facing draft.

The service recorded two tool-call rounds and executed both tools.

The drafted response explained the order's processing status and refund eligibility under the demonstration policy. It did not claim that a refund had already been processed.

#### TKT-012 — Avoiding unnecessary tool calls

The ticket described a tracking page that crashed when the customer tried to check a parcel.

Gemini:

1. Requested `classify_ticket_category`.
2. Received the classification result: `bug`.
3. Produced its final response without requesting `lookup_order_status`.

This demonstrated that Gemini could distinguish a software defect from an ordinary shipping enquiry and avoid an unnecessary tool call.

**Verification scope:** These two individual tickets were verified using live Gemini requests. A live batch execution across all 12 tickets has not been verified.

### Running an individual live demonstration

To reproduce the multi-round refund demonstration:

```cmd
python -m scripts.run_ticket_triage --mode live --ticket-ids TKT-002 --output-json reports\gemini-demo.json
```

To reproduce the tracking-page defect demonstration:

```cmd
python -m scripts.run_ticket_triage --mode live --ticket-ids TKT-012 --output-json reports\gemini-bug-demo.json
```

These commands make real Gemini API requests and may consume API quota.

## Technology Stack

### Backend

- Python
- FastAPI
- SQLAlchemy
- PostgreSQL
- Alembic
- Pydantic
- Google Gen AI SDK
- JWT authentication

### Frontend

- React
- TypeScript
- Vite
- React Router
- CSS

### Testing and quality

- pytest
- Vitest
- Ruff
- Bandit
- GitHub Actions

## Repository Structure

```text
ticketpilot/
├── backend/
│   ├── app/
│   │   ├── routes/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── tools/
│   └── tests/
├── data/
│   └── tickets.json
├── frontend/
│   └── src/
├── scripts/
│   └── run_ticket_triage.py
├── README.md
└── requirements.txt
```

## Getting Started

### Requirements

- Python 3.13 or a compatible supported Python version.
- Node.js and npm.
- PostgreSQL for database-backed application features.
- Gemini API configuration for live AI requests.

### 1. Clone the repository

```cmd
git clone https://github.com/steveviko/ticketpilot.git
cd ticketpilot
```

### 2. Create and activate a Python virtual environment

```cmd
python -m venv .venv
.venv\Scripts\activate
```

Install backend dependencies:

```cmd
python -m pip install -r requirements.txt
```

If you use the separate development requirements file:

```cmd
python -m pip install -r requirements-dev.txt
```

### 3. Configure environment variables

Create a local `.env` file using the variable names expected by the backend settings. Configure the database connection and authentication settings for local development.

For live Gemini requests, provide the Gemini API key using the environment variable expected by the Gemini service configuration.

Do not commit `.env` files, API keys, database passwords, JWT secrets, or other credentials.

### 4. Run database migrations

After configuring the local database:

```cmd
alembic upgrade head
```

### 5. Start the backend

From the repository root:

```cmd
python -m uvicorn backend.app.main:app --reload
```

The API documentation is available at:

```text
http://127.0.0.1:8000/docs
```

### 6. Start the frontend

Open a second CMD window:

```cmd
cd frontend
npm install
npm run dev
```

Use the local URL printed by Vite.

## Running Tests

Run the backend test suite from the repository root:

```cmd
python -m pytest backend\tests -v
```

Run the frontend test suite:

```cmd
cd frontend
npm test -- --run
```

Build the frontend:

```cmd
npm run build
```

Run Ruff on the relevant Week 2 implementation and tests:

```cmd
ruff check backend\app\services\gemini_service.py backend\app\tools\triage.py backend\tests\test_gemini_service.py backend\tests\test_triage_result.py
```

### Automated test reporting

The backend and frontend test counts above are generated automatically from JUnit XML reports produced by GitHub Actions.

The badges display passed, failed, and skipped tests separately. The total badge combines both test suites.

Badge data is published to the dedicated `badges` branch after pushes to `main`. Pull requests cannot publish or modify badge data.

If a test report is unavailable, the corresponding badge displays that status instead of retaining an outdated passing count.

## Security Notes

- Agent and customer authentication use separate authorization flows.
- Protected endpoints require valid authentication.
- Customer data must remain scoped to the authenticated customer.
- Internal ticket notes are intended for agents, not customer-facing responses.
- The refund eligibility tool is read-only and does not process refunds.
- Never commit API keys, database credentials, JWT secrets, or local environment files.
- Production logging should avoid exposing customer message contents, email addresses, credentials, or other sensitive data.

## Deployment

- Frontend: https://ticketpilot.pages.dev/
- Backend: https://ticketpilot-dauj.onrender.com/

Deployment configuration and environment variables must be maintained separately from local development settings.

## Project Status

- **Week 1 — LLM Function Calling:** Implemented.
- **Week 2 — Multi-Tool AI Ticket Triage:** Implementation and automated tests completed; 12-ticket offline mock demonstration passed.
- **Live Gemini multi-round execution:** Verified using TKT-002.
- **Live Gemini tool-selection restraint:** Verified using TKT-012.
- **Live Gemini batch execution across all 12 sample tickets:** Not yet verified.

## Repository

GitHub: https://github.com/steveviko/ticketpilot

## SkillMe AI Engineer Internship

This project was built during the remote [AI Engineer Internship](https://www.skill-me-intern.in/internships/ai-engineer?utm_source=github&utm_medium=readme&utm_campaign=project_readme) at [SkillMe](https://www.skill-me-intern.in/?utm_source=github&utm_medium=readme).

Each weekly milestone was developed and tested as part of the internship.

[![SkillMe AI Engineer Internship](https://img.shields.io/static/v1?label=SkillMe&message=AI%20engineer%20internship&color=4f46e5)](https://www.skill-me.in/portfolio.html?student_id=3781)

### Verified Proof of Work

[View SkillMe internship portfolio](https://www.skill-me.in/portfolio.html?student_id=3781)
