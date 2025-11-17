"""
AI Models for 3D Vision Processing
Advanced segmentation and preprocessing models
"""

import cv2
import numpy as np
import torch
import torch.nn as nn
import torchvision.transforms as transforms
from typing import Tuple, Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


class ObjectSegmentationModel(nn.Module):
    """Custom object segmentation model for 3D scanning"""
    
    def __init__(self, input_channels: int = 3, num_classes: int = 2):
        super(ObjectSegmentationModel, self).__init__()
        
        # Encoder
        self.encoder = nn.Sequential(
            nn.Conv2d(input_channels, 64, 3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(64, 64, 3, padding=1),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
            
            nn.Conv2d(64, 128, 3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(128, 128, 3, padding=1),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
            
            nn.Conv2d(128, 256, 3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(256, 256, 3, padding=1),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
        )
        
        # Decoder
        self.decoder = nn.Sequential(
            nn.ConvTranspose2d(256, 128, 2, stride=2),
            nn.ReLU(inplace=True),
            nn.Conv2d(128, 128, 3, padding=1),
            nn.ReLU(inplace=True),
            
            nn.ConvTranspose2d(128, 64, 2, stride=2),
            nn.ReLU(inplace=True),
            nn.Conv2d(64, 64, 3, padding=1),
            nn.ReLU(inplace=True),
            
            nn.ConvTranspose2d(64, 32, 2, stride=2),
            nn.ReLU(inplace=True),
            nn.Conv2d(32, num_classes, 1),
            nn.Sigmoid()
        )
    
    def forward(self, x):
        encoded = self.encoder(x)
        decoded = self.decoder(encoded)
        return decoded


class AdvancedImagePreprocessor:
    """Advanced image preprocessing for 3D scanning"""
    
    def __init__(self, model_path: Optional[str] = None):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = None
        self.transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize((512, 512)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])
        
        if model_path:
            self.load_model(model_path)
    
    def load_model(self, model_path: str):
        """Load pre-trained segmentation model"""
        try:
            self.model = ObjectSegmentationModel()
            self.model.load_state_dict(torch.load(model_path, map_location=self.device))
            self.model.to(self.device)
            self.model.eval()
            logger.info(f"Model loaded from {model_path}")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
    
    def enhance_image_quality(self, image: np.ndarray) -> np.ndarray:
        """
        Enhance image quality for better 3D reconstruction
        
        Args:
            image: Input image
            
        Returns:
            Enhanced image
        """
        try:
            # Check if image is grayscale (1 channel) or color (3 channels)
            if len(image.shape) == 2 or image.shape[2] == 1:
                # Grayscale image - convert to BGR first
                image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
            elif image.shape[2] == 4:
                # RGBA image - convert to BGR
                image = cv2.cvtColor(image, cv2.COLOR_RGBA2BGR)
            
            # Convert to LAB color space for better enhancement
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            
            # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            l = clahe.apply(l)
            
            # Merge channels and convert back to BGR
            enhanced_lab = cv2.merge([l, a, b])
            enhanced_image = cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)
            
            # Apply bilateral filter for noise reduction while preserving edges
            enhanced_image = cv2.bilateralFilter(enhanced_image, 9, 75, 75)
            
            return enhanced_image
            
        except Exception as e:
            logger.error(f"Image enhancement failed: {e}")
            return image
    
    def detect_features(self, image: np.ndarray) -> Dict[str, Any]:
        """
        Detect key features for 3D reconstruction
        
        Args:
            image: Input image
            
        Returns:
            Dictionary containing detected features
        """
        try:
            # Check image channels and convert to grayscale
            if len(image.shape) == 2:
                gray = image
            elif image.shape[2] == 1:
                gray = image[:, :, 0]
            else:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Detect corners using Harris corner detection
            corners = cv2.cornerHarris(gray, 2, 3, 0.04)
            corner_coords = np.where(corners > 0.01 * corners.max())
            
            # Detect edges using Canny
            edges = cv2.Canny(gray, 50, 150)
            
            # Detect contours
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Calculate feature statistics
            feature_stats = {
                'corner_count': len(corner_coords[0]),
                'edge_density': np.sum(edges > 0) / (image.shape[0] * image.shape[1]),
                'contour_count': len(contours),
                'largest_contour_area': max([cv2.contourArea(c) for c in contours]) if contours else 0,
                'image_sharpness': cv2.Laplacian(gray, cv2.CV_64F).var()
            }
            
            return feature_stats
            
        except Exception as e:
            logger.error(f"Feature detection failed: {e}")
            return {}
    
    def segment_object_advanced(self, image: np.ndarray) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Advanced object segmentation using custom model
        
        Args:
            image: Input image
            
        Returns:
            Tuple of (segmented_image, metadata)
        """
        try:
            if self.model is None:
                # Fallback to simple thresholding
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
                _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                segmented_image = cv2.bitwise_and(image, image, mask=mask)
                
                metadata = {
                    'method': 'threshold_fallback',
                    'confidence': 0.5
                }
                
                return segmented_image, metadata
            
            # Preprocess image for model
            input_tensor = self.transform(image).unsqueeze(0).to(self.device)
            
            # Run inference
            with torch.no_grad():
                output = self.model(input_tensor)
                mask = output.squeeze().cpu().numpy()
            
            # Convert mask to binary
            binary_mask = (mask > 0.5).astype(np.uint8) * 255
            
            # Resize mask to original image size
            binary_mask = cv2.resize(binary_mask, (image.shape[1], image.shape[0]))
            
            # Apply mask to image
            segmented_image = cv2.bitwise_and(image, image, mask=binary_mask)
            
            # Calculate confidence metrics
            confidence = float(np.mean(mask))
            object_area = np.sum(binary_mask > 0)
            total_area = image.shape[0] * image.shape[1]
            
            metadata = {
                'method': 'neural_network',
                'confidence': confidence,
                'object_area_ratio': object_area / total_area,
                'mask_quality': self._assess_mask_quality(binary_mask)
            }
            
            return segmented_image, metadata
            
        except Exception as e:
            logger.error(f"Advanced segmentation failed: {e}")
            return image, {'error': str(e)}
    
    def _assess_mask_quality(self, mask: np.ndarray) -> Dict[str, float]:
        """
        Assess the quality of segmentation mask
        
        Args:
            mask: Binary segmentation mask
            
        Returns:
            Quality metrics
        """
        try:
            # Calculate mask connectivity
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Calculate smoothness (perimeter to area ratio)
            if contours:
                largest_contour = max(contours, key=cv2.contourArea)
                area = cv2.contourArea(largest_contour)
                perimeter = cv2.arcLength(largest_contour, True)
                smoothness = perimeter / (2 * np.sqrt(np.pi * area)) if area > 0 else 0
            else:
                smoothness = 0
            
            # Calculate mask completeness (no holes)
            filled_mask = cv2.fillPoly(np.zeros_like(mask), contours, 255)
            completeness = np.sum(filled_mask == mask) / np.sum(mask > 0) if np.sum(mask > 0) > 0 else 0
            
            return {
                'smoothness': smoothness,
                'completeness': completeness,
                'contour_count': len(contours)
            }
            
        except Exception as e:
            logger.error(f"Mask quality assessment failed: {e}")
            return {'smoothness': 0, 'completeness': 0, 'contour_count': 0}
    
    def prepare_for_3d_reconstruction(self, image: np.ndarray) -> Dict[str, Any]:
        """
        Prepare image data for 3D reconstruction pipeline
        
        Args:
            image: Input image
            
        Returns:
            Dictionary containing prepared data and metadata
        """
        try:
            # Enhance image quality
            enhanced_image = self.enhance_image_quality(image)
            
            # Detect features
            features = self.detect_features(enhanced_image)
            
            # Advanced segmentation
            segmented_image, segmentation_metadata = self.segment_object_advanced(enhanced_image)
            
            # Create comprehensive metadata
            reconstruction_data = {
                'original_image': image,
                'enhanced_image': enhanced_image,
                'segmented_image': segmented_image,
                'features': features,
                'segmentation_metadata': segmentation_metadata,
                'timestamp': np.datetime64('now').astype(str),
                'image_dimensions': image.shape,
                'processing_pipeline': 'advanced_3d_preparation'
            }
            
            return reconstruction_data
            
        except Exception as e:
            logger.error(f"3D reconstruction preparation failed: {e}")
            return {'error': str(e)}


def create_sample_model():
    """Create and save a sample segmentation model"""
    model = ObjectSegmentationModel()
    torch.save(model.state_dict(), 'sample_segmentation_model.pth')
    logger.info("Sample model created and saved")


if __name__ == "__main__":
    # Test the preprocessing pipeline
    preprocessor = AdvancedImagePreprocessor()
    
    # Create sample model
    create_sample_model()
    
    print("AI preprocessing models initialized successfully")