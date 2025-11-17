#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Basler 카메라 실시간 스트리밍 - C++ 서버로 지속적으로 이미지 전송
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
from pypylon import pylon

class BaslerCameraStream:
    def __init__(self, host='127.0.0.1', port=8888):
        self.host = host
        self.port = port
        self.sock = None
        self.camera = None
        self.is_running = False
        self.frame_count = 0

    def initialize_camera(self):
        """Basler 카메라 초기화"""
        try:
            # 사용 가능한 카메라 확인
            devices = pylon.TlFactory.GetInstance().EnumerateDevices()
            if len(devices) == 0:
                print("✗ 연결된 카메라가 없습니다!")
                return False

            # 카메라 정보 출력
            camera_info = devices[0]
            print(f"카메라 모델: {camera_info.GetModelName()}")
            print(f"카메라 시리얼: {camera_info.GetSerialNumber()}")

            # 카메라 생성 및 열기
            self.camera = pylon.InstantCamera(pylon.TlFactory.GetInstance().CreateFirstDevice())
            self.camera.Open()
            print("✓ 카메라 열기 성공!")

            # 카메라 설정
            try:
                self.camera.Width.SetValue(1920)
                self.camera.Height.SetValue(1080)
                print("✓ 해상도: 1920x1080")
            except:
                print("⚠ 기본 해상도 사용")

            try:
                self.camera.PixelFormat.SetValue('BGR8')
                print("✓ 픽셀 포맷: BGR8")
            except:
                print("⚠ 기본 픽셀 포맷 사용")

            # 그래빙 시작
            self.camera.StartGrabbing(pylon.GrabStrategy_LatestImageOnly)
            print("✓ 카메라 그래빙 시작!")

            return True

        except Exception as e:
            print(f"✗ 카메라 초기화 실패: {e}")
            return False

    def connect(self):
        """서버에 연결"""
        try:
            print(f"\n서버 연결 시도: {self.host}:{self.port}")
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(10)
            self.sock.connect((self.host, self.port))
            print("✓ 서버 연결 성공!\n")
            return True
        except Exception as e:
            print(f"✗ 서버 연결 실패: {e}")
            return False

    def capture_frame(self):
        """카메라에서 프레임 캡처"""
        try:
            # 프레임 캡처 (5초 타임아웃)
            grab_result = self.camera.RetrieveResult(5000, pylon.TimeoutHandling_ThrowException)

            if grab_result.GrabSucceeded():
                # OpenCV 포맷으로 변환
                image = grab_result.Array
                grab_result.Release()
                self.frame_count += 1
                return image
            else:
                grab_result.Release()
                return None

        except Exception as e:
            print(f"✗ 프레임 캡처 실패: {e}")
            return None

    def send_frame(self, image):
        """프레임을 서버로 전송"""
        try:
            # 이미지를 JPEG로 인코딩
            _, buffer = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 85])
            image_bytes = buffer.tobytes()

            # Base64 인코딩
            image_base64 = base64.b64encode(image_bytes).decode('utf-8')

            # JSON 메시지 생성
            session_id = "preview"  # 프리뷰 전용 세션 (디스크 저장 안함)

            # 이미지 shape 처리 (그레이스케일 vs 컬러)
            if len(image.shape) == 3:
                image_shape = [image.shape[0], image.shape[1], image.shape[2]]
            else:
                image_shape = [image.shape[0], image.shape[1], 1]

            message = {
                "image_data": image_base64,
                "metadata": {
                    "session_id": session_id,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                    "image_shape": image_shape,
                    "format": "jpg",
                    "frame_number": self.frame_count,
                    "processing_info": {
                        "source": "basler_camera",
                        "stream": "true",
                        "camera_type": "real"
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
        # 카메라 초기화
        if not self.initialize_camera():
            return

        # 서버 연결
        if not self.connect():
            self.cleanup()
            return

        self.is_running = True
        frame_delay = 1.0 / fps
        start_time = time.time()

        print(f"=== Basler 카메라 스트리밍 시작 (FPS: {fps}) ===")
        print("Ctrl+C를 눌러서 중지\n")

        try:
            while self.is_running:
                loop_start = time.time()

                # 프레임 캡처
                frame = self.capture_frame()
                if frame is None:
                    print("프레임 캡처 실패, 재시도...")
                    time.sleep(0.1)
                    continue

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
                          f"해상도: {frame.shape[1]}x{frame.shape[0]}, "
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
            self.cleanup()

    def cleanup(self):
        """정리 작업"""
        self.is_running = False

        # 카메라 정리
        if self.camera:
            try:
                self.camera.StopGrabbing()
                self.camera.Close()
                print("✓ 카메라 정리 완료")
            except:
                pass

        # 소켓 정리
        if self.sock:
            try:
                self.sock.close()
            except:
                pass

        print(f"\n총 전송 프레임: {self.frame_count}")
        print("스트리밍 종료.")

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Basler 카메라 스트리밍')
    parser.add_argument('--host', default='127.0.0.1', help='서버 호스트 (기본값: 127.0.0.1)')
    parser.add_argument('--port', type=int, default=8888, help='서버 포트 (기본값: 8888)')
    parser.add_argument('--fps', type=float, default=10.0, help='FPS (기본값: 10.0)')
    parser.add_argument('--duration', type=int, default=None, help='스트리밍 시간(초) (기본값: 무제한)')

    args = parser.parse_args()

    streamer = BaslerCameraStream(host=args.host, port=args.port)
    streamer.start_streaming(fps=args.fps, duration=args.duration)
