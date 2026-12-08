"""Seed the cscs table with SAMPLE Common Service Centres for demos.

*** SAMPLE DATA — NOT REAL CSC RECORDS ***
The names, addresses and coordinates below are illustrative. The
localities and roads are real and the coordinates fall inside them, but
these are not verified centres from the official CSC directory. Replace
them with real data before any real-world use.

Safe to run more than once: a centre whose name is already in the table
is skipped, so re-running never creates duplicates.

Run from the backend/ folder:
    .venv/Scripts/python.exe -m scripts.seed_cscs
"""

# Import app.db.base first — circular import guard (see CLAUDE.md).
import app.db.base  # noqa: F401
from app.db.session import SessionLocal
from app.models.csc import CSC

# SAMPLE DATA. Every centre is within 25 km (the endpoint's default
# radius) of central Mumbai (19.0760, 72.8777).
SAMPLE_CSCS: dict[str, list[dict]] = {
    "Mumbai": [
        {
            "name": "CSC Digital Seva Kendra - Kurla West",
            "address": "LBS Marg, near Kurla Railway Station, Kurla West, Mumbai, Maharashtra 400070",
            "latitude": 19.0726,
            "longitude": 72.8845,
        },
        {
            "name": "CSC Jan Seva Kendra - Ghatkopar East",
            "address": "MG Road, near Ghatkopar Railway Station, Ghatkopar East, Mumbai, Maharashtra 400077",
            "latitude": 19.0790,
            "longitude": 72.9080,
        },
        {
            "name": "CSC Maha e-Seva Kendra - Chembur",
            "address": "N G Acharya Marg, near Chembur Railway Station, Chembur, Mumbai, Maharashtra 400071",
            "latitude": 19.0522,
            "longitude": 72.9005,
        },
        {
            "name": "CSC Digital Seva Kendra - Andheri East",
            "address": "Andheri Kurla Road, near Andheri Railway Station, Andheri East, Mumbai, Maharashtra 400069",
            "latitude": 19.1136,
            "longitude": 72.8697,
        },
        {
            "name": "CSC Aaple Sarkar Seva Kendra - Bandra West",
            "address": "Hill Road, near Bandra Talao, Bandra West, Mumbai, Maharashtra 400050",
            "latitude": 19.0596,
            "longitude": 72.8295,
        },
        {
            "name": "CSC Maha e-Seva Kendra - Dadar West",
            "address": "Ranade Road, near Dadar Railway Station, Dadar West, Mumbai, Maharashtra 400028",
            "latitude": 19.0178,
            "longitude": 72.8478,
        },
        {
            "name": "CSC Jan Seva Kendra - Fort",
            "address": "D N Road, near Chhatrapati Shivaji Maharaj Terminus, Fort, Mumbai, Maharashtra 400001",
            "latitude": 18.9398,
            "longitude": 72.8355,
        },
        {
            "name": "CSC Digital Seva Kendra - Borivali West",
            "address": "S V Road, near Borivali Railway Station, Borivali West, Mumbai, Maharashtra 400092",
            "latitude": 19.2307,
            "longitude": 72.8567,
        },
    ],
}


def seed() -> None:
    db = SessionLocal()
    try:
        existing = {name for (name,) in db.query(CSC.name).all()}
        added = 0
        for city, centres in SAMPLE_CSCS.items():
            city_added = 0
            for centre in centres:
                if centre["name"] in existing:
                    continue
                db.add(CSC(is_active=True, **centre))
                existing.add(centre["name"])
                city_added += 1
            added += city_added
            print(f"{city}: added {city_added}, skipped {len(centres) - city_added} already present")
        db.commit()
        print(f"Done. Added {added} sample centres. cscs table now has {db.query(CSC).count()} rows.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
