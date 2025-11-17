#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
자동 연속 촬영 스크립트 (3초 간격)
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import socket
import struct
import json
import time
import argparse
from datetime import datetime

def send_capture_request(host='127.0.0.1', port=8888):
    """서버에 캡처 요청 전송"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((host, port))

        # 캡처 요청 데이터 (빈 JSON)
        request_data = {}
        json_str = json.dumps(request_data)
        json_bytes = json_str.encode('utf-8')

        # TCP 프로토콜: 4-byte length + 1-byte type (0x01 = capture) + JSON
        header = struct.pack('>I', len(json_bytes)) + b'\x01'
        sock.sendall(header)
        sock.sendall(json_bytes)

        # 응답 받기
        header = sock.recv(5)
        if len(header) < 5:
            return False

        length = struct.unpack('>I', header[:4])[0]
        msg_type = header[4]

        response_data = sock.recv(length)
        response = json.loads(response_data.decode('utf-8'))

        sock.close()

        if response.get('success'):
            return True
        else:
            print(f"캡처 실패: {response.get('error', 'Unknown error')}")
            return False

    except Exception as e:
        print(f"오류: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description='자동 연속 촬영')
    parser.add_argument('--count', type=int, default=30,
                       help='촬영할 사진 개수 (기본값: 30)')
    parser.add_argument('--interval', type=float, default=3.0,
                       help='촬영 간격(초) (기본값: 3.0)')
    parser.add_argument('--host', type=str, default='127.0.0.1',
                       help='서버 주소 (기본값: 127.0.0.1)')
    parser.add_argument('--port', type=int, default=8888,
                       help='서버 포트 (기본값: 8888)')

    args = parser.parse_args()

    print("="*60)
    print("자동 연속 촬영 시작")
    print("="*60)
    print(f"촬영 개수: {args.count}장")
    print(f"촬영 간격: {args.interval}초")
    print(f"서버: {args.host}:{args.port}")
    print()
    print("물체를 천천히 회전시켜 주세요...")
    print("촬영을 시작합니다!")
    print()

    success_count = 0
    fail_count = 0

    for i in range(args.count):
        print(f"[{i+1}/{args.count}] 촬영 중...", end=' ')

        if send_capture_request(args.host, args.port):
            success_count += 1
            print("✓ 완료")
        else:
            fail_count += 1
            print("✗ 실패")

        # 마지막 촬영이 아니면 대기
        if i < args.count - 1:
            time.sleep(args.interval)

    print()
    print("="*60)
    print("촬영 완료!")
    print("="*60)
    print(f"성공: {success_count}장")
    print(f"실패: {fail_count}장")
    print()
    print("다음 단계:")
    print("1. 세션 ID 확인:")
    print("   dir C:\\ai_3d_vision_system_windows\\cpp_server\\build\\bin\\Release\\captured_images\\session_*.jpg")
    print()
    print("2. COLMAP으로 3D 재구성:")
    print("   python run_colmap.py --session [세션_ID]")

    return 0

if __name__ == "__main__":
    sys.exit(main())
