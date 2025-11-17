"""
3D Reconstruction Module using Open3D
Open3D를 이용한 3D 복원 구현
"""

import numpy as np
import cv2
from typing import List, Tuple, Optional, Dict, Any
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    import open3d as o3d
    OPEN3D_AVAILABLE = True
except ImportError:
    OPEN3D_AVAILABLE = False
    logger.warning("Open3D not available, 3D reconstruction will be limited")
    o3d = None


class Open3DReconstructor:
    """Open3D를 이용한 3D 복원 클래스"""
    
    def __init__(self):
        """Initialize 3D reconstructor"""
        self.available = OPEN3D_AVAILABLE
        if not self.available:
            logger.warning("Open3D is not available. Install with: pip install open3d")
    
    def create_point_cloud_from_images(self, 
                                       images: List[np.ndarray],
                                       camera_poses: Optional[List[np.ndarray]] = None) -> Optional[o3d.geometry.PointCloud]:
        """
        여러 이미지로부터 포인트 클라우드 생성
        
        Args:
            images: 이미지 리스트
            camera_poses: 카메라 포즈 (선택사항)
            
        Returns:
            포인트 클라우드 객체
        """
        if not self.available:
            logger.error("Open3D is not available")
            return None
        
        try:
            # 간단한 스테레오 비전 기반 포인트 클라우드 생성
            if len(images) < 2:
                logger.warning("Need at least 2 images for point cloud reconstruction")
                return None
            
            # 첫 번째 이미지에서 특징점 추출
            gray1 = cv2.cvtColor(images[0], cv2.COLOR_BGR2GRAY) if len(images[0].shape) == 3 else images[0]
            
            # SIFT 특징점 추출
            sift = cv2.SIFT_create()
            kp1, des1 = sift.detectAndCompute(gray1, None)
            
            if des1 is None or len(kp1) < 10:
                logger.warning("Not enough keypoints detected")
                return None
            
            # 두 번째 이미지와 매칭
            gray2 = cv2.cvtColor(images[1], cv2.COLOR_BGR2GRAY) if len(images[1].shape) == 3 else images[1]
            kp2, des2 = sift.detectAndCompute(gray2, None)
            
            if des2 is None:
                return None
            
            # 특징점 매칭
            bf = cv2.BFMatcher()
            matches = bf.knnMatch(des1, des2, k=2)
            
            # 좋은 매칭 필터링
            good_matches = []
            for match_pair in matches:
                if len(match_pair) == 2:
                    m, n = match_pair
                    if m.distance < 0.7 * n.distance:
                        good_matches.append(m)
            
            if len(good_matches) < 10:
                logger.warning("Not enough good matches")
                return None
            
            # 매칭된 포인트 추출
            pts1 = np.float32([kp1[m.queryIdx].pt for m in good_matches]).reshape(-1, 2)
            pts2 = np.float32([kp2[m.trainIdx].pt for m in good_matches]).reshape(-1, 2)
            
            # 기본 카메라 파라미터 (실제로는 캘리브레이션 필요)
            focal_length = images[0].shape[1]  # 대략적인 값
            cx = images[0].shape[1] / 2
            cy = images[0].shape[0] / 2
            
            # 카메라 내부 파라미터 행렬
            K = np.array([
                [focal_length, 0, cx],
                [0, focal_length, cy],
                [0, 0, 1]
            ], dtype=np.float32)
            
            # Essential Matrix 계산
            E, mask = cv2.findEssentialMat(pts1, pts2, K, method=cv2.RANSAC, prob=0.999, threshold=1.0)
            
            if E is None or mask.sum() < 10:
                logger.warning("Failed to compute essential matrix")
                return None
            
            # Essential Matrix로부터 포즈 추정
            _, R, t, mask_pose = cv2.recoverPose(E, pts1, pts2, K)
            
            # 투영 행렬 생성
            P1 = K @ np.hstack([np.eye(3), np.zeros((3, 1))])
            P2 = K @ np.hstack([R, t])
            
            # 트라이앵귤레이션으로 3D 포인트 복원
            points_4d = cv2.triangulatePoints(P1, P2, pts1[mask_pose.ravel() == 1].T, 
                                             pts2[mask_pose.ravel() == 1].T)
            
            # 동차 좌표를 3D 좌표로 변환
            points_3d = points_4d[:3] / points_4d[3]
            points_3d = points_3d.T
            
            # 유효한 포인트만 필터링 (Z > 0, 범위 제한)
            valid_mask = (points_3d[:, 2] > 0) & (points_3d[:, 2] < 1000)
            points_3d = points_3d[valid_mask]
            
            if len(points_3d) < 10:
                logger.warning("Not enough valid 3D points after triangulation")
                return None
            
            # Open3D 포인트 클라우드 생성
            pcd = o3d.geometry.PointCloud()
            pcd.points = o3d.utility.Vector3dVector(points_3d)
            
            # 색상 정보 추가 (첫 번째 이미지에서 색상 추출)
            colors = []
            for pt in pts1[mask_pose.ravel() == 1][valid_mask]:
                x, y = int(pt[0]), int(pt[1])
                if 0 <= x < images[0].shape[1] and 0 <= y < images[0].shape[0]:
                    color = images[0][y, x] / 255.0
                    colors.append(color[::-1])  # BGR to RGB
                else:
                    colors.append([0.5, 0.5, 0.5])
            
            pcd.colors = o3d.utility.Vector3dVector(colors)
            
            # Outlier 제거
            pcd, _ = pcd.remove_statistical_outlier(nb_neighbors=20, std_ratio=2.0)
            
            logger.info(f"Point cloud created with {len(pcd.points)} points")
            return pcd
            
        except Exception as e:
            logger.error(f"Point cloud creation failed: {e}")
            return None
    
    def create_mesh_from_point_cloud(self, 
                                    point_cloud: o3d.geometry.PointCloud) -> Optional[o3d.geometry.TriangleMesh]:
        """
        포인트 클라우드로부터 메시 생성
        
        Args:
            point_cloud: 포인트 클라우드 객체
            
        Returns:
            삼각형 메시 객체
        """
        if not self.available:
            return None
        
        try:
            # 포인트 클라우드 다운샘플링
            pcd_down = point_cloud.voxel_down_sample(voxel_size=0.05)
            
            # 노말 추정
            pcd_down.estimate_normals(
                search_param=o3d.geometry.KDTreeSearchParamHybrid(radius=0.1, max_nn=30)
            )
            
            # Poisson 메시 복원
            mesh, _ = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(
                pcd_down, depth=9
            )
            
            # 메시 정리
            mesh.remove_degenerate_triangles()
            mesh.remove_duplicated_triangles()
            mesh.remove_duplicated_vertices()
            mesh.remove_non_manifold_edges()
            
            logger.info("Mesh created successfully")
            return mesh
            
        except Exception as e:
            logger.error(f"Mesh creation failed: {e}")
            return None
    
    def save_point_cloud(self, 
                         point_cloud: o3d.geometry.PointCloud,
                         filepath: str) -> bool:
        """포인트 클라우드를 파일로 저장"""
        if not self.available:
            return False
        
        try:
            o3d.io.write_point_cloud(filepath, point_cloud)
            logger.info(f"Point cloud saved: {filepath}")
            return True
        except Exception as e:
            logger.error(f"Failed to save point cloud: {e}")
            return False
    
    def save_mesh(self, 
                  mesh: o3d.geometry.TriangleMesh,
                  filepath: str) -> bool:
        """메시를 파일로 저장"""
        if not self.available:
            return False
        
        try:
            o3d.io.write_triangle_mesh(filepath, mesh)
            logger.info(f"Mesh saved: {filepath}")
            return True
        except Exception as e:
            logger.error(f"Failed to save mesh: {e}")
            return False
    
    def load_point_cloud(self, filepath: str) -> Optional[o3d.geometry.PointCloud]:
        """포인트 클라우드 파일 로드"""
        if not self.available:
            return None
        
        try:
            pcd = o3d.io.read_point_cloud(filepath)
            logger.info(f"Point cloud loaded: {filepath}")
            return pcd
        except Exception as e:
            logger.error(f"Failed to load point cloud: {e}")
            return None
    
    def load_mesh(self, filepath: str) -> Optional[o3d.geometry.TriangleMesh]:
        """메시 파일 로드"""
        if not self.available:
            return None
        
        try:
            mesh = o3d.io.read_triangle_mesh(filepath)
            logger.info(f"Mesh loaded: {filepath}")
            return mesh
        except Exception as e:
            logger.error(f"Failed to load mesh: {e}")
            return None


