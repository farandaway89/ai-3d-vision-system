#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PLY 파일 3D 시각화
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D

def read_ply(file_path):
    """PLY 파일 읽기"""
    vertices = []
    colors = []
    faces = []
    has_color = False

    with open(file_path, 'r') as f:
        lines = f.readlines()

        # 헤더 파싱
        vertex_count = 0
        face_count = 0
        in_header = True

        for i, line in enumerate(lines):
            if line.startswith('element vertex'):
                vertex_count = int(line.split()[2])
            elif line.startswith('element face'):
                face_count = int(line.split()[2])
            elif line.startswith('property uchar red') or line.startswith('property uchar red'):
                has_color = True
            elif line.startswith('end_header'):
                header_end = i
                in_header = False
                break

        # 정점 데이터 읽기
        for i in range(header_end + 1, header_end + 1 + vertex_count):
            parts = lines[i].strip().split()
            x, y, z = float(parts[0]), float(parts[1]), float(parts[2])
            vertices.append([x, y, z])

            # RGB 색상 데이터 읽기 (있는 경우)
            if has_color and len(parts) >= 6:
                r, g, b = int(parts[3]), int(parts[4]), int(parts[5])
                colors.append([r / 255.0, g / 255.0, b / 255.0])  # Normalize to 0-1
            else:
                colors.append([0.5, 0.5, 1.0])  # Default blue color

        # 면 데이터 읽기
        for i in range(header_end + 1 + vertex_count, header_end + 1 + vertex_count + face_count):
            parts = lines[i].strip().split()
            # 첫 번째 숫자는 정점 개수 (3 for triangle)
            if len(parts) >= 4:
                face = [int(parts[1]), int(parts[2]), int(parts[3])]
                faces.append(face)

    return np.array(vertices), np.array(colors), np.array(faces), has_color

def visualize_ply(file_path):
    """PLY 파일 3D 시각화"""
    print(f"\nPLY 파일 로드 중: {file_path}")

    vertices, colors, faces, has_color = read_ply(file_path)

    print(f"정점(Vertex) 개수: {len(vertices)}")
    print(f"면(Face) 개수: {len(faces)}")
    print(f"색상 정보: {'있음' if has_color else '없음'}")

    # 3D 플롯 생성
    fig = plt.figure(figsize=(12, 8))
    ax = fig.add_subplot(111, projection='3d')

    # 정점 그리기 (색상 적용)
    ax.scatter(vertices[:, 0], vertices[:, 1], vertices[:, 2],
               c=colors, marker='o', s=50, alpha=0.8, label='Vertices')

    # 면(삼각형) 그리기
    for face in faces:
        triangle = vertices[face]
        # 삼각형 그리기 (닫힌 루프)
        triangle_closed = np.vstack([triangle, triangle[0]])
        ax.plot(triangle_closed[:, 0],
                triangle_closed[:, 1],
                triangle_closed[:, 2],
                'r-', alpha=0.3, linewidth=0.5)

    # 축 레이블
    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    ax.set_zlabel('Z')
    ax.set_title(f'3D Model Visualization\n{file_path.split("/")[-1]}')
    ax.legend()

    # 축 스케일 동일하게
    max_range = np.array([
        vertices[:, 0].max() - vertices[:, 0].min(),
        vertices[:, 1].max() - vertices[:, 1].min(),
        vertices[:, 2].max() - vertices[:, 2].min()
    ]).max() / 2.0

    mid_x = (vertices[:, 0].max() + vertices[:, 0].min()) * 0.5
    mid_y = (vertices[:, 1].max() + vertices[:, 1].min()) * 0.5
    mid_z = (vertices[:, 2].max() + vertices[:, 2].min()) * 0.5

    ax.set_xlim(mid_x - max_range, mid_x + max_range)
    ax.set_ylim(mid_y - max_range, mid_y + max_range)
    ax.set_zlim(mid_z - max_range, mid_z + max_range)

    print("\n3D 모델 시각화 창이 열립니다...")
    print("마우스로 드래그해서 회전할 수 있습니다.")
    print("창을 닫으면 프로그램이 종료됩니다.\n")

    # 창 최대화 (전체화면)
    try:
        mng = plt.get_current_fig_manager()
        # Try different backends
        if hasattr(mng, 'window'):
            if hasattr(mng.window, 'state'):
                # TkAgg backend
                mng.window.state('zoomed')
            elif hasattr(mng.window, 'showMaximized'):
                # Qt backend
                mng.window.showMaximized()
    except:
        pass  # If maximization fails, just show normal window

    plt.show()

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='PLY 파일 3D 시각화')
    parser.add_argument('--file', type=str,
                       default='C:/ai_3d_vision_system_windows/cpp_server/build/bin/Release/models_output/session_20251031_184158_model.PLY',
                       help='PLY 파일 경로')

    args = parser.parse_args()

    visualize_ply(args.file)
