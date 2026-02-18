"""
Clean combined-raw.csv by removing businesses that are clearly NOT
mobile/manufactured home service contractors.

Strategy:
  1. Define exact-match REMOVE categories
  2. Define keyword-based REMOVE patterns for long-tail junk
  3. RESCUE rows from remove categories if their name contains service keywords
     (catches miscategorized service contractors)
  4. Everything not matching a remove rule is KEPT
"""
import pandas as pd
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

df = pd.read_csv('combined-raw.csv')
print(f"Starting rows: {len(df)}")

# ── Service keyword pattern (used to rescue miscategorized rows) ──
SERVICE_KW = re.compile(
    r'(?i)\b(repair|service|transport|level|relevel|supply|restoration|'
    r'contractor|plumb|electric|hvac|heat|roof|foundation|instal|'
    r'mover|moving|setup|set.up|skirting|underpin|anchor|tie.down|'
    r'remodel|handyman|maintenance)\b'
)

MH_KW = re.compile(
    r'(?i)(mobile home|manufactured|modular home|trailer home|double.wide|single.wide)'
)

# Categories where MH context is already implied (dealers/parks that sell/rent MH).
# For these, having a service keyword in the name is enough to rescue.
MH_IMPLIED_CATS = {
    'Mobile home dealer', 'Mobile home park', 'Mobile home rental agency',
    'RV park',  # many MH service cos are miscategorized here
    'RV dealer', 'RV supply store',
    'Non-profit organization',
}

def should_rescue(row):
    """
    Decide if a row in a remove category should be rescued.
    - MH-implied categories: rescue if name has service keywords
    - Other categories: rescue only if name has BOTH service + MH keywords
    """
    name = str(row.get('name', ''))
    cat = str(row.get('category', ''))
    has_svc = bool(SERVICE_KW.search(name))
    has_mh = bool(MH_KW.search(name))

    if cat in MH_IMPLIED_CATS:
        return has_svc
    else:
        return has_svc and has_mh

# ═══════════════════════════════════════════════════════════════════
# BATCH 1: High-volume obvious removes
# ═══════════════════════════════════════════════════════════════════
batch1_remove = {
    'Mobile home dealer',        # sells homes, not service
    'Mobile home park',          # rents lots, not repairs
    'Mobile home rental agency', # rents homes
    'Custom home builder',       # not manufactured home service
    'Log home builder',          # not manufactured homes
    'RV repair shop',            # RV, not MH
    'RV park',                   # RV, not MH
    'RV dealer',                 # RV, not MH
    'Cell phone store',          # Google confused "mobile"
    'Mobile phone repair shop',  # Google confused "mobile"
    'Phone repair service',      # Google confused "mobile"
}

# ═══════════════════════════════════════════════════════════════════
# BATCH 2: Auto, insurance, real estate, storage, associations
# ═══════════════════════════════════════════════════════════════════
batch2_remove = {
    'Auto repair shop', 'Auto body shop', 'Auto glass shop',
    'Auto glass repair service', 'Auto dent removal service',
    'Auto electrical service', 'Auto market',
    'Insurance agency', 'Insurance company', 'Insurance broker',
    'Health insurance agency', 'Home insurance agency',
    'Real estate agency', 'Real estate developer', 'Real estate consultant',
    'Real estate', 'Real estate appraiser', 'Commercial real estate agency',
    'Real estate agent',
    'Self-storage facility', 'Storage',
    'Association / Organization',  # industry associations
    'Non-profit organization',     # housing associations (rescue w/ service kw)
    'Homeowners\' association', 'Housing authority', 'Housing cooperative',
    'Housing society', 'Housing complex',
    'Property management company', 'Property investment company',
}

