from machine import Pin
from time import sleep 
from machine import UART
import struct
import time

import LoRa
import send
import receive
import ConfigTreat



def main():
    uart = LoRa.LoRaBegin()

    ConfigTreat.ConfigApply(uart)
    time.sleep(0.5)
    ConfigTreat.ConfigAllDisp(uart)

    while True:
        # ここで payload を作る！
        payload = [1, 2, 3, 4, 5]  # ←送りたいデータをここに書く

        send.send(uart, payload)  # payloadを渡して送信！

        time.sleep(1)

if __name__ == "__main__":
    main()

