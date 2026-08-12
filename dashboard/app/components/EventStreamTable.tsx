"use client";

import React, { useState, useMemo } from "react";
import { SecurityEvent } from "../types/security";

interface EventStreamTableProps {
  events: SecurityEvent[];
  selectedEventType: string | null;
  selectedSeverity: string | null;
  onSelectEventType: (type: string | null) => void;
  onSelectSeverity: (severity: string | null) => void;
  onSelectEvent: (event: SecurityEvent) => void;
}

export const EventStreamTable: React.FC<EventStreamTableProps> = ({
  events,
  selectedEventType,
  selectedSeverity,
  onSelectEventType,
  onSelectSeverity,
  onSelectEvent,
}) => {
  const [searchQuery, setSearchQuery] = useState<string>("");

  const filteredEvents = useMemo(() => {
    return events.filter((ev) => {
      // Type filter
      if (selectedEventType && ev.event_type !== selectedEventType) return false;
      // Severity filter
      if (selectedSeverity && ev.severity.toLowerCase() !== selectedSeverity.toLowerCase()) return false;
      // Search query
      if (searchQuery.trim() !== "") {
        const q = searchQuery.toLowerCase();
        const matchIp = ev.ip_address.toLowerCase().includes(q);
        const matchUser = ev.user_id ? ev.user_id.toLowerCase().includes(q) : false;
        const matchMsg = ev.message.toLowerCase().includes(q);
        const matchDevice = ev.device_id.toLowerCase().includes(q);
        const matchSource = ev.source.toLowerCase().includes(q);
        if (!matchIp && !matchUser && !matchMsg && !matchDevice && !matchSource) {
          return false;
        }
      }
      return true;
    });
  }, [events, selectedEventType, selectedSeverity, searchQuery]);

  const getSeverityBadge = (sev: string) => {
    const s = sev.toLowerCase();
    if (s === "critical") return "bg-red-500/20 text-red-400 border-red-500/40";
    if (s === "high") return "bg-orange-500/20 text-orange-400 border-orange-500/40";
    if (s === "warning") return "bg-amber-500/20 text-amber-400 border-amber-500/40";
    return "bg-emerald-500/20 text-emerald-400 border-emerald-500/40";
  };

  return (
    <div className="p-5 rounded-2xl bg-slate-900/90 border border-slate-800/80 shadow-md">
      {/* Table Header & Controls */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-4">
        <div>
          <h3 className="text-base font-bold text-white flex items-center gap-2">
            <span>📡 Live Raw Event Stream</span>
            <span className="px-2 py-0.5 rounded text-xs font-mono bg-blue-500/10 text-blue-400 border border-blue-500/20">
              {filteredEvents.length} / {events.length} Events
            </span>
          </h3>
          <p className="text-xs text-slate-400">Click any row to inspect complete raw payload</p>
        </div>

        {/* Filter Controls Bar */}
        <div className="flex flex-wrap items-center gap-2.5">
          {/* Search Input */}
          <div className="relative">
            <input
              type="text"
              placeholder="Search IP, User, Message... (/)"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-48 sm:w-64 px-3 py-1.5 pl-8 rounded-xl bg-slate-950 border border-slate-800 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 font-mono"
            />
            <svg
              className="w-3.5 h-3.5 text-slate-500 absolute left-2.5 top-2.5"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
            {searchQuery && (
              <button
                onClick={() => setSearchQuery("")}
                className="absolute right-2.5 top-2 text-slate-500 hover:text-slate-300 text-xs"
              >
                ✕
              </button>
            )}
          </div>

          {/* Event Type Filter Dropdown */}
          <select
            value={selectedEventType || ""}
            onChange={(e) => onSelectEventType(e.target.value || null)}
            className="px-2.5 py-1.5 rounded-xl bg-slate-950 border border-slate-800 text-xs text-slate-300 focus:outline-none focus:border-blue-500 font-sans"
          >
            <option value="">All Event Types</option>
            <option value="login_success">Login Success</option>
            <option value="login_failure">Login Failure</option>
            <option value="network_activity">Network Activity</option>
            <option value="server_error">Server Error</option>
            <option value="suspicious_behavior">Suspicious Behavior</option>
          </select>

          {/* Severity Filter Dropdown */}
          <select
            value={selectedSeverity || ""}
            onChange={(e) => onSelectSeverity(e.target.value || null)}
            className="px-2.5 py-1.5 rounded-xl bg-slate-950 border border-slate-800 text-xs text-slate-300 focus:outline-none focus:border-blue-500 font-sans"
          >
            <option value="">All Severities</option>
            <option value="info">Info</option>
            <option value="warning">Warning</option>
            <option value="high">High</option>
            <option value="critical">Critical</option>
          </select>
        </div>
      </div>

      {/* Events Data Table */}
      {filteredEvents.length === 0 ? (
        <div className="py-12 text-center border border-dashed border-slate-800 rounded-xl bg-slate-950/40">
          <p className="text-xs text-slate-400">No security events match the current filter criteria.</p>
          {(selectedEventType || selectedSeverity || searchQuery) && (
            <button
              onClick={() => {
                onSelectEventType(null);
                onSelectSeverity(null);
                setSearchQuery("");
              }}
              className="mt-2 text-xs font-mono text-blue-400 hover:underline"
            >
              Clear All Filters
            </button>
          )}
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-800/80">
          <table className="w-full text-left text-xs font-mono">
            <thead className="bg-slate-950 text-slate-400 uppercase tracking-wider border-b border-slate-800">
              <tr>
                <th className="p-3">Timestamp (UTC)</th>
                <th className="p-3">Event Type</th>
                <th className="p-3">Severity</th>
                <th className="p-3">IP Address</th>
                <th className="p-3">User ID</th>
                <th className="p-3">Source System</th>
                <th className="p-3">Message</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 bg-slate-950/40">
              {filteredEvents.map((ev) => (
                <tr
                  key={ev.event_id}
                  onClick={() => onSelectEvent(ev)}
                  className="hover:bg-slate-800/50 transition-colors cursor-pointer group"
                >
                  <td className="p-3 text-slate-400 whitespace-nowrap">{ev.timestamp}</td>
                  <td className="p-3 whitespace-nowrap">
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-200 font-sans font-medium capitalize">
                      {ev.event_type.replace("_", " ")}
                    </span>
                  </td>
                  <td className="p-3 whitespace-nowrap">
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase border ${getSeverityBadge(ev.severity)}`}>
                      {ev.severity}
                    </span>
                  </td>
                  <td className="p-3 text-indigo-400 font-semibold group-hover:text-blue-300 transition-colors whitespace-nowrap">
                    {ev.ip_address}
                  </td>
                  <td className="p-3 text-slate-400 whitespace-nowrap">
                    {ev.user_id || <span className="text-slate-600">-</span>}
                  </td>
                  <td className="p-3 text-slate-500 font-sans whitespace-nowrap">{ev.source}</td>
                  <td className="p-3 text-slate-300 max-w-xs truncate font-sans">{ev.message}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
