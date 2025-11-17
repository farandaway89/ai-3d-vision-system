# AI-Driven 3D Vision System - 개발자 문서

## 프로젝트 구조

```
ai_3d_vision_system/
├── python_capture/          # Python 캡처 및 AI 전처리 모듈
│   ├── ai_models/           # AI 모델 및 전처리 코드
│   ├── utils/               # 유틸리티 함수
│   ├── camera_capture.py    # 메인 캡처 클래스
│   ├── main.py             # 실행 스크립트
│   └── requirements.txt     # Python 의존성
├── cpp_server/              # C++ 중앙 서버
│   ├── src/                 # 소스 코드
│   ├── include/             # 헤더 파일
│   ├── lib/                 # 라이브러리
│   └── CMakeLists.txt       # 빌드 설정
├── csharp_client/           # C# WPF 클라이언트
│   ├── Views/               # UI 뷰
│   ├── Models/              # 데이터 모델
│   ├── ViewModels/          # MVVM 패턴
│   ├── Services/            # 서비스 레이어
│   └── *.csproj             # 프로젝트 파일
├── database/                # 데이터베이스 관련
│   ├── scripts/             # SQL 스크립트
│   └── schema/              # 스키마 정의
├── docs/                    # 문서
├── test_data/               # 테스트 데이터
├── build_and_run.sh         # 빌드 및 실행 스크립트
└── README.md                # 프로젝트 개요
```

## 기술 스택 상세

### Python 모듈
- **pypylon**: Basler 카메라 SDK Python 바인딩
- **PyTorch**: 딥러닝 모델 및 추론
- **OpenCV**: 이미지 처리 및 컴퓨터 비전
- **MediaPipe**: Google의 실시간 AI 파이프라인
- **NumPy**: 수치 계산
- **asyncio**: 비동기 네트워크 통신

### C++ 서버
- **asio**: 비동기 네트워크 프로그래밍
- **OpenCV**: 이미지 처리
- **Open3D**: 3D 데이터 처리 및 시각화
- **COLMAP**: Structure-from-Motion 및 Multi-View Stereo
- **MySQL Connector**: 데이터베이스 연결
- **nlohmann/json**: JSON 처리
- **spdlog**: 로깅

### C# 클라이언트
- **WPF**: Windows Presentation Foundation UI 프레임워크
- **HelixToolkit**: 3D 그래픽스 및 시각화
- **CommunityToolkit.Mvvm**: MVVM 패턴 지원
- **Newtonsoft.Json**: JSON 직렬화/역직렬화
- **Microsoft.Extensions.Logging**: 로깅 프레임워크

### 데이터베이스
- **MySQL 8.0+**: 관계형 데이터베이스
- **JSON 컬럼**: 메타데이터 저장
- **인덱싱**: 성능 최적화

## 아키텍처 설계 원칙

### 1. 모듈화
각 컴포넌트는 독립적으로 개발, 테스트, 배포 가능하도록 설계되었습니다.

### 2. 확장성
새로운 카메라 타입, AI 모델, 3D 복원 알고리즘을 쉽게 추가할 수 있습니다.

### 3. 성능
- 비동기 처리
- 멀티스레딩
- 메모리 효율적 데이터 구조
- 네트워크 최적화

### 4. 안정성
- 예외 처리
- 로깅 및 모니터링
- 자동 재연결
- 데이터 무결성

## 핵심 클래스 및 인터페이스

### Python 모듈

#### BaslerCameraCapture
```python
class BaslerCameraCapture:
    def __init__(self, camera_serial: Optional[str] = None)
    def capture_frame(self) -> Optional[np.ndarray]
    def start_capture_loop(self)
    def stop_capture_loop(self)
    def preprocess_image(self, image: np.ndarray) -> Tuple[np.ndarray, Dict[str, Any]]
```

#### AdvancedImagePreprocessor
```python
class AdvancedImagePreprocessor:
    def __init__(self, model_path: Optional[str] = None)
    def enhance_image_quality(self, image: np.ndarray) -> np.ndarray
    def detect_features(self, image: np.ndarray) -> Dict[str, Any]
    def segment_object_advanced(self, image: np.ndarray) -> Tuple[np.ndarray, Dict[str, Any]]
    def prepare_for_3d_reconstruction(self, image: np.ndarray) -> Dict[str, Any]
```

### C++ 서버

#### TCPServer
```cpp
class TCPServer {
public:
    explicit TCPServer(const ServerConfig& config);
    bool start();
    void stop();
    void handle_client(std::shared_ptr<asio::ip::tcp::socket> socket);
private:
    void accept_connections();
    void process_message(std::shared_ptr<asio::ip::tcp::socket> socket, const std::vector<uint8_t>& data);
};
```