# ═══════════════════════════════════════════════════════════════════
# BATCH 3: Long-tail junk categories
# ═══════════════════════════════════════════════════════════════════
batch3_remove = {
    # Food & drink
    'restaurants', 'Deli', 'Hamburger restaurant', 'Sushi restaurant',
    'Bakery', 'Caterer', 'Dessert shop', 'Food bank',
    'Food products supplier', 'Grocery store', 'Butcher shop',
    'Meat wholesaler', 'Mobile caterer', 'Restaurant supply store',
    'coffee shops', 'cafes', 'Wine store', 'Coffee machine supplier',

    # Medical / Health
    'Medical clinic', 'Medical Center', 'Medical spa', 'Medical supply store',
    'Urgent care center', 'Hospital', 'Veterans hospital', 'Surgical center',
    'Dentist', 'Physical therapist', 'Physical therapy clinic',
    'Massage therapist', 'Alternative medicine practitioner',
    'IV therapy service', 'Wheelchair store', 'Mobility equipment supplier',
    'Orthopedic shoe store', 'Home health care service',
    'Pharmacy',

    # Retail / Personal
    'Clothing store', 'Women\'s clothing store', 'Men\'s clothing store',
    'Clothing alteration service', 'Sportswear store',
    'Jewelry store', 'Jewelry designer', 'Jeweler',
    'Shoe store', 'Shoe repair shop',
    'Cosmetics store', 'Make-up artist',
    'Department store', 'Dollar store', 'Shopping mall',
    'Mattress store', 'Bedding store', 'Furniture store',
    'Children\'s furniture store', 'Bar restaurant furniture store',
    'Office furniture store', 'Antique furniture store',
    'Convenience store',

    # Beauty / Personal care
    'Beauty salon', 'Hair salon', 'Hairdresser', 'Nail salon',
    'Barber shop', 'Facial spa', 'Pilates studio',

    # Pets
    'Veterinarian', 'Pet groomer', 'Animal hospital', 'Animal protection organization',

    # Auto / Vehicles (not MH)
    'Tire shop', 'Tire repair shop', 'Used tire shop', 'Wheel store',
    'Transmission shop', 'Car wash', 'Car detailing service',
    'Car repair and maintenance service', 'Car accessories store',
    'Car alarm supplier', 'Car stereo store',
    'BMW dealer', 'Ford dealer', 'Hyundai dealer', 'Nissan dealer',
    'Volvo dealer', 'Motor vehicle dealer', 'Used car dealer',
    'Mechanic', 'Diesel engine repair service',
    'Truck repair shop',  # auto truck, not MH transport

    # RV (more)
    'RV supply store',  # pure RV supply
    'RV inspection service',
    'Recreational vehicle rental agency',
    'Venta de caravanas y autocaravanas',  # Spanish RV sales

    # Electronics / Computers / Telecom
    'Electronics store', 'Electronics repair shop',
    'Computer repair service', 'Computer support and services',
    'Computer consultant', 'Computer store', 'Computer service',
    'Computer networking service', 'Computer security service',
    'Data recovery service', 'Television repair service',
    'Software company', 'Web hosting company',
    'Internet service provider', 'Internet marketing service',
    'Telecommunications service provider', 'Mobile network operator',
    'Tienda de m\u00f3viles',  # Spanish cell phone store
    'Home automation company',  # smart home, not MH
    'Home cinema installation',

    # Government / Legal / Education
    'Department of motor vehicles', 'Visa and passport office',
    'Passport office', 'Passport photo processor', 'Probation office',
    'Government office', 'State government office',
    'City or town hall', 'County government office', 'Public works department',
    'Department of housing',
    'Technical school', 'Training center', 'Truck driving school',
    'Notary public', 'Title company',

    # Finance
    'Bank', 'Mortgage lender', 'Mortgage broker', 'Loan agency',
    'Finance broker', 'Financial institution',

    # Transportation (non-MH)
    'Towing service', 'Limousine service', 'Chauffeur service',
    'Bus company', 'Train station', 'Bridge',
    'Bicycle repair shop', 'Bicycle store', 'Bicycle rental service',
    'Boat repair shop', 'Marina',

    # Shipping / Logistics
    'Shipping and mailing service', 'Shipping company', 'Shipping service',
    'Mailing service', 'Delivery service', 'Logistics service',
    'Packaging supply store', 'Moving supply store',

    # Marketing / Business services
    'Advertising agency', 'Marketing agency', 'Marketing consultant',
    'Design agency', 'E commerce agency', 'Video production service',
    'Photography studio', 'Print shop', 'Promotional products supplier',
    'Business management consultant', 'Business to business service',
    'Business development service', 'Translation service',
    'Recruiter', 'Temp agency', 'Talent agency',
    'Academic department',
    'Audio visual consultant', 'Audio visual equipment supplier',
    'Audiovisual equipment rental service',

    # Misc clearly irrelevant
    'Cannabis store', 'Gas station', 'Parking garage',
    'Indoor golf course', 'Boxing gym', 'Gym',
    'Club', 'Event planner',
    'Religious organization', 'Church',
    'Music instructor',
    'Homeless shelter', 'Assisted living facility',
    'Retirement community',
    'Container terminal',
    'Exhibition and trade center',
    'Watch repair service',
    'Sewing machine repair service', 'Sewing shop',
    'Sharpening service', 'Leather goods store',
    'Leather repair service',
    'Dry cleaner', 'Cleaners', 'House cleaning service',
    'Window cleaning service',
    'Laundry service',
    'Money transfer service',
    'Ice supplier',
    'Office supply store', 'Office space rental agency',
    'Warehouse club',

    # Hotels / Lodging
    'hotels', 'Motel', 'Bed & breakfast', 'Vacation rental',

    # Attractions / Entertainment
    'attractions',

    # Housing (not service)
    'Apartment building', 'Apartment rental agency',
    'Housing development',
    'Log cabins',  # like log home builder

    # More misc junk
    'Child care agency', 'Day care center',
    'Post office', 'Picture frame shop',
    'Farm equipment supplier', 'Lawn mower store',
    'Key duplication service', 'Basketball court contractor',
    'Elevator service', 'Elevator manufacturer',

    # Landscaping (not MH service)
    'Landscape architect', 'Landscape designer', 'Landscaping supply store',

    # Security (guard services, not installation)
    'Security guard service',

    # Swimming pools
    'Swimming pool contractor',

    # Portable toilets
    'Portable toilet supplier',
}