class COLMAPWrapper:
    """COLMAP 래퍼 클래스 (미래 구현)"""
    
    def __init__(self, colmap_path: Optional[str] = None):
        """
        Initialize COLMAP wrapper
        
        Args:
            colmap_path: COLMAP 실행 파일 경로
        """
        self.colmap_path = colmap_path or "colmap"  # 시스템 PATH에서 찾기
        self.available = self._check_colmap_available()
    
    def _check_colmap_available(self) -> bool:
        """COLMAP 설치 확인"""
        import subprocess
        try:
            result = subprocess.run(
                [self.colmap_path, "--version"],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except:
            return False
    
    def reconstruct_from_images(self,
                                image_directory: str,
                                output_directory: str) -> Dict[str, Any]:
        """
        이미지로부터 COLMAP을 이용한 3D 복원
        
        Args:
            image_directory: 입력 이미지 디렉토리
            output_directory: 출력 디렉토리
            
        Returns:
            복원 결과 메타데이터
        """
        if not self.available:
            logger.error("COLMAP is not available. Please install COLMAP.")
            return {'error': 'COLMAP not available', 'status': 'error'}
        
        try:
            import subprocess
            import os
            
            # 디렉토리 생성
            os.makedirs(output_directory, exist_ok=True)
            
            database_path = os.path.join(output_directory, "database.db")
            sparse_path = os.path.join(output_directory, "sparse")
            dense_path = os.path.join(output_directory, "dense")
            
            os.makedirs(sparse_path, exist_ok=True)
            os.makedirs(dense_path, exist_ok=True)
            
            # Step 1: Feature extraction
            logger.info("COLMAP: Extracting features...")
            cmd1 = [
                self.colmap_path, "feature_extractor",
                "--database_path", database_path,
                "--image_path", image_directory,
                "--ImageReader.camera_model", "OPENCV",
                "--ImageReader.single_camera", "1",
                "--SiftExtraction.use_gpu", "0"
            ]
            result1 = subprocess.run(cmd1, capture_output=True, text=True, timeout=300)
            if result1.returncode != 0:
                logger.error(f"COLMAP feature extraction failed: {result1.stderr}")
                return {'error': 'Feature extraction failed', 'status': 'error'}
            
            # Step 2: Feature matching
            logger.info("COLMAP: Matching features...")
            cmd2 = [
                self.colmap_path, "exhaustive_matcher",
                "--database_path", database_path,
                "--SiftMatching.use_gpu", "0"
            ]
            result2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=300)
            if result2.returncode != 0:
                logger.error(f"COLMAP feature matching failed: {result2.stderr}")
                return {'error': 'Feature matching failed', 'status': 'error'}
            
            # Step 3: Sparse reconstruction
            logger.info("COLMAP: Sparse reconstruction...")
            cmd3 = [
                self.colmap_path, "mapper",
                "--database_path", database_path,
                "--image_path", image_directory,
                "--output_path", sparse_path
            ]
            result3 = subprocess.run(cmd3, capture_output=True, text=True, timeout=600)
            if result3.returncode != 0:
                logger.error(f"COLMAP sparse reconstruction failed: {result3.stderr}")
                return {'error': 'Sparse reconstruction failed', 'status': 'error'}
            
            # Step 4: Dense reconstruction (optional)
            logger.info("COLMAP: Dense reconstruction...")
            try:
                # Image undistortion
                cmd4 = [
                    self.colmap_path, "image_undistorter",
                    "--image_path", image_directory,
                    "--input_path", os.path.join(sparse_path, "0"),
                    "--output_path", dense_path,
                    "--output_type", "COLMAP"
                ]
                result4 = subprocess.run(cmd4, capture_output=True, text=True, timeout=300)
                
                if result4.returncode == 0:
                    # Patch match stereo
                    cmd5 = [
                        self.colmap_path, "patch_match_stereo",
                        "--workspace_path", dense_path
                    ]
                    result5 = subprocess.run(cmd5, capture_output=True, text=True, timeout=600)
                    
                    if result5.returncode == 0:
                        # Stereo fusion
                        cmd6 = [
                            self.colmap_path, "stereo_fusion",
                            "--workspace_path", dense_path,
                            "--output_path", os.path.join(dense_path, "fused.ply")
                        ]
                        result6 = subprocess.run(cmd6, capture_output=True, text=True, timeout=300)
                        
                        if result6.returncode == 0:
                            logger.info("COLMAP dense reconstruction completed")
                            return {
                                'status': 'completed',
                                'sparse_path': sparse_path,
                                'dense_path': dense_path,
                                'point_cloud_path': os.path.join(dense_path, "fused.ply")
                            }
            
            except Exception as e:
                logger.warning(f"Dense reconstruction skipped: {e}")
            
            # Sparse reconstruction 결과 반환
            return {
                'status': 'sparse_completed',
                'sparse_path': sparse_path,
                'dense_path': None,
                'point_cloud_path': None
            }
            
        except subprocess.TimeoutExpired:
            logger.error("COLMAP reconstruction timed out")
            return {'error': 'Timeout', 'status': 'error'}
        except Exception as e:
            logger.error(f"COLMAP reconstruction failed: {e}")
            return {'error': str(e), 'status': 'error'}