#### ImageProcessor
```cpp
class ImageProcessor {
public:
    explicit ImageProcessor(const ServerConfig& config);
    bool save_image(const ImageData& image_data, const ImageMetadata& metadata);
    bool reconstruct_3d_model(const ReconstructionParams& params, ReconstructionResult& result);
private:
    bool extract_features(const cv::Mat& image, std::vector<cv::KeyPoint>& keypoints, cv::Mat& descriptors);
    bool triangulate_points(const std::vector<cv::Mat>& images, const std::vector<std::vector<cv::KeyPoint>>& keypoints_list, const std::vector<std::vector<cv::DMatch>>& matches, open3d::geometry::PointCloud& point_cloud);
};
```

#### DatabaseManager
```cpp
class DatabaseManager {
public:
    explicit DatabaseManager(const ServerConfig& config);
    bool connect();
    bool save_image_metadata(const ImageMetadata& metadata);
    bool save_reconstruction_result(const ReconstructionResult& result);
    bool get_session_statistics(const SessionID& session_id, nlohmann::json& stats);
};
```

### C# 클라이언트

#### MainViewModel
```csharp
public partial class MainViewModel : ObservableObject, IDisposable {
    [ObservableProperty] private string _connectionStatus;
    [ObservableProperty] private string _currentSessionId;
    [ObservableProperty] private MeshGeometry3D _modelGeometry;
    
    public ICommand ConnectCommand { get; }
    public ICommand StartCaptureCommand { get; }
    public ICommand RequestReconstructionCommand { get; }
}
```

## 네트워크 프로토콜

### 메시지 형식
```
[4 bytes: Length][1 byte: Type][N bytes: Data]
```

### 메시지 타입
- `0x01`: IMAGE_DATA - 이미지 데이터 전송
- `0x02`: REQUEST_3D - 3D 복원 요청
- `0x03`: RESPONSE_3D - 3D 복원 응답
- `0x04`: STATUS_UPDATE - 상태 업데이트
- `0x05`: ERROR - 오류 메시지
- `0x06`: HEARTBEAT - 연결 유지

### 데이터 직렬화
- **Python → C++**: Pickle + Base64 인코딩
- **C++ → C#**: JSON 직렬화
- **이미지 데이터**: JPEG 압축 + Base64 인코딩

## 데이터베이스 스키마

### 주요 테이블

#### sessions
```sql
CREATE TABLE sessions (
    session_id VARCHAR(255) PRIMARY KEY,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    status ENUM('ACTIVE', 'COMPLETED', 'ERROR', 'CANCELLED') DEFAULT 'ACTIVE'
);
```

#### image_metadata
```sql
CREATE TABLE image_metadata (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL,
    timestamp VARCHAR(255) NOT NULL,
    image_width INT NOT NULL,
    image_height INT NOT NULL,
    format VARCHAR(50) DEFAULT 'JPEG',
    file_path VARCHAR(500) NOT NULL,
    processing_info JSON,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);
```

#### reconstruction_results
```sql
CREATE TABLE reconstruction_results (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'PROCESSING',
    model_path VARCHAR(500),
    error_message TEXT,
    metrics JSON,
    completion_time TIMESTAMP NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);
```

## 성능 최적화 가이드

### 1. 이미지 처리 최적화

#### GPU 가속 활용
```python
# CUDA 사용 가능 여부 확인
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

# 모델을 GPU로 이동
model.to(device)
```

#### 메모리 효율적 처리
```python
# 배치 처리로 메모리 사용량 최적화
def process_images_batch(images, batch_size=32):
    for i in range(0, len(images), batch_size):
        batch = images[i:i+batch_size]
        yield process_batch(batch)
```

### 2. 네트워크 최적화

#### 압축 및 스트리밍
```cpp
// 이미지 압축
cv::Mat compressed;
cv::imencode(".jpg", image, compressed, {cv::IMWRITE_JPEG_QUALITY, 95});

// 청크 단위 전송
void send_large_data(const std::vector<uint8_t>& data) {
    const size_t chunk_size = 4096;
    for (size_t i = 0; i < data.size(); i += chunk_size) {
        size_t send_size = std::min(chunk_size, data.size() - i);
        socket.write_some(asio::buffer(data.data() + i, send_size));
    }
}
```

### 3. 3D 복원 최적화

