---
paths:
  - "firmware/**"
---

# 펌웨어 규칙 (STM32, FreeRTOS)

- CubeMX 생성 파일은 `USER CODE BEGIN/END` 구간 안에서만 수정한다. 직접 작성한 모듈은 별도 파일로 둔다.
- `.ioc`(핀, 클록, 주변장치) 변경은 승인을 받는다.
- `Drivers/`, `Middlewares/`의 외부 코드는 수정하지 않는다.
- ISR에서는 blocking 호출, 동적 할당, `printf`를 쓰지 않는다. ISR에서는 `FromISR` API를 사용한다.
- ISR과 태스크, 태스크 사이의 공유 데이터는 보호한다.
- RAM(20KB)과 Flash(128KB) 사용량, 태스크 스택 여유를 확인한다.
- 모터 출력은 부팅, 리셋, 오류, 명령 timeout 시 정지 상태여야 한다.
