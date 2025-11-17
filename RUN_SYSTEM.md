# 전체 시스템 실행 가이드

## 🚀 빠른 시작

### 방법 1: PowerShell 스크립트 (가장 간단)
```powershell
cd C:\ai_3d_vision_system_windows
.\START_SYSTEM.ps1
```

### 방법 2: 수동 실행

**1단계: 서버 실행**
```powershell
# 새 PowerShell 창 열기
cd C:\ai_3d_vision_system_windows\python_capture
python test_server.py
```
서버 창에서 "Waiting for connections..." 메시지가 보이면 준비 완료

**2단계: 클라이언트 실행**
```powershell
# 또 다른 새 PowerShell 창 열기
cd C:\ai_3d_vision_system_windows\python_capture

# 연속 캡처 모드 실행 (30 FPS)
python main.py --session-id my_session_001
```

## 📊 실행 모드 설명

### 1. 테스트 모드 (`--test-mode`)
- 모든 컴포넌트 동작 확인
- 카메라, AI 전처리, 네트워크 연결 테스트
- 성능 리포트 출력

```powershell
python main.py --test-mode
```

### 2. 단일 프레임 모드 (`--single-frame`)
- 한 장의 이미지만 캡처 및 전송
- 성능 측정 포함
- 디버깅에 유용

```powershell
python main.py --single-frame
```

### 3. 연속 캡처 모드 (기본 모드)
- 30 FPS 목표로 연속 캡처
- 10초마다 성능 리포트 자동 출력
- Ctrl+C로 안전하게 종료

```powershell
python main.py --session-id my_session_001
```

## 📈 성능 모니터링

연속 캡처 모드에서는 자동으로 성능 모니터링이 실행되며:
- **10초마다**: 성능 리포트 자동 출력
- **30프레임마다**: 현재 FPS 및 지연 시간 로그
- **종료 시**: 최종 성능 리포트 출력

### 성능 리포트 예시
```
============================================================
Performance Report
============================================================
Current FPS: 28.5 / Target: 30.0 (95.0%)
Average Latency: 31.2ms (Target: <=33.33ms) [OK]
Frame Drops: 2 (1.5%)
Total Frames: 285
Average Capture Time: 5.2ms
Average Preprocess Time: 18.5ms
Average Transfer Time: 7.5ms
============================================================
```

## ⚙️ 설정 파일

설정 파일: `python_capture/config.json`

```json
{
    "camera_serial": null,
    "model_path": null,
    "server_host": "localhost",
    "server_port": 8888,
    "capture_fps": 30.0,
    "image_quality": 95,
    "preprocessing_enabled": true,
    "ai_segmentation_enabled": true
}
```

## 🔧 문제 해결

### 서버 연결 실패
```
ERROR: Failed to connect to server
```
**해결**: 서버가 실행 중인지 확인
```powershell
netstat -an | findstr 8888
```

### 카메라 인식 실패
```
ERROR: No device is available
```
**해결**: 
1. PYLON VIEWER 종료
2. 카메라 USB 재연결
3. `python simple_test.py`로 카메라 테스트

### 성능 목표 미달성
- **현재 FPS가 낮은 경우**: 네트워크 지연 또는 전처리 시간 단축 필요
- **지연 시간 초과**: 서버 응답 속도 개선 필요

## 📝 실행 체크리스트

- [ ] 서버 실행 확인 (포트 8888 리스닝)
- [ ] 카메라 연결 확인 (`python simple_test.py`)
- [ ] 네트워크 연결 테스트 (`python main.py --test-mode`)
- [ ] 연속 캡처 실행 (`python main.py --session-id test`)

## 🎯 성공 기준

✅ **정상 실행 시 보이는 메시지**:
```
INFO: Camera initialized: acA1920-150um
INFO: All components initialized successfully
INFO: Capture session started: [session_id]
INFO: Frames: 30 | FPS: 28.5 | Latency: 31.2ms
```

✅ **성능 목표**:
- FPS: 28.5 이상 (30FPS의 95%)
- Latency: 33ms 이하
- Frame Drops: 5% 이하
