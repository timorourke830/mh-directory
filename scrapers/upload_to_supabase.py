"""
Upload cleaned.csv to the Supabase 'contractors' table via the REST API.
Uses httpx (already installed) — no supabase SDK needed.
"""
import pandas as pd
import httpx
import re
import math
import sys
import time

sys.stdout.reconfigure(encoding='utf-8')

SUPABASE_URL = "https://kkpzlqebsxufegsospfq.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImtrcHpscWVic3h1ZmVnc29zcGZxIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc3MTM0OTM0NywiZXhwIjoyMDg2OTI1MzQ3fQ.ISVr-HnDgCbfHVmWzipttQLGoFx6QvJ3H5xDQkEcwaA"
TABLE = "contractors"
BATCH_SIZE = 500  # Supabase REST API handles up to ~1000 rows per request


def make_slug(name, city):
    """Generate a URL-friendly slug from name + city."""
    raw = f"{name}-{city}" if pd.notna(city) else str(name)
    raw = raw.lower()
    raw = re.sub(r"[^a-z0-9\s-]", "", raw)  # remove special chars
    raw = re.sub(r"[\s-]+", "-", raw)         # spaces/hyphens → single hyphen
    raw = raw.strip("-")
    return raw[:200]  # reasonable max length


def clean_val(v):
    """Convert pandas NaN/NaT to None for JSON serialization."""
    if v is None:
        return None
    if isinstance(v, float) and math.isnan(v):
        return None
    if isinstance(v, (int, float)):
        # Keep numbers as-is but convert numpy types
        if isinstance(v, float) and v == int(v):
            return int(v)
        return float(v) if isinstance(v, float) else int(v)
    return str(v) if v is not None else None


def map_row(row):
    """Map a CSV row to the contractors table schema."""
    name = str(row.get("name", "")) if pd.notna(row.get("name")) else ""
    city = str(row.get("city", "")) if pd.notna(row.get("city")) else ""

    # Clean phone: keep as-is (OutScraper gives +1 format)
    phone = clean_val(row.get("phone"))

    # Postal code: ensure it's a string, zero-padded to 5 digits
    zip_code = row.get("postal_code")
    if pd.notna(zip_code):
        zip_code = str(int(float(zip_code))).zfill(5)
    else:
        zip_code = None

    return {
        "name": clean_val(row.get("name")),
        "slug": make_slug(name, city),
        "phone": phone,
        "email": None,  # OutScraper doesn't provide email
        "website_url": clean_val(row.get("website")),
        "address": clean_val(row.get("street")),
        "city": clean_val(row.get("city")),
        "state": clean_val(row.get("state_code")),
        "zip": zip_code,
        "latitude": clean_val(row.get("latitude")),
        "longitude": clean_val(row.get("longitude")),
        "google_place_id": clean_val(row.get("place_id")),
        "google_rating": clean_val(row.get("rating")),
        "google_review_count": clean_val(row.get("reviews")),
        "source": "outscraper",
        # Enrichment columns — left NULL
        "services": None,
        "home_types": None,
        "fha_va_compliant": None,
        "warranty_info": None,
        "years_in_business": None,
        "starting_price_low": None,
        "starting_price_high": None,
        "emergency_service": None,
        "service_area_description": None,
        "enriched_at": None,
        "license_number": None,
        "license_type": None,
        "license_state": None,
        "license_status": None,
        "license_expiry": None,
        "service_radius_miles": None,
    }


def main():
    df = pd.read_csv("cleaned.csv")
    print(f"Loaded {len(df)} rows from cleaned.csv")

    # Map all rows
    records = [map_row(row) for _, row in df.iterrows()]

    # Deduplicate slugs by appending a counter
    slug_counts = {}
    for rec in records:
        slug = rec["slug"]
        if slug in slug_counts:
            slug_counts[slug] += 1
            rec["slug"] = f"{slug}-{slug_counts[slug]}"
        else:
            slug_counts[slug] = 0

    duped_slugs = sum(1 for v in slug_counts.values() if v > 0)
    print(f"Slug collisions resolved: {duped_slugs}")

    # Upload in batches
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation,count=exact",
    }

    url = f"{SUPABASE_URL}/rest/v1/{TABLE}"
    total_inserted = 0
    total_errors = 0

    with httpx.Client(timeout=60.0) as client:
        for i in range(0, len(records), BATCH_SIZE):
            batch = records[i : i + BATCH_SIZE]
            batch_num = i // BATCH_SIZE + 1
            total_batches = math.ceil(len(records) / BATCH_SIZE)

            resp = client.post(url, json=batch, headers=headers)

            if resp.status_code in (200, 201):
                # Count from content-range header or response body
                inserted = len(resp.json()) if resp.json() else len(batch)
                total_inserted += inserted
                print(f"  Batch {batch_num}/{total_batches}: {inserted} rows inserted")
            else:
                total_errors += len(batch)
                print(f"  Batch {batch_num}/{total_batches}: ERROR {resp.status_code}")
                print(f"    {resp.text[:500]}")
                # If first batch fails, stop early
                if batch_num == 1:
                    print("\nFirst batch failed. Stopping.")
                    break

            # Small delay between batches to be kind to the API
            if i + BATCH_SIZE < len(records):
                time.sleep(0.5)

    print(f"\n{'='*50}")
    print(f"UPLOAD COMPLETE")
    print(f"{'='*50}")
    print(f"Total inserted: {total_inserted}")
    print(f"Total errors:   {total_errors}")
    print(f"Total rows:     {len(records)}")


if __name__ == "__main__":
    main()
