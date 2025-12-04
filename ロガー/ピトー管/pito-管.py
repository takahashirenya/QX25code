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

# ヘッダーを書き込む（スピードを追加）
SDcard.write("timestamp,raw1,raw2,raw3,speed,AoA,AoS")

# I2Cバスの初期化
i2c = I2C(1, scl=Pin(31), sda=Pin(30), freq=100000)

# センサーのアドレス一覧
sensor_addresses = [0x40, 0x44, 0x4f]

# 各アドレスに対応するセンサーインスタンスを作成
sensors = [SDP610(i2c, address=addr) for addr in sensor_addresses]

T = 27
pito_ka = 0.000385
pito_k = pito_ka * (((T + 273.15) * 287) ** 0.5)

while True:
    row = []
    timestamp = time.ticks_ms()
    row.append(str(timestamp))
    print(timestamp)

    speed = "NaN"
    AoA = "NaN"
    AoS = "NaN"
    raw_values = []

    # --- 生データ取得 ---
    for idx, sensor in enumerate(sensors):
        try:
            raw = sensor.read_raw()
        except Exception as e:
            raw = None
        raw_values.append(raw)
        row.append(str(raw) if raw is not None else "NaN")

    # --- ここから計算部分 ---
    if raw_values[0] is not None:
        try:
            if raw_values[0] < 0 :
                speed = 0
            else:
                speed = pito_k * (raw_values[0] ** 0.5) + 0.822
        except Exception:
            speed = "NaN"

    speed_threshold = 1.0  # しきい値
    if speed == "NaN" or speed < speed_threshold:
        AoA = "NaN"
        AoS = "NaN"
    else:
        # AoA計算 (raw2)
        if raw_values[1] is not None:
            try:
                AoA_tare_a = 0.182
                AoA_tare_b = 0.169
                AoA_tare = ((speed - AoA_tare_b) / AoA_tare_a) ** 2

                AoA_step_a = 0.185
                AoA_step_b = 0.070
                AoA_step = ((speed - AoA_step_b) / AoA_step_a) ** 2

                if AoA_step == 0:
                    AoA = "NaN"
                else:
                    AoA = (raw_values[1] - AoA_tare) / AoA_step * 5
            except Exception:
                AoA = "NaN"
        # AoS計算 (raw3)
        if raw_values[2] is not None:
            try:
                AoS_tare = 0  # 必要ならここで適切な値を設定
                AoS_step_a = 0.179
                AoS_step_b = 0.034
                AoS_step = ((speed - AoS_step_b) / AoS_step_a) ** 2

                if AoS_step == 0:
                    AoS = "NaN"
                else:
                    AoS = (raw_values[2] - AoS_tare) / AoS_step * 5
            except Exception:
                AoS = "NaN"

    # rowへ書き込み
    row.append(str(speed))
    row.append(str(AoA))
    row.append(str(AoS))

    SDcard.write(",".join(row))
    print(row)
    print("-" * 40)
    time.sleep(0.1)