#### COLMAP 매개변수 튜닝
```cpp
// COLMAP 설정 최적화
struct ColmapConfig {
    int max_image_size = 1600;
    int max_num_features = 8192;
    bool use_gpu = true;
    float match_threshold = 0.7f;
};
```

#### 메모리 관리
```cpp
// 대용량 포인트 클라우드 처리
class PointCloudManager {
    std::vector<Eigen::Vector3d> points_;
    std::vector<Eigen::Vector3d> colors_;
    
    void optimize_memory() {
        points_.shrink_to_fit();
        colors_.shrink_to_fit();
    }
};
```

## 테스트 전략

### 1. 단위 테스트

#### Python 모듈 테스트
```python
import unittest
from camera_capture import BaslerCameraCapture

class TestCameraCapture(unittest.TestCase):
    def setUp(self):
        self.capture = BaslerCameraCapture()
    
    def test_camera_initialization(self):
        self.assertIsNotNone(self.capture.camera)
    
    def test_image_preprocessing(self):
        test_image = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        processed, metadata = self.capture.preprocess_image(test_image)
        self.assertIsNotNone(processed)
        self.assertIn('timestamp', metadata)
```

#### C++ 서버 테스트
```cpp
#include <gtest/gtest.h>
#include "image_processor.h"

class ImageProcessorTest : public ::testing::Test {
protected:
    void SetUp() override {
        processor = std::make_unique<ImageProcessor>(config);
    }
    
    std::unique_ptr<ImageProcessor> processor;
    ServerConfig config;
};

TEST_F(ImageProcessorTest, SaveImageTest) {
    ImageData image_data = {1, 2, 3, 4, 5};
    ImageMetadata metadata;
    metadata.session_id = "test_session";
    
    EXPECT_TRUE(processor->save_image(image_data, metadata));
}
```

### 2. 통합 테스트

#### End-to-End 테스트
```python
def test_full_pipeline():
    # 1. Python 모듈 시작
    capture = BaslerCameraCapture()
    capture.start_capture_loop()
    
    # 2. C++ 서버 시작
    server = TCPServer(config)
    server.start()
    
    # 3. C# 클라이언트 연결
    client = VisionClient()
    client.connect("localhost", 8888)
    
    # 4. 3D 복원 요청
    result = client.request_reconstruction("test_session")
    
    # 5. 결과 검증
    assert result.status == "COMPLETED"
    assert os.path.exists(result.model_path)
```

### 3. 성능 테스트

#### 벤치마크 테스트
```python
import time
import psutil

def benchmark_image_processing():
    capture = BaslerCameraCapture()
    
    start_time = time.time()
    start_memory = psutil.Process().memory_info().rss
    
    for i in range(100):
        image = capture.capture_frame()
        processed, _ = capture.preprocess_image(image)
    
    end_time = time.time()
    end_memory = psutil.Process().memory_info().rss
    
    print(f"Processing time: {end_time - start_time:.2f}s")
    print(f"Memory usage: {(end_memory - start_memory) / 1024 / 1024:.2f}MB")
```

## 디버깅 가이드

### 1. 로깅 설정

#### Python 로깅
```python
import logging

# 로깅 설정
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('capture_module.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)
logger.debug("Debug message")
logger.info("Info message")
logger.error("Error message")
```

#### C++ 로깅
```cpp
#include <spdlog/spdlog.h>

// 로깅 설정
spdlog::set_level(spdlog::level::debug);
auto logger = spdlog::basic_logger_mt("server", "server.log");

logger->debug("Debug message");
logger->info("Info message");
logger->error("Error message");
```

### 2. 프로파일링

#### Python 프로파일링
```python
import cProfile
import pstats

def profile_capture_module():
    profiler = cProfile.Profile()
    profiler.enable()
    
    # 코드 실행
    capture = BaslerCameraCapture()
    capture.start_capture_loop()
    time.sleep(10)
    capture.stop_capture_loop()
    
    profiler.disable()
    
    # 결과 출력
    stats = pstats.Stats(profiler)
    stats.sort_stats('cumulative')
    stats.print_stats(10)
```

#### C++ 프로파일링
```cpp
// gprof 사용
// 컴파일 시 -pg 플래그 추가
// 실행 후 gprof 명령으로 분석

// 또는 Valgrind 사용
// valgrind --tool=callgrind ./AI3DVisionServer
```

### 3. 메모리 디버깅

