from __future__ import annotations
import base64
import json
from typing import Any


from google.adk.agents.context import Context
from google.adk.apps.app import App
from google.adk.events.event import Event
from google.adk.events import RequestInput
from google.adk.workflow import Edge, Workflow, node
import google.generativeai as genai

from config import EXPENSE_THRESHOLD, MODEL

@node
def parse_expense(node_input: str):
    """Parse the incoming expense JSON event."""
    try:
        data = json.loads(node_input)
        if "data" in data:
            try:
                decoded = base64.b64decode(data["data"]).decode("utf-8")
                expense = json.loads(decoded)
            except Exception:
                expense = data["data"]
        else:
            expense = data
        yield Event(data=json.dumps(expense), state={"expense": expense})
    except Exception:
        yield Event(data=node_input, state={"expense": {"amount": 0}})


@node
def route_expense(ctx: Context, node_input: Any):
    """Route based on amount threshold."""

    expense = ctx.state.get("expense", {})

    try:
        amount = float(expense.get("amount", 0))
    except (TypeError, ValueError):
        amount = 0

    if amount < EXPENSE_THRESHOLD:
        yield Event(
            data=node_input,
            route="auto_approve"
        )
    else:
        yield Event(
            data=node_input,
            route="llm_review"
        )


@node
def auto_approve(ctx: Context, node_input: Any):
    """Auto-approve low-value expenses."""
    expense = ctx.state.get("expense", {})
    result = {"status": "AUTO_APPROVED", "expense": expense}
    msg = "AUTO-APPROVED: " + str(expense.get("description", "expense")) + " for $" + str(expense.get("amount", 0))
    yield Event(data=msg, state={"outcome": result})


@node
def llm_review(ctx: Context, node_input: Any):
    """Use Gemini to review high-value expenses for risk."""
    expense = ctx.state.get("expense", {})
    client = genai.GenerativeModel(MODEL)
    prompt = (
        "You are a corporate expense compliance officer.\n"
        "Review this expense and identify any risk factors:\n"
        + json.dumps(expense, indent=2)
        + "\nRespond with: RISK LEVEL (Low/Medium/High) and a brief explanation.\n"
        "End with: HUMAN REVIEW REQUIRED - please type approve or reject."
    )
    response = client.generate_content(prompt)
    yield Event(
        data=response.text,
        state={"llm_review": response.text, "awaiting_human": True}
    )

@node
def human_review(ctx: Context, node_input: Any):
    """Pause workflow and request human decision."""

    expense = ctx.state.get("expense", {})

    yield RequestInput(
        prompt=(
            f"""
Expense requires approval.

Description:
{expense.get("description")}

Amount:
${expense.get("amount")}

Type APPROVE or REJECT.
"""
        )
    )

@node
def human_review(ctx: Context, node_input: Any):
    """Pause workflow and request human decision."""

    expense = ctx.state.get("expense", {})

    yield RequestInput(
        prompt=(
            f"""
Expense requires approval.

Description:
{expense.get("description")}

Amount:
${expense.get("amount")}

Type APPROVE or REJECT.
"""
        )
    )

@node
def record_outcome(ctx: Context, node_input: Any):
    """Record the human decision."""

    decision = str(node_input).strip().lower()
    expense = ctx.state.get("expense", {})

    if ctx.state.get("awaiting_human"):

        if decision == "approve":
            status = "APPROVED"
            msg = (
                "APPROVED: "
                + str(expense.get("description", "expense"))
                + " for $"
                + str(expense.get("amount", 0))
            )

        elif decision == "reject":
            status = "REJECTED"
            msg = (
                "REJECTED: "
                + str(expense.get("description", "expense"))
                + " for $"
                + str(expense.get("amount", 0))
            )

        else:
            yield Event(
                data="Please enter APPROVE or REJECT"
            )
            return

        outcome = {
            "status": status,
            "expense": expense,
            "decision": decision,
        }

        yield Event(
            data=msg,
            state={"outcome": outcome}
        )

    else:
        yield Event(data=node_input)


root_agent = Workflow(
    name="expense_workflow",
    edges=[
        ("START", parse_expense),
        (parse_expense, route_expense),

        (
            route_expense,
            {
                "auto_approve": auto_approve,
                "llm_review": llm_review,
            },
        ),

        (llm_review, human_review),
        (human_review, record_outcome),
    ],
)

app = App(
    name="expense_agent",
    root_agent=root_agent,
)