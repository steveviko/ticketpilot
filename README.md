# TicketPilot — AI-Powered Customer Support Agent

[![TicketPilot CI](https://github.com/steveviko/ticketpilot/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/steveviko/ticketpilot/actions/workflows/ci.yml)
![Backend Tests](https://img.shields.io/badge/backend_tests-187_passed-brightgreen)
![Frontend Tests](https://img.shields.io/badge/frontend_tests-24_passed-brightgreen)
![Total Tests](https://img.shields.io/badge/automated_tests-211_passed-brightgreen)

TicketPilot is an AI-powered customer support application built with Python, FastAPI, Google Gemini, and PostgreSQL.

The project explores how Large Language Models (LLMs) can use function calling to interact with application logic, retrieve structured information, and generate responses grounded in application data.

## Week 1: LLM Function Calling

The first development milestone implements an order status lookup tool using the Google Gemini API and the Google Gen AI Python SDK.

### Learning Objectives

- Connect a Python application to an LLM using an API.
- Define Python functions as callable tools.
- Describe tools using function declarations and JSON schemas.
- Inspect model-generated function calls.
- Execute requested functions using Python.
- Return function results to the LLM.
- Generate natural-language responses grounded in tool results.
- Handle unknown orders and invalid function arguments.

## How Function Calling Works

TicketPilot implements the following workflow:

1. A customer asks about an order.
2. The application sends the message and tool declaration to Gemini.
3. Gemini requests the `lookup_order_status` function when appropriate.
4. The application extracts the function name and arguments.
5. Python executes the corresponding function.
6. The application sends the function result back to Gemini.
7. Gemini generates a natural-language response based on the returned data.

### Function Calling Flow

```text
Customer Message
       |
       v
Python Application
       |
       v
Google Gemini API
       |
       v
Function Call Request
       |
       v
Function Handler
       |
       v
lookup_order_status()
       |
       v
Order Data
       |
       v
Function Response
       |
       v
Google Gemini API
       |
       v
Final Natural-Language Response
```

## Available Tool

### `lookup_order_status(order_id: str) -> dict`

Retrieves an order's current status using its unique order ID.

The function uses a local Python dictionary containing five sample orders:

| Order ID | Status |
|---|---|
| ORD-1001 | Shipped |
| ORD-1002 | Processing |
| ORD-1003 | Delivered |
| ORD-1004 | Pending |
| ORD-1005 | Cancelled |

For an unknown order ID, the function returns `found: false` and a `null` status rather than inventing order information.

## Technology Stack

- **Python 3.13** — Application logic.
- **FastAPI** — Backend API framework.
- **Google Gemini API** — Language model and function calling.
- **Google Gen AI SDK** — Python integration with Gemini.
- **Pydantic** — Data validation and schemas.
- **SQLAlchemy** — Database interaction.
- **PostgreSQL** — Relational database.
- **pytest** — Automated testing.

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/steveviko/ticketpilot.git
cd ticketpilot
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

Windows Command Prompt:

```cmd
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a reference.

Configure the required values:

- `GEMINI_API_KEY`
- `DB_USER`
- `DB_PASSWORD`
- `DB_HOST`
- `DB_PORT`
- `DB_NAME`
- `JWT_SECRET_KEY`

Obtain a Gemini API key through [Google AI Studio](https://aistudio.google.com/).

Never commit your `.env` file or expose API credentials publicly.

### 5. Run database migrations

```bash
alembic upgrade head
```

This prepares the database schema.

### 6. Start the backend

```bash
uvicorn backend.app.main:app --reload
```

The API documentation is available at:

http://127.0.0.1:8000/docs

The chat endpoint is:

`POST /api/v1/chat`

It requires an authenticated agent.

## Running Tests

Run the complete backend test suite:

```bash
python -m pytest backend/tests -q
```

Run the Week 1 function-calling tests specifically:

```bash
python -m pytest backend/tests/test_gemini_service.py backend/tests/test_function_handler.py backend/tests/test_orders.py -q
```

The Gemini service tests use mocked responses to verify function calling and response handling without requiring live Gemini API requests.

## Security

- Store API keys and credentials in environment variables.
- Keep `.env` excluded from version control.
- Never hardcode API keys in application code.
- Do not commit database credentials or JWT secrets.
- Use environment-specific configuration for development and production.

See [SECURITY.md](SECURITY.md) for security reporting and handling information.

## Project Status

**Week 1 — LLM Function Calling:** Implemented.

The initial milestone establishes the function-calling workflow, including tool declaration, function execution, tool-response handling, and final natural-language response generation.

TicketPilot is being developed incrementally, with automated tests used to validate application behaviour.

## Repository

[GitHub — TicketPilot](https://github.com/steveviko/ticketpilot)

## License

See [LICENSE](LICENSE).

## Internship

This project was built during the remote [AI engineer internship](https://www.skill-me-intern.in/internships/ai-engineer?utm_source=github&utm_medium=readme&utm_campaign=project_readme) at [SkillMe](https://www.skill-me-intern.in/?utm_source=github&utm_medium=readme). Each weekly milestone was reviewed and approved by the SkillMe team.

[![SkillMe AI engineer internship](https://img.shields.io/static/v1?label=SkillMe&message=AI%20engineer%20internship&color=4f46e5)](https://www.skill-me-intern.in/portfolio.html?student_id=3781)

Verified Proof of Work: https://www.skill-me-intern.in/portfolio.html?student_id=3781
