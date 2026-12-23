# TTL cache

Cache key is (normalized domain, query type). Entries expire using monotonic time at upstream minimum RR TTL. TTL is capped at 24 hours as a safety bound, never raised above upstream TTL. The bounded LRU evicts oldest entries. Concurrent access is protected by asyncio.Lock.
