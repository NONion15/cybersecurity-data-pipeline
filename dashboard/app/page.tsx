"use client";

import { useEffect, useState, useCallback } from "react";
import { Header } from "./components/Header";
import { MetricsGrid } from "./components/MetricsGrid";
import { ControlPanel } from "./components/ControlPanel";
import { AnalyticsSection } from "./components/AnalyticsSection";
import { ThreatAlertsFeed } from "./components/ThreatAlertsFeed";
import { EventStreamTable } from "./components/EventStreamTable";
import { EventDetailModal } from "./components/EventDetailModal";
import { Footer } from "./components/Footer";
import {
  Metrics,
  SecurityEvent,
  Alert,
  HealthStatus,
  ConnectionState,
} from "./types/security";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function SecurityDashboard() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [events, setEvents] = useState<SecurityEvent[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [connectionStatus, setConnectionStatus] = useState<ConnectionState>("reconnecting");
  const [lastUpdated, setLastUpdated] = useState<string>("-");
  const [isPaused, setIsPaused] = useState<boolean>(false);
  const [simulatingMode, setSimulatingMode] = useState<string | null>(null);

  // Filter States
  const [selectedEventType, setSelectedEventType] = useState<string | null>(null);
  const [selectedSeverity, setSelectedSeverity] = useState<string | null>(null);
  const [inspectItem, setInspectItem] = useState<SecurityEvent | Alert | null>(null);

  const fetchData = useCallback(async () => {
    try {
      const [healthRes, metricsRes, eventsRes, alertsRes] = await Promise.all([
        fetch(`${API_BASE}/health`).catch(() => null),
        fetch(`${API_BASE}/api/metrics`).catch(() => null),
        fetch(`${API_BASE}/api/events?limit=50`).catch(() => null),
        fetch(`${API_BASE}/api/alerts?limit=50`).catch(() => null),
      ]);

      if (!healthRes || !healthRes.ok) {
        setConnectionStatus("offline");
        return;
      }

      setConnectionStatus("connected");
      setLastUpdated(new Date().toLocaleTimeString());

      const hData = await healthRes.json();
      setHealth(hData);

      if (metricsRes && metricsRes.ok) {
        const mData = await metricsRes.json();
        setMetrics(mData);
      }

      if (eventsRes && eventsRes.ok) {
        const eData = await eventsRes.json();
        setEvents(eData);
      }

      if (alertsRes && alertsRes.ok) {
        const aData = await alertsRes.json();
        setAlerts(aData);
      }
    } catch {
      setConnectionStatus("offline");
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Periodic polling interval
  useEffect(() => {
    if (isPaused) return;
    const interval = setInterval(fetchData, 3000);
    return () => clearInterval(interval);
  }, [fetchData, isPaused]);

  // Keyboard Shortcuts Listener
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      // Don't trigger when inside inputs
      if (["INPUT", "TEXTAREA", "SELECT"].includes((e.target as HTMLElement).tagName)) {
        return;
      }
      if (e.key === "r" || e.key === "R") {
        fetchData();
      } else if (e.key === " ") {
        e.preventDefault();
        setIsPaused((prev) => !prev);
      } else if (e.key === "Escape") {
        setInspectItem(null);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [fetchData]);

  const triggerSimulation = async (mode: "normal-traffic" | "brute-force") => {
    try {
      setSimulatingMode(mode);
      await fetch(`${API_BASE}/api/demo/${mode}`, { method: "POST" });
      setTimeout(() => {
        fetchData();
        setSimulatingMode(null);
      }, 1500);
    } catch {
      setSimulatingMode(null);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans selection:bg-blue-500 selection:text-white">
      {/* Header Bar */}
      <Header
        connectionStatus={connectionStatus}
        health={health}
        lastUpdated={lastUpdated}
        isPaused={isPaused}
        onTogglePause={() => setIsPaused((prev) => !prev)}
        onManualRefresh={fetchData}
      />

      {/* Main Container */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-6">
        {/* Offline Banner */}
        {connectionStatus === "offline" && (
          <div className="p-4 rounded-xl bg-red-950/80 border border-red-800 text-red-200 text-xs flex items-center justify-between shadow-lg">
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-red-500 animate-ping" />
              <span className="font-bold uppercase tracking-wider">Backend API Unreachable:</span>
              <span>Ensure the FastAPI server is running on {API_BASE}. Retrying in background...</span>
            </div>
            <button
              onClick={fetchData}
              className="px-3 py-1 rounded bg-red-900 hover:bg-red-800 font-mono text-[11px] font-semibold border border-red-700"
            >
              Retry Connection
            </button>
          </div>
        )}

        {/* Operational Control Bar */}
        <ControlPanel
          simulatingMode={simulatingMode}
          onTriggerSimulation={triggerSimulation}
        />

        {/* Executive Metrics Grid */}
        <MetricsGrid metrics={metrics} />

        {/* Analytics Distribution & Severity Breakdown */}
        <AnalyticsSection
          events={events}
          selectedEventType={selectedEventType}
          selectedSeverity={selectedSeverity}
          onSelectEventType={setSelectedEventType}
          onSelectSeverity={setSelectedSeverity}
        />

        {/* Primary Feeds Section (Threat Alerts & Event Stream) */}
        <div className="grid grid-cols-1 gap-6">
          <ThreatAlertsFeed
            alerts={alerts}
            onSelectAlert={(alert) => setInspectItem(alert)}
          />

          <EventStreamTable
            events={events}
            selectedEventType={selectedEventType}
            selectedSeverity={selectedSeverity}
            onSelectEventType={setSelectedEventType}
            onSelectSeverity={setSelectedSeverity}
            onSelectEvent={(evt) => setInspectItem(evt)}
          />
        </div>
      </main>

      {/* Payload Inspection Modal */}
      <EventDetailModal
        item={inspectItem}
        onClose={() => setInspectItem(null)}
      />

      {/* Governance Footer */}
      <Footer />
    </div>
  );
}
