"use client";
import React, { useState } from 'react';
import DraftCard from './DraftCard';

interface AssetInboxProps {
    assets: any[];
    onApprove: (id: number) => void;
    onDiscard: (id: number) => void;
}

export default function AssetInbox({ assets, onApprove, onDiscard }: AssetInboxProps) {
    return (
        <div className="space-y-4">
            {assets.length === 0 ? (
                <div className="text-center text-slate-500 py-10 font-medium">Inbox is empty</div>
            ) : null}

            {assets.map(asset => (
                <DraftCard
                    key={asset.id}
                    asset={asset}
                    onApprove={() => onApprove(asset.id)}
                    onDiscard={() => onDiscard(asset.id)}
                />
            ))}
        </div>
    );
}
