import asyncio
import time
import threading
import secrets

import psutil

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.tables import DomainRule, DNSQuery
from app.firewall.rules import normalize_domain
from app.dns.engine import process_query, cache
from app.ml.predict import predict
from app.core.config import ADMIN_USERNAME, ADMIN_PASSWORD


# ==================================================
# ROUTER CONFIGURATION
# ==================================================

router = APIRouter(prefix="/api", tags=["HostelGuard"])
basic = HTTPBasic()


# ==================================================
# ADMIN AUTHENTICATION
# ==================================================

def admin(credentials: HTTPBasicCredentials = Depends(basic)):

    valid_username = secrets.compare_digest(
        credentials.username,
        ADMIN_USERNAME
    )

    valid_password = secrets.compare_digest(
        credentials.password,
        ADMIN_PASSWORD
    )

    if not (valid_username and valid_password):
        raise HTTPException(
            status_code=401,
            detail="Invalid administrator credentials",
            headers={"WWW-Authenticate": "Basic"}
        )

    return True


# ==================================================
# REQUEST MODELS
# ==================================================

class RuleIn(BaseModel):
    domain: str
    category: str = "custom"
    source: str = "admin"


class QueryIn(BaseModel):
    domain: str
    qtype: str = "A"
    client_id: str = "api"


# ==================================================
# HEALTH CHECK
# ==================================================

@router.get("/health")
def health():
    return {
        "status": "ok",
        "service": "hostel-smart-dns"
    }


# ==================================================
# DASHBOARD
# ==================================================

@router.get("/dashboard")
async def dashboard(db: Session = Depends(get_db)):

    total = db.scalar(
        select(func.count(DNSQuery.id))
    ) or 0

    blocked = db.scalar(
        select(func.count(DNSQuery.id)).where(
            DNSQuery.decision == "blocked"
        )
    ) or 0

    average_latency = db.scalar(
        select(func.avg(DNSQuery.latency_ms))
    ) or 0

    cache_stats = await cache.stats()

    return {
        "total_requests": total,
        "ads_trackers_blocked": blocked,
        "cache": cache_stats,
        "average_latency_ms": round(float(average_latency), 2),
        "active_workers": threading.active_count(),
        "configured_workers": 8,
        "cpu_percent": psutil.cpu_percent(interval=None),
        "memory_percent": psutil.virtual_memory().percent,
        "uptime_seconds": int(time.monotonic())
    }


# ==================================================
# DNS STATISTICS
# ==================================================

@router.get("/dns/stats")
def dns_stats(db: Session = Depends(get_db)):

    total = db.scalar(
        select(func.count(DNSQuery.id))
    ) or 0

    blocked = db.scalar(
        select(func.count(DNSQuery.id)).where(
            DNSQuery.decision == "blocked"
        )
    ) or 0

    average = db.scalar(
        select(func.avg(DNSQuery.latency_ms))
    ) or 0

    return {
        "total": total,
        "blocked": blocked,
        "average_latency_ms": round(float(average), 2)
    }


# ==================================================
# DNS QUERY HISTORY
# ==================================================

@router.get("/dns/queries")
def dns_queries(
    limit: int = 100,
    db: Session = Depends(get_db)
):

    limit = max(1, min(limit, 500))

    records = db.scalars(
        select(DNSQuery)
        .order_by(DNSQuery.id.desc())
        .limit(limit)
    ).all()

    return [
        {
            "id": item.id,
            "domain": item.domain,
            "qtype": item.qtype,
            "decision": item.decision,
            "reason": item.reason,
            "latency_ms": item.latency_ms,
            "created_at": (
                item.created_at.isoformat()
                if item.created_at else None
            )
        }
        for item in records
    ]


# ==================================================
# DNS QUERY PROCESSING
# ==================================================

@router.post("/dns/query")
async def dns_query(query: QueryIn):

    try:
        domain = normalize_domain(query.domain)

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    return await process_query(
        domain,
        query.qtype,
        query.client_id
    )


# ==================================================
# TRACKER / ML ANALYSIS
# ==================================================

@router.post("/trackers/analyze")
def analyze_tracker(domain: str):

    try:
        domain = normalize_domain(domain)

    except ValueError as error:
        raise HTTPException(422, str(error))

    return predict(domain)


