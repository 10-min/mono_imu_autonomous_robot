# PLAN: 단안 카메라 + IMU 자율주행 로봇 (MVP)

상태: **승인됨 (2026-12-06)** / 기준: 승인된 `PRD.md` (2026-12-05)
담당 표기: `사용자` 직접 작성 / `Claude` AI 도구로 작성 후 사용자 검토

## Phase 개요

| Phase | 목표 | 관련 FR | 상태 | 승인일 |
|---|---|---|---|---|
| 1 | 위험 검증, 펌웨어 기준선, 상세 설계 | FR-006, 009 (위험 확인) | IN_PROGRESS | |
| 2 | 안전하게 움직이는 펌웨어: 프로토콜, 안전 정지, 엔코더, PID, IMU 200Hz, 배터리 보호 | FR-001, 003, 004, 005, 013 | TODO | |
| 3 | ROS 2 통합: bridge, 수동 주행, wheel odometry, TF/URDF, 모니터링 | FR-002, 004, 005, 012 | TODO | |
| 4 | 센서 데이터: 카메라, 시간 동기화, 캘리브레이션, 기록 | FR-006, 007, 008, 011 | TODO | |
| 5 | VIO 통합과 EKF 결합 | FR-009, 010 | TODO | |
| 6 | 정확도/성능 평가, 결과 문서 정리 | FR-011, PRD 5절과 10절 | TODO | |

## Phase 1. 위험 검증, 펌웨어 기준선, 상세 설계
- 목표: 계획을 뒤집을 수 있는 위험을 먼저 확인하고 Phase 2의 설계를 확정한다.
- 완료 조건:
  1. 저장소의 펌웨어가 micro-ROS 설정 없이 빌드된다.
  2. Pi 5에서 Camera Module 3 영상이 ROS 2 토픽으로 640×480, 5분 평균 28fps 이상 나온다.
  3. VIO 라이브러리가 Pi 5에서 공개 데이터셋(단안+IMU)을 처리하며, 처리율과 CPU 사용률을 근거로 라이브러리를 확정한다 (기준: 10Hz 이상).
  4. 펌웨어 문제 목록과 UART 프로토콜, 핀 배치, 시각 부여 방식의 설계가 합의된다.
- 이 Phase에서는 로봇을 바닥에서 주행하지 않는다. (현재 펌웨어에 명령 timeout이 없음)

### T1-1 개발/타깃 환경 점검  [DONE]
- 관련: 환경 구축
- 선행: 없음
- 담당: Claude (점검 절차), 사용자 (Pi에서 실행)
- 작업: PC와 Pi 5의 OS, ROS 2, 도구 버전 확인. Pi 접속과 코드 전달 방법 결정
- 검증(Claude): PC의 도구 버전 확인
- 검증(사용자): Pi의 확인 명령 출력, PC와 Pi 사이의 ROS 2 토픽 송수신
- 결과 (2026-12-06):
  - PC: Ubuntu 24.04.5 x86_64, ROS 2 Jazzy (`rmw_fastrtps_cpp`), colcon, cmake 3.28.3. 펌웨어 툴체인은 CubeIDE 2.2.0 내장 `arm-none-eabi-gcc` 14.3.1 (PATH에는 없음). `camera_ros`, `robot_localization`은 미설치 (각각 T1-3, Phase 3에서 설치)
  - Pi: Raspberry Pi 5 (RAM 7.8GiB, 디스크 여유 37GB), Ubuntu 24.04.3 aarch64, ROS 2 Jazzy, git/cmake/colcon 있음. `rpicam-hello`, `libcamera-hello`, `cam`은 없음 (T1-3에서 구성). `vcgencmd`는 권한 없음 (`/dev/vcio`)
  - 접속: `ssh tm@192.168.4.1` (Pi의 AP `ap0` 주소, 키 인증). Pi의 `wlan0`은 192.168.219.112로 PC `eno1`과 같은 LAN
  - 코드 전달: Pi에서 HTTPS `git clone` (public 저장소). Pi 경로 `~/dev_ws/mono_imu_autonomous_robot`
  - ROS 2 송수신 (`ROS_DOMAIN_ID=42`, 시험용): Pi 발행 → PC 수신 PASS, PC 발행 → Pi 수신 PASS (10Hz 발행에 Pi 측 평균 10.001Hz). 둘 다 문자열 메시지이며, 영상 같은 대용량 대역폭은 T1-3에서 따로 확인
  - 알려진 한계: 시험은 비교적 가벼운 메시지 기준. 이미지 토픽을 PC로 직접 받는 구성은 Wi-Fi 대역폭에 따라 불가능할 수 있음 (T1-3에서 측정)

