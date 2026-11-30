# Salon AI — Intelligent Booking & Customer Support Agent

A full-stack, intelligent AI agent for salon appointment management and customer support, powered by local large language models, LangGraph, FastAPI, PostgreSQL and Angular.

Salon AI demonstrates how agentic AI can be integrated with traditional software architecture to perform real-world business operations while maintaining persistent conversation state, human oversight and reliable business logic.

## Overview

Salon AI is an AI-powered virtual assistant for a fictional hair salon. Customers can interact with the agent using natural language to explore salon services, check appointment availability, book appointments, reschedule existing appointments, cancel bookings and receive customer support.

Unlike a traditional chatbot, Salon AI can interact with backend business tools, retrieve information from a database and execute business operations through stateful agent workflows.

The application supports local LLM inference through Ollama without requiring paid external LLM APIs.

## Key Features

### AI Agent Capabilities

- Natural language understanding and interaction
- Local LLM inference using Ollama
- LangGraph-based agent orchestration
- Intelligent tool selection and execution
- Stateful conversation management
- Persistent conversation memory
- Human-in-the-loop booking confirmation
- Multi-turn conversations
- Context-aware customer support

### Appointment Management

- Browse salon services
- Retrieve service pricing
- Check appointment availability
- Book appointments
- Reschedule existing appointments
- Cancel appointments
- Answer salon-related questions

### Application Capabilities

- Angular-based frontend
- FastAPI REST backend
- PostgreSQL database integration
- Persistent business and conversation data
- Automated agent testing
- Docker Compose infrastructure
- Local AI model execution

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | Angular, TypeScript |
| Backend | Python, FastAPI |
| Data Validation | Pydantic |
| AI Agent Framework | LangGraph |
| LLM Integration | LangChain |
| LLM Runtime | Ollama |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| Testing | pytest |
| Infrastructure | Docker, Docker Compose |
| Version Control | Git, GitHub |

## System Architecture

```mermaid
flowchart TD
    U[Customer] --> UI[Angular Frontend]
    UI <--> API[FastAPI Backend]
    API <--> AG[LangGraph Agent]

    AG <--> LLM[Ollama Local LLM]
    AG <--> MEM[Persistent Conversation Memory]
    AG <--> TOOLS[Business Tools]
    AG <--> HITL[Human-in-the-Loop]

    TOOLS --> S1[Salon Services]
    TOOLS --> S2[Appointment Availability]
    TOOLS --> S3[Booking Management]
    TOOLS --> S4[Customer Support]

    S1 <--> DB[(PostgreSQL)]
    S2 <--> DB
    S3 <--> DB
```

## Agent Workflow

The agent interprets customer requests, determines the appropriate business tools, executes operations and generates contextual responses.

```mermaid
flowchart TD
    START([Customer Message]) --> A[Load Conversation State]
    A --> B[LLM Request Analysis]
    B --> C{Tool Required?}

    C -->|No| R[Generate Response]
    C -->|Yes| D{Confirmation Required?}

    D -->|Yes| E[Request Human Confirmation]
    E --> F{Customer Approved?}

    F -->|Yes| G[Execute Business Tool]
    F -->|No| R

    D -->|No| G
    G --> H[Process Tool Result]
    H --> B

    R --> I[Persist Conversation State]
    I --> END([Return Response])
```

## AI Engineering Concepts

This project demonstrates the practical implementation of several important agentic AI concepts.

| Concept | Implementation |
|---|---|
| Local LLM Integration | Running language models locally using Ollama |
| Tool Calling | Connecting language models to executable business functions |
| Agent Orchestration | Managing stateful workflows using LangGraph |
| Conversation Memory | Preserving context across multiple interactions |
| Persistence | Storing application and conversation data |
| Human-in-the-Loop | Requiring customer confirmation before booking |
| Business Integration | Connecting AI agents with backend business operations |
| Structured Data | Validating application and tool inputs |
| Agent Testing | Testing agent behavior and business operations |
| Local AI Infrastructure | Running the application without mandatory cloud AI services |

## Example Conversations

### Explore Salon Services

**Customer:** What services do you offer?

**Agent:** Retrieves available salon services and provides relevant information about pricing and services.

### Check Appointment Availability

**Customer:** Do you have any haircut appointments available tomorrow afternoon?

**Agent:** Checks appointment availability and presents available time slots.

### Book an Appointment

**Customer:** Book a haircut for Friday at 3 PM.

**Agent:** Checks availability, presents booking details and requests confirmation before completing the appointment.

### Reschedule an Appointment

**Customer:** Can you move my appointment to Saturday morning?

**Agent:** Retrieves the appointment and checks alternative availability before processing the rescheduling request.

### Cancel an Appointment

**Customer:** I would like to cancel my upcoming appointment.

**Agent:** Identifies the appointment and processes the cancellation through the appropriate business workflow.

## Human-in-the-Loop

Salon AI incorporates human oversight into its booking workflow.

```mermaid
sequenceDiagram
    actor Customer
    participant Agent as AI Agent
    participant Tools as Business Tools
    participant DB as PostgreSQL

    Customer->>Agent: Book an appointment
    Agent->>Tools: Check availability
    Tools->>DB: Retrieve available slots
    DB-->>Tools: Available slots
    Tools-->>Agent: Availability results
    Agent-->>Customer: Present booking details
    Customer->>Agent: Confirm booking
    Agent->>Tools: Create appointment
    Tools->>DB: Save appointment
    DB-->>Tools: Booking result
    Tools-->>Agent: Booking successful
    Agent-->>Customer: Appointment confirmation
```

