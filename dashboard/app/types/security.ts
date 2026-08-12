export interface Metrics {
  status: string;
  events_received: number;
  events_valid: number;
  events_quarantined: number;
  malformed_json: number;
  alerts_created: number;
  storage_mode: string;
  failed_login_count: number;
  critical_alert_count: number;
  suspicious_ip_count: number;
}

export interface SecurityEvent {
  event_id: string;
  timestamp: string;
  event_type: string;
  severity: "info" | "warning" | "high" | "critical" | string;
  source: string;
  user_id?: string | null;
  ip_address: string;
  device_id: string;
  message: string;
  schema_version?: string;
}

export interface Alert {
  alert_id: string;
  alert_type: string;
  severity: "info" | "warning" | "high" | "critical" | string;
  detected_at: string;
  related_ip_address?: string | null;
  related_device_id?: string | null;
  event_count: number;
  time_window_seconds: number;
  rule_name: string;
  message: string;
}

export interface HealthStatus {
  status: "ok" | "degraded" | string;
  storage_mode: string;
  storage_available: boolean;
  events_stored: number;
  alerts_stored: number;
  quarantine_stored: number;
  message: string;
}

export type ConnectionState = "connected" | "reconnecting" | "offline";
