#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
3D 재구성용 자동 촬영 스크립트
물체를 천천히 회전시키는 동안 자동으로 다수의 사진 촬영
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import argparse
import time
from datetime import datetime
from pypylon import pylon

def auto_capture_for_3d(count=100, duration=10, session_name=None):
    """
    3D 재구성용 자동 촬영

    Args:
        count: 촬영할 사진 개수 (기본값: 100장)
        duration: 촬영 시간 (초, 기본값: 10초)
        session_name: 세션 이름 (기본값: 타임스탬프)
    """

    print("="*70)
    print("3D 재구성용 자동 촬영 시작")
    print("="*70)
    print(f"촬영 매수: {count}장")
    print(f"촬영 시간: {duration}초")
    print(f"촬영 간격: {duration/count:.3f}초/장")
    print()

    # 세션 ID 생성
    if session_name:
        session_id = f"session_{session_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    else:
        session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    print(f"세션 ID: {session_id}")
    print()

    # 카메라 연결
    print("카메라 연결 중...")
    try:
        camera = pylon.InstantCamera(pylon.TlFactory.GetInstance().CreateFirstDevice())
        camera.Open()

        # 카메라 정보
        print(f"✓ 카메라 연결 성공")
        print(f"  모델: {camera.GetDeviceInfo().GetModelName()}")
        print(f"  시리얼: {camera.GetDeviceInfo().GetSerialNumber()}")
        print()

    except Exception as e:
        print(f"✗ 카메라 연결 실패: {e}")
        return False

    # 이미지 컨버터 설정
    converter = pylon.ImageFormatConverter()
    converter.OutputPixelFormat = pylon.PixelType_BGR8packed
    converter.OutputBitAlignment = pylon.OutputBitAlignment_MsbAligned

    # 촬영 준비 안내
    print("="*70)
    print("촬영 준비")
    print("="*70)
    print()
    print("지금부터 5초 후 촬영을 시작합니다.")
    print()
    print("촬영 중 해야 할 일:")
    print("  1. 대상 물체를 천천히 360도 회전시키세요")
    print("  2. 동시에 카메라를 위아래로 천천히 이동하세요")
    print("  3. 일정한 속도로 움직이세요")
    print("  4. 절대 멈추지 마세요!")
    print()
    print("준비 시작...")

    for i in range(5, 0, -1):
        print(f"  {i}초 남음...")
        time.sleep(1)

    print()
    print("="*70)
    print("촬영 시작! 지금 물체를 회전시키세요!")
    print("="*70)
    print()

    # 촬영 시작
    camera.StartGrabbing(pylon.GrabStrategy_LatestImageOnly)

    interval = duration / count
    captured = 0
    start_time = time.time()

    try:
        for i in range(count):
            # 다음 촬영 시간까지 대기
            next_capture_time = start_time + (i * interval)
            wait_time = next_capture_time - time.time()
            if wait_time > 0:
                time.sleep(wait_time)

            # 이미지 촬영
            grabResult = camera.RetrieveResult(5000, pylon.TimeoutHandling_ThrowException)

            if grabResult.GrabSucceeded():
                # 이미지 변환
                image = converter.Convert(grabResult)
                img_array = image.GetArray()

                # 파일 저장
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')[:-3]
                filename = f"C:\\ai_3d_vision_system_windows\\cpp_server\\build\\bin\\Release\\captured_images\\{session_id}_{timestamp}.jpg"

                import cv2
                cv2.imwrite(filename, img_array)

                captured += 1
                elapsed = time.time() - start_time
                progress = (i + 1) / count * 100
                remaining = count - (i + 1)

                print(f"[{i+1:3d}/{count}] 촬영 완료 | "
                      f"진행률: {progress:5.1f}% | "
                      f"경과: {elapsed:5.1f}초 | "
                      f"남은 사진: {remaining:3d}장")

            grabResult.Release()

    except KeyboardInterrupt:
        print("\n\n사용자가 촬영을 중단했습니다.")
    except Exception as e:
        print(f"\n\n촬영 중 오류 발생: {e}")
    finally:
        camera.StopGrabbing()
        camera.Close()

    # 결과 요약
    print()
    print("="*70)
    print("촬영 완료!")
    print("="*70)
    print(f"촬영된 사진: {captured}장")
    print(f"총 소요 시간: {time.time() - start_time:.1f}초")
    print(f"세션 ID: {session_id}")
    print()

    # 품질 예측
    if captured >= 150:
        quality = "◎ 매우 좋음 (25,000+ sparse points 예상)"
    elif captured >= 100:
        quality = "○ 좋음 (15,000+ sparse points 예상)"
    elif captured >= 50:
        quality = "△ 보통 (8,000+ sparse points 예상)"
    else:
        quality = "✗ 부족함 (더 많은 사진 필요)"

    print(f"예상 품질: {quality}")
    print()

    # 다음 단계 안내
    print("다음 단계:")
    print(f"  1. COLMAP Sparse 재구성:")
    print(f"     python run_colmap.py --session {session_id}")
    print()
    print(f"  2. PyMeshLab Mesh 생성:")
    print(f"     python run_pymeshlab_mesh.py --session {session_id}")
    print()
    print(f"  3. 결과 확인:")
    print(f"     CloudCompare로 PLY 파일 열기")
    print()

    return True

def main():
    parser = argparse.ArgumentParser(
        description='3D 재구성용 자동 촬영',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
사용 예시:
  # 100장 촬영 (10초 동안)
  python auto_capture_for_3d.py --count 100 --duration 10

  # 150장 촬영 (15초 동안, 세션 이름 지정)
  python auto_capture_for_3d.py --count 150 --duration 15 --session cup

  # 200장 고품질 촬영 (20초 동안)
  python auto_capture_for_3d.py --count 200 --duration 20 --session highquality

권장 설정:
  - 기본: --count 100 --duration 10
  - 고품질: --count 150 --duration 15
  - 최고품질: --count 200 --duration 20
        """
    )

    parser.add_argument('--count', type=int, default=100,
                       help='촬영할 사진 개수 (기본값: 100장)')
    parser.add_argument('--duration', type=int, default=10,
                       help='촬영 시간 (초, 기본값: 10초)')
    parser.add_argument('--session', type=str, default=None,
                       help='세션 이름 (예: cup, toy, object)')

    args = parser.parse_args()

    # 유효성 검사
    if args.count < 50:
        print("경고: 50장 미만은 품질이 매우 낮습니다!")
        print("최소 50장 이상을 권장합니다.")
        response = input("계속하시겠습니까? (y/n): ")
        if response.lower() != 'y':
            return 1

    if args.duration < 5:
        print("경고: 5초 미만은 너무 짧습니다!")
        print("최소 5초 이상을 권장합니다.")
        response = input("계속하시겠습니까? (y/n): ")
        if response.lower() != 'y':
            return 1

    success = auto_capture_for_3d(args.count, args.duration, args.session)

    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())
