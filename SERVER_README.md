# 서버 실행 가이드

## 빠른 시작

### 1. 서버 실행 (반드시 먼저 실행!)

**방법 1: 배치 파일 사용 (권장)**
```
start_server.bat 파일을 더블클릭
```

**방법 2: 수동 실행**
```cmd
cd C:\ai_3d_vision_system_windows\python_capture
python csharp_server.py
```

### 2. 서버 실행 확인

서버가 정상 실행되면 다음 메시지가 표시됩니다:
```
=== AI 3D Vision C# Compatible Server ===
Listening on localhost:8888
Waiting for C# client connections...
Press Ctrl+C to stop
```

### 3. 클라이언트 실행

서버가 실행 중인 상태에서:
```
build_and_run.bat 파일을 더블클릭
```

### 4. 클라이언트에서 연결

1. 클라이언트가 실행되면
2. `Session` > `Connect to Server` 메뉴 클릭
3. 연결 상태가 "Connected"로 변경되는지 확인

## 문제 해결

### 포트가 이미 사용 중인 경우
```
[ERROR] Port 8888 is already in use!
```
- 다른 프로그램이 포트 8888을 사용 중입니다
- 해당 프로그램을 종료하거나 다른 포트를 사용하세요

### 서버가 시작되지 않는 경우
1. Python이 설치되어 있는지 확인:
   ```cmd
   python --version
   ```
2. Python 3.8 이상이 필요합니다

### 연결이 거부되는 경우
1. **서버가 실행 중인지 확인**
   - `start_server.bat`를 먼저 실행했는지 확인
   - 서버 콘솔 창이 열려있는지 확인

2. **포트 확인**
   - 서버가 포트 8888에서 실행 중인지 확인
   - 방화벽이 포트를 차단하지 않는지 확인

3. **서버 주소 확인**
   - 클라이언트의 `appsettings.json`에서 서버 주소 확인
   - 기본값: `localhost:8888`

## 실행 순서 중요!

1. ✅ **먼저 서버 실행** (`start_server.bat`)
2. ✅ **그 다음 클라이언트 실행** (`build_and_run.bat`)
3. ✅ **클라이언트에서 연결** (`Session` > `Connect to Server`)

## 서버 기능

- ✅ `start_capture` - 캡처 시작
- ✅ `stop_capture` - 캡처 중지
- ✅ `request_3d_reconstruction` - 3D 재구성 요청
- ✅ `get_latest_frame` - 최신 프레임 가져오기
