---
paths:
  - "ros2_ws/**"
---

# ROS 2 규칙 (Jazzy)

- 단위와 좌표계는 REP-103, 프레임 이름과 TF 구조는 REP-105를 따른다.
- 바퀴 반지름, 휠베이스, 포트 같은 값은 하드코딩하지 않고 파라미터로 둔다.
- `colcon build`와 `colcon test`를 자동 회귀 검증의 기본으로 사용한다.
- MCU와 주고받는 메시지 형식을 바꾸면 펌웨어와 ROS 2 양쪽을 함께 수정하고 검증한다.
- `build/`, `install/`, `log/`, rosbag은 커밋하지 않는다.