# ═══════════════════════════════════════════════════════════════════
# Apply removal logic
# ═══════════════════════════════════════════════════════════════════
all_remove_cats = batch1_remove | batch2_remove | batch3_remove

# Mark rows for removal
in_remove_cat = df['category'].isin(all_remove_cats)

# Rescue rows that look like MH service contractors despite being in a remove category
rescue_mask = df.apply(should_rescue, axis=1)

# Final remove: in a remove category AND NOT rescued by service keywords
remove_mask = in_remove_cat & ~rescue_mask

# ═══════════════════════════════════════════════════════════════════
# Report
# ═══════════════════════════════════════════════════════════════════
removed = df[remove_mask]
rescued = df[in_remove_cat & rescue_mask]
kept = df[~remove_mask]

print(f"\n{'='*60}")
print(f"REMOVAL SUMMARY")
print(f"{'='*60}")
print(f"Total rows:              {len(df):>5}")
print(f"Rows removed:            {len(removed):>5}")
print(f"Rows rescued (svc kw):   {len(rescued):>5}")
print(f"Rows kept:               {len(kept):>5}")

# Breakdown by batch
b1_removed = removed[removed['category'].isin(batch1_remove)]
b2_removed = removed[removed['category'].isin(batch2_remove)]
b3_removed = removed[removed['category'].isin(batch3_remove)]
print(f"\nBatch 1 (dealers/parks/RV/phone):  {len(b1_removed):>5} removed")
print(f"Batch 2 (auto/ins/RE/storage):     {len(b2_removed):>5} removed")
print(f"Batch 3 (long-tail junk):          {len(b3_removed):>5} removed")

# Top removed categories
print(f"\nTop 15 removed categories:")
for cat, count in removed['category'].value_counts().head(15).items():
    print(f"  {count:>5}  {cat}")

# Show rescued examples
print(f"\nRescued service contractors ({len(rescued)} rows):")
for _, r in rescued.head(15).iterrows():
    print(f"  [{r['category']}] {r['name']}")

# Show what categories remain
print(f"\nKept categories breakdown (top 20):")
for cat, count in kept['category'].value_counts().head(20).items():
    print(f"  {count:>5}  {cat}")

# Save
kept.to_csv('cleaned.csv', index=False)
print(f"\nSaved cleaned.csv with {len(kept)} rows.")
