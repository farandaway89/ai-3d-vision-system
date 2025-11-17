#!/usr/bin/env python3
"""
Complete System Runner
전체 시스템을 순서대로 실행하는 스크립트
"""

import subprocess
import time
import sys
import os
from pathlib import Path

def print_header(text):
    print("\n" + "="*60)
    print(text)
    print("="*60)

def check_port(port):
    """포트가 사용 중인지 확인"""
    import socket
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        result = sock.connect_ex(('localhost', port))
        sock.close()
        return result == 0
    except:
        return False

def main():
    project_root = Path(__file__).parent
    python_capture = project_root / "python_capture"
    
    print_header("AI-Driven 3D Vision System - Complete System Runner")
    
    # 1. MySQL 데이터베이스 설정
    print("\n[1/5] Setting up MySQL database...")
    try:
        result = subprocess.run(
            [sys.executable, str(python_capture / "setup_mysql.py")],
            cwd=str(python_capture),
            capture_output=True,
            text=True
        )
        print(result.stdout)
        if result.returncode != 0:
            print("⚠ Warning: Database setup had issues, continuing anyway...")
    except Exception as e:
        print(f"⚠ Warning: Could not setup database: {e}")
    
    # 2. 서버 실행 확인
    print("\n[2/5] Checking server status...")
    
    if check_port(8888):
        print("✓ Server is already running on port 8888")
    else:
        print("⚠ Server is not running on port 8888")
        print("  Please start the server manually:")
        print("  - Windows: cd cpp_server\\build\\bin && AI3DVisionServer.exe")
        print("  - Or use test_server.py: cd python_capture && python test_server.py")
        
        # 테스트 서버 실행 옵션
        response = input("\nStart Python test server? (y/n): ").strip().lower()
        if response == 'y':
            print("Starting Python test server...")
            subprocess.Popen(
                [sys.executable, str(python_capture / "test_server.py")],
                cwd=str(python_capture)
            )
            time.sleep(2)
            if check_port(8888):
                print("✓ Test server started")
            else:
                print("✗ Failed to start test server")
                return
    
    # 3. 시스템 테스트
    print("\n[3/5] Running system tests...")
    try:
        result = subprocess.run(
            [sys.executable, str(python_capture / "main.py"), "--test-mode"],
            cwd=str(python_capture),
            capture_output=True,
            text=True
        )
        print(result.stdout)
        if "test passed" in result.stdout.lower():
            print("✓ System tests passed")
        else:
            print("⚠ Some tests may have issues")
    except Exception as e:
        print(f"⚠ Test execution error: {e}")
    
    # 4. 실행 모드 선택
    print("\n[4/5] Choose execution mode:")
    print("  1. Single frame test")
    print("  2. Continuous capture (30 FPS)")
    print("  3. Exit")
    
    choice = input("\nEnter choice (1-3): ").strip()
    
    if choice == "1":
        print("\n[5/5] Running single frame test...")
        subprocess.run(
            [sys.executable, str(python_capture / "main.py"), "--single-frame"],
            cwd=str(python_capture)
        )
    elif choice == "2":
        print("\n[5/5] Starting continuous capture...")
        print("Press Ctrl+C to stop")
        session_id = input("Enter session ID (or press Enter for default): ").strip()
        if not session_id:
            session_id = "default_session"
        
        subprocess.run(
            [sys.executable, str(python_capture / "main.py"), "--session-id", session_id],
            cwd=str(python_capture)
        )
    else:
        print("Exiting...")
        return
    
    print_header("System execution completed")

if __name__ == "__main__":
    main()
