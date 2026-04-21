import rclpy
from rclpy.node import Node
from tf2_ros import TransformListener, Buffer
from tf_transformations import euler_from_quaternion
import math

class TFListener(Node):
    def __init__(self):
        super().__init__('tf_listener')
        self.buffer = Buffer()
        self.listener = TransformListener(self.buffer, self)
        self.timer = self.create_timer(5.0, self.listen_transform)

    def listen_transform(self):
        try:
            result = self.buffer.lookup_transform('map', 'base_footprint_link', rclpy.time.Time(seconds=0), rclpy.duration.Duration(seconds=1))
            transform = result.transform
            self.get_logger().info(f'从map到base_footprint_link的平移变换: {transform.translation}')
            self.get_logger().info(f'从map到base_footprint_link的旋转变换: {transform.rotation}')
            rotation_euler = euler_from_quaternion([
                transform.rotation.x, 
                transform.rotation.y, 
                transform.rotation.z, 
                transform.rotation.w])
            self.get_logger().info(f'从map到base_footprint_link的旋转欧拉角变换: {rotation_euler}')

        except Exception as e:
            self.get_logger().error(f'无法获取变换: {e}')
        

def main(args=None):
    rclpy.init(args=args)
    node = TFListener()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()