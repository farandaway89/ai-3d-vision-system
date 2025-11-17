#!/usr/bin/env python3
"""
C# Client Compatible Test Server
C# 클라이언트와 호환되는 테스트 서버
Handles JSON messages from C# client
PIL 없이도 작동하는 간단한 버전
"""

import socket
import json
import threading
import time
import struct
import base64
from datetime import datetime

# Optional: OpenCV for real camera capture
try:
    import cv2  # type: ignore
except Exception:
    cv2 = None

# Optional: Basler (pypylon) for industrial cameras
try:
    from pypylon import pylon  # type: ignore
except Exception:
    pylon = None

class CSharpCompatibleServer:
    def __init__(self, host='localhost', port=8888):
        self.host = host
        self.port = port
        self.socket = None
        self.running = False
        self.clients = []
        self.capturing = False
        self.camera = None  # OpenCV VideoCapture instance
        self.basler_cam = None  # pypylon InstantCamera
        self.camera_source = 'auto'  # 'basler' | 'opencv' | 'auto'
        self.basler_converter = None
        
    def start(self):
        """Start the server"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket.bind((self.host, self.port))
            self.socket.listen(5)
            self.running = True
            
            print(f"=== AI 3D Vision C# Compatible Server ===")
            print(f"Listening on {self.host}:{self.port}")
            print(f"Waiting for C# client connections...")
            print(f"Press Ctrl+C to stop")
            print()
            
            while self.running:
                try:
                    client_socket, client_address = self.socket.accept()
                    print(f"\n[INFO] Client connected: {client_address}")
                    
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
                    
        except OSError as e:
            if e.errno == 10048:  # Address already in use on Windows
                print(f"\n[ERROR] Port {self.port} is already in use!")
                print(f"Please close the application using port {self.port} or use a different port.")
            else:
                print(f"Server error: {e}")
            import traceback
            traceback.print_exc()
        except Exception as e:
            print(f"Server error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.stop()
    
    def handle_client(self, client_socket, client_address):
        """Handle client connection with JSON protocol"""
        try:
            client_socket.settimeout(30.0)
            print(f"[INFO] Handling client: {client_address}")
            
            while self.running:
                try:
                    # C# client sends: 4 bytes (length) + JSON data
                    # Read length header (4 bytes)
                    length_bytes = b''
                    while len(length_bytes) < 4:
                        chunk = client_socket.recv(4 - len(length_bytes))
                        if not chunk:
                            print(f"[INFO] Connection closed by client: {client_address}")
                            return
                        length_bytes += chunk
                    
                    data_length = struct.unpack('>I', length_bytes)[0]
                    print(f"[DEBUG] Received message length: {data_length} bytes")
                    
                    if data_length > 10 * 1024 * 1024:  # Max 10MB
                        print(f"[ERROR] Message too large: {data_length} bytes")
                        break
                    
                    # Read JSON data
                    message_data = b''
                    while len(message_data) < data_length:
                        chunk = client_socket.recv(min(65536, data_length - len(message_data)))
                        if not chunk:
                            print(f"[INFO] Connection closed while receiving data")
                            return
                        message_data += chunk
                    
                    # Parse JSON message
                    try:
                        message_str = message_data.decode('utf-8')
                        message = json.loads(message_str)
                        
                        action = message.get('action', 'unknown')
                        session_id = message.get('session_id', 'N/A')
                        print(f"[DEBUG] Received command: {action}, Session: {session_id}")
                        
                        # Handle different actions
                        response = self.process_command(message)
                        
                        # Send response
                        self.send_response(client_socket, response)
                        
                    except json.JSONDecodeError as e:
                        print(f"[ERROR] Failed to parse JSON: {e}")
                        error_response = {
                            "status": "ERROR",
                            "error": f"Invalid JSON: {str(e)}"
                        }
                        self.send_response(client_socket, error_response)
                    
                except socket.timeout:
                    # Timeout is OK, continue waiting
                    continue
                except Exception as e:
                    print(f"[ERROR] Error handling client: {e}")
                    import traceback
                    traceback.print_exc()
                    break
                    
        except Exception as e:
            print(f"[ERROR] Client handling error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            try:
                client_socket.close()
            except:
                pass
            print(f"[INFO] Client disconnected: {client_address}")
    
    def process_command(self, message):
        """Process command from client"""
        action = message.get('action', '')
        session_id = message.get('session_id', '')
        
        if action == 'start_capture':
            print(f"[ACTION] Start capture for session: {session_id}")
            self.capturing = True

            # Determine requested camera source
            requested_source = message.get('camera_source', 'auto')
            if requested_source in ('basler', 'opencv', 'auto'):
                self.camera_source = requested_source
            print(f"[INFO] Requested camera_source: {self.camera_source}")

            # Prefer Basler if available or requested
            if (self.camera_source in ('basler', 'auto')) and pylon is not None:
                try:
                    tl_factory = pylon.TlFactory.GetInstance()
                    devices = tl_factory.EnumerateDevices()
                    if len(devices) > 0:
                        self.basler_cam = pylon.InstantCamera(tl_factory.CreateDevice(devices[0]))
                        self.basler_cam.Open()
                        # Optional camera settings
                        try:
                            if hasattr(self.basler_cam, 'AcquisitionFrameRateEnable'):
                                self.basler_cam.AcquisitionFrameRateEnable.SetValue(True)
                            if hasattr(self.basler_cam, 'AcquisitionFrameRate'):
                                self.basler_cam.AcquisitionFrameRate.SetValue(30.0)
                        except Exception:
                            pass
                        self.basler_cam.StartGrabbing(pylon.GrabStrategy_LatestImageOnly)

                        # Setup converter to BGR8 for OpenCV/JPEG
                        self.basler_converter = pylon.ImageFormatConverter()
                        self.basler_converter.OutputPixelFormat = pylon.PixelType_BGR8packed
                        self.basler_converter.OutputBitAlignment = pylon.OutputBitAlignment_MsbAligned
                        print("[INFO] Basler camera opened successfully.")
                        self.camera_source = 'basler'
                    else:
                        print("[WARN] No Basler devices found. Falling back to OpenCV/test.")
                except Exception as e:
                    print(f"[WARN] Failed to initialize Basler camera: {e}")
                    self.basler_cam = None

            # If not using Basler, try OpenCV if available/requested
            if self.basler_cam is None and (self.camera_source in ('opencv', 'auto')) and cv2 is not None:
                try:
                    index = int(message.get('camera_index', 0))
                    self.camera = cv2.VideoCapture(index)
                    try:
                        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
                        self.camera.set(cv2.CAP_PROP_FPS, 30)
                    except Exception:
                        pass
                    if not self.camera.isOpened():
                        print("[WARN] Failed to open OpenCV camera. Falling back to test frames.")
                        self.camera.release()
                        self.camera = None
                    else:
                        print("[INFO] OpenCV camera opened successfully.")
                        self.camera_source = 'opencv'
                except Exception as e:
                    print(f"[WARN] Exception opening OpenCV camera: {e}. Falling back to test frames.")
                    self.camera = None

            if self.basler_cam is None and self.camera is None:
                if pylon is None and cv2 is None:
                    print("[INFO] Neither pypylon nor OpenCV available; using test pattern frames.")
                else:
                    print("[INFO] No camera available; using test pattern frames.")
            return {
                "status": "SUCCESS",
                "message": f"Capture started for session {session_id}"
            }
        
        elif action == 'stop_capture':
            print(f"[ACTION] Stop capture for session: {session_id}")
            self.capturing = False
            # Release camera if opened
            try:
                if self.camera is not None:
                    self.camera.release()
                    self.camera = None
                    print("[INFO] Camera released.")
                if self.basler_cam is not None:
                    try:
                        if self.basler_cam.IsGrabbing():
                            self.basler_cam.StopGrabbing()
                    except Exception:
                        pass
                    self.basler_cam.Close()
                    self.basler_cam = None
                    self.basler_converter = None
                    print("[INFO] Basler camera released.")
            except Exception as e:
                print(f"[WARN] Exception releasing camera: {e}")
            return {
                "status": "SUCCESS",
                "message": f"Capture stopped for session {session_id}"
            }
        
        elif action == 'request_3d_reconstruction':
            print(f"[ACTION] Request 3D reconstruction for session: {session_id}")
            return {
                "status": "SUCCESS",
                "message": f"3D reconstruction requested for session {session_id}",
                "data": {
                    "processing_time": 1234.56,
                    "point_count": 10000,
                    "triangle_count": 5000
                }
            }
        
        elif action == 'get_latest_frame':
            print(f"[ACTION] Get latest frame for session: {session_id}")
            
            import zlib
            import struct
            
            # Create a larger, more visible test image (640x480)
            width = 640
            height = 480
            
            # Create a pattern: checkerboard pattern for visibility
            rgb_data = bytearray()
            for y in range(height):
                rgb_data.append(0)  # Filter byte (no filter) - PNG requires this for each scanline
                for x in range(width):
                    # Create a checkerboard pattern
                    if (x // 32 + y // 32) % 2 == 0:
                        # Light red for even squares
                        rgb_data.extend([255, 100, 100])
                    else:
                        # Light blue for odd squares
                        rgb_data.extend([100, 100, 255])
            
            # Compress with zlib
            compressed = zlib.compress(rgb_data)
            
            # Build PNG structure
            png_data = bytearray()
            png_data.extend(b'\x89PNG\r\n\x1a\n')  # Signature
            
            # IHDR chunk
            ihdr_data = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)  # RGB, 8-bit
            ihdr_chunk = b'IHDR' + ihdr_data
            ihdr_crc = struct.pack('>I', zlib.crc32(ihdr_chunk) & 0xffffffff)
            png_data.extend(struct.pack('>I', len(ihdr_data)))
            png_data.extend(ihdr_chunk)
            png_data.extend(ihdr_crc)
            
            # IDAT chunk
            idat_chunk = b'IDAT' + compressed
            idat_crc = struct.pack('>I', zlib.crc32(idat_chunk) & 0xffffffff)
            png_data.extend(struct.pack('>I', len(compressed)))
            png_data.extend(idat_chunk)
            png_data.extend(idat_crc)
            
            # IEND chunk
            iend_chunk = b'IEND'
            iend_crc = struct.pack('>I', zlib.crc32(iend_chunk) & 0xffffffff)
            png_data.extend(struct.pack('>I', 0))
            png_data.extend(iend_chunk)
            png_data.extend(iend_crc)
            
            # Base64 encode
            simple_png = base64.b64encode(bytes(png_data)).decode('utf-8')
            
            print(f"[DEBUG] Generated image data length: {len(simple_png)} bytes (base64)")
            print(f"[DEBUG] Image dimensions: {width}x{height}, Pattern: Checkerboard")
            
            return {
                "status": "SUCCESS",
                "data": {
                    "image_data": simple_png,
                    "fps": "30",
                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
                }
            }
        
        elif action == 'get_camera_frame':
            print(f"[ACTION] Get camera frame for session: {session_id}")
            
            if not self.capturing:
                return {
                    "status": "ERROR",
                    "message": "Not currently capturing"
                }
            
            # Try to get actual camera frame
            try:
                # 1) Basler first
                if self.basler_cam is not None and self.basler_cam.IsGrabbing() and pylon is not None:
                    grab_result = self.basler_cam.RetrieveResult(50, pylon.TimeoutHandling_ThrowException)
                    try:
                        if grab_result.GrabSucceeded():
                            img = self.basler_converter.Convert(grab_result)
                            frame_bgr = img.GetArray()  # OpenCV BGR format
                            # Encode as JPEG
                            _, buffer = cv2.imencode('.jpg', frame_bgr, [cv2.IMWRITE_JPEG_QUALITY, 80]) if cv2 is not None else (True, bytearray())
                            image_data = base64.b64encode(buffer if buffer is not None else b'').decode('utf-8')
                            h, w = frame_bgr.shape[:2]
                            return {
                                "status": "SUCCESS",
                                "message": f"Basler frame retrieved for session {session_id}",
                                "data": {
                                    "image_data": image_data,
                                    "fps": "30",
                                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                    "width": w,
                                    "height": h
                                }
                            }
                        else:
                            print("[WARN] Basler grab not succeeded; falling back.")
                    finally:
                        grab_result.Release()

                # 2) OpenCV next
                if hasattr(self, 'camera') and self.camera is not None and cv2 is not None:
                    ret, frame = self.camera.read()
                    if ret:
                        # Convert BGR to RGB
                        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        
                        # Encode as JPEG
                        _, buffer = cv2.imencode('.jpg', frame_rgb, [cv2.IMWRITE_JPEG_QUALITY, 80])
                        image_data = base64.b64encode(buffer).decode('utf-8')
                        
                        return {
                            "status": "SUCCESS",
                            "message": f"Camera frame retrieved for session {session_id}",
                            "data": {
                                "image_data": image_data,
                                "fps": "30",
                                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                "width": frame_rgb.shape[1],
                                "height": frame_rgb.shape[0]
                            }
                        }
                    else:
                        # Fallback to test pattern
                        return self._create_test_frame(session_id)
                # 3) Fallback to test pattern
                return self._create_test_frame(session_id)
            except Exception as e:
                print(f"Error getting camera frame: {e}")
                # Fallback to test pattern
                return self._create_test_frame(session_id)
        
        else:
            print(f"[WARNING] Unknown action: {action}")
            return {
                "status": "ERROR",
                "error": f"Unknown action: {action}"
            }
    
    def _create_test_frame(self, session_id):
        """Create a test frame as fallback"""
        import zlib
        import struct
        
        # Create a larger, more visible test image (640x480)
        width = 640
        height = 480
        
        # Create a pattern: checkerboard pattern for visibility
        rgb_data = bytearray()
        for y in range(height):
            rgb_data.append(0)  # Filter byte (no filter) - PNG requires this for each scanline
            for x in range(width):
                # Create a checkerboard pattern
                if (x // 32 + y // 32) % 2 == 0:
                    # Light red for even squares
                    rgb_data.extend([255, 100, 100])
                else:
                    # Light blue for odd squares
                    rgb_data.extend([100, 100, 255])
        
        # Compress with zlib
        compressed = zlib.compress(rgb_data)
        
        # Build PNG structure
        png_data = bytearray()
        png_data.extend(b'\x89PNG\r\n\x1a\n')  # Signature
        
        # IHDR chunk
        ihdr_data = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)  # RGB, 8-bit
        ihdr_chunk = b'IHDR' + ihdr_data
        ihdr_crc = struct.pack('>I', zlib.crc32(ihdr_chunk) & 0xffffffff)
        png_data.extend(struct.pack('>I', len(ihdr_data)))
        png_data.extend(ihdr_chunk)
        png_data.extend(ihdr_crc)
        
        # IDAT chunk
        idat_chunk = b'IDAT' + compressed
        idat_crc = struct.pack('>I', zlib.crc32(idat_chunk) & 0xffffffff)
        png_data.extend(struct.pack('>I', len(compressed)))
        png_data.extend(idat_chunk)
        png_data.extend(idat_crc)
        
        # IEND chunk
        iend_chunk = b'IEND'
        iend_crc = struct.pack('>I', zlib.crc32(iend_chunk) & 0xffffffff)
        png_data.extend(struct.pack('>I', 0))
        png_data.extend(iend_chunk)
        png_data.extend(iend_crc)
        
        # Base64 encode
        simple_png = base64.b64encode(bytes(png_data)).decode('utf-8')
        
        return {
            "status": "SUCCESS",
            "message": f"Test frame created for session {session_id}",
            "data": {
                "image_data": simple_png,
                "fps": "30",
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
            }
        }
    
    def send_response(self, client_socket, response):
        """Send JSON response to client"""
        try:
            response_json = json.dumps(response)
            response_bytes = response_json.encode('utf-8')
            
            # Send length + data
            length_bytes = struct.pack('>I', len(response_bytes))
            client_socket.sendall(length_bytes + response_bytes)
            
            print(f"[RESPONSE] Sent: {response.get('status', 'unknown')}")
        except Exception as e:
            print(f"[ERROR] Failed to send response: {e}")
    
    def stop(self):
        """Stop the server"""
        self.running = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        print("\n[INFO] Server stopped")

def main():
    print("Starting C# Compatible Test Server...")
    print("=" * 50)
    server = CSharpCompatibleServer()
    
    try:
        server.start()
    except KeyboardInterrupt:
        print("\n\n[INFO] Shutting down server...")
        server.stop()

if __name__ == "__main__":
    main()
