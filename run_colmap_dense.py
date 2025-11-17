#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
COLMAP Dense 재구성 스크립트
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import os
import subprocess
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

def run_dense_reconstruction(session_id):
    """COLMAP Dense 재구성 실행"""

    base_dir = r"C:\ai_3d_vision_system_windows"
    workspace = os.path.join(base_dir, "colmap_workspace", session_id)

    sparse_dir = os.path.join(workspace, "sparse", "0")
    dense_dir = os.path.join(workspace, "dense")

    # Dense 디렉토리 생성
    os.makedirs(dense_dir, exist_ok=True)

    if not os.path.exists(sparse_dir):
        print(f"✗ Sparse 모델이 없습니다: {sparse_dir}")
        print("먼저 run_colmap.py를 실행하세요.")
        return False

    print("="*60)
    print("COLMAP Dense 재구성 시작")
    print("="*60)
    print(f"세션 ID: {session_id}")
    print(f"작업 디렉토리: {workspace}")
    print("\n주의: Dense 재구성은 시간이 오래 걸립니다 (30분~수 시간)")
    print("CPU만 사용하므로 더 느릴 수 있습니다.\n")

    # 1. Image undistortion (이미지 왜곡 보정)
    print("\n[1/3] 이미지 왜곡 보정 중...")
    cmd = [
        COLMAP_EXE, "image_undistorter",
        "--image_path", os.path.join(workspace, "images"),
        "--input_path", sparse_dir,
        "--output_path", dense_dir,
        "--output_type", "COLMAP"
    ]
    if not run_command(cmd, "이미지 왜곡 보정 (Image Undistortion)"):
        return False

    # 2. Patch match stereo (dense depth map 생성)
    print("\n[2/3] Dense depth map 생성 중...")
    print("이 단계가 가장 오래 걸립니다 (수십 분~시간)...")
    cmd = [
        COLMAP_EXE, "patch_match_stereo",
        "--workspace_path", dense_dir,
        "--workspace_format", "COLMAP",
        "--PatchMatchStereo.geom_consistency", "true",
        "--PatchMatchStereo.gpu_index", "-1"  # CPU only
    ]
    if not run_command(cmd, "Dense Depth Map 생성 (Patch Match Stereo)"):
        return False

    # 3. Stereo fusion (depth map 융합)
    print("\n[3/3] Depth map 융합 중...")
    output_ply = os.path.join(workspace, f"{session_id}_dense.ply")
    cmd = [
        COLMAP_EXE, "stereo_fusion",
        "--workspace_path", dense_dir,
        "--workspace_format", "COLMAP",
        "--input_type", "geometric",
        "--output_path", output_ply
    ]
    if not run_command(cmd, "Stereo Fusion (Dense Point Cloud 생성)"):
        return False

    # 결과 요약
    print("\n" + "="*60)
    print("Dense 재구성 완료!")
    print("="*60)
    print(f"작업 디렉토리: {workspace}")

    if os.path.exists(output_ply):
        ply_size = os.path.getsize(output_ply)
        print(f"\n생성된 Dense PLY 파일:")
        print(f"  경로: {output_ply}")
        print(f"  크기: {ply_size:,} bytes ({ply_size/1024/1024:.2f} MB)")

        # 포인트 개수 추정
        print(f"\n시각화 방법:")
        print(f"  python visualize_colmap_ply.py --file \"{output_ply}\"")

    return True

def main():
    parser = argparse.ArgumentParser(description='COLMAP Dense 재구성')
    parser.add_argument('--session', type=str, required=True,
                       help='세션 ID (예: session_20251031_215807)')

    args = parser.parse_args()

    success = run_dense_reconstruction(args.session)

    if success:
        print("\n✓ 모든 Dense 재구성 작업이 완료되었습니다!")
        return 0
    else:
        print("\n✗ Dense 재구성 실패")
        return 1

if __name__ == "__main__":
    sys.exit(main())
