"""
Main execution script for Python Capture Module
AI-Driven 3D Vision Capture and Preprocessing
"""

import sys
import os
import argparse
import logging
import json
import time
from pathlib import Path

# Add current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from camera_capture import BaslerCameraCapture
from ai_models.advanced_preprocessing import AdvancedImagePreprocessor
from utils.network_communication import TCPClient, NetworkProtocol
from performance_monitor import PerformanceMonitor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('capture_module.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class CaptureModuleManager:
    """Main manager class for the capture module"""
    
    def __init__(self, config: dict):
        self.config = config
        self.camera_capture = None
        self.image_preprocessor = None
        self.network_client = None
        self.running = False
        
        # Initialize performance monitor
        target_fps = config.get('capture_fps', 30.0)
        self.performance_monitor = PerformanceMonitor(
            target_fps=target_fps,
            max_latency_ms=1000.0 / target_fps  # 예: 30FPS = 33.33ms
        )
        
        # Initialize components
        self._initialize_components()
    
    def _initialize_components(self):
        """Initialize all components"""
        try:
            # Initialize camera capture
            camera_serial = self.config.get('camera_serial')
            self.camera_capture = BaslerCameraCapture(camera_serial)
            
            # Initialize AI preprocessor
            model_path = self.config.get('model_path')
            self.image_preprocessor = AdvancedImagePreprocessor(model_path)
            
            # Initialize network client
            server_host = self.config.get('server_host', 'localhost')
            server_port = self.config.get('server_port', 8888)
            self.network_client = TCPClient(server_host, server_port)
            
            logger.info("All components initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize components: {e}")
            raise
    
    def start_capture_session(self, session_id: str) -> bool:
        """
        Start a new capture session with performance monitoring
        
        Args:
            session_id: Unique session identifier
            
        Returns:
            Success status
        """
        try:
            # Connect to server
            if not self.network_client.connect():
                logger.error("Failed to connect to server")
                return False
            
            # Initialize performance monitoring for session
            self.performance_monitor.__init__(
                target_fps=self.config.get('capture_fps', 30.0),
                max_latency_ms=1000.0 / self.config.get('capture_fps', 30.0)
            )
            
            # Start camera capture with enhanced loop
            self.camera_capture.session_id = session_id
            self.camera_capture.performance_monitor = self.performance_monitor  # Pass monitor reference
            self.camera_capture.network_client = self.network_client  # Pass network client
            self.camera_capture.start_capture_loop()
            self.running = True
            
            logger.info(f"Capture session started: {session_id}")
            logger.info(f"Target FPS: {self.config.get('capture_fps', 30.0)}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start capture session: {e}")
            return False
    
    def stop_capture_session(self):
        """Stop the current capture session"""
        try:
            self.running = False
            self.camera_capture.stop_capture_loop()
            self.network_client.disconnect()
            
            logger.info("Capture session stopped")
            
        except Exception as e:
            logger.error(f"Error stopping capture session: {e}")
    
    def process_single_frame(self) -> bool:
        """
        Process a single frame for testing with performance monitoring
        
        Returns:
            Success status
        """
        try:
            # Start performance monitoring
            frame_start_time = time.time()
            self.performance_monitor.record_frame()
            
            # Capture frame with timing
            capture_start = time.time()
            image = self.camera_capture.capture_frame()
            if image is None:
                logger.warning("Failed to capture frame")
                return False
            capture_time = time.time() - capture_start
            self.performance_monitor.record_capture_time(capture_time)
            
            # Preprocess image with timing
            preprocess_start = time.time()
            processed_data = self.image_preprocessor.prepare_for_3d_reconstruction(image)
            preprocess_time = time.time() - preprocess_start
            self.performance_monitor.record_preprocess_time(preprocess_time)
            
            # Serialize and send data with timing
            transfer_start = time.time()
            serialized_data = self.camera_capture.serialize_image_data(
                processed_data['segmented_image'],
                processed_data
            )
            
            # Send to server
            success = self.network_client.send_image_data(
                serialized_data,
                processed_data
            )
            transfer_time = time.time() - transfer_start
            self.performance_monitor.record_transfer_time(transfer_time)
            
            # Record end-to-end latency
            frame_end_time = time.time()
            self.performance_monitor.record_end_to_end_latency(frame_start_time, frame_end_time)
            
            # 성능 리포트 출력 (성공/실패 관계없이)
            try:
                stats = self.performance_monitor.get_performance_stats()
                logger.info(f"Frame processed: FPS={stats['current_fps']:.1f}, "
                          f"Latency={stats['average_latency_ms']:.1f}ms")
                
                if not success:
                    logger.warning("Failed to send frame to server (but processing completed)")
            except Exception as e:
                logger.error(f"Failed to get performance stats: {e}")
            
            return success
            
        except Exception as e:
            logger.error(f"Single frame processing failed: {e}")
            return False


def load_config(config_path: str) -> dict:
    """
    Load configuration from file
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        Configuration dictionary
    """
    import json
    
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        return config
    except Exception as e:
        logger.warning(f"Failed to load config file {config_path}: {e}")
        return {}


def create_default_config():
    """Create default configuration"""
    config = {
        "camera_serial": None,
        "model_path": None,
        "server_host": "localhost",
        "server_port": 8888,
        "capture_fps": 30,
        "image_quality": 95,
        "preprocessing_enabled": True,
        "ai_segmentation_enabled": True
    }
    
    config_path = Path(__file__).parent / "config.json"
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=4)
    
    logger.info(f"Default configuration created: {config_path}")
    return config


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='AI-Driven 3D Vision Capture Module')
    parser.add_argument('--config', type=str, help='Configuration file path')
    parser.add_argument('--session-id', type=str, default='default_session', help='Session ID')
    parser.add_argument('--single-frame', action='store_true', help='Process single frame only')
    parser.add_argument('--test-mode', action='store_true', help='Run in test mode')
    
    args = parser.parse_args()
    
    try:
        # Load configuration
        if args.config and Path(args.config).exists():
            config = load_config(args.config)
        else:
            config = create_default_config()
        
        # Initialize capture module manager
        manager = CaptureModuleManager(config)
        
        if args.test_mode:
            # Test mode - check components
            logger.info("Running in test mode")
            
            # Test camera
            test_image = manager.camera_capture.capture_frame()
            if test_image is not None:
                logger.info("[OK] Camera test passed")
            else:
                logger.error("[FAIL] Camera test failed")
            
            # Test AI preprocessing
            if test_image is not None:
                processed_data = manager.image_preprocessor.prepare_for_3d_reconstruction(test_image)
                if 'error' not in processed_data:
                    logger.info("[OK] AI preprocessing test passed")
                else:
                    logger.error("[FAIL] AI preprocessing test failed")
            
            # Test network connection
            if manager.network_client.connect():
                logger.info("[OK] Network connection test passed")
                manager.network_client.disconnect()
            else:
                logger.error("[FAIL] Network connection test failed")
            
            # Print performance report
            manager.performance_monitor.print_performance_report()
            
            logger.info("Test mode completed")
            
        elif args.single_frame:
            # Single frame mode
            logger.info("Processing single frame")
            success = manager.process_single_frame()
            # Print performance report regardless of success/failure
            logger.info("\n" + "="*60)
            logger.info("Performance Report")
            logger.info("="*60)
            manager.performance_monitor.print_performance_report()
            
            if success:
                logger.info("Single frame processing completed successfully")
            else:
                logger.warning("Single frame processing completed with warnings (network connection issue)")
        
        else:
            # Continuous capture mode
            logger.info(f"Starting continuous capture session: {args.session_id}")
            
            if manager.start_capture_session(args.session_id):
                try:
                    logger.info("Capture session running. Press Ctrl+C to stop.")
                    
                    # Print performance report periodically
                    last_report_time = time.time()
                    report_interval = 10.0  # Print report every 10 seconds
                    
                    while manager.running:
                        time.sleep(1)
                        
                        # Print performance report periodically
                        current_time = time.time()
                        if current_time - last_report_time >= report_interval:
                            manager.performance_monitor.print_performance_report()
                            last_report_time = current_time
                            
                except KeyboardInterrupt:
                    logger.info("Interrupted by user")
                finally:
                    manager.stop_capture_session()
                    # Print final performance report
                    logger.info("\nFinal Performance Report:")
                    manager.performance_monitor.print_performance_report()
            else:
                logger.error("Failed to start capture session")
    
    except Exception as e:
        logger.error(f"Main execution failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()