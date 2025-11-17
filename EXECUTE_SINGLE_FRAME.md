# 단일 프레임 캡처 실행 가이드

PowerShell에서 다음 명령어를 실행하세요:

```powershell
cd C:\ai_3d_vision_system_windows\python_capture
python main.py --single-frame
```

또는:

```powershell
cd C:\ai_3d_vision_system_windows
.\START_SYSTEM.ps1
# 선택: 2
```

## 예상 결과

1. 카메라에서 이미지 캡처
2. AI 전처리 수행 (SimpleSegmenter)
3. 이미지 압축 및 최적화
4. 서버로 전송 (localhost:8888)
5. 성능 통계 출력

## 확인 사항

- 서버가 포트 8888에서 실행 중인지 확인
- 카메라가 연결되어 있는지 확인
- PYLON VIEWER가 종료되어 있는지 확인
