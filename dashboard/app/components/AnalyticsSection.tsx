"use client";

import React from "react";
import { SecurityEvent } from "../types/security";

interface AnalyticsSectionProps {
  events: SecurityEvent[];
  selectedEventType: string | null;
  selectedSeverity: string | null;
  onSelectEventType: (type: string | null) => void;
  onSelectSeverity: (severity: string | null) => void;
}

export const AnalyticsSection: React.FC<AnalyticsSectionProps> = ({
  events,
  selectedEventType,
  selectedSeverity,
  onSelectEventType,
  onSelectSeverity,
}) => {
  const eventTypes: Record<string, number> = {
    login_success: 0,
    login_failure: 0,
    network_activity: 0,
    server_error: 0,
    suspicious_behavior: 0,
  };

  const severityCounts: Record<string, number> = {
    info: 0,
    warning: 0,
    high: 0,
    critical: 0,
  };

  events.forEach((e) => {
    const etype = e.event_type;
    const esev = e.severity.toLowerCase();
    if (eventTypes[etype] !== undefined) eventTypes[etype]++;
    if (severityCounts[esev] !== undefined) severityCounts[esev]++;
  });

  const totalEventCount = events.length || 1;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
      {/* Event Types Distribution */}
      <div className="p-5 rounded-2xl bg-slate-900/90 border border-slate-800/80 shadow-md">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <span>Event Types Stream Breakdown</span>
            </h3>
            <p className="text-xs text-slate-400">Click any type to filter raw stream</p>
          </div>
          {selectedEventType && (
            <button
              onClick={() => onSelectEventType(null)}
              className="text-xs font-mono text-blue-400 hover:underline"
            >
              Reset Filter
            </button>
          )}
        </div>

        <div className="space-y-3.5">
          {Object.entries(eventTypes).map(([type, count]) => {
            const pct = Math.round((count / totalEventCount) * 100);
            const isSelected = selectedEventType === type;

            return (
              <button
                key={type}
                onClick={() => onSelectEventType(isSelected ? null : type)}
                className={`w-full text-left p-2 rounded-xl transition-all ${
                  isSelected
                    ? "bg-blue-500/10 border border-blue-500/30"
                    : "hover:bg-slate-800/40 border border-transparent"
                }`}
              >
                <div className="flex justify-between text-xs font-medium mb-1">
                  <span className="capitalize text-slate-200 font-sans">
                    {type.replace("_", " ")}
                  </span>
                  <span className="font-mono text-slate-400">
                    {count} ({pct}%)
                  </span>
                </div>
                <div className="w-full h-2 bg-slate-950 rounded-full overflow-hidden border border-slate-800">
                  <div
                    className={`h-full transition-all duration-500 rounded-full ${
                      type === "login_failure"
                        ? "bg-amber-500"
                        : type === "suspicious_behavior"
                        ? "bg-purple-500"
                        : type === "server_error"
                        ? "bg-red-500"
                        : type === "login_success"
                        ? "bg-emerald-500"
                        : "bg-blue-500"
                    }`}
                    style={{ width: `${Math.max(pct, count > 0 ? 5 : 0)}%` }}
                  />
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Severity Breakdown */}
      <div className="p-5 rounded-2xl bg-slate-900/90 border border-slate-800/80 shadow-md">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-sm font-bold text-white">Severity Classification</h3>
            <p className="text-xs text-slate-400">Click any severity level to filter stream</p>
          </div>
          {selectedSeverity && (
            <button
              onClick={() => onSelectSeverity(null)}
              className="text-xs font-mono text-blue-400 hover:underline"
            >
              Reset Filter
            </button>
          )}
        </div>

        <div className="grid grid-cols-2 gap-3.5">
          {/* Info */}
          <button
            onClick={() => onSelectSeverity(selectedSeverity === "info" ? null : "info")}
            className={`p-4 rounded-xl text-left border transition-all ${
              selectedSeverity === "info"
                ? "bg-emerald-500/20 border-emerald-500/60 ring-2 ring-emerald-500/20"
                : "bg-slate-950/60 border-slate-800 hover:border-emerald-900/40"
            }`}
          >
            <span className="text-xs font-bold text-emerald-400 uppercase tracking-wider block">
              Info
            </span>
            <span className="text-2xl font-extrabold text-white font-mono mt-1 block">
              {severityCounts.info}
            </span>
            <span className="text-[10px] text-slate-400 mt-1 block">Benign events</span>
          </button>

          {/* Warning */}
          <button
            onClick={() => onSelectSeverity(selectedSeverity === "warning" ? null : "warning")}
            className={`p-4 rounded-xl text-left border transition-all ${
              selectedSeverity === "warning"
                ? "bg-amber-500/20 border-amber-500/60 ring-2 ring-amber-500/20"
                : "bg-slate-950/60 border-slate-800 hover:border-amber-900/40"
            }`}
          >
            <span className="text-xs font-bold text-amber-400 uppercase tracking-wider block">
              Warning
            </span>
            <span className="text-2xl font-extrabold text-white font-mono mt-1 block">
              {severityCounts.warning}
            </span>
            <span className="text-[10px] text-slate-400 mt-1 block">Low risk anomalies</span>
          </button>

          {/* High */}
          <button
            onClick={() => onSelectSeverity(selectedSeverity === "high" ? null : "high")}
            className={`p-4 rounded-xl text-left border transition-all ${
              selectedSeverity === "high"
                ? "bg-orange-500/20 border-orange-500/60 ring-2 ring-orange-500/20"
                : "bg-slate-950/60 border-slate-800 hover:border-orange-900/40"
            }`}
          >
            <span className="text-xs font-bold text-orange-400 uppercase tracking-wider block">
              High
            </span>
            <span className="text-2xl font-extrabold text-white font-mono mt-1 block">
              {severityCounts.high}
            </span>
            <span className="text-[10px] text-slate-400 mt-1 block">Suspicious behavior</span>
          </button>

          {/* Critical */}
          <button
            onClick={() => onSelectSeverity(selectedSeverity === "critical" ? null : "critical")}
            className={`p-4 rounded-xl text-left border transition-all ${
              selectedSeverity === "critical"
                ? "bg-red-500/20 border-red-500/60 ring-2 ring-red-500/20"
                : "bg-slate-950/60 border-slate-800 hover:border-red-900/40"
            }`}
          >
            <span className="text-xs font-bold text-red-400 uppercase tracking-wider block">
              Critical
            </span>
            <span className="text-2xl font-extrabold text-white font-mono mt-1 block">
              {severityCounts.critical}
            </span>
            <span className="text-[10px] text-red-300/80 mt-1 block">Action required</span>
          </button>
        </div>
      </div>
    </div>
  );
};
