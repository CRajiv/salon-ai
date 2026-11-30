
from threading import Lock
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from langchain_core import messages
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field

from app.agent import agent
from app.tools import confirm_booking
from app.tools import booking_proposals
from app.tools import current_session_id
from fastapi.middleware.cors import CORSMiddleware
from app.tools import booking_proposals, proposal_lock
from app.database import SessionLocal
from app.models import Stylist, Service

app = FastAPI(
    title="SalonAI API",
    description="AI-powered salon appointment assistant",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


# Local development only.
# Conversations disappear when the server restarts.
conversations = {}
conversation_lock = Lock()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    session_id: str | None = None


class BookingProposalResponse(BaseModel):
    token: str
    stylist_id: int
    stylist_name: str
    service_id: int
    service_name: str
    start_local: str



class ChatResponse(BaseModel):
    session_id: str
    response: str
    booking_proposal: BookingProposalResponse | None = None


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "SalonAI",
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    message = request.message.strip()

    if not message:
        raise HTTPException(
            status_code=422,
            detail="Message cannot be empty.",
        )

    session_id = request.session_id or uuid4().hex

    # Retrieve the conversation history.
    with conversation_lock:
        if request.session_id and session_id not in conversations:
            raise HTTPException(
                status_code=404,
                detail="Conversation session not found.",
            )

        messages = list(conversations.get(session_id, []))

    # Add the new customer message.
    messages.append(HumanMessage(content=message))

    context_token = current_session_id.set(session_id)

    try:
        result = agent.invoke({
            "messages": messages,
        })
    except Exception as exc:
        import logging

        logging.exception("SalonAI chat failed")

        raise HTTPException(
            status_code=503,
            detail="SalonAI is temporarily unavailable.",
        ) from exc
    finally:
        current_session_id.reset(context_token)

    updated_messages = result["messages"]
    response_text = updated_messages[-1].content


    
    booking_proposal = None
    proposal_data = None

    # Copy the latest proposal for this session while holding the lock.
    with proposal_lock:
        for token, proposal in reversed(
            list(booking_proposals.items())
        ):
            if proposal.get("session_id") == session_id:
                proposal_data = {
                    "token": token,
                    **proposal,
                }
                break

    # Query PostgreSQL outside the proposal lock.
    if proposal_data is not None:
        with SessionLocal() as db:
            stylist = db.get(
                Stylist,
                proposal_data["stylist_id"],
            )
            service = db.get(
                Service,
                proposal_data["service_id"],
            )

            if stylist is not None and service is not None:
                booking_proposal = BookingProposalResponse(
                    token=proposal_data["token"],
                    stylist_id=stylist.id,
                    stylist_name=stylist.name,
                    service_id=service.id,
                    service_name=service.name,
                    start_local=str(
                        proposal_data["start_local"]
                    ),
                )


    # Save the conversation for the next request.
    with conversation_lock:
        conversations[session_id] = updated_messages

    return ChatResponse(
        session_id=session_id,
        response=response_text,
        booking_proposal=booking_proposal,
    )


class ConfirmBookingRequest(BaseModel):
    session_id: str
    token: str = Field(min_length=1)


class ConfirmBookingResponse(BaseModel):
    status: str
    appointment_id: int | None = None
    message: str | None = None
    error: str | None = None


@app.post(
    "/bookings/confirm",
    response_model=ConfirmBookingResponse,
)
def confirm_appointment(request: ConfirmBookingRequest):
    # Validate that the conversation exists.
    with conversation_lock:
        if request.session_id not in conversations:
            raise HTTPException(
                status_code=404,
                detail="Conversation session not found.",
            )

    token = request.token.strip().upper()

    with conversation_lock:
        proposal = booking_proposals.get(token)

        if proposal is None:
            raise HTTPException(
                status_code=404,
                detail="Confirmation token is invalid or expired.",
            )

        if proposal.get("session_id") != request.session_id:
            raise HTTPException(
                status_code=403,
                detail="Confirmation token does not belong to this session.",
            )

    result = confirm_booking(
    token,
    session_id=request.session_id,
)

    if result.get("error") == (
    "Confirmation token does not belong to this session."
):
        raise HTTPException(
            status_code=403,
            detail=result["error"],
        )

    if result.get("status") == "confirmed":
        response = (
            f"Booking confirmed! "
            f"Appointment ID: {result['appointment_id']}"
        )
    else:
        response = (
            f"Booking failed: {result.get('error')}"
        )

    # Preserve the outcome in the conversation history.
    with conversation_lock:
        conversations[request.session_id].append(
            HumanMessage(
                content=f"Application booking result: {response}"
            )
        )

    return ConfirmBookingResponse(
        status=result.get("status", "failed"),
        appointment_id=result.get("appointment_id"),
        message=result.get("message"),
        error=result.get("error"),
    )
