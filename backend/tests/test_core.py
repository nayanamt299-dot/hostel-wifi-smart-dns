import asyncio, time, pytest
from app.cache.ttl_cache import TTLCache
from app.ml.features import extract_features
from app.firewall.rules import normalize_domain

def test_domain_validation():
    assert normalize_domain('Example.COM.')=='example.com'
    with pytest.raises(ValueError): normalize_domain('not a domain')

def test_features():
    f=extract_features('track.analytics-example.com')
    assert len(f)==8 and f[0]>0 and f[6]==1

def test_cache_hit_miss_expiry():
    async def run():
        c=TTLCache(); assert await c.get('x') is None
        await c.set('x',{'v':1},.03); assert (await c.get('x'))['v']==1
        await asyncio.sleep(.04); assert await c.get('x') is None
        s=await c.stats(); assert s['hits']==1 and s['expired']==1
    asyncio.run(run())

def test_cache_eviction():
    async def run():
        c=TTLCache(1); await c.set('a',1,10); await c.set('b',2,10)
        assert await c.get('a') is None and (await c.stats())['evictions']==1
    asyncio.run(run())
