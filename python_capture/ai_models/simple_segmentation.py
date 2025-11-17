"""
Simple Segmentation Module
MediaPipe 없이 작동하는 간단한 배경 제거 모듈
"""

import cv2
import numpy as np
from typing import Tuple, Dict, Any
import logging

logger = logging.getLogger(__name__)


class SimpleSegmenter:
    """간단한 객체 분리 클래스 - MediaPipe 대체"""
    
    def __init__(self):
        """Initialize simple segmenter"""
        self.method = 'grabcut'  # or 'threshold', 'kmeans'
        
    def segment_object(self, image: np.ndarray, method: str = 'grabcut') -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        객체 분리 수행
        
        Args:
            image: 입력 이미지
            method: 분리 방법 ('grabcut', 'threshold', 'kmeans')
            
        Returns:
            (분리된 이미지, 메타데이터)
        """
        try:
            # 이미지 채널 확인
            if len(image.shape) == 2:
                image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
            elif image.shape[2] == 4:
                image = cv2.cvtColor(image, cv2.COLOR_RGBA2BGR)
            
            if method == 'grabcut':
                return self._grabcut_segmentation(image)
            elif method == 'threshold':
                return self._threshold_segmentation(image)
            elif method == 'kmeans':
                return self._kmeans_segmentation(image)
            else:
                logger.warning(f"Unknown method: {method}, using grabcut")
                return self._grabcut_segmentation(image)
                
        except Exception as e:
            logger.error(f"Segmentation failed: {e}")
            # Fallback: 원본 이미지 반환
            return image, {'error': str(e), 'method': 'fallback', 'confidence': 0.0}
    
    def _grabcut_segmentation(self, image: np.ndarray) -> Tuple[np.ndarray, Dict[str, Any]]:
        """GrabCut 알고리즘을 이용한 객체 분리"""
        try:
            # Rect는 이미지 중앙 60% 영역
            h, w = image.shape[:2]
            rect = (int(w*0.2), int(h*0.2), int(w*0.6), int(h*0.6))
            
            # GrabCut 적용
            mask = np.zeros((h, w), np.uint8)
            bgd_model = np.zeros((1, 65), np.float64)
            fgd_model = np.zeros((1, 65), np.float64)
            
            cv2.grabCut(image, mask, rect, bgd_model, fgd_model, 5, cv2.GC_INIT_WITH_RECT)
            
            # 마스크 정제
            mask2 = np.where((mask == 2) | (mask == 0), 0, 1).astype('uint8')
            
            # 모폴로지 연산으로 노이즈 제거
            kernel = np.ones((5, 5), np.uint8)
            mask2 = cv2.morphologyEx(mask2, cv2.MORPH_CLOSE, kernel)
            mask2 = cv2.morphologyEx(mask2, cv2.MORPH_OPEN, kernel)
            
            # 마스크 적용
            segmented = image * mask2[:, :, np.newaxis]
            
            # 배경을 검은색으로
            segmented[mask2 == 0] = [0, 0, 0]
            
            confidence = float(np.sum(mask2 > 0) / (h * w))
            
            return segmented, {
                'method': 'grabcut',
                'confidence': round(confidence, 3),
                'object_area_ratio': round(confidence, 3)
            }
            
        except Exception as e:
            logger.error(f"GrabCut segmentation failed: {e}")
            return self._threshold_segmentation(image)
    
    def _threshold_segmentation(self, image: np.ndarray) -> Tuple[np.ndarray, Dict[str, Any]]:
        """임계값 기반 분리"""
        try:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # OTSU 임계값 적용
            _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # 모폴로지 연산
            kernel = np.ones((5, 5), np.uint8)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
            
            # 마스크 적용
            segmented = cv2.bitwise_and(image, image, mask=mask)
            
            confidence = float(np.sum(mask > 0) / (image.shape[0] * image.shape[1]))
            
            return segmented, {
                'method': 'threshold',
                'confidence': round(confidence, 3),
                'object_area_ratio': round(confidence, 3)
            }
            
        except Exception as e:
            logger.error(f"Threshold segmentation failed: {e}")
            return image, {'error': str(e), 'method': 'fallback', 'confidence': 0.0}
    
    def _kmeans_segmentation(self, image: np.ndarray) -> Tuple[np.ndarray, Dict[str, Any]]:
        """K-means 클러스터링을 이용한 분리"""
        try:
            # 이미지를 벡터로 변환
            data = image.reshape((-1, 3))
            data = np.float32(data)
            
            # K-means 적용 (2개 클러스터: 배경과 객체)
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
            _, labels, centers = cv2.kmeans(data, 2, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
            
            # 중심이 더 밝은 쪽을 객체로 간주
            centers = np.uint8(centers)
            object_label = np.argmax(np.sum(centers, axis=1))
            
            # 마스크 생성
            mask = (labels.flatten() == object_label).reshape(image.shape[:2]).astype(np.uint8) * 255
            
            # 모폴로지 연산
            kernel = np.ones((5, 5), np.uint8)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
            
            # 마스크 적용
            segmented = cv2.bitwise_and(image, image, mask=mask)
            
            confidence = float(np.sum(mask > 0) / (image.shape[0] * image.shape[1]))
            
            return segmented, {
                'method': 'kmeans',
                'confidence': round(confidence, 3),
                'object_area_ratio': round(confidence, 3)
            }
            
        except Exception as e:
            logger.error(f"K-means segmentation failed: {e}")
            return self._threshold_segmentation(image)
