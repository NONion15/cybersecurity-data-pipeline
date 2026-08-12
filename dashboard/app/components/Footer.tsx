"use client";

import React from "react";

export const Footer: React.FC = () => {
  return (
    <footer className="mt-12 pt-6 pb-8 border-t border-slate-800/80 text-center text-xs text-slate-500 font-sans">
      <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-2 text-slate-400">
          <span className="w-2 h-2 rounded-full bg-blue-500" />
          <span className="font-semibold text-slate-300">
            Real-Time Cyber Threat Intelligence Pipeline
          </span>
          <span>— Educational Big Data Project</span>
        </div>

        <div className="text-slate-500 text-[11px] font-mono">
          Synthetic Event Generator · Schema v1.0 · HDFS Storage
        </div>
      </div>
      <p className="mt-3 text-[11px] text-slate-600 max-w-2xl mx-auto">
        Data Governance Notice: All cyber events, IP addresses, usernames, and threat alerts displayed on this platform are 100% synthetically generated. No real personal credentials, PII, or attack tools are used.
      </p>
    </footer>
  );
};
