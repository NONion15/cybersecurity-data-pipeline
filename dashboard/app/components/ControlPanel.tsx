"use client";

import React from "react";

interface ControlPanelProps {
  simulatingMode: string | null;
  onTriggerSimulation: (mode: "normal-traffic" | "brute-force") => void;
}

export const ControlPanel: React.FC<ControlPanelProps> = ({
  simulatingMode,
  onTriggerSimulation,
}) => {
  return (
    <div className="mb-6 p-4 sm:p-5 rounded-2xl bg-gradient-to-r from-slate-900 via-slate-900/90 to-slate-950 border border-slate-800/80 shadow-md flex flex-col md:flex-row md:items-center justify-between gap-4">
      {/* Simulation Info */}
      <div className="flex items-center gap-3">
        <div className="p-2 rounded-xl bg-slate-800 text-slate-300 border border-slate-700/60 hidden sm:flex">
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" />
          </svg>
        </div>
        <div>
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center gap-2">
            <span>Synthetic Event Simulator</span>
            <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-blue-500/10 text-blue-400 border border-blue-500/20">
              Interactive Testbed
            </span>
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Inject synthetic security traffic to test schema validation, HDFS partitioning, and real-time brute-force detection.
          </p>
        </div>
      </div>

      {/* Trigger Buttons */}
      <div className="flex flex-wrap items-center gap-3 shrink-0">
        <button
          onClick={() => onTriggerSimulation("normal-traffic")}
          disabled={simulatingMode !== null}
          className="px-4 py-2 rounded-xl text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-100 border border-slate-700 transition-all shadow-sm active:scale-95 disabled:opacity-50 flex items-center gap-2"
        >
          {simulatingMode === "normal-traffic" ? (
            <>
              <svg className="w-3.5 h-3.5 animate-spin text-blue-400" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
              </svg>
              <span>Injecting Traffic...</span>
            </>
          ) : (
            <>
              <span className="w-2 h-2 rounded-full bg-blue-400" />
              <span>Simulate Normal Traffic</span>
            </>
          )}
        </button>

        <button
          onClick={() => onTriggerSimulation("brute-force")}
          disabled={simulatingMode !== null}
          className="px-4 py-2 rounded-xl text-xs font-semibold bg-gradient-to-r from-red-950/80 to-red-900/80 hover:from-red-900 hover:to-red-850 text-red-200 border border-red-800/80 transition-all shadow-sm active:scale-95 disabled:opacity-50 flex items-center gap-2"
        >
          {simulatingMode === "brute-force" ? (
            <>
              <svg className="w-3.5 h-3.5 animate-spin text-red-400" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
              </svg>
              <span>Executing Attack...</span>
            </>
          ) : (
            <>
              <span className="w-2 h-2 rounded-full bg-red-500 animate-ping" />
              <span>Simulate Brute-Force Attack</span>
            </>
          )}
        </button>
      </div>
    </div>
  );
};
