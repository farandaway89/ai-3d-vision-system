"""
AI-Driven 3D Vision Capture Module
Basler Camera Integration with AI Preprocessing
"""

import cv2
import numpy as np
import torch
try:
    import mediapipe as mp
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False
    print("Warning: mediapipe not available, using simple segmentation")
from pypylon import pylon
from ai_models.simple_segmentation import SimpleSegmenter
try:
    from utils.image_optimizer import ImageOptimizer
    IMAGE_OPTIMIZER_AVAILABLE = True
except ImportError:
    ImageOptimizer = None
    IMAGE_OPTIMIZER_AVAILABLE = False
    logger.warning("ImageOptimizer not available, using simple compression")
import socket
import json
import pickle
import base64
import logging
from datetime import datetime
from pathlib import Path
import threading
import time
from typing import Optional, Tuple, Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BaslerCameraCapture:
    """Basler Camera Capture Class with AI Preprocessing"""
    
    def __init__(self, camera_serial: Optional[str] = None):
        """
        Initialize Basler camera capture
        
        Args:
            camera_serial: Specific camera serial number (optional)
        """
        self.camera = None
        self.camera_serial = camera_serial
        self.is_capturing = False
        self.capture_thread = None
        
        # AI Models
        self.mp_selfie_segmentation = None
        self.simple_segmenter = SimpleSegmenter()  # MediaPipe ??
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # Network settings
        self.server_host = 'localhost'
        self.server_port = 8888
        
        # Initialize components
        self._initialize_camera()
        self._initialize_ai_models()
    
    def _initialize_camera(self):
        """Initialize Basler camera"""
        try:
            # Create an instant camera object
            self.camera = pylon.InstantCamera(pylon.TlFactory.GetInstance().CreateFirstDevice())
            
            if self.camera_serial:
                # Find camera by serial number
                for i in pylon.TlFactory.GetInstance().EnumerateDevices():
                    if i.GetSerialNumber() == self.camera_serial:
                        self.camera = pylon.InstantCamera(pylon.TlFactory.GetInstance().CreateDevice(i))
                        break
            
            # Configure camera settings
            self.camera.Open()
            
            # Set camera parameters for optimal 3D scanning
            try:
                self.camera.Width.SetValue(1920)
                self.camera.Height.SetValue(1080)
            except:
                logger.warning("Could not set resolution, using default")
            
            try:
                self.camera.PixelFormat.SetValue('BGR8')
            except:
                logger.warning("Could not set pixel format to BGR8, using default")
            
            try:
                self.camera.AcquisitionMode.SetValue('Continuous')
            except:
                logger.warning("Could not set acquisition mode, using default")
            
            logger.info(f"Camera initialized: {self.camera.GetDeviceInfo().GetModelName()}")
            
        except Exception as e:
            logger.error(f"Failed to initialize camera: {e}")
            raise
    
    def _initialize_ai_models(self):
        """Initialize AI models for preprocessing"""
        try:
            if MEDIAPIPE_AVAILABLE:
                # Initialize MediaPipe Selfie Segmentation
                self.mp_selfie_segmentation = mp.solutions.selfie_segmentation
                self.selfie_segmentation = self.mp_selfie_segmentation.SelfieSegmentation(model_selection=1)
                logger.info("AI models initialized successfully")
            else:
                logger.warning("AI models not available (mediapipe not installed)")
                self.mp_selfie_segmentation = None
                self.selfie_segmentation = None
            
        except Exception as e:
            logger.error(f"Failed to initialize AI models: {e}")
            self.mp_selfie_segmentation = None
            self.selfie_segmentation = None
    
    def preprocess_image(self, image: np.ndarray) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        AI-based image preprocessing
        
        Args:
            image: Input image from camera
            
        Returns:
            Tuple of (processed_image, metadata)
        """
        try:
            # MediaPipe ?? ???? ??
            if MEDIAPIPE_AVAILABLE and self.selfie_segmentation is not None:
                # Convert BGR to RGB for MediaPipe
                rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                
                # Apply selfie segmentation for background removal
                results = self.selfie_segmentation.process(rgb_image)
                segmentation_mask = results.segmentation_mask
                
                # Create binary mask
                binary_mask = (segmentation_mask > 0.5).astype(np.uint8) * 255
                
                # Apply morphological operations to clean up the mask
                kernel = np.ones((5, 5), np.uint8)
                binary_mask = cv2.morphologyEx(binary_mask, cv2.MORPH_CLOSE, kernel)
                binary_mask = cv2.morphologyEx(binary_mask, cv2.MORPH_OPEN, kernel)
                
                # Apply mask to original image
                processed_image = cv2.bitwise_and(image, image, mask=binary_mask)
                
                # Create metadata
                metadata = {
                    'timestamp': datetime.now().isoformat(),
                    'image_shape': image.shape,
                    'mask_area': np.sum(binary_mask > 0),
                    'total_pixels': image.shape[0] * image.shape[1],
                    'segmentation_confidence': float(np.mean(segmentation_mask)),
                    'method': 'mediapipe'
                }
                
                return processed_image, metadata
            else:
                # MediaPipe ??? SimpleSegmenter ??
                processed_image, seg_metadata = self.simple_segmenter.segment_object(image, method='grabcut')
                
                # Create metadata
                metadata = {
                    'timestamp': datetime.now().isoformat(),
                    'image_shape': image.shape,
                    'mask_area': int(seg_metadata.get('object_area_ratio', 0) * image.shape[0] * image.shape[1]),
                    'total_pixels': image.shape[0] * image.shape[1],
                    'segmentation_confidence': seg_metadata.get('confidence', 0.0),
                    'method': seg_metadata.get('method', 'simple')
                }
                
                return processed_image, metadata
            
        except Exception as e:
            logger.error(f"Image preprocessing failed: {e}")
            return image, {'error': str(e), 'method': 'fallback', 'confidence': 0.0}
    
    def serialize_image_data(self, image: np.ndarray, metadata: Dict[str, Any], compress: bool = True) -> bytes:
        """
        Serialize image and metadata for network transmission
        
        Args:
            image: Processed image
            metadata: Image metadata
            
        Returns:
            Serialized data as bytes
        """
        try:
            # Optimize and compress image
            if compress and IMAGE_OPTIMIZER_AVAILABLE and ImageOptimizer:
                try:
                    image_bytes, compress_metadata = ImageOptimizer.compress_image(
                        image, 
                        quality=85, 
                        max_size_kb=100
                    )
                    metadata.update(compress_metadata)
                except Exception as e:
                    logger.warning(f"Image compression failed, using simple encoding: {e}")
                    _, buffer = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 95])
                    image_bytes = buffer.tobytes()
            else:
                # Simple JPEG encoding
                _, buffer = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 95])
                image_bytes = buffer.tobytes()
            
            # Create data package
            data_package = {
                'image_data': base64.b64encode(image_bytes).decode('utf-8'),
                'metadata': metadata,
                'timestamp': datetime.now().isoformat()
            }
            
            # Serialize package
            serialized_data = pickle.dumps(data_package)
            
            return serialized_data
            
        except Exception as e:
            logger.error(f"Data serialization failed: {e}")
            raise
    
    def send_to_server(self, data: bytes) -> bool:
        """
        Send serialized data to C++ server
        
        Args:
            data: Serialized image data
            
        Returns:
            Success status
        """
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.connect((self.server_host, self.server_port))
                
                # Send data length first
                data_length = len(data)
                sock.send(data_length.to_bytes(4, byteorder='big'))
                
                # Send actual data
                sock.send(data)
                
                # Receive acknowledgment
                response = sock.recv(1024)
                return response.decode('utf-8') == 'OK'
                
        except Exception as e:
            logger.error(f"Failed to send data to server: {e}")
            return False
    
    def capture_frame(self) -> Optional[np.ndarray]:
        """
        Capture a single frame from camera
        
        Returns:
            Captured image or None if failed
        """
        try:
            if not self.camera.IsGrabbing():
                self.camera.StartGrabbing(pylon.GrabStrategy_LatestImageOnly)
            
            # Grab image
            grab_result = self.camera.RetrieveResult(5000, pylon.TimeoutHandling_ThrowException)
            
            if grab_result.GrabSucceeded():
                # Convert to OpenCV format
                image = grab_result.Array
                return image
            else:
                logger.warning("Failed to grab image")
                return None
                
        except Exception as e:
            logger.error(f"Frame capture failed: {e}")
            return None
    
    def start_capture_loop(self):
        """Start continuous capture and processing loop"""
        self.is_capturing = True
        self.capture_thread = threading.Thread(target=self._capture_loop)
        self.capture_thread.start()
        logger.info("Capture loop started")
    
    def stop_capture_loop(self):
        """Stop continuous capture loop"""
        self.is_capturing = False
        if self.capture_thread:
            self.capture_thread.join()
        logger.info("Capture loop stopped")
    
    def _capture_loop(self):
        """Internal capture loop for continuous operation with performance monitoring"""
        frame_count = 0
        target_fps = 30.0
        frame_interval = 1.0 / target_fps
        
        # Get performance monitor if available
        perf_monitor = getattr(self, 'performance_monitor', None)
        network_client = getattr(self, 'network_client', None)
        
        while self.is_capturing:
            try:
                loop_start_time = time.time()
                
                # Performance monitoring: record frame start
                if perf_monitor:
                    perf_monitor.record_frame()
                
                # Capture frame with timing
                capture_start = time.time()
                image = self.capture_frame()
                if image is None:
                    time.sleep(0.01)
                    continue
                capture_time = time.time() - capture_start
                
                if perf_monitor:
                    perf_monitor.record_capture_time(capture_time)
                
                # Preprocess image with timing
                preprocess_start = time.time()
                processed_image, metadata = self.preprocess_image(image)
                preprocess_time = time.time() - preprocess_start
                
                if perf_monitor:
                    perf_monitor.record_preprocess_time(preprocess_time)
                
                # Serialize and send with timing
                transfer_start = time.time()
                
                # Use network client if available, otherwise fallback to send_to_server
                if network_client:
                    serialized_data = self.serialize_image_data(processed_image, metadata)
                    success = network_client.send_image_data(serialized_data, metadata)
                else:
                    serialized_data = self.serialize_image_data(processed_image, metadata)
                    success = self.send_to_server(serialized_data)
                
                transfer_time = time.time() - transfer_start
                
                if perf_monitor:
                    perf_monitor.record_transfer_time(transfer_time)
                    perf_monitor.record_end_to_end_latency(loop_start_time, time.time())
                
                if success:
                    frame_count += 1
                    if frame_count % 30 == 0:  # Log every 30 frames
                        if perf_monitor:
                            stats = perf_monitor.get_performance_stats()
                            logger.info(f"Frames: {frame_count} | FPS: {stats['current_fps']:.1f} | Latency: {stats['average_latency_ms']:.1f}ms")
                        else:
                            logger.info(f"Processed and sent {frame_count} frames")
                else:
                    logger.warning("Failed to send frame to server")
                
                # Control frame rate (target 30 FPS) - adjust sleep based on processing time
                elapsed = time.time() - loop_start_time
                sleep_time = max(0, frame_interval - elapsed)
                if sleep_time > 0:
                    time.sleep(sleep_time)
                
            except Exception as e:
                logger.error(f"Error in capture loop: {e}")
                time.sleep(0.1)
    
    def __del__(self):
        """Cleanup resources"""
        if self.camera and self.camera.IsOpen():
            self.camera.Close()


def main():
    """Main function for testing the capture module"""
    try:
        # Initialize camera capture
        capture = BaslerCameraCapture()
        
        print("AI-Driven 3D Vision Capture Module")
        print("Press 'q' to quit, 's' to start capture, 't' to stop capture")
        
        while True:
            command = input().strip().lower()
            
            if command == 'q':
                break
            elif command == 's':
                capture.start_capture_loop()
            elif command == 't':
                capture.stop_capture_loop()
            elif command == 'test':
                # Test single frame capture
                image = capture.capture_frame()
                if image is not None:
                    processed_image, metadata = capture.preprocess_image(image)
                    print(f"Test frame captured and processed. Metadata: {metadata}")
                else:
                    print("Failed to capture test frame")
        
        # Cleanup
        capture.stop_capture_loop()
        
    except KeyboardInterrupt:
        print("\nShutting down...")
    except Exception as e:
        logger.error(f"Main execution failed: {e}")


if __name__ == "__main__":
    main()