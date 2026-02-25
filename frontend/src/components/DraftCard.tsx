"use client";
import React from 'react';
import { CheckCircle2, XCircle, Image as ImageIcon, Video } from 'lucide-react';

interface DraftCardProps {
    asset: {
        id: number;
        type: string;
        title: string;
        time: string;
        status: string;
    };
    onApprove: () => void;
    onDiscard: () => void;
}

export default function DraftCard({ asset, onApprove, onDiscard }: DraftCardProps) {
    if (asset.status === 'approved') {
        return (
            <div className="bg-green-900/20 border border-green-800 rounded-xl p-4 flex items-center justify-between opacity-50 transition-all duration-500 mb-4">
                <div className="flex items-center gap-3">
                    <CheckCircle2 className="text-green-500" />
                    <span className="text-sm font-medium text-green-400">Published to Production</span>
                </div>
            </div>
        );
    }

    return (
        <div className="p-5 bg-slate-800 shadow-2xl rounded-xl border border-slate-700 hover:border-slate-600 transition-all duration-300 group hover:-translate-y-1 mb-4">
            <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                    {asset.type === 'Video' ? <Video size={16} className="text-purple-400" /> : <ImageIcon size={16} className="text-indigo-400" />}
                    <span className="text-xs font-bold uppercase tracking-widest text-slate-400">{asset.type}</span>
                </div>
                <span className="text-xs text-slate-500 font-medium">{asset.time}</span>
            </div>

            <div className="w-full h-36 bg-slate-900 rounded-lg mb-4 flex items-center justify-center border border-slate-700/50 overflow-hidden relative group-hover:border-slate-500/50 transition-colors">
                <div className="absolute inset-0 bg-gradient-to-tr from-indigo-500/10 to-purple-500/10" />
                <span className="text-slate-600 font-mono text-xs z-10">Generative Preview Loading...</span>
            </div>

            <h3 className="font-semibold text-slate-200 text-[15px] mb-5 leading-snug">{asset.title}</h3>

            <div className="flex gap-3">
                <button
                    onClick={onApprove}
                    className="flex-1 flex items-center justify-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold py-2.5 rounded-lg transition-all active:scale-95 shadow-lg shadow-indigo-600/20"
                >
                    <CheckCircle2 size={18} /> Approve/Post
                </button>
                <button
                    onClick={onDiscard}
                    className="px-4 flex items-center justify-center bg-slate-700 hover:bg-red-500/20 hover:text-red-400 text-slate-400 transition-all rounded-lg border border-transparent hover:border-red-500/50 active:scale-95"
                    title="Discard"
                >
                    <XCircle size={20} />
                </button>
            </div>
        </div>
    );
}
