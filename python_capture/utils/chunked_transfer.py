"""
Chunked Transfer Utility
대용량 데이터를 안정적으로 전송하기 위한 청크 단위 전송 모듈
"""

import socket
import struct
import time
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class ChunkedSender:
    """청크 단위 데이터 전송 클래스"""
    
    def __init__(self, chunk_size: int = 65536):
        """
        Initialize chunked sender
        
        Args:
            chunk_size: 청크 크기 (기본값: 64KB)
        """
        self.chunk_size = chunk_size
    
    def send_data(self, sock: socket.socket, data: bytes, timeout: float = 30.0) -> bool:
        """
        데이터를 청크 단위로 전송
        
        Args:
            sock: 소켓 객체
            data: 전송할 데이터
            timeout: 타임아웃 (초)
            
        Returns:
            전송 성공 여부
        """
        try:
            sock.settimeout(timeout)
            
            # 1. 전체 데이터 크기 전송 (4바이트)
            data_length = len(data)
            sock.sendall(struct.pack('>I', data_length))
            
            # 2. 청크 단위로 데이터 전송
            total_sent = 0
            while total_sent < data_length:
                chunk = data[total_sent:total_sent + self.chunk_size]
                sent = sock.sendall(chunk)
                
                if sent is None:
                    # sendall은 성공 시 None 반환
                    total_sent += len(chunk)
                else:
                    # 오류 발생
                    raise socket.error(f"Failed to send chunk at offset {total_sent}")
                
                # 진행률 로깅 (큰 데이터의 경우)
                if data_length > 100000:  # 100KB 이상
                    progress = (total_sent / data_length) * 100
                    if total_sent % (self.chunk_size * 10) < self.chunk_size:  # 10청크마다
                        logger.debug(f"Transfer progress: {progress:.1f}% ({total_sent}/{data_length} bytes)")
            
            # 3. 응답 대기
            response = sock.recv(1024)
            if response:
                response_str = response.decode('utf-8', errors='ignore')
                if 'OK' in response_str or 'success' in response_str.lower():
                    return True
            
            logger.warning(f"Unexpected server response: {response[:50]}")
            return False
            
        except socket.timeout:
            logger.error("Transfer timeout")
            return False
        except Exception as e:
            logger.error(f"Chunked transfer failed: {e}")
            return False


class ChunkedReceiver:
    """청크 단위 데이터 수신 클래스"""
    
    def __init__(self, chunk_size: int = 65536):
        """
        Initialize chunked receiver
        
        Args:
            chunk_size: 청크 크기 (기본값: 64KB)
        """
        self.chunk_size = chunk_size
    
    def receive_data(self, sock: socket.socket, timeout: float = 30.0) -> Optional[bytes]:
        """
        데이터를 청크 단위로 수신
        
        Args:
            sock: 소켓 객체
            timeout: 타임아웃 (초)
            
        Returns:
            수신된 데이터 또는 None
        """
        try:
            sock.settimeout(timeout)
            
            # 1. 데이터 크기 수신 (4바이트)
            size_data = b''
            while len(size_data) < 4:
                chunk = sock.recv(4 - len(size_data))
                if not chunk:
                    raise socket.error("Connection closed while receiving size")
                size_data += chunk
            
            data_length = struct.unpack('>I', size_data)[0]
            
            if data_length > 100 * 1024 * 1024:  # 100MB 제한
                raise ValueError(f"Data size too large: {data_length} bytes")
            
            # 2. 데이터 수신
            data = b''
            while len(data) < data_length:
                remaining = data_length - len(data)
                chunk_size = min(self.chunk_size, remaining)
                chunk = sock.recv(chunk_size)
                
                if not chunk:
                    raise socket.error("Connection closed while receiving data")
                
                data += chunk
                
                # 진행률 로깅
                if data_length > 100000:  # 100KB 이상
                    progress = (len(data) / data_length) * 100
                    if len(data) % (self.chunk_size * 10) < self.chunk_size:  # 10청크마다
                        logger.debug(f"Receive progress: {progress:.1f}% ({len(data)}/{data_length} bytes)")
            
            # 3. 성공 응답 전송
            sock.sendall(b"OK")
            
            return data
            
        except socket.timeout:
            logger.error("Receive timeout")
            return None
        except Exception as e:
            logger.error(f"Chunked receive failed: {e}")
            try:
                sock.sendall(b"ERROR")
            except:
                pass
            return None
