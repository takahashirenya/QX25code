from machine import UART, Pin
import time

# UART0 を使用（TX=GP0, RX=GP1）
uart = UART(1, baudrate=9600, tx=Pin(8), rx=Pin(9))

# 自分の名前を定義（区別のため）
DEVICE_NAME = "PICO_A"  # ピコB側は "PICO_B" に変えるとわかりやすい

count = 0
while True:
    # 定期的に送信
    message = f"{DEVICE_NAME}: hello {count}\n"
    uart.write(message)
    count += 1
    time.sleep(1)

    # 受信処理
    while uart.any():
        received = uart.readline()
        if received:
            print("Received:", received.decode().strip())

