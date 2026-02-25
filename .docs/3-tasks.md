# Omnicast Project Tasks

Below is the atomic, sequential checklist for building the Omnicast system, starting with the foundational backend architecture and moving towards full integration.

## Phase 1: Backend Foundation & WebSocket Setup
- [x] **Task 1.1:** Initialize the Python FastAPI project structure and core dependencies (`fastapi`, `uvicorn`, `websockets`).
- [x] **Task 1.2:** Implement the core WebSocket endpoint in FastAPI to accept incoming streaming video frames.
- [x] **Task 1.3:** Create a simple mock HTML/JS client to connect to the FastAPI WebSocket, send dummy frames, and establish bidirectional communication.
- [x] **Task 1.4:** **[TESTING MANDATE]** Write `pytest` unit tests validating the core WebSocket connection and frame ingestion endpoints.

## Phase 2: Core AI Orchestration (ADK & Audio)
- [x] **Task 2.1:** Integrate the Google Agent Development Kit (ADK) and instantiate the Bidi-streaming Agent targeting `gemini-live-2.5-flash-native-audio`.
- [x] **Task 2.2:** Connect the FastAPI WebSocket receiver to the ADK `LiveRequestQueue` to pipe frames directly to the model.
- [x] **Task 2.3:** Implement the ADK streaming receiver to capture the raw PCM audio response from Gemini.
- [x] **Task 2.4:** Integrate `pydub` (or `numpy`) to dynamically mix the incoming PCM commentary stream with the stadium crowd `.wav` noise file.
- [x] **Task 2.5:** Route the final mixed audio stream back through the WebSocket downlink to the client.
- [x] **Task 2.6:** **[TESTING MANDATE]** Write `pytest` unit tests mocking the ADK agent to validate the audio mixing and returning WebSocket pipeline.

## Phase 3: Frontend Director's Dashboard (Next.js)
- [x] **Task 3.1:** Initialize the Next.js React frontend application and configure UI libraries.
- [x] **Task 3.2:** Build the Left Panel "Live Monitor" and establish the React-side WebSocket connection to the FastAPI backend.
- [x] **Task 3.3:** Implement the **3-Second Broadcast Buffer**: create a local client-side queue that intentionally delays video playback by 3000ms.
- [x] **Task 3.4:** Implement real-time audio playback using the HTML5 Web Audio API, ensuring it syncs perfectly with the buffered video feed.

## Phase 4: MCP Server Infrastructure (Tool Isolation)
- [x] **Task 4.1:** Establish a FastMCP server boilerplate project structure for offloaded tools.
- [x] **Task 4.2:** Build the **GenMedia MCP Server**, creating mock endpoints/wrappers for Veo (video) and Nano Banana (images).
- [x] **Task 4.4:** Build the **Social Media MCP Engine**, implementing logic to format metadata into social threads.
- [x] **Task 4.5:** Create Dockerfiles for each of the three MCP servers in preparation for Google Cloud Run deployment.


## Phase 5: Asynchronous Triggering & UI Inbox
- [x] **Task 5.1:** Implement the `after_tool_callback` within the FastAPI ADK agent to intercept tool calls without pausing the live stream.
- [x] **Task 5.2:** Write the asynchronous HTTP/RPC dispatchers to correctly route intercepted tool calls to the respective FastMCP servers.
- [x] **Task 5.3:** Build the Right Panel "Asset Inbox" in the Next.js UI to receive responses from the MCP servers.
- [x] **Task 5.4:** Implement the "Draft Cards" UI components with "Approve/Post" and "Discard" interactive states.

## Phase 6: End-to-End Polish & Deployment
- [x] **Task 6.1:** Conduct an end-to-end local integration test using a recorded video file as the simulated live feed.
- [x] **Task 6.2:** Fine-tune the 3-second buffer and audio mixing algorithms based on local latency observations.
- [x] **Task 6.3:** Final code review against the `constitution.md` mandates before deploying the backend, frontend, and MCP containers.
