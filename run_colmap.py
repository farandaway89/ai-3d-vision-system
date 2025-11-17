#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
COLMAP을 사용한 3D 재구성 스크립트
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import os
import subprocess
import shutil
import glob
import argparse

# COLMAP 실행 파일 경로
COLMAP_EXE = r"C:\colmap\COLMAP-3.8-windows-no-cuda\COLMAP.bat"

def run_command(cmd, description):
    """명령어 실행"""
    print(f"\n{'='*60}")
    print(f"단계: {description}")
    print(f"{'='*60}")
    print(f"명령어: {' '.join(cmd)}\n")

    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(result.stdout)
        if result.stderr:
            print("경고:", result.stderr)
        print(f"✓ {description} 완료!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ 오류 발생!")
        print(f"stdout: {e.stdout}")
        print(f"stderr: {e.stderr}")
        return False

def run_colmap_reconstruction(session_id):
    """COLMAP으로 3D 재구성 실행"""

    # 경로 설정
    base_dir = r"C:\ai_3d_vision_system_windows"
    images_dir = r"C:\ai_3d_vision_system_windows\cpp_server\build\bin\Release\captured_images"
    workspace = os.path.join(base_dir, "colmap_workspace", session_id)

    # 작업 디렉토리 생성
    os.makedirs(workspace, exist_ok=True)

    # 세션 이미지 복사
    session_images_dir = os.path.join(workspace, "images")
    os.makedirs(session_images_dir, exist_ok=True)

    print(f"\n이미지 복사 중... (세션: {session_id})")
    image_pattern = os.path.join(images_dir, f"{session_id}_*.jpg")
    image_files = glob.glob(image_pattern)

    if not image_files:
        print(f"✗ 세션 {session_id}의 이미지를 찾을 수 없습니다!")
        return False

    print(f"찾은 이미지: {len(image_files)}개")
    for img in image_files:
        shutil.copy(img, session_images_dir)
        print(f"  - {os.path.basename(img)}")

    database_path = os.path.join(workspace, "database.db")
    sparse_dir = os.path.join(workspace, "sparse")
    dense_dir = os.path.join(workspace, "dense")

    os.makedirs(sparse_dir, exist_ok=True)
    os.makedirs(dense_dir, exist_ok=True)

    # 1. Feature extraction
    cmd = [
        COLMAP_EXE, "feature_extractor",
        "--database_path", database_path,
        "--image_path", session_images_dir
    ]
    if not run_command(cmd, "특징점 추출 (Feature Extraction)"):
        return False

    # 2. Feature matching (CPU 전용 모드 - loop detection 비활성화)
    cmd = [
        COLMAP_EXE, "sequential_matcher",
        "--database_path", database_path,
        "--SiftMatching.use_gpu", "0",                # GPU 완전히 비활성화
        "--SiftMatching.max_num_matches", "500",      # 매칭 수 더 감소
        "--SiftMatching.max_distance", "0.9",         # 매칭 임계값 더 완화
        "--SiftMatching.max_ratio", "0.9",            # 비율 테스트 더 완화
        "--SiftMatching.min_num_inliers", "5",        # 최소 inlier 수 감소
        "--SequentialMatching.overlap", "15"          # 인접 15개 이미지와 매칭
    ]
    if not run_command(cmd, "특징점 매칭 (CPU 전용 모드)"):
        return False

    # 3. Sparse reconstruction
    cmd = [
        COLMAP_EXE, "mapper",
        "--database_path", database_path,
        "--image_path", session_images_dir,
        "--output_path", sparse_dir
    ]
    if not run_command(cmd, "Sparse 재구성"):
        return False

    # 4. Model converter (sparse to PLY)
    model_dir = os.path.join(sparse_dir, "0")
    output_ply = os.path.join(workspace, f"{session_id}_sparse.ply")

    if os.path.exists(model_dir):
        cmd = [
            COLMAP_EXE, "model_converter",
            "--input_path", model_dir,
            "--output_path", output_ply,
            "--output_type", "PLY"
        ]
        run_command(cmd, "PLY 파일 생성 (Sparse)")

    # 5. Dense reconstruction (선택사항 - 시간이 오래 걸림)
    print("\n" + "="*60)
    print("Dense 재구성은 시간이 오래 걸립니다 (수십 분~시간)")
    print("지금은 Sparse 재구성 결과만 확인하겠습니다.")
    print("="*60)

    # 결과 요약
    print("\n" + "="*60)
    print("재구성 완료!")
    print("="*60)
    print(f"작업 디렉토리: {workspace}")
    print(f"이미지 개수: {len(image_files)}")
    if os.path.exists(output_ply):
        ply_size = os.path.getsize(output_ply)
        print(f"생성된 PLY 파일: {output_ply}")
        print(f"파일 크기: {ply_size:,} bytes")

    return True

def main():
    parser = argparse.ArgumentParser(description='COLMAP으로 3D 재구성')
    parser.add_argument('--session', type=str, default='session_20251031_195201',
                       help='세션 ID (기본값: session_20251031_195201)')

    args = parser.parse_args()

    print("="*60)
    print("COLMAP 3D 재구성 시작")
    print("="*60)
    print(f"세션 ID: {args.session}")

    success = run_colmap_reconstruction(args.session)

    if success:
        print("\n✓ 모든 작업이 완료되었습니다!")
        print("\n결과 확인 방법:")
        print(f"  python visualize_ply.py --file C:\\ai_3d_vision_system_windows\\colmap_workspace\\{args.session}\\{args.session}_sparse.ply")
    else:
        print("\n✗ 재구성 실패")
        return 1

    return 0

if __name__ == "__main__":
    sys.exit(main())
