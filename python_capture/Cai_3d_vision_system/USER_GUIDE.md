# AI-Driven 3D Vision System - 사용자 가이드

## 시스템 개요
AI 기반 3D 비전 스캔 & 네트워크 전송 시스템은 Basler 카메라를 활용한 고해상도 영상 캡처부터 AI 전처리, 3D 복원, 원격 시각화까지의 전체 파이프라인을 제공합니다.

## 시스템 아키텍처
```
① Python (Capture & AI) → ② C++ Server (Integration) → ③ MySQL DB
                                    ↓
④ C# Client (Visualizer) ← ← ← ← ← ←
```

## 설치 및 실행

### 1. 시스템 요구사항
- **운영체제**: Windows 10/11, Linux (Ubuntu 20.04+)
- **Python**: 3.8 이상
- **MySQL**: 8.0 이상
- **CMake**: 3.16 이상
- **.NET SDK**: 6.0 이상
- **Basler 카메라**: pypylon SDK 지원 모델

### 2. 빠른 시작

#### 전체 시스템 빌드 및 실행
```bash
# 프로젝트 디렉토리로 이동
cd ai_3d_vision_system

# 환경 설정 및 빌드
./build_and_run.sh setup
./build_and_run.sh build

# 시스템 시작
./build_and_run.sh start
```

#### 개별 컴포넌트 실행

**Python 캡처 모듈:**
```bash
cd python_capture
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 또는 venv\Scripts\activate  # Windows
pip install -r requirements.txt
python main.py --test-mode  # 테스트 모드
python main.py  # 일반 실행
```

**C++ 서버:**
```bash
cd cpp_server
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j$(nproc)
./AI3DVisionServer -c ../../config.json
```

**C# 클라이언트:**
```bash
cd csharp_client
dotnet restore
dotnet build --configuration Release
dotnet run --configuration Release
```

### 3. 데이터베이스 설정

#### MySQL 데이터베이스 생성
```bash
cd database/scripts
chmod +x setup_database.sh
./setup_database.sh
```

#### 수동 설정
```sql
-- MySQL에 접속
mysql -u root -p

-- 데이터베이스 생성
CREATE DATABASE ai3d_vision CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 스키마 적용
USE ai3d_vision;
SOURCE database/schema/database_schema.sql;
```

## 사용 방법

### 1. 시스템 시작 순서
1. **MySQL 서버 시작**
2. **C++ 중앙 서버 시작**
3. **C# 클라이언트 시작**
4. **Python 캡처 모듈 시작**

### 2. 3D 스캐닝 워크플로우

#### 단계 1: 세션 생성
- C# 클라이언트에서 "New Session" 클릭
- 고유한 세션 ID가 자동 생성됩니다

#### 단계 2: 서버 연결
- C# 클라이언트에서 "Connect to Server" 클릭
- 연결 상태가 "Connected"로 변경됩니다

#### 단계 3: 이미지 캡처 시작
- "Start Capture" 버튼 클릭
- Python 모듈이 Basler 카메라로부터 이미지를 캡처하고 AI 전처리를 수행합니다

#### 단계 4: 3D 복원 요청
- 충분한 이미지가 캡처된 후 "Request 3D Reconstruction" 클릭
- C++ 서버가 Open3D/COLMAP을 사용하여 3D 모델을 생성합니다

#### 단계 5: 결과 시각화
- 생성된 3D 모델이 C# 클라이언트의 HelixToolkit 뷰어에 자동으로 로드됩니다
- 마우스로 모델을 회전, 확대/축소, 이동할 수 있습니다

### 3. 고급 설정

#### Python 캡처 모듈 설정
```python
# config.json에서 설정 가능
{
    "camera_serial": "specific_camera_id",  # 특정 카메라 지정
    "server_host": "localhost",
    "server_port": 8888,
    "capture_fps": 30,
    "image_quality": 95,
    "preprocessing_enabled": true,
    "ai_segmentation_enabled": true
}
```

