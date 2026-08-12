"use client";

import React, { useState } from "react";
import { SecurityEvent, Alert } from "../types/security";

interface EventDetailModalProps {
  item: SecurityEvent | Alert | null;
  onClose: () => void;
}

export const EventDetailModal: React.FC<EventDetailModalProps> = ({ item, onClose }) => {
  const [copied, setCopied] = useState<boolean>(false);

  if (!item) return null;

  const isAlert = "alert_id" in item;
  const rawJson = JSON.stringify(item, null, 2);

  const handleCopy = () => {
    navigator.clipboard.writeText(rawJson);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const getSeverityBadge = (sev: string) => {
    const s = sev.toLowerCase();
    if (s === "critical") return "bg-red-500/20 text-red-400 border-red-500/40";
    if (s === "high") return "bg-orange-500/20 text-orange-400 border-orange-500/40";
    if (s === "warning") return "bg-amber-500/20 text-amber-400 border-amber-500/40";
    return "bg-emerald-500/20 text-emerald-400 border-emerald-500/40";
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-fade-in">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl shadow-2xl max-w-2xl w-full overflow-hidden flex flex-col max-h-[85vh]">
        {/* Modal Header */}
        <div className="p-5 border-b border-slate-800 flex items-center justify-between bg-slate-950/50">
          <div className="flex items-center gap-3">
            <span className={`px-2.5 py-0.5 rounded text-xs font-bold uppercase border ${getSeverityBadge(item.severity)}`}>
              {item.severity}
            </span>
            <div>
              <h3 className="text-base font-bold text-white">
                {isAlert ? (item as Alert).rule_name : (item as SecurityEvent).event_type.replace("_", " ")}
              </h3>
              <p className="text-xs text-slate-400 font-mono">
                ID: {isAlert ? (item as Alert).alert_id : (item as SecurityEvent).event_id}
              </p>
            </div>
          </div>

          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
          >
            ✕
          </button>
        </div>

        {/* Modal Content / Payload */}
        <div className="p-5 overflow-y-auto space-y-4 font-mono text-xs">
          {/* Metadata Highlights */}
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 p-3 rounded-xl bg-slate-950 border border-slate-800/80">
            <div>
              <span className="text-[10px] text-slate-500 uppercase block">IP Address</span>
              <span className="text-indigo-400 font-bold">
                {isAlert ? (item as Alert).related_ip_address || "N/A" : (item as SecurityEvent).ip_address}
              </span>
            </div>
            <div>
              <span className="text-[10px] text-slate-500 uppercase block">Timestamp</span>
              <span className="text-slate-300">
                {isAlert ? (item as Alert).detected_at : (item as SecurityEvent).timestamp}
              </span>
            </div>
            <div>
              <span className="text-[10px] text-slate-500 uppercase block">Category</span>
              <span className="text-slate-300 capitalize">
                {isAlert ? (item as Alert).alert_type : (item as SecurityEvent).source}
              </span>
            </div>
          </div>

          {/* JSON Inspector Header & Copy */}
          <div className="flex items-center justify-between pt-2">
            <span className="text-xs font-bold text-slate-300 uppercase tracking-wider font-sans">
              Raw Payload Inspector (JSON)
            </span>
            <button
              onClick={handleCopy}
              className="px-2.5 py-1 rounded-lg text-[11px] font-mono bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-all"
            >
              {copied ? "✓ Copied" : "Copy Payload"}
            </button>
          </div>

          {/* JSON Code View */}
          <pre className="p-4 rounded-xl bg-slate-950 border border-slate-800 text-emerald-400 overflow-x-auto font-mono text-[11px] leading-relaxed">
            {rawJson}
          </pre>
        </div>

        {/* Modal Footer */}
        <div className="p-4 border-t border-slate-800 bg-slate-950/50 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-1.5 rounded-xl text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-all"
          >
            Close Inspector
          </button>
        </div>
      </div>
    </div>
  );
};
