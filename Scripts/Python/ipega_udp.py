
import pygame
import socket
import json

# ==========================================
# CONFIGURACAO UDP
# ==========================================

IP_WSL = "172.31.40.76"
PORTA = 5005

sock = socket.socket(
    socket.AF_INET,
    socket.SOCK_DGRAM
)

# ==========================================
# CONFIGURACAO IPEGA
# ==========================================

pygame.init()
pygame.joystick.init()

if pygame.joystick.get_count() == 0:
    raise RuntimeError(
        "Controle IPEGA nao encontrado!"
    )

controle = pygame.joystick.Joystick(0)
controle.init()

print("Controle conectado:", controle.get_name())
print("Eixos:", controle.get_numaxes())
print("Botoes:", controle.get_numbuttons())
print("Destino:", IP_WSL, PORTA)

clock = pygame.time.Clock()

def eixo(indice):
    if indice < controle.get_numaxes():
        return controle.get_axis(indice)
    return 0.0

def botao(indice):
    if indice < controle.get_numbuttons():
        return controle.get_button(indice)
    return 0

# ==========================================
# LOOP PRINCIPAL
# ==========================================

try:

    while True:

        pygame.event.pump()

        dados = {
            "rt": botao(9),
            "lt": botao(8),
            "direcao": eixo(0),
            "camera_x": eixo(3),
            "camera_y": eixo(4)
        }

        mensagem = json.dumps(dados).encode("utf-8")

        sock.sendto(
            mensagem,
            (IP_WSL, PORTA)
        )

        clock.tick(50)

except KeyboardInterrupt:
    print("\nControle encerrado.")

finally:

    dados = {
        "rt": 0,
        "lt": 0,
        "direcao": 0,
        "camera_x": 0,
        "camera_y": 0
    }

    sock.sendto(
        json.dumps(dados).encode("utf-8"),
        (IP_WSL, PORTA)
    )

    sock.close()
    pygame.quit()