#### Python 메모리 디버깅
```python
import tracemalloc

# 메모리 추적 시작
tracemalloc.start()

# 코드 실행
capture = BaslerCameraCapture()
capture.start_capture_loop()

# 메모리 사용량 확인
current, peak = tracemalloc.get_traced_memory()
print(f"Current memory usage: {current / 1024 / 1024:.2f}MB")
print(f"Peak memory usage: {peak / 1024 / 1024:.2f}MB")

# 상위 메모리 사용 함수 확인
snapshot = tracemalloc.take_snapshot()
top_stats = snapshot.statistics('lineno')
for stat in top_stats[:10]:
    print(stat)
```

## 배포 가이드

### 1. Docker 컨테이너화

#### Python 모듈 Dockerfile
```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY python_capture/requirements.txt .
RUN pip install -r requirements.txt

COPY python_capture/ .
CMD ["python", "main.py"]
```

#### C++ 서버 Dockerfile
```dockerfile
FROM ubuntu:20.04

RUN apt-get update && apt-get install -y \
    cmake \
    build-essential \
    libopencv-dev \
    libmysqlclient-dev \
    libasio-dev

WORKDIR /app
COPY cpp_server/ .
RUN mkdir build && cd build && cmake .. && make

CMD ["./build/AI3DVisionServer"]
```

### 2. CI/CD 파이프라인

#### GitHub Actions
```yaml
name: Build and Test

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v2
    
    - name: Setup Python
      uses: actions/setup-python@v2
      with:
        python-version: 3.9
    
    - name: Setup MySQL
      run: |
        sudo systemctl start mysql
        mysql -u root -e "CREATE DATABASE ai3d_vision;"
    
    - name: Install dependencies
      run: |
        pip install -r python_capture/requirements.txt
        sudo apt-get install -y cmake libopencv-dev libmysqlclient-dev
    
    - name: Build C++ server
      run: |
        cd cpp_server
        mkdir build && cd build
        cmake .. && make
    
    - name: Run tests
      run: |
        python -m pytest tests/
        ./cpp_server/build/AI3DVisionServer --test
```

## 확장 가이드

### 1. 새로운 카메라 지원

#### 카메라 인터페이스 구현
```python
from abc import ABC, abstractmethod

class CameraInterface(ABC):
    @abstractmethod
    def capture_frame(self) -> Optional[np.ndarray]:
        pass
    
    @abstractmethod
    def start_capture(self) -> bool:
        pass
    
    @abstractmethod
    def stop_capture(self) -> bool:
        pass

class USBWebcamCapture(CameraInterface):
    def __init__(self, device_id: int = 0):
        self.cap = cv2.VideoCapture(device_id)
    
    def capture_frame(self) -> Optional[np.ndarray]:
        ret, frame = self.cap.read()
        return frame if ret else None
```

### 2. 새로운 AI 모델 통합

#### AI 모델 인터페이스
```python
class AIModelInterface(ABC):
    @abstractmethod
    def preprocess(self, image: np.ndarray) -> np.ndarray:
        pass
    
    @abstractmethod
    def predict(self, image: np.ndarray) -> Dict[str, Any]:
        pass

class YOLOSegmentation(AIModelInterface):
    def __init__(self, model_path: str):
        self.model = YOLO(model_path)
    
    def predict(self, image: np.ndarray) -> Dict[str, Any]:
        results = self.model(image)
        return {
            'masks': results[0].masks.data,
            'boxes': results[0].boxes.data,
            'confidence': results[0].boxes.conf
        }
```

### 3. 새로운 3D 복원 알고리즘

#### 3D 복원 인터페이스
```cpp
class ReconstructionInterface {
public:
    virtual ~ReconstructionInterface() = default;
    virtual bool reconstruct(const std::vector<cv::Mat>& images, 
                           const ReconstructionParams& params,
                           ReconstructionResult& result) = 0;
};

class MeshroomReconstruction : public ReconstructionInterface {
public:
    bool reconstruct(const std::vector<cv::Mat>& images,
                    const ReconstructionParams& params,
                    ReconstructionResult& result) override {
        // Meshroom 알고리즘 구현
        return true;
    }
};
```

## 보안 고려사항

### 1. 네트워크 보안
- TLS/SSL 암호화 적용
- 인증 및 권한 부여
- 입력 데이터 검증

### 2. 데이터 보안
- 민감한 데이터 암호화
- 접근 로그 기록
- 데이터 백업 및 복구

### 3. 시스템 보안
- 정기적인 보안 업데이트
- 침입 탐지 시스템
- 방화벽 설정

---

이 문서는 시스템의 기술적 세부사항과 개발 가이드를 제공합니다. 추가 질문이나 개선 사항이 있으면 GitHub Issues를 통해 문의해 주세요.