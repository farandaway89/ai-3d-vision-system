# 시스템 실행 가이드

## 실행 상태

✅ **테스트 서버**: 실행 완료 (포트 8888)
⚠️ **Python 클라이언트**: 카메라 연결 필요 (WSL2에서는 USB 카메라 접근 제한)

## 실행 방법

### 방법 1: Windows PowerShell에서 실행 (권장)

```powershell
cd C:\ai_3d_vision_system_windows
.\START_SYSTEM.ps1
```

### 방법 2: 직접 실행

#### 1. 테스트 서버 시작
```powershell
cd python_capture
python test_server.py
```

#### 2. Python 클라이언트 실행 (별도 터미널)
```powershell
cd python_capture
python main.py --single-frame    # 단일 프레임
python main.py --test-mode       # 테스트 모드
python main.py --session-id test # 연속 캡처
```

#### 3. C# 클라이언트 실행 (Visual Studio)
```powershell
cd csharp_client
dotnet run
```

## 주요 정보

- **서버 주소**: localhost:8888
- **카메라**: Basler acA1920-150um (Windows에서만 접근 가능)
- **데이터베이스**: MySQL 포트 3300

## 문제 해결

1. **카메라 연결 오류**: 
   - Windows PowerShell에서 실행
   - PYLON VIEWER 종료 확인

2. **서버 연결 오류**:
   - test_server.py가 실행 중인지 확인
   - 포트 8888이 사용 가능한지 확인