### T1-2 펌웨어 빌드 기준선  [DONE]
- 관련: 환경 구축
- 선행: 없음
- 담당: Claude
- 작업: `firmware/Test/.cproject`의 micro-ROS include/라이브러리 설정 제거 (저장소 밖 경로를 참조함)
- 검증(Claude): 명령행 빌드 (CubeIDE 도구로 가능한지 확인), Flash/RAM 사용량 기록
- 검증(사용자): CubeIDE에서 clean build
- 결과 (2026-12-06, Claude 검증 PASS, 사용자 검증 PASS: CubeIDE clean build의 text/data/bss가 명령행 빌드와 동일):
  - `.cproject`에서 micro-ROS include 경로, 라이브러리 경로, `-lmicroros` 제거 (7줄). 재생성된 makefile에 micro-ROS 참조 0건
  - 명령행 빌드: `/opt/st/stm32cubeide_2.2.0/headless-build.sh -data <workspace> -import <firmware/Test> -cleanBuild Test/Debug` (최초 1회만 `-import`)
  - 사용량: text 50116 + data 476 = Flash 50,592B (128KB 중 38.6%), data 476 + bss 18924 = RAM 19,400B (20KB 중 94.7%)
  - **RAM 여유가 약 1KB뿐임.** 새 기능(수신 버퍼, IMU 200Hz, PID 태스크)을 넣기 전에 bss 구성(FreeRTOS heap 등)을 확인해야 함 → T1-6 RAM 예산에 반영
  - 문제 해결 기록: 증상: micro-ROS 설정 제거 후 빌드 실패 (`motor.c` `fabsf`, `main.c` `memcpy`/`memset` 암묵 선언). 가설: 기존에는 micro-ROS include 경로를 통해 헤더가 간접 포함됐을 것 (미확인). 조치: `motor.c`에 `<math.h>`, `main.c`의 USER CODE Includes 구간에 `<string.h>` 추가 (사용자 승인). 재빌드 0 errors
  - 남은 경고 2건: `main.c:691, 725` `memcpy`가 `volatile` 한정자를 버림 → T1-5에서 검토

### T1-3 Pi 5 카메라 동작 확인  [TODO]
- 관련: FR-006
- 선행: T1-1
- 담당: 사용자 (Claude 안내)
- 작업: Ubuntu 24.04에서 libcamera와 ROS 2 카메라 노드(예: `camera_ros`, 예상) 구성
- 검증(사용자): 토픽 주기 5분 측정, 영상 확인, CPU 사용률
- 실패 시: 대안(Pi용 libcamera 직접 빌드, OS 또는 카메라 변경)을 정리해 PRD 변경 제안

