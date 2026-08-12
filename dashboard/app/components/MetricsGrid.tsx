"use client";

import React from "react";
import { Metrics } from "../types/security";

interface MetricsGridProps {
  metrics: Metrics | null;
}

export const MetricsGrid: React.FC<MetricsGridProps> = ({ metrics }) => {
  const eventsReceived = metrics?.events_received ?? 0;
  const eventsValid = metrics?.events_valid ?? 0;
  const eventsQuarantined = metrics?.events_quarantined ?? 0;
  const failedLogins = metrics?.failed_login_count ?? 0;
  const criticalAlerts = metrics?.critical_alert_count ?? 0;
  const suspiciousIps = metrics?.suspicious_ip_count ?? 0;

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
      {/* Card 1: Total Ingested Events */}
      <div className="p-5 rounded-2xl bg-slate-900/90 border border-slate-800/80 shadow-md relative overflow-hidden group hover:border-slate-700/80 transition-all">
        <div className="flex justify-between items-start">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Ingested Events
            </p>
            <h2 className="text-3xl font-extrabold text-white mt-1 font-mono tracking-tight">
              {eventsReceived.toLocaleString()}
            </h2>
          </div>
          <div className="p-2.5 rounded-xl bg-blue-500/10 text-blue-400 border border-blue-500/20 group-hover:scale-105 transition-transform">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
          </div>
        </div>
        <div className="mt-3.5 pt-3 border-t border-slate-800/60 flex items-center justify-between text-xs">
          <span className="text-emerald-400 font-mono font-medium flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
            {eventsValid} Valid
          </span>
          <span className="text-slate-600">•</span>
          <span className="text-amber-400 font-mono font-medium flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-amber-400" />
            {eventsQuarantined} Quarantined
          </span>
        </div>
      </div>

      {/* Card 2: Failed Logins */}
      <div className="p-5 rounded-2xl bg-slate-900/90 border border-slate-800/80 shadow-md relative overflow-hidden group hover:border-slate-700/80 transition-all">
        <div className="flex justify-between items-start">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Failed Logins
            </p>
            <h2 className="text-3xl font-extrabold text-amber-400 mt-1 font-mono tracking-tight">
              {failedLogins.toLocaleString()}
            </h2>
          </div>
          <div className="p-2.5 rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/20 group-hover:scale-105 transition-transform">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z" />
            </svg>
          </div>
        </div>
        <div className="mt-3.5 pt-3 border-t border-slate-800/60 flex items-center justify-between text-xs text-slate-400">
          <span>Auth Failure Stream</span>
          <span className="text-amber-400 font-mono text-[11px]">
            {eventsValid > 0 ? `${Math.round((failedLogins / eventsValid) * 100)}% of valid` : "0%"}
          </span>
        </div>
      </div>

      {/* Card 3: Critical Threat Alerts */}
      <div className="p-5 rounded-2xl bg-gradient-to-br from-slate-900 to-red-950/30 border border-red-900/50 shadow-md shadow-red-950/20 relative overflow-hidden group hover:border-red-800/70 transition-all">
        <div className="flex justify-between items-start">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-red-400 flex items-center gap-1.5">
              <span>Critical Alerts</span>
              {criticalAlerts > 0 && (
                <span className="w-2 h-2 rounded-full bg-red-500 animate-ping" />
              )}
            </p>
            <h2 className="text-3xl font-extrabold text-red-400 mt-1 font-mono tracking-tight">
              {criticalAlerts.toLocaleString()}
            </h2>
          </div>
          <div className="p-2.5 rounded-xl bg-red-500/10 text-red-400 border border-red-500/20 group-hover:scale-105 transition-transform">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
          </div>
        </div>
        <div className="mt-3.5 pt-3 border-t border-red-900/30 flex items-center justify-between text-xs text-red-300/80">
          <span>Rule Engine Matches</span>
          <span className="font-mono text-[11px] font-semibold text-red-400">
            $\ge 5$ fails / 60s
          </span>
        </div>
      </div>

      {/* Card 4: Suspicious IPs */}
      <div className="p-5 rounded-2xl bg-slate-900/90 border border-slate-800/80 shadow-md relative overflow-hidden group hover:border-slate-700/80 transition-all">
        <div className="flex justify-between items-start">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Suspicious IPs
            </p>
            <h2 className="text-3xl font-extrabold text-purple-400 mt-1 font-mono tracking-tight">
              {suspiciousIps.toLocaleString()}
            </h2>
          </div>
          <div className="p-2.5 rounded-xl bg-purple-500/10 text-purple-400 border border-purple-500/20 group-hover:scale-105 transition-transform">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9" />
            </svg>
          </div>
        </div>
        <div className="mt-3.5 pt-3 border-t border-slate-800/60 flex items-center justify-between text-xs text-slate-400">
          <span>Flagged Sources</span>
          <span className="text-purple-400 font-mono text-[11px]">Isolated</span>
        </div>
      </div>
    </div>
  );
};