@router.get("/trackers")
def get_trackers(db: Session = Depends(get_db)):

    records = db.scalars(
        select(DomainRule).where(
            DomainRule.kind == "block"
        )
    ).all()

    return [
        {
            "domain": item.domain,
            "category": item.category,
            "source": item.source
        }
        for item in records
    ]


@router.get("/ml/metrics")
def ml_metrics():

    return {
        "model": "RandomForest",
        "version": "rf-demo-v1",
        "training_data": "synthetic educational dataset",
        "automatic_blocking": False
    }


# ==================================================
# CACHE MANAGEMENT
# ==================================================

@router.get("/cache/stats")
async def cache_stats():
    return await cache.stats()


@router.post(
    "/cache/clear",
    dependencies=[Depends(admin)]
)
async def clear_cache():

    await cache.clear()

    return {
        "status": "success",
        "cleared": True
    }


# ==================================================
# OPERATING SYSTEM MONITORING
# ==================================================

@router.get("/os/workers")
def workers():

    return {
        "configured_workers": 8,
        "active_threads": threading.active_count(),
        "architecture": "asyncio event loop + bounded threadpool",
        "queue_limit": 500,
        "status": "running"
    }


@router.get("/os/metrics")
def os_metrics():

    return {
        "cpu_percent": psutil.cpu_percent(interval=None),
        "memory_percent": psutil.virtual_memory().percent,
        "threads": threading.active_count()
    }


# ==================================================
# CLIENT STATUS
# ==================================================

@router.get("/clients")
def clients():

    return {
        "simulation_supported": True,
        "active_simulated_clients": 0
    }


# ==================================================
# SIMULATION START
# MAXIMUM: 100 CLIENTS
# MAXIMUM: 100 REQUESTS PER CLIENT
# TOTAL: 10,000 REQUESTS
# ==================================================

@router.post("/simulation/start")
async def simulation_start(
    clients: int = 1,
    requests_per_client: int = 1
):

    clients = max(1, min(clients, 100))
    requests_per_client = max(
        1,
        min(requests_per_client, 100)
    )

    domains = [
        "example.com",
        "ads.example.test",
        "tracker.example.test",
        "python.org",
        "openai.com"
    ]

    semaphore = asyncio.Semaphore(25)
    started = time.perf_counter()

    async def one(client_index, request_index):

        async with semaphore:

            try:
                domain = domains[
                    (client_index + request_index) % len(domains)
                ]

                result = await asyncio.wait_for(
                    process_query(
                        domain,
                        "A",
                        f"sim-{client_index}"
                    ),
                    timeout=10
                )

                if not isinstance(result, dict):
                    return {
                        "error": "Invalid DNS response"
                    }

                return result

            except asyncio.TimeoutError:

                return {
                    "error": "DNS query timed out"
                }

            except Exception as error:

                return {
                    "error": str(error) or type(error).__name__
                }

    tasks = [
        one(i, j)
        for i in range(clients)
        for j in range(requests_per_client)
    ]

    results = await asyncio.gather(*tasks)

    elapsed = time.perf_counter() - started

    successful = [
        result for result in results
        if "error" not in result
    ]

    failed = len(results) - len(successful)

    latencies = [
        float(result.get("latency_ms", 0))
        for result in successful
    ]

    blocked = sum(
        1 for result in successful
        if result.get(
            "status",
            result.get("decision")
        ) == "blocked"
    )

    ordered = sorted(latencies)

    return {
        "status": "completed",
        "clients": clients,
        "requests_per_client": requests_per_client,
        "total_requests": len(results),
        "successful_requests": len(successful),
        "failed_requests": failed,
        "duration_seconds": round(elapsed, 3),
        "requests_per_second": round(
            len(successful) / max(elapsed, 0.001),
            2
        ),
        "average_latency_ms": round(
            sum(latencies) / len(latencies),
            2
        ) if latencies else 0,
        "p95_latency_ms": round(
            ordered[int(0.95 * (len(ordered) - 1))],
            2
        ) if ordered else 0,
        "blocked": blocked
    }


# ==================================================
# SIMULATION STOP
# ==================================================