#### C++ 서버 설정
```json
{
    "host": "localhost",
    "port": 8888,
    "database": {
        "host": "localhost",
        "port": 3306,
        "name": "ai3d_vision",
        "user": "root",
        "password": "your_password"
    },
    "image_storage_path": "./images",
    "model_storage_path": "./models",
    "max_clients": 10,
    "enable_3d_reconstruction": true
}
```

## 문제 해결

### 일반적인 문제

#### 1. Basler 카메라 연결 문제
```bash
# 카메라 연결 확인
python -c "from pypylon import pylon; print('Cameras found:', len(pylon.TlFactory.GetInstance().EnumerateDevices()))"

# 권한 문제 해결 (Linux)
sudo usermod -a -G video $USER
```

#### 2. MySQL 연결 문제
```bash
# MySQL 서비스 상태 확인
sudo systemctl status mysql

# MySQL 재시작
sudo systemctl restart mysql

# 연결 테스트
mysql -h localhost -u root -p -e "SELECT 1;"
```

#### 3. 네트워크 연결 문제
```bash
# 포트 사용 확인
netstat -tulpn | grep 8888

# 방화벽 설정 (Linux)
sudo ufw allow 8888
```

#### 4. 3D 복원 실패
- 충분한 이미지가 캡처되었는지 확인 (최소 10장 권장)
- 이미지 품질이 충분한지 확인
- 객체가 명확하게 분리되었는지 확인

### 로그 확인

#### Python 모듈 로그
```bash
tail -f python_capture/capture_module.log
```

#### C++ 서버 로그
```bash
tail -f cpp_server/server.log
```

#### 시스템 로그
```sql
-- MySQL에서 로그 확인
USE ai3d_vision;
SELECT * FROM system_logs ORDER BY created_at DESC LIMIT 10;
```

## 성능 최적화

### 1. 이미지 처리 최적화
- GPU 가속 사용 (CUDA 지원 시)
- 이미지 해상도 조정
- 프레임 레이트 최적화

### 2. 네트워크 최적화
- 이미지 압축 품질 조정
- TCP 버퍼 크기 최적화
- 병렬 처리 활용

### 3. 3D 복원 최적화
- COLMAP 매개변수 튜닝
- 메모리 사용량 모니터링
- 배치 처리 활용

## API 참조

### Python 캡처 모듈 API
```python
from camera_capture import BaslerCameraCapture

# 카메라 초기화
capture = BaslerCameraCapture(camera_serial="your_camera_id")

# 단일 프레임 캡처
image = capture.capture_frame()

# 연속 캡처 시작
capture.start_capture_loop()

# 캡처 중지
capture.stop_capture_loop()
```

### C++ 서버 API
```cpp
#include "tcp_server.h"

// 서버 초기화
ServerConfig config;
TCPServer server(config);

// 서버 시작
server.start();

// 서버 중지
server.stop();
```

### C# 클라이언트 API
```csharp
// 서버 연결
await ConnectToServer("localhost", 8888);

// 3D 복원 요청
await RequestReconstruction(sessionId, parameters);

// 모델 로드
LoadModelFromFile(modelPath);
```

## 라이선스 및 지원

### 오픈소스 라이선스
- 이 프로젝트는 MIT 라이선스 하에 배포됩니다
- 사용된 오픈소스 라이브러리들의 라이선스를 준수합니다

### 기술 지원
- GitHub Issues를 통한 버그 리포트
- 문서화 개선 제안
- 기능 요청

### 기여 방법
1. Fork 프로젝트
2. 기능 브랜치 생성
3. 변경사항 커밋
4. Pull Request 생성

## 버전 히스토리

### v1.0.0 (현재)
- 초기 릴리스
- 기본 3D 스캐닝 파이프라인
- Basler 카메라 지원
- AI 기반 전처리
- 실시간 3D 시각화

### 향후 계획
- 다중 카메라 지원
- 클라우드 통합
- 모바일 앱 지원
- 고급 AI 모델 통합

---

**주의사항**: 이 시스템은 연구 및 개발 목적으로 제작되었습니다. 상업적 사용 시 적절한 테스트와 검증이 필요합니다.