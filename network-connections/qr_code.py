
import socket
import pygame
import qrcode


PORT = 8080


def get_local_ip():
    """Detect the computer's local network IP address."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    try:
        sock.connect(("192.0.2.1", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def get_controller_url():
    """Return the URL phones will use to connect."""
    return f"http://{get_local_ip()}:{PORT}"


def generate_qr_surface(size=220):
    """Generate a QR code as a Pygame Surface."""
    url = get_controller_url()

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )

    qr.add_data(url)
    qr.make(fit=True)

    image = qr.make_image(
        fill_color="black",
        back_color="white"
    ).convert("RGB")

    image = image.resize((size, size))

    surface = pygame.image.fromstring(
        image.tobytes(),
        image.size,
        "RGB"
    )

    return surface, url
---------