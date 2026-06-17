interface CacheEntry {
  value: unknown;
  expires: number;
}

export class FlagCache {
  private store = new Map<string, CacheEntry>();
  private ttlMs: number;

  constructor(ttlMs = 30_000) {
    this.ttlMs = ttlMs;
  }

  get(key: string): unknown | undefined {
    const e = this.store.get(key);
    if (!e || Date.now() > e.expires) return undefined;
    return e.value;
  }

  set(key: string, value: unknown): void {
    this.store.set(key, { value, expires: Date.now() + this.ttlMs });
  }

  delete(key: string): void {
    this.store.delete(key);
  }

  clear(): void {
    this.store.clear();
  }
}
