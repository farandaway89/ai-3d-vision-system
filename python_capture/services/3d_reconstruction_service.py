"""
3D Reconstruction Service for C++ Server
Python에서 Open3D/COLMAP을 호출하여 3D 복원 수행
"""

import sys
import os
import json
import logging
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

# Import using importlib for module name starting with number
import importlib
_3d_reconstruction_module = importlib.import_module('ai_models.3d_reconstruction')
Open3DReconstructor = _3d_reconstruction_module.Open3DReconstructor
COLMAPWrapper = _3d_reconstruction_module.COLMAPWrapper

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def reconstruct_3d_open3d(image_paths: list, output_path: str, session_id: str) -> dict:
    """
    Open3D를 이용한 3D 복원
    
    Args:
        image_paths: 이미지 파일 경로 리스트
        output_path: 출력 디렉토리
        session_id: 세션 ID
        
    Returns:
        복원 결과 딕셔너리
    """
    try:
        import cv2
        import numpy as np
        
        reconstructor = Open3DReconstructor()
        
        if not reconstructor.available:
            return {
                'status': 'error',
                'error': 'Open3D not available'
            }
        
        # 이미지 로드
        images = []
        for img_path in image_paths:
            img = cv2.imread(img_path)
            if img is not None:
                images.append(img)
        
        if len(images) < 2:
            return {
                'status': 'error',
                'error': 'Need at least 2 images'
            }
        
        # 포인트 클라우드 생성
        logger.info(f"Creating point cloud from {len(images)} images...")
        point_cloud = reconstructor.create_point_cloud_from_images(images)
        
        if point_cloud is None:
            return {
                'status': 'error',
                'error': 'Point cloud creation failed'
            }
        
        # 메시 생성
        logger.info("Generating mesh from point cloud...")
        mesh = reconstructor.create_mesh_from_point_cloud(point_cloud)
        
        # 결과 저장
        os.makedirs(output_path, exist_ok=True)
        
        ply_path = os.path.join(output_path, f"{session_id}_mesh.ply")
        pcd_path = os.path.join(output_path, f"{session_id}_pointcloud.ply")
        
        success = True
        if mesh is not None:
            success = reconstructor.save_mesh(mesh, ply_path)
        else:
            logger.warning("Mesh generation failed, saving point cloud only")
            success = reconstructor.save_point_cloud(point_cloud, pcd_path)
            ply_path = pcd_path
        
        if not success:
            return {
                'status': 'error',
                'error': 'Failed to save 3D model'
            }
        
        return {
            'status': 'completed',
            'mesh_path': ply_path,
            'point_cloud_path': pcd_path,
            'point_count': len(point_cloud.points),
            'has_mesh': mesh is not None
        }
        
    except Exception as e:
        logger.error(f"Open3D reconstruction failed: {e}")
        return {
            'status': 'error',
            'error': str(e)
        }


def reconstruct_3d_colmap(image_directory: str, output_directory: str, session_id: str) -> dict:
    """
    COLMAP을 이용한 3D 복원
    
    Args:
        image_directory: 이미지 디렉토리
        output_directory: 출력 디렉토리
        session_id: 세션 ID
        
    Returns:
        복원 결과 딕셔너리
    """
    try:
        colmap_wrapper = COLMAPWrapper()
        
        result = colmap_wrapper.reconstruct_from_images(
            image_directory,
            output_directory
        )
        
        return result
        
    except Exception as e:
        logger.error(f"COLMAP reconstruction failed: {e}")
        return {
            'status': 'error',
            'error': str(e)
        }


def main():
    """Main entry point for C++ server calls"""
    if len(sys.argv) < 2:
        print(json.dumps({'error': 'Invalid arguments'}))
        sys.exit(1)
    
    try:
        # Parse JSON input
        input_data = json.loads(sys.argv[1])
        
        method = input_data.get('method', 'open3d')
        session_id = input_data.get('session_id', 'default')
        
        if method == 'open3d':
            image_paths = input_data.get('image_paths', [])
            output_path = input_data.get('output_path', './output')
            
            result = reconstruct_3d_open3d(image_paths, output_path, session_id)
            
        elif method == 'colmap':
            image_directory = input_data.get('image_directory', '')
            output_directory = input_data.get('output_directory', './output')
            
            result = reconstruct_3d_colmap(image_directory, output_directory, session_id)
            
        else:
            result = {'error': f'Unknown method: {method}'}
        
        # Output JSON result
        print(json.dumps(result))
        
    except Exception as e:
        logger.error(f"Service error: {e}")
        print(json.dumps({'error': str(e)}))


if __name__ == '__main__':
    main()
