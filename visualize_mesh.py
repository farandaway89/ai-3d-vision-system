#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mesh PLY 파일 시각화
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from plyfile import PlyData
import argparse

def visualize_mesh_ply(file_path, show_wireframe=True):
    """Mesh PLY 파일 시각화"""
    print(f"\nMesh PLY 파일 로드 중: {file_path}")

    # PLY 파일 읽기
    plydata = PlyData.read(file_path)
    vertex = plydata['vertex']
    face = plydata['face']

    # 좌표 데이터 추출
    x = vertex['x']
    y = vertex['y']
    z = vertex['z']
    vertices = np.stack([x, y, z], axis=1)

    # Face 데이터 추출
    faces = np.array([f[0] for f in face['vertex_indices']])

    # RGB 색상 데이터 추출 (0-255 -> 0-1)
    if 'red' in vertex.data.dtype.names:
        r = vertex['red'] / 255.0
        g = vertex['green'] / 255.0
        b = vertex['blue'] / 255.0
        vertex_colors = np.stack([r, g, b], axis=1)
        has_colors = True
    else:
        vertex_colors = None
        has_colors = False

    print(f"Vertex 개수: {len(vertices):,}개")
    print(f"Face 개수: {len(faces):,}개")
    print(f"X 범위: {x.min():.2f} ~ {x.max():.2f}")
    print(f"Y 범위: {y.min():.2f} ~ {y.max():.2f}")
    print(f"Z 범위: {z.min():.2f} ~ {z.max():.2f}")
    print(f"색상 정보: {'있음' if has_colors else '없음'}")

    # 3D 플롯 생성
    fig = plt.figure(figsize=(14, 10))
    ax = fig.add_subplot(111, projection='3d')

    # Face별 색상 계산 (각 face의 vertex 색상 평균)
    if has_colors:
        face_colors = []
        for face_vertices in faces:
            face_color = vertex_colors[face_vertices].mean(axis=0)
            face_colors.append(face_color)
        face_colors = np.array(face_colors)
    else:
        face_colors = 'cyan'

    # Mesh 그리기
    triangles = [vertices[face] for face in faces]
    mesh = Poly3DCollection(triangles, alpha=0.7, edgecolor='black' if show_wireframe else None, linewidths=0.1 if show_wireframe else 0)
    mesh.set_facecolor(face_colors)
    ax.add_collection3d(mesh)

    # 축 레이블
    ax.set_xlabel('X', fontsize=12)
    ax.set_ylabel('Y', fontsize=12)
    ax.set_zlabel('Z', fontsize=12)
    ax.set_title(f'3D Mesh 재구성 결과\nVertex: {len(vertices):,}개 | Face: {len(faces):,}개', fontsize=14)

    # 축 스케일 동일하게
    max_range = np.array([
        x.max() - x.min(),
        y.max() - y.min(),
        z.max() - z.min()
    ]).max() / 2.0

    mid_x = (x.max() + x.min()) * 0.5
    mid_y = (y.max() + y.min()) * 0.5
    mid_z = (z.max() + z.min()) * 0.5

    ax.set_xlim(mid_x - max_range, mid_x + max_range)
    ax.set_ylim(mid_y - max_range, mid_y + max_range)
    ax.set_zlim(mid_z - max_range, mid_z + max_range)

    # 그리드 설정
    ax.grid(True, alpha=0.3)

    print("\n3D Mesh 시각화 창이 열립니다...")
    print("마우스로 드래그해서 회전할 수 있습니다.")
    print("창을 닫으면 프로그램이 종료됩니다.\n")

    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Mesh PLY 파일 시각화')
    parser.add_argument('--file', type=str, required=True,
                       help='PLY 파일 경로')
    parser.add_argument('--no-wireframe', action='store_true',
                       help='Wireframe 표시 안함')

    args = parser.parse_args()
    visualize_mesh_ply(args.file, show_wireframe=not args.no_wireframe)
