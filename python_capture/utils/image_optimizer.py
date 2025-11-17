"""
Image Optimization Utilities
이미지 압축 및 최적화를 위한 유틸리티
"""

import cv2
import numpy as np
from typing import Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class ImageOptimizer:
    """이미지 최적화 클래스 - 네트워크 전송을 위한 압축"""
    
    @staticmethod
    def compress_image(image: np.ndarray, quality: int = 85, max_size_kb: int = 100) -> Tuple[bytes, dict]:
        """
        이미지를 JPEG로 압축하여 네트워크 전송 최적화
        
        Args:
            image: 입력 이미지 (numpy array)
            quality: JPEG 품질 (1-100, 기본값: 85)
            max_size_kb: 최대 크기 목표 (KB, 기본값: 100KB)
            
        Returns:
            (압축된 이미지 바이트, 메타데이터)
        """
        try:
            # 이미지 채널 확인 및 변환
            if len(image.shape) == 2:
                # Grayscale -> BGR
                image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
            elif image.shape[2] == 4:
                # RGBA -> BGR
                image = cv2.cvtColor(image, cv2.COLOR_RGBA2BGR)
            
            # 초기 압축
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
            result, encoded_img = cv2.imencode('.jpg', image, encode_param)
            
            if not result:
                raise ValueError("Failed to encode image")
            
            current_size_kb = len(encoded_img.tobytes()) / 1024
            
            # 목표 크기보다 크면 품질을 낮춰서 재압축
            if current_size_kb > max_size_kb:
                quality_step = 10
                min_quality = 30
                current_quality = quality
                
                while current_size_kb > max_size_kb and current_quality >= min_quality:
                    current_quality -= quality_step
                    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), current_quality]
                    result, encoded_img = cv2.imencode('.jpg', image, encode_param)
                    
                    if result:
                        current_size_kb = len(encoded_img.tobytes()) / 1024
                    else:
                        break
                
                logger.info(f"Image compressed: {current_size_kb:.1f}KB (quality: {current_quality})")
            else:
                logger.debug(f"Image size: {current_size_kb:.1f}KB (quality: {quality})")
            
            metadata = {
                'original_shape': image.shape,
                'compressed_size_kb': round(current_size_kb, 2),
                'quality_used': current_quality if current_size_kb > max_size_kb else quality,
                'compression_ratio': round(len(encoded_img.tobytes()) / (image.shape[0] * image.shape[1] * image.shape[2]), 4)
            }
            
            return encoded_img.tobytes(), metadata
            
        except Exception as e:
            logger.error(f"Image compression failed: {e}")
            raise
    
    @staticmethod
    def resize_if_needed(image: np.ndarray, max_width: int = 1920, max_height: int = 1080) -> np.ndarray:
        """
        필요시 이미지 리사이즈 (너무 큰 이미지 처리)
        
        Args:
            image: 입력 이미지
            max_width: 최대 너비
            max_height: 최대 높이
            
        Returns:
            리사이즈된 이미지
        """
        height, width = image.shape[:2]
        
        if width > max_width or height > max_height:
            # 비율 유지하면서 리사이즈
            scale = min(max_width / width, max_height / height)
            new_width = int(width * scale)
            new_height = int(height * scale)
            
            resized = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_AREA)
            logger.info(f"Image resized: {width}x{height} -> {new_width}x{new_height}")
            return resized
        
        return image
