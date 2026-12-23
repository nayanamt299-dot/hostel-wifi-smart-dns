import re
from sqlalchemy import select
from app.models.tables import DomainRule

DOMAIN_RE=re.compile(r"^(?=.{1,253}$)(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}$")
def normalize_domain(domain:str)->str:
    d=domain.strip().rstrip('.').lower()
    if not DOMAIN_RE.match(d): raise ValueError("Invalid domain name")
    return d

def match_rule(db, domain):
    domain=domain.lower().rstrip('.')
    rules=db.scalars(select(DomainRule)).all()
    matches=[r for r in rules if domain==r.domain or domain.endswith('.'+r.domain)]
    # Explicit allowlist has precedence over blocklist.
    allow=next((r for r in matches if r.kind=='allow'),None)
    if allow: return 'allow', allow.source
    block=next((r for r in matches if r.kind=='block'),None)
    if block: return 'block', block.source
    return None, None
