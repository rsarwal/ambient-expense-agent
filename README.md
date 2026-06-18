# Ambient Expense Approval Agent

An AI-powered expense approval workflow built using Google Agent Development Kit (ADK) and Gemini.

## Overview

This project automates corporate expense approvals using a workflow-based architecture.

- Expenses under $100 are automatically approved.
- Expenses of $100 or more are reviewed by Gemini for risk assessment.
- High-value expenses are routed to a human reviewer for final approval or rejection.
- Workflow state is maintained throughout the approval process.

## Features

- Rule-based expense routing
- Gemini-powered risk analysis
- Human-in-the-loop approval workflow
- Event-driven architecture
- Configurable approval threshold
- Pub/Sub-compatible JSON event ingestion

## Workflow

```text
Expense Submitted
        ↓
Parse Expense
        ↓
Threshold Check

 < $100            >= $100
    ↓                  ↓
Auto Approve      Gemini Review
                        ↓
                 Human Approval
                        ↓
                  Final Outcome
```

## Example Input

```json
{
  "amount": 500,
  "description": "Hotel stay"
}
```

## Example Outcome

```json
{
  "status": "APPROVED",
  "expense": {
    "amount": 500,
    "description": "Hotel stay"
  },
  "decision": "approve"
}
```

## Tech Stack

- Python
- Google Agent Development Kit (ADK)
- Gemini
- GitHub
- Event-driven workflows

## Project Structure

```text
expense_agent/
├── agent.py
├── config.py
└── workflow logic
```

## Future Enhancements

- PII redaction (SSN and credit card masking)
- Prompt injection detection
- Audit logging
- Production deployment on Google Cloud
