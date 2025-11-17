#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PyMeshLab Mesh 재구성 스크립트
COLMAP Sparse PLY → Dense Mesh
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import os
import argparse
import pymeshlab

def create_mesh_from_sparse(sparse_ply_path, output_mesh_path):
    """Sparse point cloud에서 Mesh 생성"""

    print("="*60)
    print("PyMeshLab Mesh 재구성 시작")
    print("="*60)
    print(f"입력 파일: {sparse_ply_path}")
    print(f"출력 파일: {output_mesh_path}\n")

    if not os.path.exists(sparse_ply_path):
        print(f"✗ 파일이 없습니다: {sparse_ply_path}")
        return False

    # MeshSet 생성
    ms = pymeshlab.MeshSet()

    # 1. Sparse PLY 로드
    print("[1/5] Sparse point cloud 로드 중...")
    ms.load_new_mesh(sparse_ply_path)
    print(f"  포인트 개수: {ms.current_mesh().vertex_number():,}개")
    print(f"✓ 로드 완료\n")

    # 2. Normal 계산 (Poisson reconstruction에 필요)
    print("[2/5] Normal 벡터 계산 중...")
    ms.compute_normal_for_point_clouds(k=10, smoothiter=3)
    print("✓ Normal 계산 완료\n")

    # 3. Screened Poisson Surface Reconstruction
    print("[3/5] Screened Poisson Surface Reconstruction 실행 중...")
    print("  이 단계는 몇 분 걸릴 수 있습니다...\n")

    # Poisson reconstruction parameters:
    # - depth: octree depth (default 8, 더 높을수록 디테일하지만 느림)
    # - samplespernode: minimum number of samples per node (default 1.5)
    # - pointweight: importance of point interpolation (default 4)
    ms.generate_surface_reconstruction_screened_poisson(
        depth=10,           # Octree depth (8-12 권장)
        samplespernode=1.5,
        pointweight=4.0,
        preclean=True
    )
    print(f"  생성된 Face 개수: {ms.current_mesh().face_number():,}개")
    print(f"  생성된 Vertex 개수: {ms.current_mesh().vertex_number():,}개")
    print("✓ Surface Reconstruction 완료\n")

    # 4. Mesh 정제 (refine and smooth)
    print("[4/5] Mesh 정제 중...")

    # 고립된 조각 제거 (isolated pieces removal)
    ms.meshing_remove_connected_component_by_face_number(mincomponentsize=100)

    # Laplacian smoothing
    ms.apply_coord_laplacian_smoothing(stepsmoothnum=3, boundary=True)

    print(f"  최종 Face 개수: {ms.current_mesh().face_number():,}개")
    print(f"  최종 Vertex 개수: {ms.current_mesh().vertex_number():,}개")
    print("✓ Mesh 정제 완료\n")

    # 5. Mesh 저장
    print("[5/5] Mesh 파일 저장 중...")
    ms.save_current_mesh(output_mesh_path)

    # 파일 크기 확인
    if os.path.exists(output_mesh_path):
        file_size = os.path.getsize(output_mesh_path)
        print(f"✓ Mesh 저장 완료")
        print(f"  경로: {output_mesh_path}")
        print(f"  크기: {file_size:,} bytes ({file_size/1024/1024:.2f} MB)\n")
    else:
        print(f"✗ Mesh 저장 실패\n")
        return False

    # 결과 요약
    print("="*60)
    print("Mesh 재구성 완료!")
    print("="*60)
    print(f"최종 Mesh:")
    print(f"  Face: {ms.current_mesh().face_number():,}개")
    print(f"  Vertex: {ms.current_mesh().vertex_number():,}개")
    print(f"\n시각화 방법:")
    print(f"  1. CloudCompare: 파일 직접 열기")
    print(f"  2. MeshLab: 파일 직접 열기")
    print(f"  3. Python: python visualize_mesh.py --file \"{output_mesh_path}\"")

    return True

def main():
    parser = argparse.ArgumentParser(description='PyMeshLab Mesh 재구성')
    parser.add_argument('--session', type=str, required=True,
                       help='세션 ID (예: session_20251031_223951)')
    parser.add_argument('--depth', type=int, default=10,
                       help='Poisson octree depth (8-12, 기본값: 10)')

    args = parser.parse_args()

    # 파일 경로 설정
    base_dir = r"C:\ai_3d_vision_system_windows"
    workspace = os.path.join(base_dir, "colmap_workspace", args.session)

    sparse_ply = os.path.join(workspace, f"{args.session}_sparse.ply")
    output_mesh = os.path.join(workspace, f"{args.session}_mesh.ply")

    if not os.path.exists(workspace):
        print(f"✗ 작업 디렉토리가 없습니다: {workspace}")
        print("먼저 run_colmap.py를 실행하세요.")
        return 1

    if not os.path.exists(sparse_ply):
        print(f"✗ Sparse PLY 파일이 없습니다: {sparse_ply}")
        print("먼저 run_colmap.py를 실행하세요.")
        return 1

    success = create_mesh_from_sparse(sparse_ply, output_mesh)

    if success:
        print("\n✓ 모든 Mesh 재구성 작업이 완료되었습니다!")
        return 0
    else:
        print("\n✗ Mesh 재구성 실패")
        return 1

if __name__ == "__main__":
    sys.exit(main())
