"""
Network Communication Utilities
TCP/IP communication protocols and data serialization
"""

import socket
import json
import pickle
import base64
import struct
import threading
import time
import logging
from typing import Any, Dict, Optional, Callable
from datetime import datetime
from .chunked_transfer import ChunkedSender

logger = logging.getLogger(__name__)


class NetworkProtocol:
    """Network communication protocol definitions"""
    
    # Message types
    MSG_TYPE_IMAGE_DATA = 0x01
    MSG_TYPE_3D_REQUEST = 0x02
    MSG_TYPE_3D_RESPONSE = 0x03
    MSG_TYPE_STATUS_UPDATE = 0x04
    MSG_TYPE_ERROR = 0x05
    MSG_TYPE_HEARTBEAT = 0x06
    
    # Response codes
    RESPONSE_OK = "OK"
    RESPONSE_ERROR = "ERROR"
    RESPONSE_PROCESSING = "PROCESSING"
    
    @staticmethod
    def create_message(msg_type: int, data: Any, metadata: Optional[Dict] = None) -> bytes:
        """
        Create a network message with header and data
        
        Args:
            msg_type: Message type identifier
            data: Message payload
            metadata: Optional metadata
            
        Returns:
            Serialized message bytes
        """
        try:
            # Create message structure
            message = {
                'type': msg_type,
                'timestamp': datetime.now().isoformat(),
                'data': data,
                'metadata': metadata or {}
            }
            
            # Serialize message
            serialized_data = pickle.dumps(message)
            
            # Create header (4 bytes for length + 1 byte for type)
            header = struct.pack('>IB', len(serialized_data), msg_type)
            
            # Combine header and data
            full_message = header + serialized_data
            
            return full_message
            
        except Exception as e:
            logger.error(f"Failed to create message: {e}")
            raise
    
    @staticmethod
    def parse_message(data: bytes) -> Dict[str, Any]:
        """
        Parse incoming network message
        
        Args:
            data: Raw message bytes
            
        Returns:
            Parsed message dictionary
        """
        try:
            # Extract header
            if len(data) < 5:
                raise ValueError("Message too short")
            
            length, msg_type = struct.unpack('>IB', data[:5])
            
            # Extract payload
            payload = data[5:5+length]
            
            # Deserialize message
            message = pickle.loads(payload)
            
            return {
                'type': msg_type,
                'length': length,
                'message': message
            }
            
        except Exception as e:
            logger.error(f"Failed to parse message: {e}")
            raise


class TCPClient:
    """TCP Client for communication with C++ server"""
    
    def __init__(self, host: str = 'localhost', port: int = 8888):
        self.host = host
        self.port = port
        self.socket = None
        self.connected = False
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 5
        self.chunked_sender = ChunkedSender(chunk_size=65536)  # 64KB ??
    
    def connect(self) -> bool:
        """
        Connect to the server
        
        Returns:
            Connection success status
        """
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(10)  # 10 second timeout
            self.socket.connect((self.host, self.port))
            self.connected = True
            self.reconnect_attempts = 0
            logger.info(f"Connected to server at {self.host}:{self.port}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to server: {e}")
            self.connected = False
            return False
    
    def disconnect(self):
        """Disconnect from server"""
        try:
            if self.socket:
                self.socket.close()
            self.connected = False
            logger.info("Disconnected from server")
        except Exception as e:
            logger.error(f"Error during disconnect: {e}")
    
    def send_message(self, msg_type: int, data: Any, metadata: Optional[Dict] = None) -> bool:
        """
        Send a message to the server (with chunked transfer for large data)
        
        Args:
            msg_type: Message type
            data: Message data
            metadata: Optional metadata
            
        Returns:
            Send success status
        """
        try:
            if not self.connected:
                if not self._attempt_reconnect():
                    return False
            
            # Create message
            message = NetworkProtocol.create_message(msg_type, data, metadata)
            
            # Use chunked transfer for large messages (>64KB)
            if len(message) > 65536:
                success = self.chunked_sender.send_data(self.socket, message)
                if success:
                    return True
                else:
                    # Fallback to regular send
                    logger.warning("Chunked transfer failed, trying regular send")
            
            # Regular send for small messages
            self.socket.sendall(message)
            
            # Wait for acknowledgment
            self.socket.settimeout(10.0)
            response = self.socket.recv(1024)
            response_str = response.decode('utf-8', errors='ignore')
            
            if NetworkProtocol.RESPONSE_OK in response_str or 'OK' in response_str:
                return True
            else:
                logger.warning(f"Server response: {response_str[:100]}")
                return False
                
        except socket.timeout:
            logger.error("Send message timeout")
            self.connected = False
            return False
        except Exception as e:
            logger.error(f"Failed to send message: {e}")
            self.connected = False
            return False
    
    def send_image_data(self, image_data: bytes, metadata: Dict[str, Any]) -> bool:
        """
        Send image data to server
        
        Args:
            image_data: Serialized image data
            metadata: Image metadata
            
        Returns:
            Send success status
        """
        try:
            # Encode image data as base64 for transmission
            encoded_data = base64.b64encode(image_data).decode('utf-8')
            
            return self.send_message(
                NetworkProtocol.MSG_TYPE_IMAGE_DATA,
                encoded_data,
                metadata
            )
            
        except Exception as e:
            logger.error(f"Failed to send image data: {e}")
            return False
    
    def request_3d_reconstruction(self, session_id: str, parameters: Dict[str, Any]) -> bool:
        """
        Request 3D reconstruction from server
        
        Args:
            session_id: Session identifier
            parameters: Reconstruction parameters
            
        Returns:
            Request success status
        """
        try:
            request_data = {
                'session_id': session_id,
                'parameters': parameters,
                'timestamp': datetime.now().isoformat()
            }
            
            return self.send_message(
                NetworkProtocol.MSG_TYPE_3D_REQUEST,
                request_data
            )
            
        except Exception as e:
            logger.error(f"Failed to request 3D reconstruction: {e}")
            return False
    
    def _attempt_reconnect(self) -> bool:
        """
        Attempt to reconnect to server
        
        Returns:
            Reconnection success status
        """
        if self.reconnect_attempts >= self.max_reconnect_attempts:
            logger.error("Max reconnection attempts reached")
            return False
        
        self.reconnect_attempts += 1
        logger.info(f"Attempting reconnection {self.reconnect_attempts}/{self.max_reconnect_attempts}")
        
        time.sleep(1)  # Wait before retry
        return self.connect()


