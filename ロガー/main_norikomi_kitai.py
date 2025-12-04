from gnss import GNSS
import utime
from machine import freq

import sdcard
import time

import time
from machine import Pin, I2C, SPI,UART
from time import sleep 
import struct

import LoRa
import send
import ConfigTreat

from machine import Pin, SPI
import sdcard
import time

# SPIピンの設定（SPI0: SCK=GP18, MOSI=GP19, MISO=GP16）
spi = SPI(0, sck=Pin(6), mosi=Pin(7), miso=Pin(4))

cs = 5

# SDカード初期化
SDcard = sdcard.init(spi, cs, gbyte=1, filename="log_", time_out=10, flag_use=True)

# ファイル作成（/sd/log_1.txt, log_2.txt, ... となる）
SDcard.mkfile()

uart = LoRa.LoRaBegin() 
ConfigTreat.ConfigApply(uart)
time.sleep(0.5)
ConfigTreat.ConfigAllDisp(uart)


max_speed = 0
data = [ 0 , 0 ]

freq(250_000_000)

gnss = GNSS()
gnss.initialize()



while True:
    sentence = gnss.read_sentence()
    speed = gnss.extract_speed(sentence)
    
    if speed :
        data[0] = speed
        send.send(uart, data)
        if max_speed < speed and speed < 8:
            send.send(uart, data)
            max_speed = speed
            data[1] = max_speed
    SDcard.write(data)
    
    utime.sleep_ms(70)


