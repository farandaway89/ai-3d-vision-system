# 프로젝트 개선 사항 요약

개발계획서(`basler MFC.html`) 분석을 기반으로 한 프로젝트 개선 사항

## 📊 개발계획서 분석 결과

### 목표 성능 지표
- **이미지 전송 속도**: 30FPS 이상 유지
- **End-to-End Latency**: 33ms 이하 (목표)
- **3D 복원 RMS 오차**: 2mm 이하
- **Segmentation 정확도**: 90% 이상 (IoU 기준)

## ✅ 구현된 개선 사항

### 1. 성능 모니터링 시스템 추가

**파일**: `python_capture/performance_monitor.py`

**주요 기능**:
- 실시간 FPS 추적 (목표: 30FPS)
- End-to-End 지연 시간 측정 (목표: ≤33ms)
- 단계별 처리 시간 추적:
  - 캡처 시간
  - 전처리 시간
  - 전송 시간
- 프레임 드롭 감지 및 통계
- 성능 리포트 자동 생성

**통합 위치**:
- `main.py`: 모든 캡처 모드에 성능 모니터링 통합
- 테스트 모드, 단일 프레임 모드, 연속 캡처 모드 모두 지원

**사용 예시**:
```python
# 성능 리포트 출력
manager.performance_monitor.print_performance_report()

# 성능 목표 달성 여부 확인
if manager.performance_monitor.is_performance_acceptable():
    print("✓ 성능 목표 달성!")
```

### 2. 실시간 성능 리포트

**출력 예시**:
```
============================================================
Performance Report
============================================================
Current FPS: 28.5 / Target: 30.0 (95.0%)
Average Latency: 31.2ms (Target: ≤33.33ms) ✓
Frame Drops: 2 (1.5%)
Total Frames: 135
Average Capture Time: 5.2ms
Average Preprocess Time: 18.5ms
Average Transfer Time: 7.5ms
============================================================
```

### 3. 향후 개선 예정 사항

#### A. AI Segmentation 개선 (MediaPipe 대체)
- **현재 상태**: MediaPipe 미설치로 인한 경고 메시지
- **개선 방안**:
  1. OpenCV 기반 배경 제거 (간단한 객체)
  2. DeepLabV3 등 경량 모델 통합
  3. 커스텀 PyTorch 모델 활용 (`advanced_preprocessing.py`의 `ObjectSegmentationModel`)

#### B. 이미지 전송 최적화
- **현재 이슈**: 대용량 데이터 전송 시 연결 끊김
- **개선 방안**:
  1. 청크 단위 전송 (64KB 청크)
  2. 압축 레벨 조정 (JPEG quality 최적화)
  3. 비동기 전송 큐 구현
  4. 재연결 로직 강화

#### C. 30FPS 최적화
- **개선 방안**:
  1. 비동기 이미지 처리 (멀티스레딩)
  2. 프레임 버퍼링 최적화
  3. 불필요한 처리 단계 제거
  4. GPU 가속 활용 (CUDA)

#### D. 데이터베이스 통합
- MySQL 연동 완성
- 이미지 메타데이터 저장
- 세션 관리 및 로깅

#### E. 3D 복원 파이프라인
- COLMAP/Open3D 통합
- 포인트 클라우드 생성
- 메시 복원 및 최적화

## 📈 성능 지표 추적

### 현재 측정 가능한 지표

1. **FPS (Frames Per Second)**
   - 실시간 계산
   - 최근 100프레임 기준 평균

2. **End-to-End Latency**
   - 캡처 시작 → 전송 완료까지의 총 시간
   - 목표: ≤33ms

3. **단계별 처리 시간**
   - 캡처 시간
   - 전처리 시간
   - 네트워크 전송 시간

4. **프레임 드롭률**
   - 목표 FPS 대비 드롭된 프레임 비율

## 🔧 사용 방법

### 성능 모니터링 포함된 명령어

```bash
# 테스트 모드 (성능 리포트 포함)
python main.py --test-mode

# 단일 프레임 처리 (성능 리포트 포함)
python main.py --single-frame

# 연속 캡처 (10초마다 성능 리포트 출력)
python main.py --session-id my_session
```

### 프로그래밍 방식 사용

```python
from performance_monitor import PerformanceMonitor

# 모니터 생성
monitor = PerformanceMonitor(target_fps=30.0, max_latency_ms=33.0)

# 프레임 처리 시작
start_time = monitor.record_frame()

# 각 단계 시간 기록
monitor.record_capture_time(capture_time)
monitor.record_preprocess_time(preprocess_time)
monitor.record_transfer_time(transfer_time)

# End-to-End 지연 시간 기록
monitor.record_end_to_end_latency(start_time, end_time)

# 성능 리포트 출력
monitor.print_performance_report()

# 성능 목표 달성 여부
if monitor.is_performance_acceptable():
    print("Performance targets met!")
```

## 📋 체크리스트

- [x] 성능 모니터링 시스템 구현
- [x] 실시간 FPS 추적
- [x] End-to-End 지연 시간 측정
- [x] 단계별 처리 시간 추적
- [x] 성능 리포트 자동 생성
- [ ] MediaPipe 대체 Segmentation 구현
- [ ] 이미지 전송 최적화 (청크 전송)
- [ ] 30FPS 달성 최적화
- [ ] MySQL 완전 통합
- [ ] 3D 복원 파이프라인 통합
- [ ] C# 클라이언트 연동

## 🎯 다음 단계 우선순위

1. **높음**: 이미지 전송 최적화 (현재 가장 큰 병목)
2. **높음**: MediaPipe 대체 Segmentation (90% 정확도 목표)
3. **중간**: 30FPS 달성 최적화
4. **중간**: MySQL 완전 통합
5. **낮음**: C# 클라이언트 연동

## 📝 참고 사항

- 성능 모니터링은 모든 모드에서 자동으로 활성화됩니다
- 연속 캡처 모드에서는 10초마다 성능 리포트가 자동 출력됩니다
- Ctrl+C로 종료 시 최종 성능 리포트가 출력됩니다
- 모든 성능 데이터는 메모리에 보관되며 (최근 100개) 재시작 시 초기화됩니다