class TCPServer:
    """TCP Server for handling multiple clients"""
    
    def __init__(self, host: str = 'localhost', port: int = 8888):
        self.host = host
        self.port = port
        self.server_socket = None
        self.clients = {}
        self.running = False
        self.message_handlers = {}
    
    def register_handler(self, msg_type: int, handler: Callable):
        """
        Register message handler for specific message type
        
        Args:
            msg_type: Message type
            handler: Handler function
        """
        self.message_handlers[msg_type] = handler
    
    def start(self):
        """Start the TCP server"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            self.running = True
            
            logger.info(f"TCP Server started on {self.host}:{self.port}")
            
            # Start accepting connections
            while self.running:
                try:
                    client_socket, address = self.server_socket.accept()
                    client_thread = threading.Thread(
                        target=self._handle_client,
                        args=(client_socket, address)
                    )
                    client_thread.daemon = True
                    client_thread.start()
                    
                except Exception as e:
                    if self.running:
                        logger.error(f"Error accepting connection: {e}")
                        
        except Exception as e:
            logger.error(f"Failed to start server: {e}")
            raise
    
    def stop(self):
        """Stop the TCP server"""
        self.running = False
        if self.server_socket:
            self.server_socket.close()
        logger.info("TCP Server stopped")
    
    def _handle_client(self, client_socket: socket.socket, address: tuple):
        """
        Handle individual client connection
        
        Args:
            client_socket: Client socket
            address: Client address
        """
        client_id = f"{address[0]}:{address[1]}"
        logger.info(f"Client connected: {client_id}")
        
        try:
            while self.running:
                # Receive message length
                length_data = client_socket.recv(4)
                if not length_data:
                    break
                
                length = struct.unpack('>I', length_data)[0]
                
                # Receive message type
                type_data = client_socket.recv(1)
                if not type_data:
                    break
                
                msg_type = struct.unpack('B', type_data)[0]
                
                # Receive message data
                message_data = b''
                while len(message_data) < length:
                    chunk = client_socket.recv(min(length - len(message_data), 4096))
                    if not chunk:
                        break
                    message_data += chunk
                
                if len(message_data) == length:
                    # Parse and handle message
                    parsed_message = pickle.loads(message_data)
                    
                    # Call appropriate handler
                    if msg_type in self.message_handlers:
                        response = self.message_handlers[msg_type](parsed_message)
                    else:
                        response = NetworkProtocol.RESPONSE_ERROR
                    
                    # Send response
                    client_socket.send(response.encode('utf-8'))
                
        except Exception as e:
            logger.error(f"Error handling client {client_id}: {e}")
        finally:
            client_socket.close()
            if client_id in self.clients:
                del self.clients[client_id]
            logger.info(f"Client disconnected: {client_id}")


class DataCompressor:
    """Data compression utilities for efficient transmission"""
    
    @staticmethod
    def compress_image(image: bytes, quality: int = 95) -> bytes:
        """
        Compress image data using JPEG compression
        
        Args:
            image: Raw image bytes
            quality: JPEG quality (1-100)
            
        Returns:
            Compressed image bytes
        """
        try:
            import cv2
            import numpy as np
            
            # Decode image
            nparr = np.frombuffer(image, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            # Compress image
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
            _, compressed = cv2.imencode('.jpg', img, encode_param)
            
            return compressed.tobytes()
            
        except Exception as e:
            logger.error(f"Image compression failed: {e}")
            return image
    
    @staticmethod
    def create_metadata_package(image_shape: tuple, processing_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create metadata package for image data
        
        Args:
            image_shape: Image dimensions
            processing_info: Processing information
            
        Returns:
            Metadata package
        """
        return {
            'image_shape': image_shape,
            'timestamp': datetime.now().isoformat(),
            'processing_info': processing_info,
            'version': '1.0',
            'format': 'JPEG'
        }


def test_network_communication():
    """Test network communication functionality"""
    print("Testing network communication...")
    
    # Test message creation and parsing
    test_data = {'test': 'data', 'number': 42}
    message = NetworkProtocol.create_message(NetworkProtocol.MSG_TYPE_IMAGE_DATA, test_data)
    parsed = NetworkProtocol.parse_message(message)
    
    print(f"Original data: {test_data}")
    print(f"Parsed data: {parsed['message']['data']}")
    print("Network communication test completed successfully!")


if __name__ == "__main__":
    test_network_communication()