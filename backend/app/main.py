from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import select

from app.database.db import Base, engine, SessionLocal
from app.models.tables import DomainRule
from app.api.routes import router
from app.dns.engine import start_dns


app = FastAPI(
    title="Hostel Smart DNS Firewall",
    version="1.0.0",
    description=(
        "Local-first DNS filtering, TTL cache, "
        "advisory ML and concurrency monitoring."
    )
)


# CORS CONFIGURATION
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
         "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://10.110.121.5:5174",
        "https://hostel-wifi-smart-dns.vercel.app/",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# REGISTER API ROUTES
app.include_router(router)


# DATABASE AND DNS STARTUP
@app.on_event("startup")
def startup():

    # Create database tables
    Base.metadata.create_all(bind=engine)

    # Add demo blocklist domains
    db = SessionLocal()

    try:
        seeds = [
            ("ads.example.test", "ads"),
            ("tracker.example.test", "tracker"),
        ]

        for domain, category in seeds:

            existing = db.scalar(
                select(DomainRule).where(
                    DomainRule.domain == domain
                )
            )

            if not existing:
                db.add(
                    DomainRule(
                        domain=domain,
                        kind="block",
                        category=category,
                        source="demo-seed"
                    )
                )

        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

    # Start local DNS listener
    try:
        start_dns(5353)
        print("DNS listener started on port 5353")

    except Exception as error:
        print("DNS listener not started:", error)


@app.get("/")
def root():
    return {
        "message": "Hostel Smart DNS Firewall Backend is Running",
        "status": "success",
        "docs": "/docs"
    }