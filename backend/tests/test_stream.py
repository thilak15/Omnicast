import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch
from main import app

client = TestClient(app)

def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert "Omnicast Backend Streaming Hub" in response.text

@patch("main.BidiStreamingAgent.stream_responses")
@patch("main.BidiStreamingAgent.start", new_callable=AsyncMock)
def test_websocket_stream(mock_start, mock_stream):
    # Mock stream_responses to yield async chunks simulating Gemini Live output
    async def mock_generator():
        yield b"[SYNC]"
        yield b"MOCK_AUDIO"
    
    mock_stream.return_value = mock_generator()
    
    with client.websocket_connect("/stream") as websocket:
        # Send a dummy frame
        websocket.send_text("test_frame")
        
        # The frontend expects [SYNC] as a text message
        response1 = websocket.receive_text()
        assert response1 == "[SYNC]"
        
        # The frontend expects Audio as raw bytes
        response2 = websocket.receive_bytes()
        assert response2 == b"MOCK_AUDIO"
