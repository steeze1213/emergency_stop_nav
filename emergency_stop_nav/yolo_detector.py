#!/usr/bin/env python3
# yolo_detector.py
# 웹캠 이미지에서 YOLO로 '특정 객체'를 검출하고
# 검출되면 /emergency_stop 토픽에 True 발행
# 시각화 이미지는 /camera/webcam/detection 토픽으로 발행

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import Bool
from cv_bridge import CvBridge
from ultralytics import YOLO
import cv2
import os
from ament_index_python.packages import get_package_share_directory


class YoloDetector(Node):
    def __init__(self):
        super().__init__('yolo_detector')

        # 파라미터
        self.declare_parameter('model_path', '')
        self.declare_parameter('target_classes', ['cell phone'])  # 리스트로 여러 개 가능
        self.declare_parameter('confidence_threshold', 0.5)
        self.declare_parameter('input_topic', '/camera/webcam/image_raw')
        self.declare_parameter('output_image_topic', '/camera/webcam/detection')
        self.declare_parameter('stop_signal_topic', '/emergency_stop')

        # 모델 경로 결정 (파라미터 비어 있으면 패키지 기본 경로 사용)
        model_path = self.get_parameter('model_path').value
        if not model_path:
            pkg_share = get_package_share_directory('emergency_stop_nav')
            model_path = os.path.join(pkg_share, 'config', 'yolov8n.pt')

        # 모델 없으면 현재 디렉터리에서 찾기
        if not os.path.exists(model_path):
            fallback = os.path.expanduser(
                '~/turtlebot3_ws/src/emergency_stop_nav/config/yolov8n.pt'
            )
            if os.path.exists(fallback):
                model_path = fallback

        self.target_classes = self.get_parameter('target_classes').value
        self.conf_threshold = self.get_parameter('confidence_threshold').value
        input_topic = self.get_parameter('input_topic').value
        output_img_topic = self.get_parameter('output_image_topic').value
        stop_topic = self.get_parameter('stop_signal_topic').value

        # YOLO 모델 로드
        self.get_logger().info(f'🔍 YOLO 모델 로드 중: {model_path}')
        self.model = YOLO(model_path)
        self.class_names = self.model.names  # {0: 'person', 1: 'bicycle', ...}
        self.get_logger().info(f'✅ 모델 로드 완료, 목표 클래스: {self.target_classes}')

        # 구독·발행자
        self.bridge = CvBridge()
        self.subscriber = self.create_subscription(
            Image, input_topic, self.image_callback, 10
        )
        self.detection_image_pub = self.create_publisher(
            Image, output_img_topic, 10
        )
        self.stop_signal_pub = self.create_publisher(Bool, stop_topic, 10)

        # 상태
        self.frame_count = 0
        self.detect_count = 0

    def image_callback(self, msg: Image):
        # ROS Image → OpenCV BGR
        frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')

        # YOLO 추론 (verbose=False로 콘솔 스팸 방지)
        results = self.model(frame, conf=self.conf_threshold, verbose=False)

        # 검출 결과 해석
        detected_target = False
        annotated = frame.copy()

        for result in results:
            boxes = result.boxes
            if boxes is None or len(boxes) == 0:
                continue

            for box in boxes:
                cls_id = int(box.cls[0])
                cls_name = self.class_names[cls_id]
                conf = float(box.conf[0])
                x1, y1, x2, y2 = map(int, box.xyxy[0])

                # 목표 클래스인지 확인
                is_target = cls_name in self.target_classes
                if is_target:
                    detected_target = True

                # 박스 색상: 목표는 빨강, 아니면 회색
                color = (0, 0, 255) if is_target else (128, 128, 128)
                thickness = 3 if is_target else 1

                # 박스 + 라벨 그리기
                cv2.rectangle(annotated, (x1, y1), (x2, y2), color, thickness)
                label = f'{cls_name} {conf:.2f}'
                cv2.putText(
                    annotated, label, (x1, y1 - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2
                )

        # 비상정지 신호 발행
        stop_msg = Bool()
        stop_msg.data = detected_target
        self.stop_signal_pub.publish(stop_msg)

        # 화면 상단에 상태 표시
        status_text = '🛑 EMERGENCY STOP' if detected_target else '✓ SAFE'
        status_color = (0, 0, 255) if detected_target else (0, 200, 0)
        cv2.putText(
            annotated, status_text, (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.9, status_color, 2
        )

        # 시각화 이미지 발행
        out_msg = self.bridge.cv2_to_imgmsg(annotated, encoding='bgr8')
        out_msg.header = msg.header
        self.detection_image_pub.publish(out_msg)

        # 통계 로그 (가끔만)
        self.frame_count += 1
        if detected_target:
            self.detect_count += 1
        if self.frame_count % 30 == 0:
            self.get_logger().info(
                f'📊 {self.frame_count}프레임 처리, 검출률 {self.detect_count}/{self.frame_count}'
            )


def main(args=None):
    rclpy.init(args=args)
    node = YoloDetector()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info('⏹ Ctrl+C 감지, 종료')
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
