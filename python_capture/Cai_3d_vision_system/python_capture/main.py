"""
Main execution script for Python Capture Module
AI-Driven 3D Vision Capture and Preprocessing
"""

import sys
import os
import argparse
import logging
import json
from pathlib import Path

# Add current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from camera_capture import BaslerCameraCapture
from ai_models.advanced_preprocessing import AdvancedImagePreprocessor
from utils.network_communication import TCPClient, NetworkProtocol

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
        Start a new capture session
        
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
            
            # Start camera capture
            self.camera_capture.start_capture_loop()
            self.running = True
            
            logger.info(f"Capture session started: {session_id}")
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
        Process a single frame for testing
        
        Returns:
            Success status
        """
        try:
            # Capture frame
            image = self.camera_capture.capture_frame()
            if image is None:
                logger.warning("Failed to capture frame")
                return False
            
            # Preprocess image
            processed_data = self.image_preprocessor.prepare_for_3d_reconstruction(image)
            
            # Serialize and send data
            serialized_data = self.camera_capture.serialize_image_data(
                processed_data['segmented_image'],
                processed_data
            )
            
            # Send to server
            success = self.network_client.send_image_data(
                serialized_data,
                processed_data
            )
            
            if success:
                logger.info("Single frame processed and sent successfully")
            else:
                logger.warning("Failed to send frame to server")
            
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
                logger.info("✓ Camera test passed")
            else:
                logger.error("✗ Camera test failed")
            
            # Test AI preprocessing
            if test_image is not None:
                processed_data = manager.image_preprocessor.prepare_for_3d_reconstruction(test_image)
                if 'error' not in processed_data:
                    logger.info("✓ AI preprocessing test passed")
                else:
                    logger.error("✗ AI preprocessing test failed")
            
            # Test network connection
            if manager.network_client.connect():
                logger.info("✓ Network connection test passed")
                manager.network_client.disconnect()
            else:
                logger.error("✗ Network connection test failed")
            
            logger.info("Test mode completed")
            
        elif args.single_frame:
            # Single frame mode
            logger.info("Processing single frame")
            success = manager.process_single_frame()
            if success:
                logger.info("Single frame processing completed successfully")
            else:
                logger.error("Single frame processing failed")
        
        else:
            # Continuous capture mode
            logger.info(f"Starting continuous capture session: {args.session_id}")
            
            if manager.start_capture_session(args.session_id):
                try:
                    logger.info("Capture session running. Press Ctrl+C to stop.")
                    while manager.running:
                        import time
                        time.sleep(1)
                except KeyboardInterrupt:
                    logger.info("Interrupted by user")
                finally:
                    manager.stop_capture_session()
            else:
                logger.error("Failed to start capture session")
    
    except Exception as e:
        logger.error(f"Main execution failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()