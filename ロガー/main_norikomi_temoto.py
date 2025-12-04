from machine import Pin, UART
import time
import struct

import LoRa
import receive
import ConfigTreat


def main():
    # LoRa UART初期化（UART0: TX=GP0, RX=GP1）
    uart = LoRa.LoRaBegin()

    # LoRa設定適用
    ConfigTreat.ConfigApply(uart)
    time.sleep(0.5)
    ConfigTreat.ConfigAllDisp(uart)

    while True:
        try:
            # LoRaからのデータを受信（float型を想定）
            data = receive.recv(uart)  # 単一 float または list が返る

            if isinstance(data, list):
                for i, val in enumerate(data):
                    print(f"speed[{i}]:{val:.5f}")
            else:
                print(f"speed:{data:.5f}")

            time.sleep(0.1)

        except Exception as e:
            print("受信エラー:", e)
            time.sleep(0.5)


if __name__ == "__main__":
    main()

