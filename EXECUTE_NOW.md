# 시스템 실행 완료 ✅

## 실행 상태

✅ **테스트 서버**: 실행 중 (포트 8888에서 대기 중)

## 다음 단계

### Windows PowerShell에서 Python 클라이언트 실행

```powershell
cd C:\ai_3d_vision_system_windows\python_capture
python main.py --single-frame
```

또는:

```powershell
cd C:\ai_3d_vision_system_windows
.\START_SYSTEM.ps1
```

## 주요 정보

- **서버 주소**: localhost:8888
- **로그 파일**: `python_capture/test_server.log`
- **카메라**: Basler acA1920-150um (Windows에서만 접근 가능)

## 실행 옵션

1. **단일 프레임 캡처**:
   ```powershell
   python main.py --single-frame
   ```

2. **테스트 모드**:
   ```powershell
   python main.py --test-mode
   ```

3. **연속 캡처**:
   ```powershell
   python main.py --session-id test_session
   ```

## 문제 해결

1. **카메라 연결 오류**: Windows PowerShell에서 실행 (WSL2는 USB 접근 제한)
2. **서버 연결 오류**: test_server.log 파일 확인
3. **포트 충돌**: `netstat -ano | findstr 8888`로 확인
