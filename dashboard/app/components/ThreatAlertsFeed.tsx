"use client";

import React from "react";
import { Alert } from "../types/security";

interface ThreatAlertsFeedProps {
  alerts: Alert[];
  onSelectAlert: (alert: Alert) => void;
}

export const ThreatAlertsFeed: React.FC<ThreatAlertsFeedProps> = ({
  alerts,
  onSelectAlert,
}) => {
  const getSeverityBadge = (sev: string) => {
    const s = sev.toLowerCase();
    if (s === "critical") return "bg-red-500/20 text-red-400 border-red-500/40";
    if (s === "high") return "bg-orange-500/20 text-orange-400 border-orange-500/40";
    if (s === "warning") return "bg-amber-500/20 text-amber-400 border-amber-500/40";
    return "bg-emerald-500/20 text-emerald-400 border-emerald-500/40";
  };

  return (
    <div className="p-5 rounded-2xl bg-slate-900/90 border border-slate-800/80 shadow-md">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2.5">
          <div className="w-3 h-3 rounded-full bg-red-500 animate-pulse" />
          <h3 className="text-base font-bold text-white">
            Detected Threat Alerts
          </h3>
          <span className="px-2 py-0.5 rounded-full text-xs font-mono bg-red-500/10 text-red-400 border border-red-500/20">
            {alerts.length} Active
          </span>
        </div>
        <span className="text-xs text-slate-400 font-mono">
          Sliding Window: 60s
        </span>
      </div>

      {alerts.length === 0 ? (
        <div className="py-12 text-center border border-dashed border-slate-800 rounded-xl bg-slate-950/40">
          <div className="w-10 h-10 mx-auto rounded-full bg-slate-800/60 flex items-center justify-center text-slate-400 mb-2">
            🛡️
          </div>
          <p className="text-xs text-slate-400 font-medium">No threat alerts detected in stream</p>
          <p className="text-[11px] text-slate-500 mt-0.5">
            Click &quot;Simulate Brute-Force Attack&quot; above to trigger an active detection rule.
          </p>
        </div>
      ) : (
        <div className="space-y-3 max-h-[420px] overflow-y-auto pr-1 custom-scrollbar">
          {alerts.map((alert) => (
            <div
              key={alert.alert_id}
              onClick={() => onSelectAlert(alert)}
              className="p-4 rounded-xl bg-slate-950/80 border border-red-900/40 hover:border-red-600/60 transition-all cursor-pointer group shadow-sm flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3"
            >
              <div className="space-y-1.5 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider border ${getSeverityBadge(alert.severity)}`}>
                    {alert.severity}
                  </span>
                  <h4 className="font-bold text-slate-100 text-xs sm:text-sm group-hover:text-red-300 transition-colors">
                    {alert.rule_name}
                  </h4>
                  <span className="text-[10px] text-slate-500 font-mono">
                    [{alert.alert_id.slice(0, 14)}]
                  </span>
                </div>
                <p className="text-xs text-slate-300 font-sans leading-relaxed">
                  {alert.message}
                </p>
              </div>

              <div className="shrink-0 text-left sm:text-right text-xs font-mono space-y-1">
                <div className="text-slate-300">
                  Target IP:{" "}
                  <span className="text-red-400 font-bold bg-red-950/60 px-1.5 py-0.5 rounded border border-red-800/40">
                    {alert.related_ip_address || "N/A"}
                  </span>
                </div>
                <div className="text-[11px] text-slate-500 flex items-center justify-end gap-1">
                  <span>Detected: {alert.detected_at}</span>
                  <svg className="w-3 h-3 text-slate-400 group-hover:translate-x-0.5 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                  </svg>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
