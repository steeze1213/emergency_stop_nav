#!/usr/bin/env python3
# emergency_stop.py
# 비상정지 필터: /cmd_vel_raw를 받아 /emergency_stop 신호에 따라 필터링
# 신호 true -> /cmd_vel에 0 덮어쓰기, false -> 그대로 통과

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import Bool


class EmergencyStopFilter(Node):
    def __init__(self):
        super().__init__('emergency_stop_filter')

        self.declare_parameter('input_cmd_topic', '/cmd_vel_raw')
        self.declare_parameter('output_cmd_topic', '/cmd_vel')
        self.declare_parameter('stop_signal_topic', '/emergency_stop')
        self.declare_parameter('stop_hold_seconds', 1.0)

        input_topic = self.get_parameter('input_cmd_topic').value
        output_topic = self.get_parameter('output_cmd_topic').value
        stop_topic = self.get_parameter('stop_signal_topic').value
        self.hold_sec = self.get_parameter('stop_hold_seconds').value

        self.stop_active = False
        self.last_stop_time = None

        self.cmd_sub = self.create_subscription(
            Twist, input_topic, self.cmd_callback, 10
        )
        self.stop_sub = self.create_subscription(
            Bool, stop_topic, self.stop_callback, 10
        )
        self.cmd_pub = self.create_publisher(Twist, output_topic, 10)
        self.timer = self.create_timer(0.1, self.check_hold_timeout)

        self.get_logger().info(
            f'emergency_stop_filter start: '
            f'{input_topic} -> {output_topic}, signal={stop_topic}'
        )

    def stop_callback(self, msg: Bool):
        if msg.data:
            if not self.stop_active:
                self.get_logger().warn('STOP activated (target detected)')
            self.stop_active = True
            self.last_stop_time = self.get_clock().now()

    def check_hold_timeout(self):
        if not self.stop_active or self.last_stop_time is None:
            return
        elapsed = (self.get_clock().now() - self.last_stop_time).nanoseconds / 1e9
        if elapsed > self.hold_sec:
            self.stop_active = False
            self.get_logger().info('STOP released (resuming)')

    def cmd_callback(self, msg: Twist):
        if self.stop_active:
            safe = Twist()
            self.cmd_pub.publish(safe)
        else:
            self.cmd_pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = EmergencyStopFilter()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info('Ctrl+C detected')
    finally:
        stop = Twist()
        node.cmd_pub.publish(stop)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
