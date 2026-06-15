export type Admin = { id: number; username: string; is_sudo: boolean };

export type Summary = {
  total_users: number;
  active: number;
  disabled: number;
  limited: number;
  expired: number;
  on_hold: number;
  unlimited_volume: number;
  volume_limited: number;
  real_online: number;
  offline_inactive: number;
  total_used_traffic: number;
  configured_connections: number;
  real_active_connections: number;
  by_status: Record<string, number>;
};

export type Overview = {
  summary: Summary;
  system: {
    version?: string;
    mem_used?: number;
    mem_total?: number;
    cpu_usage?: number;
    cpu_cores?: number;
    incoming_bandwidth_speed?: number;
    outgoing_bandwidth_speed?: number;
    incoming_bandwidth?: number;
    outgoing_bandwidth?: number;
  };
  core: { version?: string; started?: boolean };
  features: Record<string, boolean>;
};

export type User = {
  username: string;
  service_name: string;
  status: string;
  online_count: number;
  active_ip_count: number;
  active_ips: string[];
  protocols: string[];
  inbounds: string[];
  used_traffic: number;
  used_traffic_h: string;
  lifetime_used_traffic_h: string;
  data_limit: number;
  data_limit_h: string;
  is_unlimited: boolean;
  remaining_traffic_h: string;
  usage_percent: number | null;
  expire: number | null;
  days_left: number | null;
  online_at: string | null;
  admin: string | null;
  subscription_url: string | null;
  telegram_id: number | null;
  ip_limit_enabled: boolean;
  ip_limit_value: number | null;
  ip_limit_violation_count: number;
  ip_limit_blocked_until: string | null;
  whitelisted: boolean;
};

export type NodeItem = {
  id: number;
  name: string;
  status: string;
  xray_version?: string;
  usage_coefficient?: number;
  address?: string;
  uplink?: number;
  downlink?: number;
};

export type IpLimitService = {
  id: number;
  marzban_username: string;
  service_name: string | null;
  telegram_id: number | null;
  allowed_users: number | null;
  override_allowed_users: number | null;
  effective_allowed_users: number | null;
  enabled: boolean;
  whitelisted: boolean;
  note_valid: boolean;
  current_unique_ips: number;
  connected_ips: string[];
  violation_count: number;
  warning_sent_at: string | null;
  blocked_until: string | null;
  last_seen_at: string | null;
  current_action: string | null;
  violation_status: string;
};
