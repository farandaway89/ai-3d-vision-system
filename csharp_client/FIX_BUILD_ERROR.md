# 빌드 오류 해결 방법

## 문제
`project.assets.json` 파일이 이전 프레임워크(`net6.0-windows`)로 생성되어 있어서 발생한 오류입니다.

## 해결 방법

### 방법 1: 복원 후 빌드 (권장)

```powershell
# 1. 먼저 복원 (새 프레임워크로)
dotnet restore

# 2. 빌드
dotnet build

# 3. 실행
dotnet run
```

### 방법 2: 수동 정리 후 복원

```powershell
# obj와 bin 폴더 삭제
Remove-Item -Recurse -Force obj, bin -ErrorAction SilentlyContinue

# 복원 및 빌드
dotnet restore
dotnet build
dotnet run
```

## 참고

- `net8.0-windows`는 .NET 8.0 SDK가 필요합니다
- .NET 9.0 SDK를 사용 중이므로 net8.0을 지원합니다
- `dotnet restore`를 먼저 실행하면 문제가 해결됩니다
