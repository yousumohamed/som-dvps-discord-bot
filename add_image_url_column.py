"""
Run this with Railway environment variables to add image_url column.
Usage: railway run python add_image_url_column.py
"""

import os
import psycopg2

# Get Railway database URL from environment
database_url = os.getenv('DATABASE_URL')

if not database_url:
    print("[ERROR] DATABASE_URL not found. Run this with: railway run python add_image_url_column.py")
    exit(1)

# Replace internal hostname with public one if needed
if 'postgres.railway.internal' in database_url:
    # Get public URL instead
    database_public_url = os.getenv('DATABASE_PUBLIC_URL')
    if database_public_url:
        database_url = database_public_url
        print("Using DATABASE_PUBLIC_URL for external connection...")
    else:
        print("[ERROR] Cannot connect from outside Railway. DATABASE_PUBLIC_URL not found.")
        exit(1)

print("Connecting to Railway database...")

try:
    # Connect to database
    conn = psycopg2.connect(database_url)
    cursor = conn.cursor()
    
    # Add image_url column if it doesn't exist
    print("Adding image_url column to giveaways table...")
    try:
        cursor.execute("ALTER TABLE giveaways ADD COLUMN image_url TEXT")
        conn.commit()
        print("[SUCCESS] Added image_url column to giveaways table!")
    except Exception as e:
        if "already exists" in str(e).lower() or "duplicate" in str(e).lower():
            print("[OK] image_url column already exists")
            conn.rollback()
        else:
            print(f"[ERROR] {e}")
            conn.rollback()
    
    cursor.close()
    conn.close()
    print("\n[DONE] Migration complete!")
    
except Exception as e:
    print(f"[ERROR] Failed to connect or migrate: {e}")
