export interface Stats {
  guilds: number | null;
  members: number | null;
  latency_ms: number | null;
  uptime: string;
  commands: number | null;
  avatar_url: string | null;
}

export interface UpdateField {
  name: string;
  value: string;
}

export interface UpdateEntry {
  title: string | null;
  description: string | null;
  fields: UpdateField[];
  color: number | null;
  timestamp: string | null;
}

export interface CommandEntry {
  name: string;
  description: string;
  category: string;
  subcommands: string[];
  permissions: string[];
  enabled: boolean;
}

export interface CatalogCommand {
  name: string;
  description: string;
  category: string;
  subcommands: string[];
  permissions: string[];
}

export interface IdName {
  id: string;
  name: string;
}

export interface DiscordUser {
  id: string;
  username: string | null;
  avatar_url: string | null;
}

export interface Session {
  token: string;
  user: DiscordUser;
}

export interface DashboardGuild {
  id: string;
  name: string;
  icon_url: string | null;
}

export interface GuildConfigResponse {
  guild: { id: string; name: string };
  categories: Record<string, boolean>;
  commands: CommandEntry[];
}

export interface LogEventType {
  type: string;
  label: string;
  channel_id: string | null;
}

export interface LogCategory {
  name: string;
  types: LogEventType[];
}

export interface LogConfigResponse {
  categories: LogCategory[];
  channels: IdName[];
}

export interface AliasEntry {
  name: string;
  target: string;
}

export interface AliasConfigResponse {
  aliases: AliasEntry[];
}

export interface PrefixConfigResponse {
  prefix: string | null;
  default_prefix: string;
}

export interface StickyEntry {
  channel_id: string;
  channel_name: string | null;
  content: string;
  is_active: boolean;
}

export interface StickyConfigResponse {
  stickies: StickyEntry[];
  channels: IdName[];
  max: number;
}

export interface AutonickRule {
  id: string;
  enabled: boolean;
  target: "user" | "bot" | "all";
  trigger: "join" | "role_add" | "role_remove";
  role_id: string | null;
  role_name: string | null;
  prefix: string | null;
  suffix: string | null;
}

export interface AutonickConfigResponse {
  rules: AutonickRule[];
  roles: IdName[];
  max: number;
}

export interface StatusroleConfig {
  enabled: boolean;
  role_id: string | null;
  role_name: string | null;
  condition_type: "text" | "invite";
  condition_value: string | null;
  log_channel_id: string | null;
  log_channel_name: string | null;
}

export interface StatusroleConfigResponse {
  config: StatusroleConfig | null;
  roles: IdName[];
  channels: IdName[];
}

export interface SlowmodeConfigResponse {
  channels: IdName[];
  available_channels: IdName[];
  max: number;
}
