#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
간단한 테스트 클라이언트 - C++ 서버 연결 테스트
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import socket
import json
import time
import cv2
import numpy as np
import base64

def create_test_image():
    """테스트용 이미지 생성"""
    # 640x480 컬러 이미지 생성
    image = np.zeros((480, 640, 3), dtype=np.uint8)

    # 그라데이션 배경
    for i in range(480):
        image[i, :] = [i * 255 // 480, 100, 255 - i * 255 // 480]

    # 텍스트 추가
    cv2.putText(image, 'AI 3D Vision Test', (150, 240),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

    return image

def test_server_connection():
    """C++ 서버 연결 테스트"""
    print("=== AI 3D Vision System - Server Connection Test ===\n")

    host = '127.0.0.1'
    port = 8888

    try:
        # 소켓 생성 및 연결
        print(f"서버 연결 시도: {host}:{port}")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)
        sock.connect((host, port))
        print("✓ 서버 연결 성공!\n")

        # 테스트 이미지 생성
        print("테스트 이미지 생성 중...")
        test_image = create_test_image()

        # 이미지 저장 (확인용)
        cv2.imwrite('test_image.jpg', test_image)
        print("✓ 테스트 이미지 생성 완료 (test_image.jpg)\n")

        # 이미지를 JPEG로 인코딩
        _, buffer = cv2.imencode('.jpg', test_image)
        image_bytes = buffer.tobytes()

        # Base64 인코딩
        image_base64 = base64.b64encode(image_bytes).decode('utf-8')

        # JSON 메시지 생성
        session_id = f"test_session_{int(time.time())}"
        message = {
            "image_data": image_base64,
            "metadata": {
                "session_id": session_id,
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "image_shape": [test_image.shape[0], test_image.shape[1], test_image.shape[2]],
                "format": "jpg",
                "processing_info": {
                    "source": "test_client",
                    "test": "true"
                }
            }
        }

        # JSON을 문자열로 변환
        json_str = json.dumps(message)
        json_bytes = json_str.encode('utf-8')

        print(f"메시지 전송 중...")
        print(f"  Session ID: {session_id}")
        print(f"  이미지 크기: {test_image.shape}")
        print(f"  메시지 크기: {len(json_bytes)} bytes\n")

        # 메시지 헤더 전송 (타입: 0x01 = IMAGE_DATA)
        header = len(json_bytes).to_bytes(4, byteorder='big') + b'\x01'
        sock.sendall(header)

        # 메시지 데이터 전송
        sock.sendall(json_bytes)
        print("✓ 메시지 전송 완료\n")

        # 응답 대기
        print("서버 응답 대기 중...")
        response = sock.recv(4096)

        if response:
            try:
                response_data = json.loads(response.decode('utf-8'))
                print("✓ 서버 응답 수신:")
                print(f"  Status: {response_data.get('status')}")
                print(f"  Message: {response_data.get('message')}")
                print(f"  Timestamp: {response_data.get('timestamp')}\n")

                if response_data.get('status') == 'SUCCESS':
                    print("🎉 테스트 성공! 서버가 정상 작동 중입니다.")
                    return True
            except:
                print(f"✓ 서버 응답 (Raw): {response.decode('utf-8', errors='ignore')}\n")
        else:
            print("⚠ 서버 응답 없음\n")

        sock.close()
        return True

    except socket.timeout:
        print("✗ 연결 타임아웃 - 서버가 응답하지 않습니다.")
        return False
    except ConnectionRefusedError:
        print("✗ 연결 거부 - 서버가 실행 중이 아닙니다.")
        return False
    except Exception as e:
        print(f"✗ 오류 발생: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        try:
            sock.close()
        except:
            pass

if __name__ == "__main__":
    success = test_server_connection()
    exit(0 if success else 1)
