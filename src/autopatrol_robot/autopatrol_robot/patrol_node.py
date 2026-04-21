import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped,Pose
from nav2_simple_commander.robot_navigator import BasicNavigator,TaskResult
import rclpy.time
from tf2_ros import TransformListener, Buffer
from tf_transformations import euler_from_quaternion, quaternion_from_euler
import math
from autopatrol_interfaces.srv import SpeechText
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
from std_srvs.srv import Empty
from rclpy.parameter import Parameter


class PatrolNode(BasicNavigator):
    def __init__(self):
        super().__init__('patrol_node')
        self.set_parameters([Parameter('use_sim_time', Parameter.Type.BOOL, True)])
        #声明相关参数
        self.declare_parameter('initial_point', [0.0, 0.0, 0.0])
        self.declare_parameter('patrol_points', [6.0, -2.0, -1.57, -3.0, -4.0, 3.14])
        self.declare_parameter('image_save_path','')
        initial_point_flat = self.get_parameter('initial_point').get_parameter_value().double_array_value
        self.initial_point = list(initial_point_flat)
        patrol_points_flat = self.get_parameter('patrol_points').get_parameter_value().double_array_value
        # 将扁平数组转换为三元组列表
        self.patrol_points = [list(patrol_points_flat[i:i+3]) for i in range(0, len(patrol_points_flat), 3)]
        self.image_save_path = self.get_parameter('image_save_path').value
        self.buffer = Buffer()
        self.tf_listener = TransformListener(self.buffer, self)
        self.speech_client = self.create_client(SpeechText,'speech_text')
        self.cv_bridge = CvBridge()
        self.latest_image = None
        self.image_subscriber = self.create_subscription(Image,'/camera_sensor/image_raw',self.image_callback,1)
        self.reset_client = self.create_client(Empty, '/reset_world')
    
    def reset_world(self):  # 新增方法
        while not self.reset_client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('等待 /reset_world 服务...')
        request = Empty.Request()
        future = self.reset_client.call_async(request)
        rclpy.spin_until_future_complete(self, future)
        if future.result() is not None:
            self.get_logger().info('Gazebo 世界重置成功')
        else:
            self.get_logger().error('Gazebo 世界重置失败')

    def image_callback(self,msg):
        self.latest_image = msg
    
    def save_image(self):
        if self.latest_image is not None:
            pose = self.get_current_pose()
            cv_image = self.cv_bridge.imgmsg_to_cv2(self.latest_image, desired_encoding='bgr8')
            cv2.imwrite(
                f"{self.image_save_path}image_x{pose.transform.translation.x:.2f}_y{pose.transform.translation.y:.2f}.jpg",
                cv_image 
            )
        
    
    def get_pose_by_xyyaw(self, x, y, yaw):
        pose = PoseStamped()
        pose.header.frame_id = 'map'
        pose.header.stamp = self.get_clock().now().to_msg()
        pose.pose.position.x = x
        pose.pose.position.y = y
        pose.pose.position.z = 0.0
        quat = quaternion_from_euler(0, 0, yaw)
        pose.pose.orientation.x = quat[0]
        pose.pose.orientation.y = quat[1]
        pose.pose.orientation.z = quat[2]
        pose.pose.orientation.w = quat[3]
        return pose

    def init_robot_pose(self):
        initial_pose = self.get_pose_by_xyyaw(*self.initial_point)
        self.setInitialPose(initial_pose)
        self.waitUntilNav2Active()

    def get_patrol_points(self):
        points = []
        for point in self.patrol_points:
            pose = self.get_pose_by_xyyaw(*point)
            points.append(pose)
            self.get_logger().info(f'添加巡逻点: x={point[0]:.2f}, y={point[1]:.2f}, yaw={point[2]:.2f}')
        return points

    def nav_to_patrol_point(self, point):
        self.goToPose(point)
        while not self.isTaskComplete():
            feedback = self.getFeedback()
            distance_remaining = feedback.distance_remaining
            self.get_logger().info(f'距离目标还有 {distance_remaining:.2f} 米')
        result = self.getResult()
        self.get_logger().info(f'导航结果: {result}')

    def get_current_pose(self):
        try:
            now = rclpy.time.Time()
            self.buffer.can_transform('map', 'base_footprint_link', now)
            transform = self.buffer.lookup_transform('map', 'base_footprint_link', now)
            self.get_logger().info(f'当前位姿: x={transform.transform.translation.x:.2f}, y={transform.transform.translation.y:.2f}')
            rotation = transform.transform.rotation
            euler = euler_from_quaternion([rotation.x, rotation.y, rotation.z, rotation.w])
            self.get_logger().info(f'当前朝向: yaw={euler[2]:.2f} rad')
            return transform
        except Exception as e:
            self.get_logger().error(f'获取当前姿态失败: {e}')
            return None
    
    def speech_text(self, text):
        while not self.speech_client.wait_for_service(timeout_sec=1):
            self.get_logger().info('语音服务未上线，等待中...')
        
        request = SpeechText.Request()
        request.text = text
        future = self.speech_client.call_async(request)
        rclpy.spin_until_future_complete(self,future)
        if future.result() is not None:
            response = future.result()
            if response.result == True:
                self.get_logger().info('语音合成成功')
            else:
                self.get_logger().warn('语音合成失败')
        else:
            self.get_logger().warn('语音服务响应失败')

    def check_if_localized(self):
        self.get_logger().info('正在检测系统定位状态...')
        # 🌟 核心修复二：循环 30 次，最多等待 3 秒钟
        for _ in range(30):
            rclpy.spin_once(self, timeout_sec=0.1)
            try:
                # 尝试获取最新 TF
                if self.buffer.can_transform('map', 'base_footprint_link', rclpy.time.Time()):
                    self.get_logger().info('成功读取到历史定位数据，跳过位置初始化！')
                    return True
            except Exception:
                pass # 没拿到就继续等

        self.get_logger().warn('未检测到有效定位，准备执行初始化。')
        return False
        
def main(args=None):
    rclpy.init(args=args)
    patrol_node = PatrolNode()
    patrol_node.reset_world()
    if patrol_node.check_if_localized():
        patrol_node.speech_text('检测到已有定位，直接开始巡航')
        patrol_node.waitUntilNav2Active() # 确保 Nav2 导航栈是在线状态
    else:
        patrol_node.speech_text('未检测到定位，正在准备初始化位置')
        patrol_node.init_robot_pose()
        patrol_node.speech_text('位置初始化完成')
    patrol_points = patrol_node.get_patrol_points()
    for point in patrol_points:
        yaw = euler_from_quaternion([point.pose.orientation.x, point.pose.orientation.y, point.pose.orientation.z, point.pose.orientation.w])[2]
        patrol_node.speech_text(f'正在前往x{point.pose.position.x:.2f}, y{point.pose.position.y:.2f}, yaw{yaw:.2f}')
        patrol_node.nav_to_patrol_point(point)
        patrol_node.speech_text('已到达巡逻点，正在拍照')
        patrol_node.save_image()
        patrol_node.speech_text('图像保存完成')
        patrol_node.get_current_pose()
    rclpy.shutdown()