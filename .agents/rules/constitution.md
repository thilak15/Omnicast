---
trigger: always_on
---

# Omnicast Project Constitution

## 1. Core Tech Stack
* **Backend:** Python (FastAPI, WebSockets).
* **Frontend:** React (Next.js) using standard hooks.
* **Deployment:** Google Cloud Run (containerized via Docker).

## 2. Architecture Mandates
* **Real-Time Streaming:** Use bidirectional WebSockets for all live video/audio streaming. NEVER use standard HTTP REST endpoints for the live feed.
* **AI Orchestration:** Use the Google Agent Development Kit (ADK) Bidi-streaming Agent for core logic.
* **Latency Management:** Implement a 3-second artificial "Broadcast Buffer" on the frontend video player to allow backend processing time.

## 3. Tool Isolation (Crucial)
* All media generation, database querying, and external API calls MUST be decoupled from the main AI loop. 
* Build custom Model Context Protocol (MCP) servers using the FastMCP SDK to handle these tools (GenMedia, Stats/Memory, Social Engine).

## 4. Testing & Quality
* All backend endpoints and WebSocket connections must have corresponding `pytest` unit tests written and verified before moving to the next task.