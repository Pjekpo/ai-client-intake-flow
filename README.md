# AI Client Intake Flow

An AI client intake system for **Upward Forge**. The AI triage API is live, the RPA flow runs end to end, and the Microsoft Power Platform front end is designed and documented, ready to build.

The design: enquiries come in through a **Power Apps** form or a **Copilot Studio** agent and land in a **SharePoint** list. A **Power Automate** cloud flow sends each one through a **custom connector** to a **FastAPI + OpenAI** service, which classifies it, scores the lead, summarises it and drafts a reply. The flow writes the results back to the list and emails the draft to me with buttons, and nothing reaches the client until I approve it. A **Power Automate for desktop** flow (RPA) then types the triaged leads into a legacy CRM that has no API.

## Demo

The desktop flow (RPA) running in Power Automate for desktop. It opens the legacy CRM, waits for the page, types in each triaged lead, skips the spam enquiry and logs the duplicate the CRM rejects.

![Power Automate for desktop typing triaged enquiries into the legacy CRM](docs/media/rpa-demo.gif)

[Watch it as an MP4](docs/media/rpa-demo.mp4) (33 seconds)

## Status

| Part | Status |
|---|---|
| Triage API (FastAPI + OpenAI) | **Live** on Render, deployed only after the GitHub Actions checks pass |
| Desktop flow (RPA) and demo legacy CRM | **Working.** Run end to end in Power Automate for desktop on Windows: 4 leads entered, spam skipped, duplicate rejected and logged. The CRM page is served by the API, and the flow's browser scripts also run against it in CI |
| Custom connector | **Generated and validated** as OpenAPI 2.0 from the API models. Not yet imported into Power Platform |
| Power Apps form | **Designed.** Pasteable YAML, validated against Microsoft's published schema. Not yet built in a tenant |
| SharePoint list, cloud flow, Copilot Studio agent | **Designed**, with step-by-step build guides. Not yet built in a tenant |

The designed parts need a Microsoft 365 work account and Power Platform licences, so they haven't been deployed.

```mermaid
flowchart LR
    A[Power Apps<br/>canvas form] --> L[(SharePoint list<br/>Client Enquiries)]
    B[Copilot Studio agent<br/>FAQ + agent flow] --> L
    L -->|item created| F[Power Automate<br/>cloud flow]
    F -->|custom connector| API[Triage API<br/>FastAPI + OpenAI]
    API -->|category, score,<br/>summary, draft| F
    F -->|update item| L
    F -->|draft + buttons| P[Owner's inbox]
    P -->|Send reply| C[Client]
    L -->|export| R[Desktop flow RPA]
    R --> CRM[Legacy CRM<br/>no API]
    classDef designed stroke-dasharray: 5 5
    class A,B,L,F,P designed
```

Solid boxes are built and tested. Dashed boxes are designed, with build guides in `power-platform/`.

## What's in the repo

| Folder | What it is |
|---|---|
| `intake/` | Triage API: FastAPI, Pydantic, OpenAI Structured Outputs, rule-based fallback, guardrails |
| `tests/` | 56 pytest tests: API, guardrails, connector contract, Power Apps YAML, desktop flow scripts |
| `power-platform/connector/` | Custom connector (OpenAPI 2.0), generated from the API models |
| `power-platform/sharepoint/` | List schema for **Client Enquiries** |
| `power-platform/power-apps/` | Canvas form as pasteable Power Apps YAML, validated against Microsoft's schema |
| `power-platform/power-automate/` | Cloud flow design and build guide with every expression |
| `power-platform/copilot-studio/` | Agent instructions, FAQ knowledge source, agent flow steps |
| `power-platform/desktop-flow/` | RPA flow, demo legacy CRM page and sample data |
| `docs/setup-accounts.md` | Which Microsoft accounts and trials are needed, and why |

## Tech stack

- **Built and running:** Python, FastAPI, Pydantic, OpenAI Responses API with Structured Outputs, pytest, Playwright, Docker, GitHub Actions, Render, Power Automate for desktop (RPA flow), JavaScript.
- **Designed:** Power Apps (canvas, Power Fx), Power Automate cloud flows, custom connectors (OpenAPI 2.0), Copilot Studio, SharePoint, Office 365 Outlook.

## How the triage works

`POST /v1/triage` takes the enquiry and returns:

