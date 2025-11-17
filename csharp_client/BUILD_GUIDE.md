# AI 3D Vision Client 빌드 및 실행 가이드

## 필수 요구사항

- **.NET 8.0 SDK** 이상이 설치되어 있어야 합니다.
  - 다운로드: https://dotnet.microsoft.com/download/dotnet/8.0
  - 설치 확인: `dotnet --version`

## 방법 1: 배치 파일 사용 (Windows)

### 빌드만 하기
```batch
build.bat
```

### 실행만 하기 (빌드가 이미 되어 있는 경우)
```batch
run.bat
```

### 빌드하고 실행하기
```batch
build_and_run.bat
```

## 방법 2: 명령줄 사용 (Windows/Linux/WSL)

### 1. 프로젝트 디렉토리로 이동
```bash
cd C:\ai_3d_vision_system_windows\csharp_client
```

또는 WSL에서:
```bash
cd /mnt/c/ai_3d_vision_system_windows/csharp_client
```

### 2. NuGet 패키지 복원
```bash
dotnet restore
```

### 3. 프로젝트 빌드
```bash
# Debug 모드
dotnet build

# Release 모드
dotnet build --configuration Release
```

### 4. 실행
```bash
# Debug 모드로 실행
dotnet run

# 또는 실행 파일 직접 실행
dotnet bin/Release/net8.0-windows/AI3DVisionClient.dll
```

Windows에서 직접 실행:
```bash
bin\Release\net8.0-windows\AI3DVisionClient.exe
```

## 방법 3: Visual Studio 사용

1. Visual Studio 2022를 엽니다.
2. `File` > `Open` > `Project/Solution`
3. `csharp_client\AI3DVisionClient.csproj` 파일을 선택합니다.
4. `F5` 키를 눌러 빌드하고 실행합니다.

## 빌드 출력 위치

- **Debug 모드**: `bin\Debug\net8.0-windows\`
- **Release 모드**: `bin\Release\net8.0-windows\`

## 문제 해결

### .NET SDK가 설치되지 않은 경우
```
에러: dotnet 명령을 찾을 수 없습니다.
해결: https://dotnet.microsoft.com/download 에서 .NET 8.0 SDK 설치
```

### NuGet 패키지 복원 실패
```bash
# NuGet 캐시 클리어 후 재시도
dotnet nuget locals all --clear
dotnet restore
```

### 빌드 오류 발생 시
```bash
# 클린 빌드
dotnet clean
dotnet restore
dotnet build --configuration Release
```

### appsettings.json 파일이 없다는 오류
- `appsettings.json` 파일이 프로젝트 루트에 있어야 합니다.
- 빌드 출력 디렉토리에 자동으로 복사됩니다.

## 실행 전 확인사항

1. **데이터베이스 설정 확인**
   - `appsettings.json` 파일에서 데이터베이스 연결 정보 확인
   - MySQL 서버가 실행 중인지 확인

2. **서버 설정 확인**
   - `appsettings.json`에서 서버 주소와 포트 확인
   - 서버가 실행 중인지 확인 (옵션)

3. **의존성 확인**
   - 모든 NuGet 패키지가 정상적으로 복원되었는지 확인

## 주요 기능 테스트

1. **3D 모델 로드**
   - `File` > `Load 3D Model` 메뉴 선택
   - PLY 또는 OBJ 파일 선택

2. **서버 연결**
   - `Session` > `Connect to Server` 메뉴 선택
   - 서버 주소 입력 (기본값: localhost:8888)

3. **세션 브라우저**
   - `Session` > `Browse Sessions` 메뉴 선택
   - 과거 세션 및 재구성 결과 확인

## 빌드 옵션

### Debug 모드
- 디버깅 정보 포함
- 최적화 미적용
- 빠른 빌드 시간

### Release 모드
- 최적화 적용
- 작은 파일 크기
- 더 나은 성능

## 추가 정보

- 프로젝트 타입: WPF 애플리케이션 (.NET 8.0)
- 타겟 프레임워크: net8.0-windows
- 출력 타입: WinExe (Windows 실행 파일)