This approach demonstrates how AI-driven workflows can combine autonomous decision-making with explicit human approval.

## Getting Started

### Prerequisites

Ensure the following software is installed on your local machine:

- Git
- Python
- Node.js and npm
- Angular CLI
- Docker and Docker Compose
- Ollama
- PostgreSQL, if running outside Docker

### Clone the Repository

```bash
git clone https://github.com/CRajiv/salon-ai.git
cd salon-ai
```

### Configure Environment Variables

Create the required environment configuration using the project's environment template.

Configure the following settings as required:

- PostgreSQL connection
- Ollama endpoint
- Local LLM model
- Backend application settings
- Frontend API endpoint

Do not commit sensitive credentials or environment-specific secrets.

### Local LLM Setup

Install Ollama from:

https://ollama.com

Download the language model configured for the application.

Ensure Ollama is running before starting the AI agent backend.

### Database Setup

Start PostgreSQL using the provided Docker Compose configuration.

Apply the required database migrations and initialize the application data according to the backend configuration.

### Backend Setup

Navigate to the backend directory, create and activate a Python virtual environment, install the project dependencies and start the FastAPI application.

### Frontend Setup

Navigate to the Angular frontend directory and install the dependencies.

```bash
npm install
```

Start the Angular development server using the project's configured start command.

```bash
npm start
```

### Docker Compose

The project includes Docker Compose configuration for managing local infrastructure and application dependencies.

```bash
docker compose up -d
```

Check the running services:

```bash
docker compose ps
```

Stop the services:

```bash
docker compose down
```

## Testing

Salon AI includes automated tests to validate application functionality and AI agent behavior.

The testing strategy focuses on:

- Agent tool selection
- Tool execution
- Appointment booking workflows
- Appointment cancellation and rescheduling
- Conversation state management
- Human-in-the-loop confirmation
- Business logic validation
- Error handling

Run the Python test suite from the configured backend environment:

```bash
pytest
```

## Security and Privacy

Salon AI is designed as a local AI application.

- LLM inference is performed locally through Ollama.
- Business data is stored in PostgreSQL.
- Booking operations require human confirmation.
- Environment-specific credentials should remain outside version control.
- No mandatory external LLM API subscription is required.

This project uses a fictional salon business and is intended for educational and demonstration purposes.

## Design Principles

- Separate AI orchestration from business logic.
- Use deterministic backend functions for business operations.
- Treat the database as the source of truth.
- Preserve conversation state across interactions.
- Require human approval for sensitive operations.
- Prefer local AI inference where practical.
- Design modular and testable application components.
- Avoid relying on LLM-generated information for transactional data.

## Future Enhancements

- Retrieval-Augmented Generation (RAG)
- Vector database integration
- Semantic search for salon knowledge
- Multi-agent architecture
- Model Context Protocol (MCP) integration
- Advanced agent observability and tracing
- Automated LLM evaluation
- Voice-based customer interactions
- Email and SMS appointment notifications
- Calendar integration
- Advanced analytics dashboard
- Cloud deployment

## Project Background

Salon AI is the first project in a hands-on AI engineering learning journey focused on building practical, intelligent and autonomous software systems.

The project explores how traditional enterprise software engineering practices can be combined with modern agentic AI technologies to build applications that go beyond conversational interfaces and perform meaningful business operations.

The primary objective is to gain practical experience in:

- AI agent development
- Large language model integration
- Agent orchestration
- Tool calling
- Persistent agent memory
- Human-in-the-loop workflows
- AI application architecture
- Automated agent testing
- Local AI infrastructure

## Development Roadmap

- [x] Local LLM integration using Ollama
- [x] LangGraph agent orchestration
- [x] AI tool calling
- [x] PostgreSQL database integration
- [x] Conversation memory and persistence
- [x] Human-in-the-loop booking confirmation
- [x] Angular frontend
- [x] Booking, cancellation and rescheduling
- [x] Automated agent testing
- [x] Docker Compose setup
- [ ] Retrieval-Augmented Generation
- [ ] Multi-agent collaboration
- [ ] Advanced AI observability
- [ ] Cloud deployment

## Acknowledgments

This project is built using open-source technologies, including:

- [Angular](https://angular.dev/)
- [Python](https://www.python.org/)
- [FastAPI](https://fastapi.tiangolo.com/)
- [LangChain](https://www.langchain.com/)
- [LangGraph](https://github.com/langchain-ai/langgraph)
- [Ollama](https://ollama.com/)
- [PostgreSQL](https://www.postgresql.org/)
- [Docker](https://www.docker.com/)

---


## Application Screenshots

### Angular User Interface

The Salon AI application provides a conversational
interface for salon customers.

![Salon AI Home](docs/screenshots/home.png)

### AI Agent Conversation

Natural language interaction powered by LangGraph
and Ollama local LLM.

![AI Agent Chat](docs/screenshots/agent-chat.png)

### Appointment Availability

Real-time appointment availability retrieved through
AI agent tool calling.

![Availability](docs/screenshots/availability.png)

### Human-in-the-Loop Confirmation

The agent requests explicit customer approval before
completing an appointment booking.

![Booking Confirmation](docs/screenshots/booking.png)

---

**Salon AI — Combining traditional software engineering with agentic artificial intelligence.**