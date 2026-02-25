# Omnicast Technical Architecture

## 1. System Overview
Omnicast is a real-time, AI-driven sports commentary and broadcasting acceleration system. It leverages bidirectional streaming with the Gemini Multimodal Live API to provide zero-latency audio play-by-play, while stringently isolating heavy media generation tasks to asynchronous Model Context Protocol (MCP) servers. This dual-track architecture guarantees that the fast live-streaming loop is never blocked by compute-intensive asset creation.

## 2. Real-Time Streaming & WebSocket Data Flow
The core of Omnicast must maintain a flawless continuous connection to both the raw game feed and the viewer UI.

1. **Ingestion:** The Next.js React frontend captures a silent live video feed.
2. **Uplink:** The frontend extracts video frames and streams them continuously to the Python FastAPI backend via a persistent HTML5 `WebSocket` connection.
3. **The Brain:** The FastAPI backend receives the incoming frames and rapidly pipes them into the core orchestration layer.
4. **Downlink:** Simultaneously, the orchestration layer streams raw PCM audio back to the FastAPI server.
5. **Mixing:** The backend dynamically mixes the returning AI voice stream with a looping stadium crowd `.wav` file, scaling volume based on play excitement.
6. **Delivery:** The mixed audio is streamed back to the React frontend through the same WebSocket connection.
7. **The Broadcast Buffer:** To ensure perfect sync, the frontend intentionally delays video playback by exactly **3 seconds**. The backend uses this 3-second "head start" to process, generate, mix, and deliver the audio so it aligns flawlessly with the visual action the viewer sees.

## 3. ADK Queue Integration (The Core Loop)
The core AI orchestration utilizes the Google Agent Development Kit (ADK) to build a BidiStreamingAgent fueled by `gemini-2.5-flash-native-audio-latest`.

* **Configuration:** Locked to a single prebuilt voice (`Charon`) to ensure consistent broadcast persona. Utilizes `ContextWindowCompression` with a sliding window (e.g. 12000 trigger / 2000 target tokens) to proactively manage context size, allowing the session to run indefinitely without hitting timeout limits.
* **LiveRequestQueue & Synchronization:** Incoming video frames from the WebSocket are aggressively pruned so only the latest frame is kept (`LiveRequestQueue`). The agent sends frames sequentially via `send_client_content`. Critically, the sender **waits indefinitely for the model's `turn_complete` signal** before sending the next frame. This guarantees only one frame is in flight at a time, completely eliminating overlapping or parallel audio streams.
* **Tool Interception:** When the model decides to invoke a tool (e.g., `generate_telestrator`), an async HTTP trigger is fired to the isolated MCP servers. The main loop instantly resumes commentary while the MCP server processes the heavy workload asynchronously.

## 4. MCP Server Deployment and Triggering
To adhere to strict tool isolation and prevent stream degradation, all media generation and external API interactions are offloaded to specialized servers using the Model Context Protocol (MCP).

### MCP Deployment Strategy
* Built using the Python FastMCP SDK.
* Completely decoupled from the FastAPI streaming server.
* Containerized via Docker.
* Deployed as independent, scalable microservices on **Google Cloud Run**.

### Trigger Lifecycle
1. The ADK `after_tool_callback` detects a tool invocation (e.g., `generate_telestrator`).
2. The callback immediately fires an asynchronous HTTP/RPC request to the corresponding Cloud Run MCP server.
3. The main AI loop continues its sub-second video processing.
4. The MCP server processes the heavy workload (image generation, DB queries, video clipping).
5. Upon completion, the MCP server pushes the generated asset back to the main backend (or directly via a secondary WebSocket) to be surfaced in the UI's "Asset Inbox" as a Draft Card for human approval.

### Dedicated MCP Servers
* **GenMedia MCP Server:** Wraps the external high-fidelity APIs. Triggers Veo for 15-second highlight video bumpers or Nano Banana for Telestrator graphical overlays.
* **Social Media MCP Engine:** Wraps formatting and syndication logic. Transforms play metadata into multi-platform social media threads and routes them to the Director's Dashboard.
