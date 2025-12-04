from machine import SPI, Pin
import time

# --- UBXチェックサム計算 ---
def ubx_checksum(data):
    ck_a = 0
    ck_b = 0
    for b in data:
        ck_a = (ck_a + b) & 0xFF
        ck_b = (ck_b + ck_a) & 0xFF
    return bytes([ck_a, ck_b])

# --- CFG-MSGコマンド作成 ---
def build_cfg_msg(msg_class, msg_id, rate):
    # rate: 0=OFF, 1=ON
    body = bytes([0x06, 0x01, 3, 0, msg_class, msg_id, rate])
    ck = ubx_checksum(body[2:])  # Class, ID, Rateからチェックサム計算
    return b'\xb5\x62' + body + ck

# --- SPI初期化 ---
spi = SPI(1, baudrate=1000000, polarity=0, phase=0, bits=8,
          sck=Pin(10), mosi=Pin(11), miso=Pin(8))
cs = Pin(9, Pin.OUT)
cs.value(1)

print("Waiting for GNSS to power up...")
time.sleep(2)  # GNSSモジュール起動待ち

# --- GNSS設定送信 (GNRMC以外OFFにする) ---
cfg_commands = [
    build_cfg_msg(0xF0, 0x00, 0),  # GGA OFF
    build_cfg_msg(0xF0, 0x01, 0),  # GLL OFF
    build_cfg_msg(0xF0, 0x02, 0),  # GSA OFF
    build_cfg_msg(0xF0, 0x03, 0),  # GSV OFF
    build_cfg_msg(0xF0, 0x05, 0),  # VTG OFF
    build_cfg_msg(0xF0, 0x41, 0),  # TXT OFF
    build_cfg_msg(0xF0, 0x04, 1),  # RMC ON
]

def send_cfg(cmd):
    cs.value(0)
    time.sleep_us(5)
    spi.write(cmd)
    time.sleep_us(5)
    cs.value(1)
    time.sleep_ms(100)  # GNSS内部処理待ち

print("Sending GNSS output configuration...")
for cmd in cfg_commands:
    send_cfg(cmd)

print("Configuration complete. Flushing initial garbage...")

# --- 最初のゴミデータ捨てる ---
start = time.ticks_ms()
while time.ticks_diff(time.ticks_ms(), start) < 5000:  # 5秒間捨てる
    cs.value(0)
    _ = spi.read(100)
    cs.value(1)
    time.sleep_ms(50)

print("Now starting clean NMEA read...")

# --- バッファ用 ---
buffer = b''

# --- 本番：きれいなデータを読み続ける ---
while True:
    cs.value(0)
    data = spi.read(100)
    cs.value(1)

    buffer += data

    try:
        text = buffer.decode("ascii")
    except:
        buffer = b''
        continue

    lines = text.replace('\r\n', '\n').split('\n')

    if not text.endswith('\n'):
        buffer = lines[-1].encode()
        lines = lines[:-1]
    else:
        buffer = b''

    for line in lines:
        if line.startswith("$GNRMC"):
            print("GNRMC:", line)

    time.sleep(1)