### T1-4 VIO 라이브러리 빌드와 성능 시험  [DONE]
- 관련: FR-009
- 선행: T1-1
- 담당: Claude (빌드 설정), 사용자 (실행과 분석)
- 작업: Pi 5에서 ORB-SLAM3 빌드, EuRoC 단안+IMU 실행. 기준 미달이면 VINS-Fusion 시험
- 검증(사용자): 처리율, CPU/메모리, 궤적 오차 기록
- 결과: 라이브러리 확정, PRD 6절 갱신 (승인 필요)
- 진행 기록 (2026-12-06~07):
  - 도구 (Claude 작성): `tools/vio_bench/build_orbslam3.sh`, `run_bench.py`, `analyze.py`, `stream_unzip.py`. 오픈소스: ORB-SLAM3 `4452a3c` (GPLv3), Pangolin v0.9.4, evo 1.38.3 (PC `.venv-eval`)
  - 선택: 궤적 오차는 evo 사용 (T1-4는 라이브러리 선택용 확인이며, Phase 6의 직접 구현과 비교할 기준값). governor는 `ondemand`로 먼저 측정
  - Pi 추가 설치: `libepoxy-dev wayland-protocols libegl1-mesa-dev ninja-build`
  - 빌드 PASS: `libORB_SLAM3.so`, `mono_inertial_euroc` 생성. Pangolin 2분 58초, ORB-SLAM3는 `-j1` 재개분 9분 39초, 컴파일러 최대 메모리 약 4.5GB
  - 문제 해결 (증상 → 원인 → 해결)
    1. Sophus `test_sim2` 오류 → GCC 13의 `-Warray-bounds`가 `-Werror`로 오류화 → 테스트/예제 빌드 끔
    2. Pangolin을 못 찾음 → 설정 경로의 대소문자 오류 (`cmake/Pangolin`) → 경로 수정
    3. `std::decay_t` 없음 → Pangolin 0.9.4 헤더는 C++14, ORB-SLAM3는 `-std=c++11` → `-std=c++14` 패치
    4. `cc1plus` Killed → `-j3`에서 메모리 부족 (RAM 7.8GiB, swap 1GiB) → `JOBS=1`
  - 측정용 패치: 뷰어 끔, 프레임별 처리 시간과 추적 상태 기록. Pi 재빌드 PASS
  - 측정/분석 스크립트: PC에서 가짜 실행 파일로 동작 확인. `run_bench.py`의 Pi 실행은 NOT TESTED
  - 기동 시험 (2026-12-07, 752×480 잡음 영상 40장 + 가짜 IMU): 뷰어 없이 SSH 실행 PASS, 프레임 기록 40/40 PASS. 사전 로딩 약 7.6초, 로딩 후 RSS 약 453MB, 최대 495MB. 잡음 영상이라 추적 성능은 NOT TESTED
    5. `libpango_windowing.so.0` 없음 → Pangolin을 사용자 경로에 설치 → 실행 시 `LD_LIBRARY_PATH` 지정
    6. `track_times.csv` 0행 → 종료 시 비정상 종료로 버퍼 유실 → 줄마다 flush
  - 미해결: 지도에 keyframe이 0개일 때 궤적 저장 단계에서 segfault (`exit=-11`). 원인은 빈 지도 접근으로 추정 (미확인). 실제 데이터에서도 발생하는지 확인 필요
  - 데이터셋: ETH Research Collection (DOI 10.3929/ethz-b-000690084)의 `machine_hall.zip` 12GB만 제공. 서버가 간헐적으로 500을 반환하고, 5GB 이상 오프셋의 Range 요청은 실패해 이어받기 불가. 9.0GB까지 받은 파일에서 `.bag`은 추출했으나 ASL 형식은 잘림. 사용자가 직접 다운로드 중
  - 알려진 한계: EuRoC는 752×480 20Hz의 드론 데이터. 처리율은 목표 구성(640×480, 평면 주행)의 근사치
- 측정 결과 (2026-12-07, 3회 반복, `ondemand`, 루프/병합 감지 메시지 0건):
  - 데이터: `V1_01_easy` (2912프레임). ETH 서버 장애로 비공식 미러 `huggingface.co/datasets/pepijn223/euroc-mirror` 사용 (전송 sha256 일치, ETH 원본과의 대조는 못함). 위의 MH_01 다운로드는 중단

  | run | 처리 시간 mean / p95 / max [ms] | >100ms 프레임 | ATE RMSE [m] (SE3 / Sim3) | 스케일 |
  |---|---|---|---|---|
  | 1 | 32.0 / 44.7 / 201.5 | 1 | 0.037 / 0.033 | 1.009 |
  | 2 | 32.0 / 44.5 / 113.1 | 1 | 0.040 / 0.033 | 1.012 |
  | 3 | 32.0 / 44.9 / 114.9 | 1 | 0.040 / 0.032 | 1.013 |

  - 공통: 108프레임(5.4초)에 초기화 후 끝까지 OK 2804/2804, 프로세스 CPU 평균 157% (1코어=100%), 시스템 CPU 평균 40%, RSS 최대 약 708MB, 온도 최대 60°C
  - 판정: 처리율 10Hz 이상 **PASS** (p95 기준 약 22Hz). 초기화 전에는 프레임당 약 70ms
  - 남은 확인: 카메라 노드/EKF 부하가 함께 있는 실시간 성능, 640×480 평면 주행 데이터 (Phase 5)
  - 원본 결과: PC `~/datasets/euroc/results/v101_ondemand_run{1,2,3}/` (저장소 밖)
- 확정 (2026-12-07, 사용자 승인): **ORB-SLAM3**. 이유: 10Hz 기준을 여유 있게 충족, 3회 반복 결과가 일관됨. VINS-Fusion은 시험하지 않음 (기준 미달 시의 대안). PRD 6, 9, 11절 갱신
  - 실행은 Claude가 수행. 스케일/초기화 해석은 Claude 설명을 바탕으로 함
  - 분석 메모: 초기화 전에 느린 것은 초기화용 추출기가 특징점을 5배 사용하기 때문 (`Tracking.cc:601`, 시간 분해 측정은 안 함)

