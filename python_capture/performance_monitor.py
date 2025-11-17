"""
Performance Monitoring Module
성능 모니터링 및 벤치마크 측정을 위한 모듈
"""

import time
import statistics
from collections import deque
from datetime import datetime
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class PerformanceMonitor:
    """성능 모니터링 클래스 - 30FPS 목표 달성 추적"""
    
    def __init__(self, target_fps: float = 30.0, max_latency_ms: float = 33.0):
        """
        Initialize performance monitor
        
        Args:
            target_fps: 목표 FPS (기본값: 30)
            max_latency_ms: 최대 허용 지연 시간 (기본값: 33ms for 30FPS)
        """
        self.target_fps = target_fps
        self.max_latency_ms = max_latency_ms
        
        # FPS 추적
        self.frame_times = deque(maxlen=100)  # 최근 100프레임 추적
        self.last_frame_time = None
        
        # 지연 시간 추적 (캡처 → 전송 완료)
        self.end_to_end_latencies = deque(maxlen=100)
        
        # 처리 단계별 시간
        self.capture_times = deque(maxlen=100)
        self.preprocess_times = deque(maxlen=100)
        self.transfer_times = deque(maxlen=100)
        
        # 통계 정보
        self.total_frames = 0
        self.frame_drops = 0
        self.start_time = time.time()
        
    def record_frame(self):
        """프레임 시작 시간 기록"""
        current_time = time.time()
        
        if self.last_frame_time is not None:
            frame_interval = current_time - self.last_frame_time
            self.frame_times.append(frame_interval)
            
            # 목표 FPS보다 느리면 프레임 드롭으로 간주
            target_interval = 1.0 / self.target_fps
            if frame_interval > target_interval * 1.5:  # 50% 여유
                self.frame_drops += 1
        
        self.last_frame_time = current_time
        self.total_frames += 1
        return current_time
    
    def record_capture_time(self, capture_time: float):
        """캡처 시간 기록"""
        self.capture_times.append(capture_time)
    
    def record_preprocess_time(self, preprocess_time: float):
        """전처리 시간 기록"""
        self.preprocess_times.append(preprocess_time)
    
    def record_transfer_time(self, transfer_time: float):
        """전송 시간 기록"""
        self.transfer_times.append(transfer_time)
    
    def record_end_to_end_latency(self, start_time: float, end_time: float):
        """End-to-End 지연 시간 기록"""
        latency_ms = (end_time - start_time) * 1000
        self.end_to_end_latencies.append(latency_ms)
        
        # 33ms 목표 확인
        if latency_ms > self.max_latency_ms:
            logger.warning(f"Latency exceeds target: {latency_ms:.2f}ms > {self.max_latency_ms}ms")
    
    def get_current_fps(self) -> float:
        """현재 FPS 계산"""
        if len(self.frame_times) < 2:
            return 0.0
        
        avg_interval = statistics.mean(self.frame_times)
        if avg_interval > 0:
            return 1.0 / avg_interval
        return 0.0
    
    def get_average_latency(self) -> float:
        """평균 End-to-End 지연 시간 (ms)"""
        if not self.end_to_end_latencies:
            return 0.0
        return statistics.mean(self.end_to_end_latencies)
    
    def get_performance_stats(self) -> Dict:
        """성능 통계 반환"""
        current_fps = self.get_current_fps()
        avg_latency = self.get_average_latency()
        
        elapsed_time = time.time() - self.start_time
        
        stats = {
            'current_fps': round(current_fps, 2),
            'target_fps': self.target_fps,
            'fps_achievement': round(current_fps / self.target_fps * 100, 1) if self.target_fps > 0 else 0,
            'average_latency_ms': round(avg_latency, 2),
            'max_latency_ms': self.max_latency_ms,
            'latency_target_met': avg_latency <= self.max_latency_ms,
            'total_frames': self.total_frames,
            'frame_drops': self.frame_drops,
            'drop_rate': round(self.frame_drops / self.total_frames * 100, 2) if self.total_frames > 0 else 0,
            'elapsed_time': round(elapsed_time, 2),
            'average_capture_time_ms': round(statistics.mean(self.capture_times) * 1000, 2) if self.capture_times else 0,
            'average_preprocess_time_ms': round(statistics.mean(self.preprocess_times) * 1000, 2) if self.preprocess_times else 0,
            'average_transfer_time_ms': round(statistics.mean(self.transfer_times) * 1000, 2) if self.transfer_times else 0,
        }
        
        return stats
    
    def print_performance_report(self):
        """성능 리포트 출력"""
        stats = self.get_performance_stats()
        
        print("\n" + "="*60)
        print("Performance Report")
        print("="*60)
        print(f"Current FPS: {stats['current_fps']} / Target: {stats['target_fps']} ({stats['fps_achievement']}%)")
        status_symbol = "[OK]" if stats['latency_target_met'] else "[FAIL]"
        print(f"Average Latency: {stats['average_latency_ms']}ms (Target: <={stats['max_latency_ms']}ms) {status_symbol}")
        print(f"Frame Drops: {stats['frame_drops']} ({stats['drop_rate']}%)")
        print(f"Total Frames: {stats['total_frames']}")
        print(f"Average Capture Time: {stats['average_capture_time_ms']}ms")
        print(f"Average Preprocess Time: {stats['average_preprocess_time_ms']}ms")
        print(f"Average Transfer Time: {stats['average_transfer_time_ms']}ms")
        print("="*60 + "\n")
        
        return stats
    
    def is_performance_acceptable(self) -> bool:
        """성능 목표 달성 여부 확인"""
        stats = self.get_performance_stats()
        
        fps_ok = stats['current_fps'] >= self.target_fps * 0.95  # 95% 이상
        latency_ok = stats['average_latency_ms'] <= self.max_latency_ms
        
        return fps_ok and latency_ok
