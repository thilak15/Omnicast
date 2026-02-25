"use client";

import React, { useEffect, useRef, useState } from 'react';

interface LiveMonitorProps {
  onNewAsset?: (asset: any) => void;
}

export default function LiveMonitor({ onNewAsset }: LiveMonitorProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const captureVideoRef = useRef<HTMLVideoElement>(null); // Hidden video playing ahead of time
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const [isConnected, setIsConnected] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [isAudioPlaying, setIsAudioPlaying] = useState(false);
  const [videoFile, setVideoFile] = useState<File | null>(null);
  const [isPaused, setIsPaused] = useState(false);
  const [status, setStatus] = useState('Upload a video to begin');
  const [videoReady, setVideoReady] = useState(false);

  const wsRef = useRef<WebSocket | null>(null);
  const captureIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const onNewAssetRef = useRef(onNewAsset);
  onNewAssetRef.current = onNewAsset;

  // Audio — low-latency scheduling to prevent drift
  const audioContextRef = useRef<AudioContext | null>(null);
  const nextPlayTimeRef = useRef<number>(0);
  const audioChunkCountRef = useRef<number>(0);

  function getOrCreateAudioContext(): AudioContext {
    if (!audioContextRef.current || audioContextRef.current.state === 'closed') {
      audioContextRef.current = new AudioContext({ sampleRate: 24000 });
    }
    return audioContextRef.current;
  }

  function playPCMAudio(pcmData: ArrayBuffer) {
    const ctx = getOrCreateAudioContext();
    if (ctx.state === 'suspended') ctx.resume();

    const int16 = new Int16Array(pcmData);
    const float32 = new Float32Array(int16.length);
    for (let i = 0; i < int16.length; i++) float32[i] = int16[i] / 32768.0;

    const buf = ctx.createBuffer(1, float32.length, 24000);
    buf.getChannelData(0).set(float32);

    const src = ctx.createBufferSource();
    src.buffer = buf;
    src.connect(ctx.destination);

    const now = ctx.currentTime;

    // Graceful continuous drift correction:
    // If the audio queue is playing chunks that are exceptionally old (e.g. 1.0s behind real-time),
    // skip the pointer forward to "now" so the commentary catches up to the visual action.
    if (nextPlayTimeRef.current < now - 1.0) {
      nextPlayTimeRef.current = now;
    }

    // Standard tight queuing: always schedule starting exactly when the last one ends.
    // Ensure we don't schedule in the past if the queue drained completely.
    const start = Math.max(now, nextPlayTimeRef.current);
    src.start(start);

    // Update the pointer for the NEXT chunk
    nextPlayTimeRef.current = start + buf.duration;

    audioChunkCountRef.current += 1;
    if (audioChunkCountRef.current === 1) setIsAudioPlaying(true);
  }

  function stopAudio() {
    if (audioContextRef.current && audioContextRef.current.state !== 'closed') {
      audioContextRef.current.close();
    }
    audioContextRef.current = null;
    audioChunkCountRef.current = 0;
    nextPlayTimeRef.current = 0;
    setIsAudioPlaying(false);
  }

  // Track connection generation to discard stale audio
  const connectionGenRef = useRef<number>(0);

  function connectWebSocket() {
    // Fully stop everything from previous connection
    if (wsRef.current) { wsRef.current.close(); wsRef.current = null; }
    stopAudio();
    setVideoReady(false);

    // Increment generation — any audio from old gen is discarded
    connectionGenRef.current += 1;
    const thisGen = connectionGenRef.current;
    console.log(`[WS] Creating connection gen=${thisGen}`);

    const ws = new WebSocket('ws://localhost:8000/stream');
    ws.binaryType = 'arraybuffer';
    ws.onopen = () => { console.log(`[WS] Connected gen=${thisGen}`); setIsConnected(true); };
    ws.onclose = () => {
      console.log(`[WS] Closed gen=${thisGen}`);
      setIsConnected(false); setIsStreaming(false); setIsAudioPlaying(false);
    };
    ws.onmessage = (event) => {
      // Discard messages from old connections
      if (thisGen !== connectionGenRef.current) return;

      if (event.data instanceof ArrayBuffer) {
        playPCMAudio(event.data);
      } else {
        const text = event.data as string;
        if (text === '[SYNC]') {
          console.log('[SYNC] Commentary ready — starting video');
          setVideoReady(true);
          setStatus('🔊 Live AI commentary');

          // PLAY the visible video EXACTLY when the first audio plays!
          // This perfectly syncs the video action with the AI's delayed reaction.
          if (videoRef.current && videoRef.current.paused) {
            videoRef.current.play().catch(e => console.error("Auto-play blocked", e));
          }
          return;
        }
        try {
          const payload = JSON.parse(text);
          if (payload.type === "mcp_asset" && onNewAssetRef.current) onNewAssetRef.current(payload.data);
        } catch (e) {
          console.log("[WS]", text);
        }
      }
    };
    wsRef.current = ws;
  }

  function stopAll() {
    setIsStreaming(false);
    setIsPaused(true);
    setVideoReady(false);
    setStatus('⏸ Paused');
    if (videoRef.current) videoRef.current.pause();
    if (captureVideoRef.current) captureVideoRef.current.pause();
    if (captureIntervalRef.current) { clearInterval(captureIntervalRef.current); captureIntervalRef.current = null; }
    stopAudio();
    if (wsRef.current) { wsRef.current.close(); wsRef.current = null; }
  }

  function resumeAll() {
    if (!videoFile || !videoRef.current) return;
    setIsPaused(false);
    setStatus('Reconnecting...');
    connectWebSocket();
    // Resume BOTH videos from their current (desynced) positions
    videoRef.current.play();
    if (captureVideoRef.current) captureVideoRef.current.play();
    setTimeout(() => setIsStreaming(true), 1000);
  }

  // Cleanup on unmount only
  useEffect(() => {
    return () => { if (wsRef.current) wsRef.current.close(); stopAudio(); };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!videoFile || !videoRef.current) return;
    setIsPaused(false);
    setVideoReady(false);
    setStatus('Loading video & connecting to Gemini...');
    connectWebSocket();

    const video = videoRef.current;
    const captureVideo = captureVideoRef.current;
    if (!captureVideo) return;

    video.srcObject = null;
    captureVideo.srcObject = null;

    const objUrl = URL.createObjectURL(videoFile);
    video.src = objUrl;
    captureVideo.src = objUrl;

    video.loop = false;
    captureVideo.loop = false;

    // The hidden video plays IMMEDIATELY to start feeding frames to the AI
    captureVideo.onloadeddata = () => {
      setStatus('Analyzing first frames... commentary starting soon');
      captureVideo.play().catch(e => console.error(e));
      setIsStreaming(true);
    };

    // The VISIBLE video (`videoRef`) explicitly DOES NOT PLAY yet.
    // It waits for the `[SYNC]` message from the websocket.
  }, [videoFile]); // eslint-disable-line react-hooks/exhaustive-deps

  // Frame capture — sends at 4fps for Gemini analysis
  useEffect(() => {
    if (captureIntervalRef.current) { clearInterval(captureIntervalRef.current); captureIntervalRef.current = null; }
    if (!isStreaming || isPaused) return;
    captureIntervalRef.current = setInterval(() => {
      if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
      const canvas = canvasRef.current;
      const captureVideo = captureVideoRef.current; // Read from hidden video
      if (canvas && captureVideo && !captureVideo.paused && !captureVideo.ended) {
        const ctx = canvas.getContext('2d');
        if (ctx) {
          ctx.drawImage(captureVideo, 0, 0, canvas.width, canvas.height);
          wsRef.current.send(canvas.toDataURL('image/jpeg', 0.85));
        }
      }
    }, 250);
    return () => { if (captureIntervalRef.current) { clearInterval(captureIntervalRef.current); captureIntervalRef.current = null; } };
  }, [isStreaming, isPaused]);

  return (
    <div className="w-full h-full flex flex-col relative bg-slate-950">
      {/* Controls */}
      <div className="absolute top-4 left-4 z-50 flex items-center gap-3">
        <label className="bg-indigo-600 hover:bg-indigo-700 text-white text-xs px-3 py-1.5 rounded cursor-pointer transition-colors shadow-lg border border-indigo-500 font-semibold">
          Upload Video
          <input type="file" accept="video/*" className="hidden"
            onChange={(e) => { if (e.target.files?.[0]) { setIsStreaming(false); setVideoFile(e.target.files[0]); } }} />
        </label>
        {isStreaming && !isPaused && (
          <button onClick={stopAll}
            className="bg-red-600 hover:bg-red-700 text-white text-xs px-3 py-1.5 rounded transition-colors shadow-lg border border-red-500 font-semibold">
            ⏹ Stop
          </button>
        )}
        {isPaused && videoFile && (
          <button onClick={resumeAll}
            className="bg-green-600 hover:bg-green-700 text-white text-xs px-3 py-1.5 rounded transition-colors shadow-lg border border-green-500 font-semibold">
            ▶ Resume
          </button>
        )}
      </div>

      <canvas ref={canvasRef} width={640} height={480} className="hidden" />

      {/* Hidden capture video for the broadcast buffer */}
      <video ref={captureVideoRef} muted playsInline className="hidden" />

      {/* Video area */}
      <div className="flex-1 w-full h-full flex items-center justify-center overflow-hidden relative bg-black">
        <video ref={videoRef} className="w-full h-full object-contain" muted playsInline />

        {/* Overlay hides video until SYNC */}
        {!videoReady && (
          <div className="absolute inset-0 bg-slate-950 flex items-center justify-center z-10">
            <div className="text-center">
              {!videoFile ? (
                <div className="text-slate-500 text-xl font-mono">Upload a video to begin</div>
              ) : (
                <div className="flex flex-col items-center gap-4">
                  <div className="w-10 h-10 border-4 border-indigo-500 border-t-transparent rounded-full animate-spin" />
                  <div className="text-indigo-400 text-lg font-mono">{status}</div>
                  <div className="text-slate-600 text-sm">Video will start when commentary is ready</div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Status */}
        <div className="absolute top-4 right-4 z-20 bg-black/70 px-4 py-2 rounded-lg text-sm font-mono flex items-center gap-3 backdrop-blur shadow-2xl border border-slate-700">
          <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-400 animate-pulse' : 'bg-red-500'}`} />
          <span className={isConnected ? "text-slate-200" : "text-slate-400"}>
            {isPaused ? 'PAUSED' : videoReady ? 'LIVE' : isConnected ? 'PREPARING' : 'OFFLINE'}
          </span>
          {isAudioPlaying && videoReady && (
            <div className="text-emerald-400 border-l border-slate-600 pl-3 flex items-center gap-1">
              <span className="inline-block w-1.5 h-1.5 bg-emerald-400 rounded-full animate-pulse" />
              AI VOICE LIVE
            </div>
          )}
        </div>
      </div>

      {/* Bottom bar */}
      <div className="h-14 bg-slate-900 border-t border-slate-800 px-5 flex items-center gap-4">
        <div className="text-slate-500 font-bold uppercase tracking-wider text-xs flex items-center gap-2">
          Commentary
          {isAudioPlaying && <span className="inline-block w-2 h-2 bg-red-500 rounded-full animate-pulse" />}
        </div>
        <div className="text-slate-400 text-sm">{status}</div>
      </div>
    </div>
  );
}
