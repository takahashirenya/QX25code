#time_out,flag_use,flag_init,flag_connを追加した
#動作確認済み5/15
#6/16 rangeをなくした
#6/26

"""
from machine import Pin, I2C
import BME280
import time

data=[0]*3

i2c_0= I2C(0, scl=Pin(1), sda=Pin(0), freq=100000)
bme280=BME280.init(i2c_0,time_out=10
                   ,flag_use=True)

#print(bme280._flag_init)

while True:
    bme280.data()
    data[0]=bme280.tmp
    data[1]=bme280.hum
    data[2]=bme280.pres
    print(data)
    time.sleep(1)
"""

import time
from machine import I2C

DEFAULT_PORT = 0x76

class uncompensated_readings:
    def __init__(self, block):
        self._block = block
        self.pressure = (block[0] << 16 | block[1] << 8 | block[2]) >> 4
        self.temperature = (block[3] << 16 | block[4] << 8 | block[5]) >> 4
        self.humidity = block[6] << 8 | block[7]

class compensated_readings:
    def __init__(self, raw_readings, compensation_params):
        self._comp = compensation_params
        self.uncompensated = raw_readings
        self.temperature = self.__tfine(self.uncompensated.temperature)
        self.humidity = self.__calc_humidity(self.uncompensated.humidity,
                                             self.uncompensated.temperature)
        self.pressure = self.__calc_pressure(self.uncompensated.pressure,
                                             self.uncompensated.temperature)

    def __tfine(self,t):
        v1 = (t / 16384.0 - self._comp.dig_T1 / 1024.0) * self._comp.dig_T2
        v2 = (t / 131072.0 - self._comp.dig_T1 / 8192.0) * (t / 131072.0 - self._comp.dig_T1 / 8192.0) * self._comp.dig_T3
        t_fine = v1 + v2
        temp = t_fine / 5120.0
        return temp #value51.23=51.23DegC

    def __calc_humidity(self, h, t):
        humid = self.__tfine(t) - 76800.0
        if humid != 0:
            humid = (h - (self._comp.dig_H4 * 64.0 + self._comp.dig_H5/16384.0 * humid)) * (self._comp.dig_H2 / 65536.0 * (1.0 + self._comp.dig_H6 / 67108864.0 * humid * (1.0 + self._comp.dig_H3 / 67108864.0 * humid)))
        else:
            return 0
        humid = humid * (1.0 - self._comp.dig_H1 * humid / 524288.0)
        if humid > 100.0:
            humid = 100.0
        elif humid < 0.0:
            humid = 0.0
        return humid #value46.332=46.332%

    def __calc_pressure(self, p, t):
        press = 0.0
        v1 = (self.__tfine(t) / 2.0) - 64000.0
        v2 = (((v1 / 4.0) * (v1 / 4.0)) / 2048) * self._comp.dig_P6
        v2 = v2 + ((v1 * self._comp.dig_P5) * 2.0)
        v2 = (v2 / 4.0) + (self._comp.dig_P4 * 65536.0)
        v1 = (((self._comp.dig_P3 * (((v1 / 4.0) * (v1 / 4.0)) / 8192)) / 8)  + ((self._comp.dig_P2 * v1) / 2.0)) / 262144
        v1 = ((32768 + v1) * self._comp.dig_P1) / 32768
        if v1 == 0:
            return 0
        press = ((1048576 - p) - (v2 / 4096)) * 3125
        if press < 0x80000000:
            press = (press * 2.0) / v1
        else:
            press = (press / v1) * 2
        v1 = (self._comp.dig_P9 * (((press / 8.0) * (press / 8.0)) / 8192.0)) / 4096
        v2 = ((press / 4.0) * self._comp.dig_P8) / 8192.0
        press = (press + ((v1 + v2 + self._comp.dig_P7) / 16.0)) / 100
        return press #value963.862=963.82hPa

class params:
    pass

