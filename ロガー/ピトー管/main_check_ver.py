from machine import I2C, Pin, SPI
from sdp610 import SDP610
import time
import sdcard

# SDカードのSPIとCS設定
spi = SPI(0, sck=Pin(6), mosi=Pin(7), miso=Pin(4))
cs = 5

# SDカード初期化とファイル作成
SDcard = sdcard.init(spi, cs, gbyte=1, filename="log_", time_out=10, flag_use=True)
SDcard.mkfile()

# ヘッダーを書き込む
SDcard.write("timestamp,raw1,raw2,raw3")

# I2Cバスの初期化
i2c = I2C(1, scl=Pin(31), sda=Pin(30), freq=100000)

# センサーのアドレス一覧（必要に応じて変更）
sensor_addresses = [0x40, 0x44, 0x4f]

# 各アドレスに対応するセンサーインスタンスを作成
sensors = [SDP610(i2c, address=addr) for addr in sensor_addresses]

while True:
    row = []
    timestamp = time.ticks_ms()
    row.append(str(timestamp))
    print(timestamp)

    for idx, sensor in enumerate(sensors):
        raw = sensor.read_raw()
        if raw is not None:
            print(f"Sensor {idx+1} (Address: {hex(sensor.address)}): Raw = {raw}")
            row.append(str(raw))
        else:
            row.append("NaN")
            print(f"Sensor {idx+1}: Error")

    # CSVとして1行を書き込む
    SDcard.write(",".join(row))

    print("-" * 40)
    time.sleep(0.1)

