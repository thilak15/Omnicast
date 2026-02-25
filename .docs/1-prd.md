### 1. Core Features & Capabilities

- **Live AI Commentary:** Ingests live video, analyzes the action natively using the Gemini Multimodal Live API (`gemini-live-2.5-flash-native-audio`), and generates an ongoing, dynamic audio play-by-play stream perfectly synced with the game.
- **Dynamic Audio Mixing:** Programmatically overlays the AI-generated commentary on top of a looping ambient stadium crowd noise file. Volume scales based on the excitement of the play.
- **Automated Highlight Reels:** Maintains a rolling 15-second video buffer. Upon detecting a major event, it clips the buffer, prepends a stylized AI-generated video bumper (powered by Veo), and sends it to the dashboard.
- **Visual Analytics Generation:** Automatically generates "Telestrator" breakdown diagrams or stylized player trading cards for standout moments using Gemini's native text-to-image capabilities (powered by Nano Banana).
- **Human-in-the-Loop Approval:** Holds all generated media (reels, graphics, tweets) in an inbox for a human director to approve or discard before publishing.

---

### 2. User Interface: The "Director's Dashboard"

The UI will be a split-screen web application acting as a live control room.

- **Left Panel (Live Monitor):** Displays the artificially delayed video feed synced flawlessly with the AI commentary and mixed crowd noise. A live text transcript scrolls beneath the video.
- **Right Panel (Asset Inbox):** A feed of modular "Draft Cards." When the background MCP servers generate a highlight reel, a Telestrator graphic, or a social media post, it appears here.
- **Approval Controls:** Each Draft Card features a prominent green "Approve/Post" button and a red "Discard" button.

---

### 3. System Architecture & Data Flow (Performance Protection)

Omnicast relies on a bidirectional streaming architecture combined with asynchronous microservices to prevent the live broadcast from lagging.

- **The Ingestion & Upstream:** The React UI ingests a silent live video feed and sends frames via a persistent **WebSocket** connection to the Python Backend.
- **The Brain (ADK):** The Python Backend uses the **Google Agent Development Kit (ADK)** to push these frames into a `LiveRequestQueue`. The Gemini Live API analyzes the frames natively.
- **The Downstream (Audio):** Gemini streams back raw PCM audio (the commentary) through the WebSocket. The backend mixes it with crowd noise and pushes it to the UI.
- **Tool Isolation (The MCP Decoupling):** We strictly isolate media generation from the live loop. When the AI detects a major play, it fires a lightweight JSON tool call. The main AI immediately goes back to calling the game, while the isolated MCP servers asynchronously generate the heavy media and push it to the UI inbox.

---

### 4. The Complete Tech Stack & Frameworks

**Frontend (The Director's UI)**

- **Framework:** React (via Next.js) for a highly reactive split-screen dashboard.
- **Communication:** HTML5 `WebSocket` API for real-time video/audio streaming.

**Backend (The Streaming Hub)**

- **Framework:** Python with FastAPI (utilizing native `asyncio` and WebSockets).
- **Audio Mixing:** Python library `pydub` or `numpy` to merge the AI voice PCM stream with the stadium crowd `.wav` file in real-time.

**AI & Agent Orchestration (The Core)**

- **Model:** `gemini-2.5-flash-native-audio-latest` (via Gemini Multimodal Live API).
- **Configuration:** Locked to single prebuilt voice (`Charon`) with `ContextWindowCompression` active to maintain an unlimited session duration without timeouts.
- **Orchestration:** Google ADK building a `BidiStreamingAgent`. Uses `send_client_content` to process frames sequentially. The pipeline actively waits for the model's `turn_complete` event before sending the next frame to guarantee zero audio overlap and a clean single-voice output.
- **Tooling:** Intercepts generation requests via async HTTP triggers to MCP servers for media generation.

**External Tools (Custom MCP Servers on Cloud Run)**
We are *building custom* Model Context Protocol (MCP) servers using the Python FastMCP SDK to wrap our external APIs and logic. We will deploy these to Google Cloud Run to handle offloaded tasks:

1. **GenMedia MCP Server:** We will build this server to execute Gemini's interleaved output requests (securely wrapping the API calls to trigger the Veo model for video bumpers or the Nano Banana model for Telestrator graphics).
2. **Social Media MCP Engine:** We will build this server to format play metadata into ready-to-publish social threads and route them to the React UI WebSocket.

**Development Tooling (Spec-Driven Workflow)**

- **Google Antigravity IDE:** The primary development environment, utilizing its "Agent Manager" to run parallel AI coding agents.
- **GitHub Spec Kit:** Used to maintain project architecture and enforce development rules via a `constitution.md` file, ensuring the Antigravity agents build the exact architecture defined in this document.

---

### 5. The "Zero Latency" Strategy (Broadcast Buffer)

To ensure the audio strictly matches the video without noticeable AI generation lag:

1. **The Ingestion:** Backend receives raw video.
2. **The Processing:** Frames sent to Gemini (~500ms-1000ms AI processing time).
3. **The Buffer:** The React frontend artificially delays the video playback to the user by **3 seconds**.
4. **The Sync:** The backend has a 3-second head start to generate the audio, mix it, and send it to the frontend, syncing the AI's reaction perfectly with the moment the viewer sees the play.