# emergency_stop_nav

TurtleBot3 Waffle Pi + Gazebo 시뮬레이션 환경에서
YOLOv8 객체 검출을 활용한 비상정지 주행 노드 패키지

로봇이 일정 속도로 주행하다가, PC 웹캠 영상에서 특정 객체(스마트폰)가
검출되면 즉시 정지하고, 객체가 사라지면 자동으로 주행을 재개한다.

---

## 시스템 구조

    [PC Webcam]
         v
    [Windows Flask Server]  --  http://<WIN_HOST>:8080/stream
         v
    [webcam_bridge]         ->  /camera/webcam/image_raw
         v
    [yolo_detector]         ->  /emergency_stop
                                 /camera/webcam/detection
         v
    [emergency_stop]        <-  /cmd_vel_raw
                            ->  /cmd_vel
         ^
    [goal_driver]           ->  /cmd_vel_raw
         v
    [Gazebo / TurtleBot3]

---

## 환경

- OS       : Ubuntu 22.04 (WSL2)
- ROS2     : Humble
- Gazebo   : Classic 11.10
- Python   : 3.10
- 추가 의존: ultralytics, opencv-python, cv_bridge

    pip install ultralytics opencv-python
    sudo apt install ros-humble-cv-bridge ros-humble-gazebo-ros-pkgs

---

## 노드 구성

| 노드               | 역할                             | 입력 토픽                       | 출력 토픽                                  |
| ------------------ | -------------------------------- | ------------------------------- | ------------------------------------------ |
| webcam_bridge      | HTTP 스트림 -> ROS2 이미지 발행  | (HTTP)                          | /camera/webcam/image_raw                   |
| yolo_detector      | YOLOv8 추론, 목표 클래스 검출    | /camera/webcam/image_raw        | /emergency_stop, /camera/webcam/detection  |
| emergency_stop     | 속도 명령 필터, 신호 시 정지     | /cmd_vel_raw, /emergency_stop   | /cmd_vel                                   |
| goal_driver        | 상수 속도 명령 발행              | -                               | /cmd_vel_raw                               |

---

## 파일 구조

    emergency_stop_nav/
    v emergency_stop_nav/
    |   ^ __init__.py
    |   ^ goal_driver.py            <- 주행 명령 발행
    |   ^ webcam_bridge.py          <- HTTP 스트림 구독 -> 이미지 발행
    |   ^ yolo_detector.py          <- YOLO 추론, 비상정지 신호 발행
    |   ^ emergency_stop.py         <- 속도 명령 필터
    v launch/
    |   ^ gazebo_world.launch.py    <- Gazebo + TurtleBot3 스폰
    |   ^ bringup.launch.py         <- 전체 시스템 단일 실행
    v worlds/
    |   ^ custom_world.world        <- 장애물 포함 커스텀 월드
    v config/
    |   ^ yolov8n.pt                <- YOLO 가중치 (git 제외, 별도 다운로드)
    v scripts/
    |   ^ webcam_server.py          <- Windows 측 MJPEG 스트림 서버
    ^ package.xml
    ^ setup.py
    ^ README.md

---

## 빌드

    cd ~/turtlebot3_ws
    colcon build --packages-select emergency_stop_nav --symlink-install
    source install/setup.bash

---

## 실행 전 준비

### 01-YOLOv8 가중치 다운로드

    cd ~/turtlebot3_ws/src/emergency_stop_nav/config
    python3 -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"

config 폴더에 yolov8n.pt(약 6MB) 생성.
생성 후 재빌드 필요:

    cd ~/turtlebot3_ws
    colcon build --packages-select emergency_stop_nav --symlink-install

### 02-Windows 스트림 서버 실행

Windows PowerShell:

    pip install flask opencv-python
    cd <scripts 폴더>
    python webcam_server.py

접속 확인 (Windows 브라우저):

    http://localhost:8080

### 03-WSL 환경 변수

    export TURTLEBOT3_MODEL=waffle_pi
    export LIBGL_ALWAYS_SOFTWARE=1
    export GAZEBO_MODEL_DATABASE_URI=""

---

## 실행

### 01-전체 통합 실행 (권장)

    ros2 launch emergency_stop_nav bringup.launch.py

20초 이내에 Gazebo가 뜨고, 그 뒤 웹캠 -> YOLO -> 필터 -> 주행 노드가
순차적으로 올라와 로봇이 자동 주행을 시작한다.

### 02-파라미터 조정

| 인자            | 기본값                                | 설명               |
| --------------- | ------------------------------------- | ------------------ |
| linear_speed    | 0.15                                  | 전진 속도 [m/s]    |
| angular_speed   | 0.0                                   | 회전 속도 [rad/s]  |
| stream_url      | http://172.30.64.1:8080/stream        | 웹캠 HTTP 주소     |

    ros2 launch emergency_stop_nav bringup.launch.py linear_speed:=0.3
    ros2 launch emergency_stop_nav bringup.launch.py linear_speed:=0.1 angular_speed:=0.5
    ros2 launch emergency_stop_nav bringup.launch.py stream_url:=http://192.168.0.10:8080/stream

### 03-개별 노드 실행 (디버깅용)

    ros2 run emergency_stop_nav goal_driver
    ros2 run emergency_stop_nav webcam_bridge
    ros2 run emergency_stop_nav yolo_detector
    ros2 run emergency_stop_nav emergency_stop

---

## 동작 시나리오

1. 로봇이 정의된 속도(linear=0.15 m/s)로 직진
2. 웹캠 앞에 스마트폰이 들어오면 YOLO가 검출
3. /emergency_stop 토픽에 true 발행
4. 필터가 /cmd_vel을 0으로 덮어씀 -> 로봇 즉시 정지
5. 스마트폰이 시야에서 사라지면 1초 후 자동 재개

---

## 알려진 제약

- WSL2 + Gazebo Classic 환경 한정
- LIBGL_ALWAYS_SOFTWARE=1 설정 필요 (하드웨어 렌더링 시 gzclient 불안정)
- usbipd 대신 Windows 측 HTTP 스트림 서버 사용
  (WSL에 웹캠 직접 attach 불가 환경 대응)
- 웹캠 스트림 약 8 FPS (WSL <-> Windows HTTP 전송 한계)
- YOLOv8n CPU 추론, 실시간성 제한

---

## 향후 확장

- Nav2 연동으로 목표 좌표 기반 주행
- 커스텀 클래스 학습으로 특정 객체 검출 정확도 향상
- 라이다 기반 충돌 회피와 비상정지 병합
- 실제 TurtleBot3 하드웨어 이식
