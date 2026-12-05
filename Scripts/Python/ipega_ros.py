
import socket
import json
import time

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist


class IpegaROS(Node):

    def __init__(self):

        super().__init__('ipega_ros')

        # =====================================
        # PARAMETROS
        # =====================================

        self.PORTA = 5005

        self.VELOCIDADE_MAX = 1.0
        self.VELOCIDADE_RE = 0.5
        self.ANGULAR_MAX = 2.0

        self.DEADZONE = 0.08
        self.TIMEOUT = 0.5

        # =====================================
        # PUBLISHERS ROS 2
        # =====================================

        self.publisher = self.create_publisher(
            Twist,
            '/cmd_vel',
            10
        )

        self.publisher_camera = self.create_publisher(
            Twist,
            '/camera_control',
            10
        )

        # =====================================
        # SERVIDOR UDP
        # =====================================

        self.sock = socket.socket(
            socket.AF_INET,
            socket.SOCK_DGRAM
        )

        self.sock.bind(('0.0.0.0', self.PORTA))
        self.sock.setblocking(False)

        # =====================================
        # VARIAVEIS
        # =====================================

        self.ultimo_pacote = None
        self.conectado = False

        self.dados = {
            'rt': 0,
            'lt': 0,
            'direcao': 0.0,
            'camera_x': 0.0,
            'camera_y': 0.0
        }

        self.timer = self.create_timer(
            0.02,
            self.loop
        )

        self.get_logger().info(
            'Aguardando controle IPEGA...'
        )

    # =========================================
    # ZONA MORTA
    # =========================================

    def deadzone(self, valor):

        valor = max(-1.0, min(1.0, valor))

        if abs(valor) <= self.DEADZONE:
            return 0.0

        sinal = 1.0 if valor > 0 else -1.0

        return sinal * (
            (abs(valor) - self.DEADZONE)
            / (1.0 - self.DEADZONE)
        )

    # =========================================
    # RECEBER DADOS UDP
    # =========================================

    def receber_udp(self):

        while True:

            try:

                pacote, endereco = self.sock.recvfrom(
                    4096
                )

                dados = json.loads(
                    pacote.decode('utf-8')
                )

                rt = float(dados['rt'])
                lt = float(dados['lt'])
                direcao = float(dados['direcao'])

                camera_x = float(
                    dados.get('camera_x', 0.0)
                )

                camera_y = float(
                    dados.get('camera_y', 0.0)
                )

                if rt not in (0.0, 1.0):
                    continue

                if lt not in (0.0, 1.0):
                    continue

                if not all(
                    -1.0 <= x <= 1.0
                    for x in (
                        direcao,
                        camera_x,
                        camera_y
                    )
                ):
                    continue

                self.dados = {
                    'rt': rt,
                    'lt': lt,
                    'direcao': direcao,
                    'camera_x': camera_x,
                    'camera_y': camera_y
                }

                self.ultimo_pacote = time.monotonic()

                if not self.conectado:

                    self.conectado = True

                    self.get_logger().info(
                        f'IPEGA conectado: {endereco[0]}'
                    )

            except BlockingIOError:
                break

            except (ValueError, KeyError, TypeError):
                continue

    # =========================================
    # LOOP PRINCIPAL
    # =========================================

    def loop(self):

        self.receber_udp()

        msg = Twist()
        camera = Twist()

        # Timeout

        if (
            self.ultimo_pacote is None
            or time.monotonic() - self.ultimo_pacote
            > self.TIMEOUT
        ):

            if self.conectado:

                self.conectado = False

                self.get_logger().warning(
                    'Controle desconectado.'
                )

            self.publisher.publish(msg)
            self.publisher_camera.publish(camera)

            return

        # =====================================
        # ACELERACAO E RE
        # =====================================

        rt = self.dados['rt']
        lt = self.dados['lt']

        if rt and not lt:

            msg.linear.x = self.VELOCIDADE_MAX

        elif lt and not rt:

            msg.linear.x = -self.VELOCIDADE_RE

        else:

            msg.linear.x = 0.0

        # =====================================
        # DIRECAO
        # =====================================

        msg.angular.z = (
            -self.deadzone(self.dados['direcao'])
            * self.ANGULAR_MAX
        )

        # =====================================
        # CAMERA TERCEIRA PESSOA
        # =====================================

        camera.angular.z = self.deadzone(
            self.dados['camera_x']
        )

        camera.angular.y = self.deadzone(
            self.dados['camera_y']
        )

        # =====================================
        # PUBLICACAO
        # =====================================

        self.publisher.publish(msg)

        self.publisher_camera.publish(camera)


def main(args=None):

    rclpy.init(args=args)

    node = IpegaROS()

    try:

        rclpy.spin(node)

    except KeyboardInterrupt:

        pass

    finally:

        if rclpy.ok():

            node.publisher.publish(Twist())
            node.publisher_camera.publish(Twist())

        node.sock.close()
        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':

    main()
