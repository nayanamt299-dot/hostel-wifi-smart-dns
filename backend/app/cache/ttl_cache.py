import asyncio, time
from collections import OrderedDict

class TTLCache:
    """Async-safe bounded cache. TTL is never extended beyond supplied upstream TTL."""
    def __init__(self, max_entries=5000):
        self.max_entries=max_entries; self.data=OrderedDict(); self.lock=asyncio.Lock()
        self.hits=0; self.misses=0; self.expired=0; self.evictions=0
    async def get(self,key):
        async with self.lock:
            item=self.data.get(key)
            if not item: self.misses+=1; return None
            value, expires=item
            if expires <= time.monotonic():
                self.data.pop(key,None); self.expired+=1; self.misses+=1; return None
            self.data.move_to_end(key); self.hits+=1; return value
    async def set(self,key,value,ttl):
        if ttl <= 0: return
        async with self.lock:
            self.data[key]=(value,time.monotonic()+ttl); self.data.move_to_end(key)
            while len(self.data)>self.max_entries:
                self.data.popitem(last=False); self.evictions+=1
    async def clear(self):
        async with self.lock: self.data.clear()
    async def stats(self):
        async with self.lock:
            total=self.hits+self.misses
            return {"entries":len(self.data),"hits":self.hits,"misses":self.misses,"expired":self.expired,"evictions":self.evictions,"hit_ratio":self.hits/total if total else 0}
