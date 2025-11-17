#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Base64 텍스트로 저장된 이미지 파일들을 바이너리 JPEG로 변환하는 스크립트
"""

import os
import sys
import base64
import glob

# Windows에서 UTF-8 출력을 위한 설정
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 이미지 디렉토리
image_dir = 'C:/ai_3d_vision_system_windows/cpp_server/build/bin/Release/captured_images'

# 모든 .jpg 파일 찾기
image_files = glob.glob(os.path.join(image_dir, '*.jpg'))

print(f"총 {len(image_files)}개의 이미지 파일 발견")

converted_count = 0
already_binary_count = 0
error_count = 0

for image_path in image_files:
    try:
        # 파일 읽기
        with open(image_path, 'rb') as f:
            content = f.read()

        # JPEG 매직 바이트 확인 (FF D8 FF)
        if content.startswith(b'\xff\xd8\xff'):
            already_binary_count += 1
            continue

        # Base64 텍스트인 경우 디코딩
        try:
            # 텍스트로 읽기
            text_content = content.decode('utf-8', errors='ignore')

            # Base64 디코딩
            binary_data = base64.b64decode(text_content)

            # JPEG 매직 바이트 확인
            if binary_data.startswith(b'\xff\xd8\xff'):
                # 같은 파일에 바이너리로 덮어쓰기
                with open(image_path, 'wb') as f:
                    f.write(binary_data)

                filename = os.path.basename(image_path)
                print(f"✓ 변환 완료: {filename} ({len(binary_data)} bytes)")
                converted_count += 1
            else:
                print(f"✗ JPEG 매직 바이트 없음: {os.path.basename(image_path)}")
                error_count += 1
        except Exception as e:
            print(f"✗ 디코딩 실패: {os.path.basename(image_path)} - {e}")
            error_count += 1

    except Exception as e:
        print(f"✗ 파일 읽기 실패: {os.path.basename(image_path)} - {e}")
        error_count += 1

print("\n=== 변환 완료 ===")
print(f"변환된 파일: {converted_count}개")
print(f"이미 바이너리 파일: {already_binary_count}개")
print(f"오류 발생: {error_count}개")
