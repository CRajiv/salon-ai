# Salon AI — Intelligent Booking & Customer Support Agent

An intelligent, full-stack AI agent for salon appointment management and customer support, powered by local large language models and LangGraph.

Salon AI demonstrates how agentic AI can be integrated with traditional software architecture to perform real-world business operations while maintaining persistent state, human oversight, and reliable business logic.

## Features

- Natural language customer interactions
- Local LLM inference using Ollama
- LangGraph-based agent orchestration
- AI-powered tool calling
- Appointment availability checking
- Appointment booking, cancellation and rescheduling
- Human-in-the-loop booking confirmation
- Persistent conversation memory
- PostgreSQL database integration
- React-based user interface
- Automated agent testing
- Docker Compose infrastructure

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript |
| Backend | Python, FastAPI |
| Agent Framework | LangChain, LangGraph |
| LLM Runtime | Ollama |
| Database | PostgreSQL |
| Testing | pytest |
| Infrastructure | Docker Compose |

## Architecture

```mermaid
flowchart TD
    U[Customer] --> UI[React Frontend]
    UI --> API[FastAPI Backend]
    API --> AG[LangGraph Agent]
    AG <--> LLM[Ollama Local LLM]
    AG <--> MEM[Conversation Memory]
    AG <--> T[Business Tools]
    T <--> DB[(PostgreSQL)]
    AG <--> H[Human Confirmation]
```

## AI Engineering Concepts

This project demonstrates practical implementation of:

- Agentic AI workflows
- LLM tool calling
- Stateful agent orchestration
- Persistent conversation memory
- Human-in-the-loop execution
- Structured business operations
- Local model inference
- Automated agent evaluation

## Example Interactions

- "What services do you offer?"
- "Find an available haircut appointment tomorrow."
- "Book an appointment for Friday afternoon."
- "Reschedule my appointment."
- "Cancel my existing appointment."
- "What is your cancellation policy?"

## Getting Started

### Prerequisites

- Python
- Node.js
- Docker and Docker Compose
- Ollama
- Git

### Installation

Clone the repository and configure the environment variables using the provided `.env.example` file.

Install the required local language model and start the application services according to the project configuration.

## Testing

The project includes automated tests for agent behavior, tool execution and application functionality.

## Privacy

Salon AI supports local LLM inference without requiring a paid external LLM API.

This application is a demonstration project for a fictional salon.

## Future Enhancements

- Retrieval-Augmented Generation (RAG)
- Multi-agent collaboration
- Model Context Protocol (MCP) integration
- Advanced agent observability
- Cloud deployment

## Project Background

Salon AI was developed as a hands-on AI engineering project to explore the integration of large language models, agent orchestration, business tools and traditional full-stack software architecture.