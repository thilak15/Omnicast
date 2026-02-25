"use client";
import React, { useState } from 'react';
import LiveMonitor from '@/components/LiveMonitor';
import AssetInbox from '@/components/AssetInbox';

export default function Home() {
  const [assets, setAssets] = useState<any[]>([
    { id: 1, type: "Graphic", title: "Quarterback Telestrator Analysis", time: "10s ago", status: "pending" },
  ]);

  const handleNewAsset = (mcpAssetResult: any) => {
    // Transform backend MCP format into Frontend DraftCard format
    const newAsset = {
      id: Date.now(),
      type: mcpAssetResult.asset_type || 'Unknown Asset',
      title: "New AI Generated " + mcpAssetResult.asset_type,
      time: "Just now",
      status: "pending",
      url: mcpAssetResult.url || null
    };
    setAssets(prev => [newAsset, ...prev]);
  };

  const handleApprove = (id: number) => {
    setAssets(assets.map(a => a.id === id ? { ...a, status: 'approved' } : a));
  };
  const handleDiscard = (id: number) => {
    setAssets(assets.filter(a => a.id !== id));
  };

  return (
    <main className="min-h-screen bg-slate-950 text-slate-50 flex flex-col font-sans">
      <header className="border-b border-slate-800 bg-slate-900 px-8 py-5 flex items-center justify-between shadow-sm z-20 relative">
        <div className="absolute inset-0 bg-gradient-to-r from-red-500/5 to-transparent pointer-events-none" />
        <div className="flex items-center space-x-4 relative z-10">
          <div className="w-3 h-3 rounded-full bg-red-500 animate-pulse shadow-[0_0_10px_rgba(239,68,68,0.6)]" />
          <h1 className="text-2xl font-bold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-white to-slate-400">Omnicast Director</h1>
        </div>
      </header>

      <div className="flex-1 flex overflow-hidden p-6 gap-6 relative">
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[800px] bg-indigo-500/10 blur-[120px] rounded-full pointer-events-none" />

        {/* Left Panel - Live Monitor */}
        <div className="flex-1 flex flex-col bg-slate-900 rounded-2xl border border-slate-800 shadow-2xl overflow-hidden relative z-10">
          <div className="p-4 border-b border-slate-800 bg-slate-900/90 backdrop-blur z-20 flex justify-between items-center">
            <h2 className="font-semibold text-slate-200 tracking-wide text-sm uppercase">Live Monitor</h2>
          </div>
          <div className="flex-1 relative bg-black">
            <LiveMonitor onNewAsset={handleNewAsset} />
          </div>
        </div>

        {/* Right Panel - Asset Inbox */}
        <div className="w-[420px] flex flex-col bg-slate-900 rounded-2xl border border-slate-800 shadow-2xl overflow-hidden relative z-10">
          <div className="p-4 border-b border-slate-800 bg-slate-900/90 backdrop-blur z-20 flex justify-between items-center">
            <h2 className="font-semibold text-slate-200 tracking-wide text-sm uppercase">Asset Inbox</h2>
            <span className="bg-indigo-500/20 text-indigo-300 text-xs px-2.5 py-1 rounded-full font-bold">{assets.length} items</span>
          </div>
          <div className="flex-1 overflow-y-auto p-5 custom-scrollbar">
            <AssetInbox assets={assets} onApprove={handleApprove} onDiscard={handleDiscard} />
          </div>
        </div>
      </div>
    </main>
  );
}
