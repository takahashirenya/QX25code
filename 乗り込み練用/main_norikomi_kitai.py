import time
from machine import Pin, I2C, SPI,UART
from time import sleep 
import struct

from gnss_spi import GNSS_SPI

import LoRa
import send
import receive
import ConfigTreat

spi1 = SPI(1, baudrate=1000000, polarity=0, phase=0, bits=8,
          sck=Pin(10), mosi=Pin(11), miso=Pin(8))
cs = Pin(9, Pin.OUT)
cs.value(1)

gnss = GNSS_SPI(spi1, cs)
time.sleep(2)
gnss.configure_output()
gnss.flush_garbage()


def extract_speed_ms(rmc_line):
    try:
        parts = rmc_line.split(',')
        if len(parts) > 7 and parts[7]:  # 7番目がspeed in knots
            speed_knots = float(parts[7])
            speed_ms = speed_knots * 0.514444  # 1 knot = 0.514444 m/s
            return float(speed_ms)
    except:
        pass
    return 0.0  # 明示的に float 型で返す


uart = LoRa.LoRaBegin() 
ConfigTreat.ConfigApply(uart)
time.sleep(0.5)
ConfigTreat.ConfigAllDisp(uart)

print("Reading RMC data...\n")

while True:
    rmc_data = gnss.read_gnss_data()
    for line in rmc_data:
        speed = extract_speed_ms(line)
        print("Speed: {:.2f} m/s".format(speed))
        send.send(uart, speed)
    time.sleep(0.1)
