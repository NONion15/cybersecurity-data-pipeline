"use client";

import React from "react";
import { ConnectionState, HealthStatus } from "../types/security";

interface HeaderProps {
  connectionStatus: ConnectionState;
  health: HealthStatus | null;
  lastUpdated: string;
  isPaused: boolean;
  onTogglePause: () => void;
  onManualRefresh: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  connectionStatus,
  health,
  lastUpdated,
  isPaused,
  onTogglePause,
  onManualRefresh,
}) => {
  return (
    <header className="bg-slate-900/80 backdrop-blur-md border-b border-slate-800/80 sticky top-0 z-30 px-4 sm:px-6 py-3.5">
      <div className="max-w-7xl mx-auto flex flex-col md:flex-row md:items-center justify-between gap-4">
        {/* Brand & System Title */}
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-blue-600 to-indigo-600 flex items-center justify-center shadow-lg shadow-blue-900/30 border border-blue-400/20">
            <svg
              className="w-5 h-5 text-white"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"
              />
            </svg>
          </div>

          <div>
            <div className="flex items-center gap-2.5">
              <h1 className="text-lg font-bold tracking-tight text-white">
                Real-Time Cyber Threat Intelligence
              </h1>
              <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 uppercase tracking-wider">
                SIEM Ops v1.0
              </span>
            </div>
            <p className="text-xs text-slate-400 font-normal">
              Continuous Event Ingestion · Schema Validation · HDFS Storage · Rule Detection
            </p>
          </div>
        </div>

        {/* Status Badges & Controls */}
        <div className="flex flex-wrap items-center gap-3">
          {/* Storage Mode Badge */}
          {health && (
            <div className="hidden sm:flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-950 border border-slate-800 text-xs font-mono text-slate-300">
              <span className="text-slate-500">Storage:</span>
              <span className="text-cyan-400 font-semibold uppercase">
                {health.storage_mode}
              </span>
            </div>
          )}

          {/* Connection Status Badge */}
          <div className="flex items-center gap-2 px-3 py-1 rounded-lg bg-slate-950 border border-slate-800 text-xs">
            <span
              className={`w-2 h-2 rounded-full ${
                connectionStatus === "connected"
                  ? "bg-emerald-500 animate-pulse"
                  : connectionStatus === "reconnecting"
                  ? "bg-amber-500 animate-ping"
                  : "bg-red-500"
              }`}
            />
            <span
              className={`font-mono text-xs capitalize font-medium ${
                connectionStatus === "connected"
                  ? "text-emerald-400"
                  : connectionStatus === "reconnecting"
                  ? "text-amber-400"
                  : "text-red-400"
              }`}
            >
              {connectionStatus}
            </span>
            <span className="text-slate-700">|</span>
            <span className="text-slate-400 font-mono text-[11px]">
              {lastUpdated}
            </span>
          </div>

          {/* Stream Controls */}
          <div className="flex items-center gap-1.5 bg-slate-950 p-1 rounded-lg border border-slate-800">
            <button
              onClick={onTogglePause}
              title={isPaused ? "Resume Live Stream" : "Pause Live Stream"}
              className={`px-2.5 py-1 rounded-md text-xs font-medium transition-all flex items-center gap-1.5 ${
                isPaused
                  ? "bg-amber-500/20 text-amber-300 border border-amber-500/40"
                  : "text-slate-300 hover:text-white hover:bg-slate-800"
              }`}
            >
              {isPaused ? (
                <>
                  <svg className="w-3.5 h-3.5" fill="currentColor" viewBox="0 0 24 24">
                    <path d="M8 5v14l11-7z" />
                  </svg>
                  <span>Paused</span>
                </>
              ) : (
                <>
                  <svg className="w-3.5 h-3.5 text-emerald-400" fill="currentColor" viewBox="0 0 24 24">
                    <path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z" />
                  </svg>
                  <span>Live</span>
                </>
              )}
            </button>

            <button
              onClick={onManualRefresh}
              title="Manual Refresh (Hotkey: R)"
              className="p-1 rounded-md text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
            </button>
          </div>
        </div>
      </div>
    </header>
  );
};
