#!/usr/bin/env python3
"""
Simple test server to simulate C++ server functionality
Fixed version with proper indentation and error handling
"""

import socket
import json
import threading
import time
import struct
import pickle
from datetime import datetime

class SimpleTestServer:
    def __init__(self, host='localhost', port=8888):
        self.host = host
        self.port = port
        self.socket = None
        self.running = False
        self.clients = []
        
    def start(self):
        """Start the test server"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket.bind((self.host, self.port))
            self.socket.listen(5)
            self.running = True
            
            print(f"=== AI 3D Vision Test Server Started ===")
            print(f"Listening on {self.host}:{self.port}")
            print(f"Waiting for connections...")
            
            while self.running:
                try:
                    client_socket, client_address = self.socket.accept()
                    print(f"Client connected: {client_address}")
                    
                    # Handle client in a separate thread
                    client_thread = threading.Thread(
                        target=self.handle_client,
                        args=(client_socket, client_address)
                    )
                    client_thread.daemon = True
                    client_thread.start()
                    
                except socket.error as e:
                    if self.running:
                        print(f"Socket error: {e}")
                    break
                    
        except Exception as e:
            print(f"Server error: {e}")
        finally:
            self.stop()
    
    def handle_client(self, client_socket, client_address):
        """Handle client connection"""
        try:
            client_socket.settimeout(60.0)  # 60 second timeout
            print(f"Handling client: {client_address}")
            
            while self.running:
                try:
                    # Receive header: 4 bytes for length + 1 byte for type
                    header = b''
                    while len(header) < 5:
                        chunk = client_socket.recv(5 - len(header))
                        if not chunk:
                            print(f"Connection closed by client: {client_address}")
                            return
                        header += chunk
                    
                    # Parse header
                    data_length, msg_type = struct.unpack('>IB', header)
                    print(f"Expecting {data_length} bytes (type: {msg_type}) from {client_address}")
                    
                    # Receive all data
                    message_data = b""
                    received = 0
                    chunk_size = 65536  # 64KB chunks
                    
                    while received < data_length:
                        remaining = data_length - received
                        try:
                            chunk = client_socket.recv(min(chunk_size, remaining))
                            if not chunk:
                                print(f"Connection closed prematurely at {received}/{data_length} bytes")
                                break
                            message_data += chunk
                            received += len(chunk)
                            
                            # Progress logging for large transfers
                            if data_length > 100000 and received % (100000) < chunk_size:
                                progress = (received / data_length) * 100
                                print(f"  Progress: {progress:.1f}% ({received}/{data_length} bytes)")
                        except socket.timeout:
                            print(f"Timeout while receiving data at {received}/{data_length} bytes")
                            break
                        except Exception as e:
                            print(f"Error receiving data: {e}")
                            break
                    
                    if received < data_length:
                        print(f"Warning: Received only {received} bytes out of {data_length}")
                        if received == 0:
                            break
                    
                    # Parse pickle data
                    try:
                        parsed_message = pickle.loads(message_data)
                        print(f"Successfully parsed message from {client_address}")
                        print(f"  Message type: {parsed_message.get('type', 'unknown')}")
                        print(f"  Timestamp: {parsed_message.get('timestamp', 'N/A')}")
                        
                        # Check if it's image data
                        if isinstance(parsed_message.get('data'), str):
                            data_str = parsed_message.get('data', '')
                            print(f"  Image data (base64): {len(data_str)} characters")
                        
                    except Exception as e:
                        print(f"Failed to parse message: {e}")
                        print(f"  Raw data length: {len(message_data)} bytes")
                    
                    # Send acknowledgment
                    client_socket.sendall(b"OK")
                    print(f"Sent acknowledgment to {client_address}")
                    
                except socket.timeout:
                    print(f"Timeout waiting for data from {client_address}")
                    break
                except struct.error as e:
                    print(f"Header parsing error: {e}")
                    break
                except Exception as e:
                    print(f"Error handling client: {e}")
                    import traceback
                    traceback.print_exc()
                    break
                    
        except Exception as e:
            print(f"Client handling error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            try:
                client_socket.close()
            except:
                pass
            print(f"Client disconnected: {client_address}")
    
    def stop(self):
        """Stop the server"""
        self.running = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        print("Server stopped")

def main():
    server = SimpleTestServer()
    
    try:
        server.start()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.stop()

if __name__ == "__main__":
    main()