- **category**: AI automation, AI chatbot or agent, AI workshop or training, Existing client support, Partnership or supplier, Out of scope, or Spam
- **urgency** (High, Medium, Low), **lead_score** (0 to 100), **summary**, stated **budget** and **timeline**, **suggested_next_step**
- **reply_subject**, **reply_body_text** and **reply_body_html**: a drafted reply, signed off automatically
- **review_html**: a ready-made email for the owner with the summary, flags, draft and original message
- **needs_human_review** with **review_reasons**

If no OpenAI key is set, or the OpenAI call fails or times out, a rule-based engine produces the same fields, so a caller always gets a usable result.

## Responsible AI

In the API (built and tested):
- **Prompt injection:** the enquiry goes to the model as data inside tags it can't close, and a separate check flags instructions hidden in a message, even if the model misses them.
- **No invented promises:** the model is told never to quote prices, timescales or guarantees, and a check flags any draft that mentions money or makes a promise anyway.
- **Data minimisation:** the email address and phone number are never sent to OpenAI, requests use `store: false`, and logs hold no names, emails or message text.
- **Sensitive data:** card numbers, National Insurance numbers, passwords and health details in a message are flagged for review.

In the Power Platform design:

- **A person approves every reply.** The cloud flow drafts and emails the draft to the owner; it never sends to a client on its own.
- **Grounded agent:** the Copilot Studio agent is set to answer only from the FAQ, with ungrounded responses turned off.

## Run the API locally

```bash
pip install -e ".[dev]"
cp .env.example .env          # set INTAKE_API_KEY, and OPENAI_API_KEY if you want the AI engine
uvicorn intake.app:app_factory --factory --reload
curl -X POST localhost:8000/v1/triage -H "X-API-Key: <your key>" -H "Content-Type: application/json" \
  -d '{"name":"Sarah Jones","email":"sarah@example.com","message":"Could AI automate our booking emails?"}'
```

Set `INTAKE_ENABLE_DOCS=true` to get Swagger UI at `/docs`.

## Deploy

1. In Render: **New > Blueprint**, pick this repo. `render.yaml` creates a free Docker web service in Frankfurt.
2. In the service's **Environment** tab, add `OPENAI_API_KEY` (and `BOOKING_LINK` if you have one). Copy the generated `INTAKE_API_KEY` for the connector.
3. Check `https://<service>.onrender.com/health` returns `{"status":"ok","ai_enabled":true}`.

Render deploys only after the GitHub Actions checks pass. On the free plan the service sleeps after 15 minutes without traffic and takes about a minute to wake.

## Power Platform build guides

These parts are designed but not yet built in a tenant. To build them, follow these in order. Each folder has its own README with the exact steps.

1. [Accounts, trials and the solution](docs/setup-accounts.md)
2. [SharePoint list](power-platform/sharepoint/README.md)
3. [Custom connector](power-platform/connector/README.md)
4. [Power Apps form](power-platform/power-apps/README.md)
5. [Cloud flow](power-platform/power-automate/README.md)
6. [Copilot Studio agent](power-platform/copilot-studio/README.md)
7. [Desktop flow (RPA)](power-platform/desktop-flow/README.md)

When it all works, export the **Upward Forge Intake** solution and commit the zip to `power-platform/solution/`.

## Tests

```bash
pytest
```

The tests cover the API (auth, validation, rate limiting, body size, OpenAI and fallback paths), the guardrails, the connector contract (the committed OpenAPI file must match the models and validate as OpenAPI 2.0), the Power Apps YAML (validated against Microsoft's published schema, every referenced control and list column must exist), and the desktop flow (its four browser scripts run against the legacy CRM page in headless Chromium, including a script-injection attempt). CI also builds the Docker image and smoke-tests it.

## PL-900 coverage

| PL-900 skill area (as of 24 July 2026) | Where the design covers it |
|---|---|
| Business value of Power Platform | The whole intake process, from enquiry to approved reply |
| Manage the Power Platform environment | Environments, solutions and publishers, standard vs premium vs custom connectors, SharePoint as the data source |
| Power Apps | Canvas app, SharePoint data source, Power Fx (`Patch`, `IfError`, `IsMatch`, `Notify`, `Reset`) |
| Power Automate | Automated cloud flow, conditions, switch, Try and Catch scopes, email with options, desktop flow (RPA) |
| Copilot Studio agents | Instructions, knowledge source, agent flow as a tool, generative orchestration, testing, trial publishing limits |

## Licence

MIT
