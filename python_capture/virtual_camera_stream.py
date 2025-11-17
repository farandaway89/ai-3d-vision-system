#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
가상 카메라 스트림 - C++ 서버로 지속적으로 이미지 전송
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
from datetime import datetime

class VirtualCameraStream:
    def __init__(self, host='127.0.0.1', port=8888):
        self.host = host
        self.port = port
        self.sock = None
        self.is_running = False
        self.frame_count = 0

    def connect(self):
        """서버에 연결"""
        try:
            print(f"서버 연결 시도: {self.host}:{self.port}")
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(10)
            self.sock.connect((self.host, self.port))
            print("✓ 서버 연결 성공!\n")
            return True
        except Exception as e:
            print(f"✗ 서버 연결 실패: {e}")
            return False

    def generate_frame(self):
        """가상 카메라 프레임 생성"""
        # 640x480 컬러 이미지 생성
        image = np.zeros((480, 640, 3), dtype=np.uint8)

        # 동적 그라데이션 배경 (시간에 따라 변화)
        phase = (self.frame_count % 360) * np.pi / 180
        for i in range(480):
            r = int(128 + 127 * np.sin(phase + i * 0.01))
            g = int(128 + 127 * np.sin(phase + i * 0.01 + 2 * np.pi / 3))
            b = int(128 + 127 * np.sin(phase + i * 0.01 + 4 * np.pi / 3))
            image[i, :] = [b, g, r]

        # 움직이는 원 추가
        center_x = int(320 + 200 * np.sin(phase))
        center_y = int(240 + 150 * np.cos(phase))
        cv2.circle(image, (center_x, center_y), 50, (255, 255, 255), -1)
        cv2.circle(image, (center_x, center_y), 55, (0, 0, 0), 3)

        # 텍스트 정보 추가
        timestamp = datetime.now().strftime("%H:%M:%S")
        cv2.putText(image, f'Virtual Camera Stream', (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(image, f'Frame: {self.frame_count}', (20, 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        cv2.putText(image, f'Time: {timestamp}', (20, 110),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        cv2.putText(image, f'FPS: 10', (20, 140),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

        self.frame_count += 1
        return image

    def send_frame(self, image):
        """프레임을 서버로 전송"""
        try:
            # 이미지를 JPEG로 인코딩
            _, buffer = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 85])
            image_bytes = buffer.tobytes()

            # Base64 인코딩
            image_base64 = base64.b64encode(image_bytes).decode('utf-8')

            # JSON 메시지 생성
            session_id = f"virtual_camera_session"
            message = {
                "image_data": image_base64,
                "metadata": {
                    "session_id": session_id,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                    "image_shape": [image.shape[0], image.shape[1], image.shape[2]],
                    "format": "jpg",
                    "frame_number": self.frame_count,
                    "processing_info": {
                        "source": "virtual_camera",
                        "stream": "true",
                        "camera_type": "simulated"
                    }
                }
            }

            # JSON을 문자열로 변환
            json_str = json.dumps(message)
            json_bytes = json_str.encode('utf-8')

            # 메시지 헤더 전송 (타입: 0x01 = IMAGE_DATA)
            header = len(json_bytes).to_bytes(4, byteorder='big') + b'\x01'
            self.sock.sendall(header)

            # 메시지 데이터 전송
            self.sock.sendall(json_bytes)

            return True

        except Exception as e:
            print(f"✗ 프레임 전송 실패: {e}")
            return False

    def start_streaming(self, fps=10, duration=None):
        """스트리밍 시작"""
        if not self.connect():
            return

        self.is_running = True
        frame_delay = 1.0 / fps
        start_time = time.time()

        print(f"=== 가상 카메라 스트리밍 시작 (FPS: {fps}) ===")
        print("Ctrl+C를 눌러서 중지\n")

        try:
            while self.is_running:
                loop_start = time.time()

                # 프레임 생성
                frame = self.generate_frame()

                # 프레임 전송
                if not self.send_frame(frame):
                    print("서버 연결이 끊어졌습니다. 재연결 시도...")
                    time.sleep(2)
                    if not self.connect():
                        break
                    continue

                # FPS 정보 출력
                if self.frame_count % fps == 0:
                    elapsed = time.time() - start_time
                    actual_fps = self.frame_count / elapsed if elapsed > 0 else 0
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] "
                          f"프레임: {self.frame_count}, "
                          f"실제 FPS: {actual_fps:.1f}, "
                          f"전송 성공")

                # 지속 시간 체크
                if duration and (time.time() - start_time) >= duration:
                    print(f"\n지정된 시간({duration}초) 경과. 스트리밍 종료.")
                    break

                # FPS 유지를 위한 대기
                elapsed = time.time() - loop_start
                if elapsed < frame_delay:
                    time.sleep(frame_delay - elapsed)

        except KeyboardInterrupt:
            print("\n\n사용자에 의해 중지됨.")
        except Exception as e:
            print(f"\n✗ 오류 발생: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.stop()

    def stop(self):
        """스트리밍 중지"""
        self.is_running = False
        if self.sock:
            try:
                self.sock.close()
            except:
                pass
        print(f"\n총 전송 프레임: {self.frame_count}")
        print("스트리밍 종료.")

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='가상 카메라 스트리밍')
    parser.add_argument('--host', default='127.0.0.1', help='서버 호스트 (기본값: 127.0.0.1)')
    parser.add_argument('--port', type=int, default=8888, help='서버 포트 (기본값: 8888)')
    parser.add_argument('--fps', type=int, default=10, help='FPS (기본값: 10)')
    parser.add_argument('--duration', type=int, default=None, help='스트리밍 시간(초) (기본값: 무제한)')

    args = parser.parse_args()

    streamer = VirtualCameraStream(host=args.host, port=args.port)
    streamer.start_streaming(fps=args.fps, duration=args.duration)
