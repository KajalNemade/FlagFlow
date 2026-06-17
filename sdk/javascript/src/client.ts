import { FlagCache } from './cache';
import type { EvalResult, FlagFlowConfig, UserContext } from './types';

export class FlagFlowClient {
  private base:      string;
  private workspace: string;
  private env:       string;
  private cache:     FlagCache;
  private offline:   boolean;
  private timeout:   number;

  constructor(config: FlagFlowConfig) {
    this.base      = config.apiUrl.replace(/\/$/, '');
    this.workspace = config.workspaceSlug;
    this.env       = config.environment;
    this.cache     = new FlagCache(config.cacheTtlMs ?? 30_000);
    this.offline   = config.offline ?? false;
    this.timeout   = config.timeoutMs ?? 5_000;
  }

  async isEnabled(flagKey: string, user: UserContext, defaultValue = false): Promise<boolean> {
    const result = await this.evaluate(flagKey, user, defaultValue);
    return Boolean(result.value);
  }

  async getVariant<T = unknown>(flagKey: string, user: UserContext, defaultValue: T): Promise<T> {
    const result = await this.evaluate(flagKey, user, defaultValue);
    return result.value as T;
  }

  async track(eventName: string, user: UserContext, properties?: Record<string, unknown>): Promise<void> {
    if (this.offline) return;
    try {
      await this.fetchWithTimeout(`${this.base}/api/v1/analytics/track`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ event: eventName, user_key: user.userKey, properties: properties ?? {} }),
      });
    } catch {}
  }

  close(): void {
    this.cache.clear();
  }

  private async evaluate(flagKey: string, user: UserContext, defaultValue: unknown): Promise<EvalResult> {
    const cacheKey = `${this.workspace}:${this.env}:${flagKey}`;
    const cached = this.cache.get(cacheKey);
    if (cached !== undefined) {
      return { value: cached, reason: 'CACHE_HIT', flagKey, enabled: true };
    }

    if (this.offline) {
      return { value: defaultValue, reason: 'DEFAULT', flagKey, enabled: false };
    }

    try {
      const resp = await this.fetchWithTimeout(`${this.base}/api/v1/evaluate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ flag_key: flagKey, environment: this.env, context: this.serializeUser(user) }),
      });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json() as { value: unknown; reason: string; enabled: boolean };
      this.cache.set(cacheKey, data.value);
      return { value: data.value, reason: data.reason, flagKey, enabled: data.enabled };
    } catch {
      return { value: defaultValue, reason: 'ERROR', flagKey, enabled: false };
    }
  }

  private serializeUser(user: UserContext): Record<string, unknown> {
    const { userKey, ...rest } = user;
    return { user_key: userKey, ...rest };
  }

  private fetchWithTimeout(url: string, init: RequestInit): Promise<Response> {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), this.timeout);
    return fetch(url, { ...init, signal: ctrl.signal }).finally(() => clearTimeout(timer));
  }
}
