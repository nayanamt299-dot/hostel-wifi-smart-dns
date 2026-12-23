import asyncio, socket, time
from dnslib import DNSRecord, DNSHeader, RR, QTYPE, RCODE
from dnslib.server import DNSServer, BaseResolver
from app.core.config import UPSTREAM_DNS
from app.cache.ttl_cache import TTLCache
from app.database.db import SessionLocal
from app.models.tables import DNSQuery
from app.firewall.rules import match_rule
from app.ml.predict import predict

cache=TTLCache()
async def process_query(domain,qtype='A',client_id='local'):
    start=time.perf_counter(); db=SessionLocal()
    try:
        decision,source=match_rule(db,domain)
        if decision=='block':
            result={"status":"blocked","answers":[],"reason":source,"ttl":0}
        else:
            key=(domain.lower().rstrip('.'),qtype.upper())
            cached=await cache.get(key)
            if cached is not None: result={**cached,"status":"cached"}
            else:
                risk=predict(domain)
                # ML is advisory only: never automatically block an unknown domain.
                try:
                    loop=asyncio.get_running_loop()
                    payload=await asyncio.wait_for(loop.run_in_executor(None,resolve_upstream,domain,qtype),timeout=3.0)
                except Exception as e: payload={"answers":[],"ttl":0,"error":str(e)}
                result={"status":"resolved" if payload.get('answers') else "upstream_error",**payload,"risk":risk}
                if payload.get('ttl',0)>0: await cache.set(key,result,min(int(payload['ttl']),86400))
        latency=(time.perf_counter()-start)*1000
        db.add(DNSQuery(domain=domain,qtype=qtype,decision=result['status'],reason=result.get('reason',''),latency_ms=latency,client_id=client_id)); db.commit()
        return {**result,"domain":domain,"qtype":qtype,"latency_ms":round(latency,3)}
    finally: db.close()
def resolve_upstream(domain,qtype):
    q=DNSRecord.question(domain,qtype)
    raw=q.send(UPSTREAM_DNS, port=53, timeout=2)
    reply=DNSRecord.parse(raw)
    answers=[]; ttls=[]
    for rr in reply.rr:
        answers.append({"name":str(rr.rname),"type":QTYPE[rr.rtype],"data":str(rr.rdata),"ttl":rr.ttl}); ttls.append(rr.ttl)
    return {"answers":answers,"ttl":min(ttls) if ttls else 0,"rcode":RCODE[reply.header.rcode]}
class Resolver(BaseResolver):
    def resolve(self,request,handler):
        q=request.q; domain=str(q.qname).rstrip('.'); qtype=QTYPE[q.qtype]
        loop=asyncio.new_event_loop()
        try: result=loop.run_until_complete(process_query(domain,qtype,str(handler.client_address[0])))
        finally: loop.close()
        reply=request.reply()
        if result['status']=='blocked': reply.header.rcode=RCODE.NXDOMAIN
        else:
            for a in result.get('answers',[]):
                try: reply.add_answer(RR(a['name'],getattr(QTYPE,a['type']),rdata=__import__('dnslib').RDMAP[a['type']](a['data']),ttl=int(a['ttl'])))
                except Exception: pass
        return reply
_dns_server=None
def start_dns(port=5353):
    global _dns_server
    _dns_server=DNSServer(Resolver(),port=port,address='127.0.0.1',tcp=False); _dns_server.start_thread(); return _dns_server
