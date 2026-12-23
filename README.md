# Hostel Wi-Fi Is Slow? — Smart DNS Gateway MVP

A local-first DNS filtering and observability MVP combining a FastAPI control plane, SQLite event store, TTL-aware cache, DNS listener, asyncio request handling, advisory Random Forest domain classifier, and React dashboard.

## Important scope and safety notes

- This is a **development MVP**, not a production-ready recursive resolver or a proven bandwidth accelerator.
- DNS listener binds to `127.0.0.1:5353` only. Do not expose it to the public internet. Real hostel deployment requires written network-owner authorization, a restricted LAN bind/firewall allowlist, monitoring and a proper resolver such as Unbound.
- The demo DNS service forwards to the configured upstream resolver. This is **forwarding**, not iterative recursion. For recursive resolution, configure Unbound to perform recursion and point this gateway to its local listener.
- The demo listener handles UDP DNS. TCP DNS, full CNAME chain processing, DNSSEC validation, encrypted DNS policy and robust production protocol edge cases are not implemented in this MVP.
- The bundled ML dataset is synthetic and educational. ML output is advisory; unknown domains are never blocked automatically.
- DNS filtering cannot remove first-party ads, HTTPS content, or ads served from the same domain as wanted content. It does not guarantee faster Wi-Fi. Use load-test measurements to establish any effect.

## Windows 11 setup

1. Install Python 3.11 and Node.js 20 LTS.
2. Open a terminal in `hostel-wifi-smart-dns`.
3. Create and activate the virtual environment:
   ```powershell
   cd backend
   py -3.11 -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   Copy-Item .env.example .env
   ```
4. Train the demonstration model:
   ```powershell
   python -m app.ml.train
   ```
5. Start the API and loopback DNS listener:
   ```powershell
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
6. In a second terminal:
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
7. Open `http://localhost:5173`. API docs: `http://127.0.0.1:8000/docs`.
8. Demo admin credentials are `admin` / `HostelAdmin@123`. Change these and `SECRET_KEY` in `.env` before any shared environment. Never use demo credentials on a real network.

## DNS test

After backend starts, query the local DNS listener with a DNS client such as `nslookup example.com 127.0.0.1` (server port 5353 may need a tool supporting custom ports; the API endpoint `/api/dns/query` is the portable demo test). Seed domains `ads.example.test` and `tracker.example.test` return NXDOMAIN. Add/allow rules through authenticated APIs in `/docs`.

## Linux deployment outline (authorized networks only)

1. Deploy on a hardened Linux host with a static LAN address; use a dedicated service account, firewall and updates.
2. Install and configure Unbound locally for iterative recursion (`interface: 127.0.0.1`, `access-control: 127.0.0.0/8 allow`, `root-hints` and DNSSEC validation enabled). Point `UPSTREAM_DNS`/resolver integration at the local Unbound instance after adapting the upstream port/interface.
3. Run the application under systemd or containers. Put a reverse proxy with TLS in front of the admin API; restrict admin access to management VLAN/VPN.
4. For the production DNS listener, implement and test LAN binding, UDP **and TCP** port 53, query ACLs, rate limits, DNSSEC behaviour, health checks and failover before router configuration.
5. Only after approval, configure DHCP option 6 on the hostel router to advertise the gateway IP. Keep rollback instructions and retain the previous DNS configuration.
6. Never run an unrestricted public recursive resolver. Do not intercept DoH/DoT or inspect HTTPS traffic.

## Tests

From `backend` with the virtual environment active:
```powershell
$env:PYTHONPATH="."
pytest -q
```

## API overview

FastAPI routes include `/api/health`, `/api/dashboard`, `/api/dns/stats`, `/api/dns/queries`, `/api/dns/query`, `/api/blocklist`, `/api/allowlist`, `/api/cache/stats`, `/api/os/workers`, `/api/ml/metrics`, `/api/trackers/analyze`, and `/api/simulation/start`. Administrator write operations use HTTP Basic authentication. See `/docs` for exact schemas.

## Architecture

Request order: normalize/validate → explicit allowlist → explicit blocklist → TTL cache → advisory ML score → bounded executor upstream forwarding → cache using minimum answer TTL → log aggregate query event. Allow rules take precedence over block rules. ML never makes the enforcement decision.
