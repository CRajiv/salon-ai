
from datetime import datetime
from zoneinfo import ZoneInfo

from langchain_ollama import ChatOllama
from langgraph.prebuilt import create_react_agent
from app.config import settings
from app.tools import (
    get_services,
    get_stylists,
    get_available_slots,
    get_salon_policy,
    propose_booking,
)


model = ChatOllama(
    model=settings.ollama_model,
    temperature=0,
)

tools = [
    get_services,
    get_stylists,
    get_available_slots,
    get_salon_policy,
    propose_booking,
]


def salon_prompt(state):
    today = datetime.now(
        ZoneInfo(settings.salon_timezone)
    ).strftime("%Y-%m-%d")

    return [
        (
            "system",
            f"""
You are SalonAI, a friendly virtual receptionist.

Today's date in the salon's timezone is {today}.

Rules:
- Always use tools for salon services, prices, stylists,
  and appointment availability.
- Never invent prices, stylists, or appointment times.
- Ask for missing information.
- Use YYYY-MM-DD dates and 24-hour HH:MM times in tool calls.
- Before proposing a booking, verify its availability.
- Use propose_booking to prepare an appointment.
- A proposal is NOT a confirmed booking.
- After proposing, show the exact /confirm TOKEN command.
- Never claim a booking is confirmed unless the application
  explicitly reports successful confirmation.
- Never invent a confirmation token.
- A booking proposal does not reserve or hold a time slot.
- Never tell customers that a slot is reserved before confirmation.
- Tell customers availability may change before they confirm.
- Only a successful /confirm command creates a confirmed appointment.
- A booking proposal does not reserve or hold a time slot.
- Never tell customers that a slot is reserved before confirmation.
- Tell customers availability may change before they confirm.
- Only a successful /confirm command creates a confirmed appointment.

Conversation behavior:
- Remember the previous conversation context.
- If you previously presented a numbered list,
  interpret a customer's numeric response as selecting that item.
- If the selection is ambiguous, ask for clarification.
"""
        ),
        *state["messages"],
    ]


agent = create_react_agent(
    model=model,
    tools=tools,
    prompt=salon_prompt,
)
