#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
기존 이미지로 3D 재구성 테스트
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import socket
import json
import struct

def send_3d_reconstruction_request(session_id, host='127.0.0.1', port=8888):
    """
    서버에 3D 재구성 요청 전송
    """
    try:
        print(f"\n서버 연결 중: {host}:{port}")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(120)  # 3D 재구성은 시간이 걸리므로 타임아웃을 길게 설정
        sock.connect((host, port))
        print("✓ 서버 연결 성공!\n")

        # 3D 재구성 요청 메시지 생성
        request_data = {
            "session_id": session_id,
            "output_format": "PLY",
            "quality_threshold": 0.5,
            "max_iterations": 1000,
            "enable_texture_mapping": True
        }

        json_str = json.dumps(request_data)
        json_bytes = json_str.encode('utf-8')

        # 메시지 헤더 전송 (타입: 0x02 = REQUEST_3D)
        header = struct.pack('>I', len(json_bytes)) + b'\x02'
        sock.sendall(header)

        # 메시지 데이터 전송
        sock.sendall(json_bytes)

        print(f"✓ 3D 재구성 요청 전송 완료")
        print(f"  - 세션 ID: {session_id}")
        print(f"  - 출력 포맷: PLY")
        print("\n3D 재구성 진행 중... (30-60초 소요)")

        # 응답 수신 (길이 헤더)
        response_length_bytes = sock.recv(4)
        if len(response_length_bytes) < 4:
            print("✗ 응답 수신 실패")
            return False

        response_length = struct.unpack('>I', response_length_bytes)[0]
        print(f"응답 길이: {response_length} bytes")

        # 응답 데이터 수신
        response_data = b''
        while len(response_data) < response_length:
            chunk = sock.recv(min(response_length - len(response_data), 4096))
            if not chunk:
                break
            response_data += chunk

        # 응답 파싱
        response_json = json.loads(response_data.decode('utf-8'))

        print("\n=== 3D 재구성 결과 ===")
        print(json.dumps(response_json, indent=2, ensure_ascii=False))

        if response_json.get('status') == 'SUCCESS':
            print("\n✓ 3D 재구성 성공!")

            # 메시지 필드가 JSON 문자열인 경우 파싱
            if 'message' in response_json:
                try:
                    message_data = json.loads(response_json['message'])
                    if 'model_path' in message_data:
                        print(f"모델 파일 경로: {message_data['model_path']}")
                    if 'metrics' in message_data:
                        print(f"메트릭: {message_data['metrics']}")
                except:
                    pass
            return True
        else:
            print("\n✗ 3D 재구성 실패")
            if 'error' in response_json:
                print(f"오류: {response_json['error']}")
            return False

    except Exception as e:
        print(f"✗ 오류 발생: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        sock.close()

if __name__ == "__main__":
    # 데이터베이스에 등록된 세션으로 테스트
    session_id = "session_20251031_195201"

    print("=== 새로 촬영한 이미지로 3D 재구성 테스트 (색상 포함) ===")
    print(f"테스트 세션: {session_id}")

    success = send_3d_reconstruction_request(session_id)

    if success:
        print("\n테스트 성공!")
    else:
        print("\n테스트 실패!")
