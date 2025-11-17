#!/usr/bin/env python3
"""
Test script to send REQUEST_3D message directly to the C++ server.
This bypasses the C# client UI to verify that the server correctly processes REQUEST_3D messages.
"""

import socket
import struct
import json
import time

def send_message(sock, message_type, data):
    """
    Send a message to the server using the protocol:
    - 4 bytes: message length (big-endian)
    - 1 byte: message type
    - N bytes: message data
    """
    # Convert data to JSON bytes
    data_bytes = json.dumps(data).encode('utf-8')

    # Prepare message
    message_length = len(data_bytes)
    length_bytes = struct.pack('>I', message_length)  # Big-endian unsigned int
    type_byte = struct.pack('B', message_type)

    # Send message
    sock.sendall(length_bytes)
    sock.sendall(type_byte)
    sock.sendall(data_bytes)

    print(f"✓ Sent {message_type:#04x} message ({message_length} bytes)")
    print(f"  Data: {json.dumps(data, indent=2)}")

def receive_response(sock):
    """Receive and parse server response."""
    # Read length (4 bytes)
    length_bytes = sock.recv(4)
    if not length_bytes:
        return None

    response_length = struct.unpack('>I', length_bytes)[0]

    # Read response data
    response_data = b''
    while len(response_data) < response_length:
        chunk = sock.recv(response_length - len(response_data))
        if not chunk:
            break
        response_data += chunk

    response_text = response_data.decode('utf-8')
    print(f"✓ Received response ({response_length} bytes)")
    print(f"  Response: {response_text}")

    try:
        return json.loads(response_text)
    except:
        return response_text

def main():
    HOST = '127.0.0.1'
    PORT = 8888

    print("=" * 70)
    print("REQUEST_3D Test Script")
    print("=" * 70)

    # Connect to server
    print(f"\n→ Connecting to {HOST}:{PORT}...")
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(30)

    try:
        sock.connect((HOST, PORT))
        print(f"✓ Connected to server")

        # Send REQUEST_3D message
        session_id = "basler_camera_session"  # Match the session ID from Python camera

        print(f"\n→ Sending REQUEST_3D message for session: {session_id}")
        request_data = {
            "session_id": session_id,
            "output_format": "PLY",
            "quality_threshold": 0.5,
            "max_iterations": 1000,
            "enable_texture_mapping": True
        }

        send_message(sock, 0x02, request_data)  # 0x02 = REQUEST_3D

        # Receive response
        print(f"\n→ Waiting for server response...")
        response = receive_response(sock)

        if response:
            print(f"\n✓ SUCCESS: Server processed REQUEST_3D message!")
            print(f"  Response: {json.dumps(response, indent=2) if isinstance(response, dict) else response}")
        else:
            print(f"\n✗ ERROR: No response from server")

    except socket.timeout:
        print(f"\n✗ ERROR: Connection timed out")
    except ConnectionRefusedError:
        print(f"\n✗ ERROR: Connection refused. Is the server running?")
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
    finally:
        sock.close()
        print(f"\n→ Connection closed")

    print("\n" + "=" * 70)
    print("Test complete. Check server logs for 'Handling 3D reconstruction request'")
    print("=" * 70)

if __name__ == "__main__":
    main()
