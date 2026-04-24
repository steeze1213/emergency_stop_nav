#!/usr/bin/env python3
# goal_driver.py
# 단순 주행 노드: 설정한 토픽에 일정 속도 명령을 주기적으로 발행

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist


class GoalDriver(Node):
    def __init__(self):
        super().__init__('goal_driver')

        self.declare_parameter('linear_speed', 0.15)
        self.declare_parameter('angular_speed', 0.0)
        self.declare_parameter('publish_rate', 10.0)
        self.declare_parameter('cmd_topic', '/cmd_vel_raw')

        self.linear = self.get_parameter('linear_speed').value
        self.angular = self.get_parameter('angular_speed').value
        rate = self.get_parameter('publish_rate').value
        cmd_topic = self.get_parameter('cmd_topic').value

        self.publisher = self.create_publisher(Twist, cmd_topic, 10)
        self.timer = self.create_timer(1.0 / rate, self.publish_velocity)

        self.get_logger().info(
            f'goal_driver start: linear={self.linear} m/s, '
            f'angular={self.angular} rad/s, topic={cmd_topic}'
        )

    def publish_velocity(self):
        msg = Twist()
        msg.linear.x = self.linear
        msg.angular.z = self.angular
        self.publisher.publish(msg)

    def stop(self):
        msg = Twist()
        self.publisher.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = GoalDriver()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info('Ctrl+C detected, stopping robot')
    finally:
        node.stop()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
