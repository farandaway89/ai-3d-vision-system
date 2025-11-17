#!/usr/bin/env python3
"""
Insert metadata for existing image files into the database.
"""

import mysql.connector
import glob
import os
from datetime import datetime

# Database configuration
DB_CONFIG = {
    'host': 'localhost',
    'port': 3300,
    'user': 'root',
    'password': '1234',
    'database': 'ai3d_vision'
}

# Get list of image files
image_dir = 'C:/ai_3d_vision_system_windows/cpp_server/build/bin/Release/captured_images'
image_files = glob.glob(os.path.join(image_dir, '*.jpg'))[:30]  # First 30 images

print(f"Found {len(image_files)} image files")

# Connect to database
conn = mysql.connector.connect(**DB_CONFIG)
cursor = conn.cursor()

# Insert metadata for each file
inserted_count = 0
for image_path in image_files:
    filename = os.path.basename(image_path)
    file_path = f"./captured_images/{filename}"

    # Insert record
    query = """
    INSERT INTO image_metadata
    (session_id, timestamp, file_path, image_width, image_height, format, created_at)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    """

    values = (
        'basler_camera_session',
        datetime.now(),
        file_path,
        1920,
        1200,
        'JPEG',
        datetime.now()
    )

    try:
        cursor.execute(query, values)
        inserted_count += 1
    except Exception as e:
        print(f"Error inserting {filename}: {e}")

# Commit and close
conn.commit()
cursor.close()
conn.close()

print(f"Successfully inserted {inserted_count} metadata records")
