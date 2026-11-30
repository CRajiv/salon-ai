
from langchain_core.messages import HumanMessage

from app.agent import agent
from app.tools import confirm_booking


messages = []

print("SalonAI Agent")
print("Type 'exit' to quit.")
print("Use /confirm TOKEN to confirm a proposed appointment.")

while True:
    question = input("\nYou: ").strip()

    if question.lower() == "exit":
        break

    if not question:
        continue

    # Booking confirmation is handled outside the LLM.
    if question.lower().startswith("/confirm "):
        token = question.split(maxsplit=1)[1]

        result = confirm_booking(token)

        if result.get("status") == "confirmed":
            response = (
                f"Booking confirmed! "
                f"Appointment ID: {result['appointment_id']}"
            )
        else:
            response = (
                f"Booking failed: {result.get('error')}"
            )

        print("\nAgent:", response)

        # Keep the outcome in conversation history.
        messages.append(HumanMessage(
            content=f"Application booking result: {response}"
        ))

        continue

    previous_count = len(messages)

    messages.append(HumanMessage(content=question))

    result = agent.invoke({"messages": messages})

    messages = result["messages"]

    print("\nAgent:", messages[-1].content)

    # Only display tool calls from the current turn.
    new_messages = messages[previous_count + 1:]

    for message in new_messages:
        if getattr(message, "tool_calls", None):
            for call in message.tool_calls:
                print(f"[Tool called: {call['name']}]")
                print(f"[Arguments: {call['args']}]")