### T1-5 기존 펌웨어 리뷰  [TODO]
- 관련: FR-001, 003, 004, 005
- 선행: 없음
- 담당: 사용자 (원인 설명과 수정 방향), Claude (리뷰)
- 작업: 아래 관찰 항목을 코드에서 확인하고 Phase 2에서 처리할 방법을 정함

| # | 관찰 (코드 확인, 실행 확인 전) | 관련 |
|---|---|---|
| 1 | 속도 명령 timeout이 없어 마지막 PWM이 유지됨 | FR-003 |
| 2 | 속도 명령이 duty 값이며 폐루프 제어가 없음 | FR-001 |
| 3 | 엔코더는 채널당 입력 캡처 1개이고, 방향을 명령 부호로 추정 | FR-004 |
| 4 | gyro bias 누적 배열 `samples`가 초기화되지 않음 | FR-005 |
| 5 | `start_time`이 `uint16_t`인데 `HAL_GetTick()`은 32비트 | FR-005 |
| 6 | IMU를 1바이트씩 읽어 상하위 바이트가 다른 샘플일 수 있음 | FR-005 |
| 7 | IMU 전송 약 50Hz, 측정 시각 없음 | FR-005, 007 |
| 8 | 프레임에 CRC와 길이 필드가 없고, 수신이 고정 길이에 의존 | FR-003 |
| 9 | UART 수신 콜백(ISR)에서 blocking `printf` 호출 | 펌웨어 규칙 |
| 10 | RAM 사용률 94.7% (T1-2에서 측정) | FR-013 |
| 11 | `main.c:691, 725` `memcpy`가 `volatile` 한정자를 버림 (T1-2 빌드 경고) | FR-005 |

### T1-6 상세 설계  [TODO]
- 관련: FR-001, 003, 004, 005, 007, 013
- 선행: T1-5
- 담당: 사용자 (설계), Claude (선택지 설명과 리뷰)
- 작업:
  - UART 포트, 속도, 프레임 형식(길이, 순번, CRC), 메시지 목록, 대역폭 계산
  - MCU 시각 부여와 Pi 시각 변환 방식, FR-007 검증 방법
  - 핀 배치: 엔코더 A/B용 타이머 2개(USART1 remap의 PB6/PB7과 TIM4 충돌 고려), 배터리 ADC, 필터 커패시터
  - 태스크 구성, 주기, 우선순위, RAM 예산
  - 보드 형태 확인
- 검증(Claude): 핀 충돌, 대역폭, RAM 계산 검토
- 결과: 이 Task 아래에 설계 명세와 선택 이유 기록

## 회귀 시험 목록

| ID | Task | 시험 방법 | 주체 | 관련 파일/모듈 | 상태 | 마지막 확인(날짜, 커밋) |
|---|---|---|---|---|---|---|
| R-01 | T1-2 | 펌웨어 명령행 clean build: `headless-build.sh -data <workspace> -cleanBuild Test/Debug`가 0 errors이고 `Test.elf` 생성 | Claude | `firmware/Test/` 전체 (`.cproject`, `Core/`, `.ioc`) | PASS | 2026-12-07, 1e83928 |
| R-03 | T1-4 | Pi에서 `run_bench.py <V1_01 폴더> V101 <이름>` 후 PC에서 `analyze.py`: 종료 코드 0, 추적 OK 도달, 처리 시간 p95 100ms 이하 | Claude (Pi 전원 필요) | `tools/vio_bench/`, Pi의 ORB-SLAM3 빌드와 OS 설정 | PASS | 2026-12-07, 1e83928 |
| R-02 | T1-2 | CubeIDE GUI clean build (text/data/bss가 명령행 빌드와 동일) | 사용자 | `firmware/Test/` 전체 | PASS | 2026-12-06, bc0c228 |

## 승인 기록

| 날짜 | 대상 | 결정 | 코멘트 |
|---|---|---|---|
| 2026-12-05 | PRD | 승인 | |
| 2026-12-06 | PLAN (Phase 개요, Phase 1 Task) | 승인 | |
| 2026-12-07 | PRD 변경: VIO 라이브러리 ORB-SLAM3 확정 | 승인 | T1-4 결과 |
