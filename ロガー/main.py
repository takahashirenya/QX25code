import _thread
import time
from machine import Pin, I2C, SPI, UART
from time import sleep
import struct

from bno08x_i2c import *
import BME280
import bmp581
from gnss_spi import GNSS_SPI
import sdcard
from sdp610 import SDP610


# ---- セットアップ ----

# ------global変数定義とlock------
shared_data = []
lock = _thread.allocate_lock()

# -------I2C, SPI, UART起動--------

# i2c0はbmp581とbno085
I2C0_SDA = Pin(0)
I2C0_SCL = Pin(1)
i2c0 = I2C(0, scl=I2C0_SCL, sda=I2C0_SDA, freq=1000000, timeout=200000)

# i2c1はPCA9600とbme280
I2C1_SDA = Pin(30)
I2C1_SCL = Pin(31)
i2c1 = I2C(1, scl=Pin(31), sda=Pin(30), freq=100000, timeout=200000)

# spi1はGPS
spi1 = SPI(1, baudrate=1000000, polarity=0, phase=0, bits=8,
           sck=Pin(10), mosi=Pin(11), miso=Pin(8))
cs = Pin(9, Pin.OUT)
cs.value(1)

# spi0はSDcard
spi0 = SPI(0, sck=Pin(6), mosi=Pin(7), miso=Pin(4))
cs0_pin = Pin(5)

# UART起動
uart = UART(0, baudrate=115200, tx=Pin(32), rx=Pin(33))

# ------ センサー割り当て-------

# bmp581起動
bmp = bmp581.BMP581(i2c0)
bmp.pressure_oversample_rate = bmp581.OSR128
bmp.power_mode = bmp581.NON_STOP
_ = bmp.pressure

# bno085起動
bno = BNO08X_I2C(i2c0, debug=False)
print("BNO08x I2C connection : Done\n")

bno.enable_feature(BNO_REPORT_ACCELEROMETER)
bno.enable_feature(BNO_REPORT_LINEAR_ACCELERATION)
bno.enable_feature(BNO_REPORT_MAGNETOMETER)
bno.enable_feature(BNO_REPORT_GYROSCOPE)
bno.enable_feature(BNO_REPORT_ROTATION_VECTOR)
init_q = (-0.004821777, -0.05584717, 6.103516e-05, 0.9984131)  # 胴体を水平にした状態で測っておくこと。

print("BNO08x sensors enabling : Done\n")

cpt = 0

# PCA9600（SDP610）起動
sensor_addresses = [0x40, 0x44, 0x4f]
sensors = [SDP610(i2c1, address=addr) for addr in sensor_addresses]

T = 27
pito_ka = 0.000385
pito_k = pito_ka * (((T + 273.15) * 287) ** 0.5)

# bme280起動
bme280 = BME280.init(i2c1, time_out=10, flag_use=True)

# GPS起動
gnss = GNSS_SPI(spi1, cs)
time.sleep(2)
gnss.configure_output()
gnss.flush_garbage()

# SDカード起動
SDcard = sdcard.init(spi0, cs0_pin, 16, filename='logger', time_out=10, flag_use=True)
SDcard.mkfile()

start_time = time.ticks_ms()

# SMAコネクタつけたらこれも組み込む
# while True:
#     lines = gnss.read_gnss_data()
#     for line in lines:
#         print("GNRMC:", line)
#     time.sleep(1)

# ---------task1----------
# 送信と保存をするタスクここでGPSの値を取れたら、送信みたいにする。
def core0_task():
    global shared_data
    # uart = LoRa.LoRaBegin()
    # ConfigTreat.ConfigApply(uart)
    # time.sleep(0.5)
    # ConfigTreat.ConfigAllDisp(uart)

    while True:
        gps_data = []
        lines = gnss.read_gnss_data()
        for line in lines:
            gps_data =  line
            print(gps_data)
        lock.acquire()
        data_copy = shared_data.copy()
        lock.release()
        data_copy.append(gps_data)

        if data_copy and any(data_copy):
            # send.send(uart, data_copy)
            SDcard.write(data_copy)
        else:
            print("[core0] データ未更新 or 空")
        time.sleep(0.5)

# --------task2-----------
# センサーの値を読み取るタスク
def core1_task():
    global cpt
    global shared_data

    while True:
        time.sleep_ms(1)
        cpt += 1
        print("cpt", cpt)

        q_now = bno.quaternion
        q_corr = bno.quat_mult(q_now)
        R, P, Y = bno.quat_to_euler(q_corr)
        a_x, a_y, a_z = bno.linear_acceleration
        w_x, w_y, w_z = bno.gyro
        bme280.data()

        speed = "NaN"
        AoA = "NaN"
        AoS = "NaN"

        raw_values = []
        row = []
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
                if raw_values[0] < 0:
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

        received_data = ""
        received = uart.readline()
        elapsed = time.ticks_ms() - start_time

        if received is not None:
            try:
                received_data = received.decode("utf-8").strip()
                print("受信データ:", received_data)
            except Exception as e:
                print("デコードエラー:", e)
                print("生データ:", received)


        data = [
            0,
            elapsed,
            bme280.tmp,
            bme280.hum,
            bme280.pres,
            bmp.pressure,
            R, P, Y,
            a_x, a_y, a_z,
            w_x, w_y, w_z,
            speed, AoA ,AoS,
        ]

        if isinstance(received_data, (list, tuple)):
            data.extend(received_data)
        else:
            data.append(received_data)

        uart.write(str(speed) + "\n")

        lock.acquire()
        shared_data.append(data.copy())
        if len(shared_data) > 10:
            shared_data.pop(0)  # 先頭の古いデータを削除
        lock.release()

        print(data)

        if cpt == 10:
            bno.tare()
            cpt = 0

        time.sleep(0.1)

def main():
    # コア１とコア２の起動実行
    _thread.start_new_thread(core1_task, ())
    core0_task()

if __name__ == "__main__":
    main()

