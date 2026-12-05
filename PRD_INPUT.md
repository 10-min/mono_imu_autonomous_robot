# Project: Mono Camera + IMU Autonomous Robot

## 1. Project Goal
단안 카메라와 IMU, Wheel odometry를 이용해 주변 환경을 인식하고 자신의 이동을 추정하는 자율주행 로봇 개발

## 2. Hardware
- Raspberry Pi 5, 8GB
- STM32F103RBT6
- Mono Camera(라즈베리파이 모듈 3, UDP 통신)
- IMU(ICM-20948)
- DC Motor(JGA25-370, 12V, 130RPM(출력축), 감속비 46.8:1, 엔코더 11PPR 2채널)
- Motor Driver(L298N)
- Battery(3S Li-po 1800mAh 30C )
- 벅 컨버터(12V → 5V / 5A )
- 섀시/바퀴/캐스터(조립 완료, 바퀴 반지름 32.5mm, 휠베이스 198mm)

## 3. Main Features
1. 카메라 영상 수집
2. IMU 데이터 수집
3. Wheel odometery 수집
3. Visual-Inertial-Wheel Odometry
4. 로봇 위치 추정
5. 주행 경로 계획
6. 모터 제어
7. 자율주행

## 4. Development Environment
- Ubuntu 24.04
- ROS 2(Jazzy)
- C++
- Python (필요한 시각화 및 분석)
- Gazebo(필요시)
- Git / GitHub

## 5. Development Strategy
- 기능을 작은 단위로 분리
- 단계별 구현 및 테스트
- 하드웨어와 알고리즘을 독립적으로 검증
- 모든 개발 과정을 GitHub에 기록