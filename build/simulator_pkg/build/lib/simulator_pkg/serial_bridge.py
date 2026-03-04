import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32
import serial
import time
import threading

class SerialBridge(Node):
    def __init__(self):
        super().__init__('serial_bridge')
        
        # 시리얼 포트 설정 (아두이노 포트에 맞게 수정)
        try:
            self.ser = serial.Serial('/dev/ttyACM0', 57600, timeout=1)
            self.get_logger().info(f"Serial port opened: /dev/ttyACM0")
        except Exception as e:
            self.get_logger().error(f"Failed to open serial port: {e}")
            self.ser = None

        # 시리얼 읽기 스레드 제어
        self._running = True
        self._reader_thread = threading.Thread(target=self._read_serial_loop, daemon=True)
        if self.ser is not None:
            self._reader_thread.start()
        
        # 구독자 생성
        self.steer_sub = self.create_subscription(
            Float32, 
            '/auto_steer_angle',
            self.steer_callback,
            10
        )
        
        self.throttle_sub = self.create_subscription(
            Float32,
            '/auto_throttle',
            self.throttle_callback,
            10
        )
        
        self.get_logger().info("Serial Bridge initialized and waiting for commands...")
    
    def steer_callback(self, msg):
        """스티어링 값 받아서 아두이노로 전송"""
        if self.ser is None:
            return
        
        steer_deg = msg.data
        # SA 명령: SA <각도>
        cmd = f"SA {steer_deg:.2f}\n"
        try:
            self.ser.write(cmd.encode())
            self.get_logger().info(f"TX: {cmd.strip()}")
        except Exception as e:
            self.get_logger().error(f"Serial write error (steering): {e}")
    
    def throttle_callback(self, msg):
        """스로틀 값 받아서 아두이노로 전송"""
        if self.ser is None:
            return
        
        throttle = msg.data
        # TH 명령: TH <값>
        cmd = f"TH {throttle:.2f}\n"
        try:
            self.ser.write(cmd.encode())
            self.get_logger().info(f"TX: {cmd.strip()}")
        except Exception as e:
            self.get_logger().error(f"Serial write error (throttle): {e}")

    def _read_serial_loop(self):
        """백그라운드에서 아두이노로부터 들어오는 시리얼 라인을 읽어 로그로 출력합니다."""
        while self._running:
            if self.ser is None:
                time.sleep(0.1)
                continue
            try:
                line = self.ser.readline()
                if not line:
                    continue
                try:
                    s = line.decode('utf-8', errors='ignore').strip()
                except Exception:
                    s = str(line)
                if s:
                    self.get_logger().info(f"RX: {s}")
            except Exception as e:
                self.get_logger().error(f"Serial read error: {e}")
                time.sleep(0.1)
    
    def destroy_node(self):
        # 스레드 정지 및 시리얼 포트 닫기
        self._running = False
        try:
            if hasattr(self, '_reader_thread') and self._reader_thread.is_alive():
                self._reader_thread.join(timeout=1.0)
        except Exception:
            pass
        if self.ser is not None:
            try:
                self.ser.close()
            except Exception:
                pass
        super().destroy_node()

def main(args=None):
    rclpy.init(args=args)
    node = SerialBridge()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
