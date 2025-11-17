import cv2
import numpy as np
import os
import mysql.connector
from pathlib import Path

def calculate_image_difference(img1_path, img2_path):
    """Calculate difference percentage between two images"""
    img1 = cv2.imread(img1_path)
    img2 = cv2.imread(img2_path)

    if img1 is None or img2 is None:
        return None, "Image loading failed"

    if img1.shape != img2.shape:
        return None, "Image dimensions don't match"

    # Calculate structural similarity
    diff = cv2.absdiff(img1, img2)
    diff_percentage = (np.sum(diff) / (img1.shape[0] * img1.shape[1] * img1.shape[2] * 255)) * 100

    return diff_percentage, None

def analyze_session_images():
    """Analyze all images in the session"""

    # Connect to database
    conn = mysql.connector.connect(
        host='localhost',
        port=3300,
        user='root',
        password='1234',
        database='ai3d_vision'
    )
    cursor = conn.cursor()

    # Get recent images
    cursor.execute("""
        SELECT id, file_path, created_at
        FROM image_metadata
        WHERE session_id = 'basler_camera_session'
        ORDER BY created_at DESC
        LIMIT 10
    """)

    images = cursor.fetchall()
    cursor.close()
    conn.close()

    print(f"\n=== 이미지 차이 분석 (최근 {len(images)}장) ===\n")

    base_dir = Path("C:/ai_3d_vision_system_windows/cpp_server/build/bin/Release")

    differences = []
    for i in range(len(images) - 1):
        img1_path = base_dir / images[i][1]
        img2_path = base_dir / images[i+1][1]

        if not img1_path.exists():
            print(f"❌ 파일 없음: {img1_path}")
            continue
        if not img2_path.exists():
            print(f"❌ 파일 없음: {img2_path}")
            continue

        diff_pct, error = calculate_image_difference(str(img1_path), str(img2_path))

        if error:
            print(f"⚠️  이미지 {i+1} vs {i+2}: {error}")
        else:
            differences.append(diff_pct)
            print(f"📊 이미지 {i+1} vs {i+2}: 차이율 {diff_pct:.2f}%")

    if differences:
        avg_diff = np.mean(differences)
        print(f"\n📈 평균 차이율: {avg_diff:.2f}%")

        if avg_diff < 1.0:
            print("\n⚠️  경고: 이미지들이 거의 동일합니다! (차이율 < 1%)")
            print("   → 3D 재구성이 불가능합니다.")
            print("   → 물체를 다양한 각도에서 촬영해야 합니다.")
        elif avg_diff < 5.0:
            print("\n⚠️  경고: 이미지 변화가 적습니다. (차이율 < 5%)")
            print("   → 3D 재구성 품질이 낮을 수 있습니다.")
        else:
            print("\n✅ 이미지들이 충분히 다릅니다. 3D 재구성 가능합니다.")
    else:
        print("\n❌ 분석할 이미지가 없습니다.")

if __name__ == "__main__":
    analyze_session_images()