class reader:

    def __init__(self, i2, address):
        self._i2 = i2
        self._address = address

    def unsigned_char(self, register):
        return int.from_bytes(self._i2.readfrom_mem(self._address,register,1),'big')

    def signed_char(self, register):
        char=self.unsigned_char(register)
        if char & 0x80:
            return (-char ^ 0xFF) + 1
        else:
            return char

    def unsigned_short(self,register):
        bytes=self._i2.readfrom_mem(self._address,register,2)
        return (bytes[1] << 8) | bytes[0]

    def signed_short(self, register):
        bytes=self.unsigned_short(register)
        if bytes & 0x8000:
            return (-bytes ^ 0xFFFF) + 1
        else:
            return bytes
    
    def convert_signed_short(self,byte):
        if byte & 0x800:
            return (-byte ^ 0xFFF) + 1
        else:
            return byte

def load_calibration_params(i2, address=DEFAULT_PORT):
    read = reader(i2, address)
    compensation_params = params()

    # Temperature trimming params
    compensation_params.dig_T1 = read.unsigned_short(0x88)
    compensation_params.dig_T2 = read.signed_short(0x8A)
    compensation_params.dig_T3 = read.signed_short(0x8C)

    # Pressure trimming params
    compensation_params.dig_P1 = read.unsigned_short(0x8E)
    compensation_params.dig_P2 = read.signed_short(0x90)
    compensation_params.dig_P3 = read.signed_short(0x92)
    compensation_params.dig_P4 = read.signed_short(0x94)
    compensation_params.dig_P5 = read.signed_short(0x96)
    compensation_params.dig_P6 = read.signed_short(0x98)
    compensation_params.dig_P7 = read.signed_short(0x9A)
    compensation_params.dig_P8 = read.signed_short(0x9C)
    compensation_params.dig_P9 = read.signed_short(0x9E)

    # Humidity trimming params
    compensation_params.dig_H1 = read.unsigned_char(0xA1)
    compensation_params.dig_H2 = read.signed_short(0xE1)
    compensation_params.dig_H3 = read.unsigned_char(0xE3)

    e4 = read.unsigned_char(0xE4)
    e5 = read.unsigned_char(0xE5)
    e6 = read.unsigned_char(0xE6)

    compensation_params.dig_H4 = read.convert_signed_short(e4 << 4 | e5 & 0x0F)
    compensation_params.dig_H5 = read.convert_signed_short(((e5 >> 4) & 0x0F) | (e6 << 4))
    compensation_params.dig_H6 = read.signed_char(0xE7)

    return compensation_params

class init:
    def __init__(self,i2,flag_use=True,time_out=1,address=DEFAULT_PORT):
        self._flag_use=flag_use
        self._flag_init=False
        self._flag_con=False
        self._time_out=time_out

        self.hum=0
        self.pres=0
        self.tmp=0

        self._i2 = i2
        self.address = address
        self.mode = 0b11 # forced
        self.t_oversampling = 1
        self.h_oversampling = 1
        self.p_oversampling = 1
        self.ctrl_hum_reg  = bytearray(1)
        self.ctrl_meas_reg = bytearray(1)
        self.ctrl_hum_reg[0]=self.h_oversampling
        self.ctrl_meas_reg[0] =self.t_oversampling << 5 | self.p_oversampling << 2 | self.mode

        if self._flag_use:
            for i in range(self._time_out):
                try:
                    i2.writeto_mem(address, 0xF2, self.ctrl_hum_reg)  # ctrl_hum
                    i2.writeto_mem(address, 0xF4, self.ctrl_meas_reg)  # ctrl
                    self.compensation_params=load_calibration_params(self._i2,self.address)
                    self._flag_init=True
                    break
                except:
                    print("BME280:INIT ERROR")
                    time.sleep_ms(10)
        else:
            print("BME280:USE ERROR")

    def data(self):
        self._flag_con=False
        if self._flag_init:
            try:
                block = self._i2.readfrom_mem(self.address, 0xF7, 8)
                raw_data = uncompensated_readings(block)
                compensated_data=compensated_readings(raw_data, self.compensation_params)
                self.hum=compensated_data.humidity
                self.pres=compensated_data.pressure
                self.tmp=compensated_data.temperature
                self._flag_con=True
            except:
                print("BME280:CONN ERROR")
                self.hum=0
                self.pres=0
                self.tmp=0
                self._flag_con=False




