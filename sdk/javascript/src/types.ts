export interface UserContext {
  userKey: string;
  email?:  string;
  plan?:   string;
  country?: string;
  [key: string]: unknown;
}

export interface EvalResult {
  value:    unknown;
  reason:   string;
  flagKey:  string;
  enabled:  boolean;
}

export interface FlagFlowConfig {
  apiUrl:        string;
  workspaceSlug: string;
  environment:   string;
  cacheTtlMs?:   number;
  timeoutMs?:    number;
  offline?:      boolean;
}
