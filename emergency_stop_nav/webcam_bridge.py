#!/usr/bin/env python3
# webcam_bridge.py
# Windows에서 띄운 HTTP 웹캠 스트림을 받아 ROS2 이미지 토픽으로 발행
# Windows → Flask(http://172.30.64.1:8080/stream) → 이 노드 → /camera/webcam/image_raw

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2


class WebcamBridge(Node):
    def __init__(self):
        super().__init__('webcam_bridge')

        # 파라미터 (런타임에 덮어쓰기 가능)
        self.declare_parameter('stream_url', 'http://172.30.64.1:8080/stream')
        self.declare_parameter('publish_rate', 15.0)  # Hz (프레임 발행 주기)
        self.declare_parameter('topic_name', '/camera/webcam/image_raw')

        self.stream_url = self.get_parameter('stream_url').value
        rate = self.get_parameter('publish_rate').value
        topic = self.get_parameter('topic_name').value

        # 스트림 연결
        self.get_logger().info(f'🎥 스트림 연결 시도: {self.stream_url}')
        self.cap = cv2.VideoCapture(self.stream_url)

        if not self.cap.isOpened():
            self.get_logger().error('❌ 스트림 열기 실패. Windows 웹캠 서버가 실행 중인지 확인하세요.')
            rclpy.shutdown()
            return

        self.get_logger().info('✅ 스트림 연결 성공')

        # OpenCV ↔ ROS Image 변환기
        self.bridge = CvBridge()

        # 이미지 발행자
        self.publisher = self.create_publisher(Image, topic, 10)

        # 주기 타이머
        self.timer = self.create_timer(1.0 / rate, self.publish_frame)

        self.frame_count = 0

    def publish_frame(self):
        ret, frame = self.cap.read()

        if not ret:
            self.get_logger().warn('⚠ 프레임 읽기 실패 (일시적일 수 있음)')
            return

        # OpenCV BGR → ROS Image 메시지 변환
        msg = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'webcam_frame'

        self.publisher.publish(msg)

        # 가끔씩만 로그 (1초마다)
        self.frame_count += 1
        if self.frame_count % 15 == 0:
            self.get_logger().info(f'📤 프레임 발행 중 (총 {self.frame_count}프레임, shape={frame.shape})')

    def destroy_node(self):
        if hasattr(self, 'cap') and self.cap.isOpened():
            self.cap.release()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = WebcamBridge()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info('⏹ Ctrl+C 감지, 스트림 종료')
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