@router.post(
    "/simulation/stop",
    dependencies=[Depends(admin)]
)
def simulation_stop():

    return {
        "stopped": True,
        "note": "Simulation requests complete per API call."
    }


# ==================================================
# BLOCKLIST
# ==================================================

@router.get("/blocklist")
def get_blocklist(db: Session = Depends(get_db)):

    records = db.scalars(
        select(DomainRule).where(
            DomainRule.kind == "block"
        )
    ).all()

    return [
        {
            "id": item.id,
            "domain": item.domain,
            "category": item.category,
            "source": item.source
        }
        for item in records
    ]


@router.post(
    "/blocklist",
    dependencies=[Depends(admin)]
)
def add_block(
    rule: RuleIn,
    db: Session = Depends(get_db)
):

    try:
        domain = normalize_domain(rule.domain)

    except ValueError as error:
        raise HTTPException(422, str(error))

    existing = db.scalar(
        select(DomainRule).where(
            DomainRule.domain == domain
        )
    )

    if existing:

        existing.kind = "block"
        existing.category = rule.category
        existing.source = rule.source

    else:

        db.add(
            DomainRule(
                domain=domain,
                kind="block",
                category=rule.category,
                source=rule.source
            )
        )

    db.commit()

    return {
        "domain": domain,
        "kind": "block"
    }


@router.delete(
    "/blocklist/{rule_id}",
    dependencies=[Depends(admin)]
)
def delete_block(
    rule_id: int,
    db: Session = Depends(get_db)
):

    item = db.get(DomainRule, rule_id)

    if not item or item.kind != "block":
        raise HTTPException(
            status_code=404,
            detail="Block rule not found"
        )

    db.delete(item)
    db.commit()

    return {
        "deleted": True
    }


# ==================================================
# ALLOWLIST
# ==================================================

@router.get("/allowlist")
def get_allowlist(db: Session = Depends(get_db)):

    records = db.scalars(
        select(DomainRule).where(
            DomainRule.kind == "allow"
        )
    ).all()

    return [
        {
            "id": item.id,
            "domain": item.domain,
            "source": item.source
        }
        for item in records
    ]


@router.post(
    "/allowlist",
    dependencies=[Depends(admin)]
)
def add_allow(
    rule: RuleIn,
    db: Session = Depends(get_db)
):

    try:
        domain = normalize_domain(rule.domain)

    except ValueError as error:
        raise HTTPException(422, str(error))

    existing = db.scalar(
        select(DomainRule).where(
            DomainRule.domain == domain
        )
    )

    if existing:

        existing.kind = "allow"
        existing.source = rule.source

    else:

        db.add(
            DomainRule(
                domain=domain,
                kind="allow",
                category=rule.category,
                source=rule.source
            )
        )

    db.commit()

    return {
        "domain": domain,
        "kind": "allow"
    }


@router.delete(
    "/allowlist/{rule_id}",
    dependencies=[Depends(admin)]
)
def delete_allow(
    rule_id: int,
    db: Session = Depends(get_db)
):

    item = db.get(DomainRule, rule_id)

    if not item or item.kind != "allow":
        raise HTTPException(
            status_code=404,
            detail="Allow rule not found"
        )

    db.delete(item)
    db.commit()

    return {
        "deleted": True
    }


# ==================================================
# BLOCKED ADS
# ==================================================

@router.get("/ads/blocked")
def ads_blocked(db: Session = Depends(get_db)):

    records = db.scalars(
        select(DomainRule).where(
            DomainRule.kind == "block",
            DomainRule.category == "ads"
        )
    ).all()

    return [
        {
            "domain": item.domain,
            "category": item.category
        }
        for item in records
    ]


# ==================================================
# APPLICATION LOGS
# ==================================================

@router.get("/logs")
def logs(db: Session = Depends(get_db)):

    return dns_queries(
        limit=100,
        db=db
    )


# ==================================================
# SETTINGS
# ==================================================

@router.get("/settings")
def settings():

    return {
        "dns_port": 5353,
        "upstream_dns": "configured by UPSTREAM_DNS",
        "risk_threshold": "configured by RISK_THRESHOLD",
        "ml_auto_block": False
    }