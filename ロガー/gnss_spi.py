# gnss_spi.py
from machine import SPI, Pin
import time

def ubx_checksum(data):
    ck_a = 0
    ck_b = 0
    for b in data:
        ck_a = (ck_a + b) & 0xFF
        ck_b = (ck_b + ck_a) & 0xFF
    return bytes([ck_a, ck_b])

def build_cfg_msg(msg_class, msg_id, rate):
    body = bytes([0x06, 0x01, 3, 0, msg_class, msg_id, rate])
    ck = ubx_checksum(body[2:])
    return b'\xb5\x62' + body + ck

class GNSS_SPI:
    def __init__(self, spi, cs_pin):
        self.spi = spi
        self.cs = cs_pin
        self.cs.value(1)

    def send_cfg(self, cmd):
        self.cs.value(0)
        time.sleep_us(5)
        self.spi.write(cmd)
        time.sleep_us(5)
        self.cs.value(1)
        time.sleep_ms(100)

    def configure_output(self):
        cfg_commands = [
            build_cfg_msg(0xF0, 0x00, 0),  # GGA OFF
            build_cfg_msg(0xF0, 0x01, 0),  # GLL OFF
            build_cfg_msg(0xF0, 0x02, 0),  # GSA OFF
            build_cfg_msg(0xF0, 0x03, 0),  # GSV OFF
            build_cfg_msg(0xF0, 0x05, 0),  # VTG OFF
            build_cfg_msg(0xF0, 0x41, 0),  # TXT OFF
            build_cfg_msg(0xF0, 0x04, 1),  # RMC ON
        ]

        print("Sending GNSS output configuration...")
        for cmd in cfg_commands:
            self.send_cfg(cmd)
        print("Configuration complete.")

    def flush_garbage(self, duration_ms=5000):
        print("Flushing initial garbage...")
        start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), start) < duration_ms:
            self.cs.value(0)
            _ = self.spi.read(100)
            self.cs.value(1)
            time.sleep_ms(50)
        print("Now starting clean NMEA read...")

    def read_gnss_data(self):
        buffer = b''

        self.cs.value(0)
        data = self.spi.read(100)
        self.cs.value(1)

        buffer += data

        try:
            text = buffer.decode("ascii")
        except:
            return []

        lines = text.replace('\r\n', '\n').split('\n')

        if not text.endswith('\n'):
            # 最後が不完全なら残しておく
            buffer = lines[-1].encode()
            lines = lines[:-1]
        else:
            buffer = b''

        gnrmc_lines = []
        for line in lines:
            if line.startswith("$GNRMC"):
                gnrmc_lines.append(line)

        return gnrmc_lines

