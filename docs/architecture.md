# Architecture

Student device → authorized gateway → domain validation → allowlist → blocklist → TTL cache → advisory ML → upstream DNS forwarder → response. Admin UI communicates with FastAPI. SQLite stores rule and query metadata.
