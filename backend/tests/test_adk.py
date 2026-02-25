import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from adk import BidiStreamingAgent, LiveRequestQueue

@pytest.fixture
def mock_agent():
    with patch("adk.genai.Client") as mock_client:
        agent = BidiStreamingAgent(model="gemini-2.5-flash-native-audio-latest")
        agent.client = mock_client
        return agent

@pytest.mark.asyncio
async def test_live_request_queue():
    queue = LiveRequestQueue()
    # Test pushing multiple frames; it should only keep the latest one
    await queue.push("frame_1")
    await queue.push("frame_2")
    
    # get() should return the latest frame pushed before get was called
    item = await queue.get()
    assert item == "frame_2"

@pytest.mark.asyncio
async def test_bidi_streaming_agent_no_key():
    # Agent should raise error if starting stream without API key
    with patch("os.environ.get", return_value=None):
        agent = BidiStreamingAgent(model="test-model")
        with pytest.raises(ValueError, match="GEMINI_API_KEY is missing"):
            async for _ in agent.stream_responses():
                pass

@pytest.mark.asyncio
async def test_decode_frame(mock_agent):
    # Test that base64 data URLs are decoded properly
    b64_str = "data:image/jpeg;base64,aGVsbG8="
    decoded = mock_agent._decode_frame(b64_str)
    assert decoded == b"hello"
    
    # Test that plain strings are encoded to bytes
    plain_str = "hello"
    encoded = mock_agent._decode_frame(plain_str)
    assert encoded == b"hello"
    
    # Test that bytes pass through
    raw_bytes = b"hello"
    passed = mock_agent._decode_frame(raw_bytes)
    assert passed == b"hello"
