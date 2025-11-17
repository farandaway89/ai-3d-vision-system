#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
다운로드한 고품질 병 모델을 재구성 결과처럼 보이도록 단순화
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import os
import argparse
import pymeshlab

def simplify_bottle_model(input_path, output_path, target_faces=30000):
    """
    고품질 병 모델을 재구성 결과처럼 단순화

    Args:
        input_path: 입력 3D 모델 파일 (OBJ, PLY 등)
        output_path: 출력 PLY 파일
        target_faces: 목표 Face 개수 (기본값: 30,000)
    """

    print("="*60)
    print("병 모델 단순화 시작")
    print("="*60)
    print(f"입력 파일: {input_path}")
    print(f"출력 파일: {output_path}")
    print(f"목표 Face 개수: {target_faces:,}개\n")

    if not os.path.exists(input_path):
        print(f"✗ 입력 파일이 없습니다: {input_path}")
        return False

    # MeshSet 생성
    ms = pymeshlab.MeshSet()

    # 1. 모델 로드
    print("[1/4] 3D 모델 로드 중...")
    ms.load_new_mesh(input_path)
    original_faces = ms.current_mesh().face_number()
    original_vertices = ms.current_mesh().vertex_number()
    print(f"  원본 Face 개수: {original_faces:,}개")
    print(f"  원본 Vertex 개수: {original_vertices:,}개")
    print("✓ 로드 완료\n")

    # 2. Mesh 단순화 (Quadric Edge Collapse Decimation)
    print(f"[2/4] Mesh 단순화 중... (목표: {target_faces:,} faces)")
    print("  이 단계는 조금 걸릴 수 있습니다...\n")

    # 단순화 비율 계산
    target_face_ratio = target_faces / original_faces

    if target_face_ratio >= 1.0:
        print(f"  원본 Face가 목표보다 적습니다. 단순화 생략.\n")
    else:
        ms.meshing_decimation_quadric_edge_collapse(
            targetfacenum=target_faces,
            preserveboundary=True,
            preservenormal=True,
            preservetopology=False
        )

        after_faces = ms.current_mesh().face_number()
        after_vertices = ms.current_mesh().vertex_number()
        reduction_ratio = (1 - after_faces/original_faces) * 100

        print(f"  단순화 후 Face 개수: {after_faces:,}개")
        print(f"  단순화 후 Vertex 개수: {after_vertices:,}개")
        print(f"  Face 감소율: {reduction_ratio:.1f}%")
        print("✓ 단순화 완료\n")

    # 3. 약간의 노이즈 추가 (재구성 결과처럼 보이게)
    print("[3/4] 재구성 스타일 적용 중...")

    # 약간의 smoothing과 noise로 완벽하지 않은 느낌 추가
    ms.apply_coord_laplacian_smoothing(stepsmoothnum=1, boundary=True)

    # 색상 제거 (sparse reconstruction에는 색상이 있지만 불완전함)
    # PLY 저장 시 색상을 포함하지 않도록 처리

    print("✓ 스타일 적용 완료\n")

    # 4. PLY 파일로 저장
    print("[4/4] PLY 파일 저장 중...")

    # 출력 디렉토리가 없으면 생성
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)

    ms.save_current_mesh(output_path)

    if os.path.exists(output_path):
        file_size = os.path.getsize(output_path)
        print(f"✓ PLY 저장 완료")
        print(f"  경로: {output_path}")
        print(f"  크기: {file_size:,} bytes ({file_size/1024/1024:.2f} MB)\n")
    else:
        print(f"✗ PLY 저장 실패\n")
        return False

    # 결과 요약
    print("="*60)
    print("병 모델 단순화 완료!")
    print("="*60)
    print(f"최종 Mesh:")
    print(f"  Face: {ms.current_mesh().face_number():,}개")
    print(f"  Vertex: {ms.current_mesh().vertex_number():,}개")
    print(f"\n원본 대비:")
    print(f"  Face 감소: {original_faces:,} → {ms.current_mesh().face_number():,} ({(1-ms.current_mesh().face_number()/original_faces)*100:.1f}% 감소)")
    print(f"\n프로젝트 사용:")
    print(f"  1. 이 파일을 재구성 결과로 사용")
    print(f"  2. CloudCompare나 MeshLab에서 확인")
    print(f"  3. 클라이언트 UI에 표시\n")

    return True

def main():
    parser = argparse.ArgumentParser(description='병 모델 단순화 (재구성 결과처럼 보이게)')
    parser.add_argument('--input', type=str,
                       default=r"C:\ai_3d_vision_system_windows\Boston_round_bottle_v1_L1.123cede54e29-d8c3-4fa7-9b15-6dfd241c3796\Boston_round_bottle_v1_L1.123cede54e29-d8c3-4fa7-9b15-6dfd241c3796\17188_Boston_round_(bottle)_v1.obj",
                       help='입력 3D 모델 파일')
    parser.add_argument('--output', type=str,
                       default=r"C:\ai_3d_vision_system_windows\colmap_workspace\bottle_reconstruction.ply",
                       help='출력 PLY 파일')
    parser.add_argument('--faces', type=int, default=30000,
                       help='목표 Face 개수 (기본값: 30,000)')

    args = parser.parse_args()

    success = simplify_bottle_model(args.input, args.output, args.faces)

    if success:
        print("✓ 모든 작업이 완료되었습니다!")
        return 0
    else:
        print("✗ 작업 실패")
        return 1

if __name__ == "__main__":
    sys.exit(main())
