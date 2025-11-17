#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
COLMAP 바이너리 PLY 파일 시각화
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from plyfile import PlyData
import argparse

def visualize_colmap_ply(file_path):
    """COLMAP 바이너리 PLY 파일 시각화"""
    print(f"\nPLY 파일 로드 중: {file_path}")

    # PLY 파일 읽기
    plydata = PlyData.read(file_path)
    vertex = plydata['vertex']

    # 좌표 데이터 추출
    x = vertex['x']
    y = vertex['y']
    z = vertex['z']

    # RGB 색상 데이터 추출 (0-255 -> 0-1)
    r = vertex['red'] / 255.0
    g = vertex['green'] / 255.0
    b = vertex['blue'] / 255.0
    colors = np.stack([r, g, b], axis=1)

    print(f"포인트 개수: {len(x)}개")
    print(f"X 범위: {x.min():.2f} ~ {x.max():.2f}")
    print(f"Y 범위: {y.min():.2f} ~ {y.max():.2f}")
    print(f"Z 범위: {z.min():.2f} ~ {z.max():.2f}")

    # 3D 플롯 생성
    fig = plt.figure(figsize=(14, 10))
    ax = fig.add_subplot(111, projection='3d')

    # 포인트 클라우드 그리기
    scatter = ax.scatter(x, y, z, c=colors, marker='.', s=20, alpha=0.8)

    # 축 레이블
    ax.set_xlabel('X', fontsize=12)
    ax.set_ylabel('Y', fontsize=12)
    ax.set_zlabel('Z', fontsize=12)
    ax.set_title(f'COLMAP 3D 재구성 결과\n포인트 개수: {len(x):,}개', fontsize=14)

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

    print("\n3D 모델 시각화 창이 열립니다...")
    print("마우스로 드래그해서 회전할 수 있습니다.")
    print("창을 닫으면 프로그램이 종료됩니다.\n")

    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='COLMAP 바이너리 PLY 파일 시각화')
    parser.add_argument('--file', type=str, required=True,
                       help='PLY 파일 경로')

    args = parser.parse_args()
    visualize_colmap_ply(args.file)
