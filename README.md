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

### Sample ticket dataset

The batch demonstration uses `data/tickets.json`, which contains 12 fictional support tickets. Each ticket includes:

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
| `classify_ticket_category` | Classifies the primary issue as `billing`, `shipping`, `bug`, or `other`. |
| `lookup_order_status` | Retrieves the current sample status of an order. |
| `check_refund_eligibility` | Checks whether a sample order meets the demonstration refund policy. |

The refund tool only checks eligibility. It does not issue refunds or change order records.

The classifier uses application-side keyword rules. Its precedence rules and tool descriptions help distinguish the customer's primary issue from secondary details. For example, a broken tracking page should be treated as a software defect when the customer is reporting a page failure, rather than automatically being treated as a shipping-status request.

### Multi-round tool-calling workflow

The triage service:

1. Receives the ticket content.
2. Sends the ticket and tool declarations to Gemini.
3. Executes requested functions in the backend.
4. Sends function results back to Gemini.
5. Continues the conversation when the model requests additional tools.
6. Stops when the model returns a final response or the safety limit is reached.
7. Returns the category, tools executed, and drafted reply.

```text
Ticket
  |
  v
Gemini triage request
  |
  v
Model requests tool(s)
  |
  v
Backend executes tool(s)
  |
  v
Tool results returned to Gemini
  |
  +------> More tool calls? ------> Execute next round
  |
  v
Final response
  |
  v
Category + tools called + drafted reply
```

### Safety limit

The multi-round loop has a configurable maximum number of tool-call rounds. The default limit is five.

If the model continues requesting tools after the limit is reached, the service stops the loop, logs a warning, and returns a manual-review response. This prevents an uncontrolled function-calling cycle.

### Batch demonstration

Run the offline batch demonstration from the repository root:

```cmd
python -m scripts.run_ticket_triage --mode mock
```

The mock mode runs all 12 sample tickets without making Gemini API requests. It demonstrates the dataset loader, deterministic classification and tool-selection rules, result formatting, and batch reporting.

The mock demonstration reported:

- 12 tickets processed.
- 12 categories produced.
- 12 draft replies produced.
- 12 out of 12 expected categories matched.
- No tickets left for manual review in that mock run.

Examples of multi-tool selection in the mock demonstration include:

- `TKT-002` and `TKT-003`: category classification followed by refund-eligibility checking.
- `TKT-005`: category classification followed by order-status lookup.
- `TKT-012`: classified as a software defect without performing an unnecessary order-status lookup.

**Important:** These are offline mock-mode results. They demonstrate the local batch runner and deterministic tool-selection logic; they are not evidence of live Gemini reasoning over all 12 tickets.

### Optional live Gemini mode

The batch runner also provides a live mode:

```cmd
python -m scripts.run_ticket_triage --mode live
```

Live mode requires valid Gemini API configuration in the local environment and makes real API requests. It may incur API usage or charges depending on the configured account.

Live batch execution has not yet been verified as part of the reported results. Do not interpret the mock-mode output as a live Gemini run.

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
- **Week 2 — Multi-Tool AI Ticket Triage:** Implementation and automated tests completed; offline mock batch demonstration passed.
- **Live Gemini batch execution across all sample tickets:** Not yet verified.

## Repository

GitHub: https://github.com/steveviko/ticketpilot

## SkillMe AI Engineer Internship

This project was built during the remote [AI Engineer Internship](https://www.skill-me-intern.in/internships/ai-engineer?utm_source=github&utm_medium=readme&utm_campaign=project_readme) at [SkillMe](https://www.skill-me-intern.in/?utm_source=github&utm_medium=readme).

Each weekly milestone was developed and tested as part of the internship.

[![SkillMe AI Engineer Internship](https://img.shields.io/static/v1?label=SkillMe&message=AI%20engineer%20internship&color=4f46e5)](https://www.skill-me-intern.in/portfolio.html?student_id=3781)

### Verified Proof of Work

[View SkillMe internship portfolio](https://www.skill-me-intern.in/portfolio.html?student_id=3781)
