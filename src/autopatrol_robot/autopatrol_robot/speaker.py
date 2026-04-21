import rclpy
from rclpy.node import Node
from autopatrol_interfaces.srv import SpeechText
import subprocess
import os

class Speaker(Node):
    def __init__(self,node_name):
        super().__init__(node_name)
        self.speech_service = self.create_service(SpeechText,'speech_text',self.speech_text_callback)
        self.voice = 'zh-CN-XiaoxiaoNeural'
        self.audio_file = '/tmp/temp_patrol_speech.mp3'

    def speech_text_callback(self,request,response):
        self.get_logger().info(f'正在读{request.text}')
        try:
            # 1. 调用 edge-tts 将文本合成为 MP3 音频文件
            # check=True 表示如果命令失败会抛出异常
            subprocess.run(
                ['edge-tts', '--voice', self.voice, '--text', request.text, '--write-media', self.audio_file],
                check=True
            )
            
            # 2. 使用 mpg123 播放刚才生成的 MP3 文件
            # -q 参数表示静默模式，不输出播放器的多余日志
            subprocess.run(
                ['mpg123', '-q', self.audio_file],
                check=True
            )
            
            response.result = True
            
        except subprocess.CalledProcessError as e:
            self.get_logger().error(f'语音生成或播放失败: {e}')
            response.result = False
        except Exception as e:
            self.get_logger().error(f'发生未知错误: {e}')
            response.result = False
            
        return response

def main():
    rclpy.init()
    node = Speaker('speaker')
    rclpy.spin(node)
    # 清理临时生成的音频文件
    if os.path.exists('/tmp/temp_patrol_speech.mp3'):
        os.remove('/tmp/temp_patrol_speech.mp3')
    rclpy.shutdown


'''
class Speaker(Node):
    def __init__(self):
        super().__init__('speaker')
        self.speech_service = self.create_service(SpeechText,'speech_text',self.speech_text_callback)
        self.speaker = espeakng.Speaker()
        self.speaker = 'zh'

    def speench_text_callback(self,request,response):
        self.get_logger().info(f'{request.text}')
        self.speaker.say(request.txt)
        self.speaker.wait()
        response.result = True
        return response

def main():
    rclpy.init()
    node = Speaker()
    rclpy.spin(node)
    rclpy.shutdown
'''