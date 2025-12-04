import SERVO
from machine import Pin,SPI,I2C,UART,ADC,Timer
import time
import PIO
import sdcard
import uos
import ujson
import utime
import LED
import BUZZER

class PIN:
    
    led_pin2=Pin(6)
    P_SW=Pin(39)
    L_Leg=Pin(3)
    L_Hat=Pin(4)
    R_Hat=Pin(34)
    R_Leg=Pin(36)

    LAD=Pin(32)
    
    LAD_ADC=Pin(46)
    LAD_PIO=Pin(40)

    ELE=Pin(28)
    ELE_ADC=Pin(47)
    ELE_PIO=Pin(41)
    BUZZER=Pin(37)
    
class CONFIG:
    TIME_OUT=10
    FILE_NAME="0419"
    LHSYS_DELAY=7

    BUZZER_INTERVAL=1.5
    BUZZER_SOUND_TIME=0.1

    USE_LHSYS=True
    
max_duty = 65535
spi =SPI(0,sck=Pin(18),mosi=Pin(19),miso=Pin(20))
cs_pin = Pin(21)
SDcard=sdcard.init(spi,cs_pin, 16, filename=CONFIG.FILE_NAME
                   ,time_out=10
                   ,flag_use=True)

SDcard.mkfile()
led2=LED.init(PIN.led_pin2,1000)

if SDcard._flag_init:
    led2.off()
else:
    led2.re_init(1000)
#print(SDcard._flag_init)
uart = UART(1, baudrate=115200, tx=Pin(8), rx=Pin(9))
data=[0]*6
buzzer = BUZZER.init(PIN.BUZZER)

LH_sys=SERVO.LH_SYS(p_sw   =PIN.P_SW
                    ,r_reg =PIN.R_Leg
                    ,l_reg =PIN.L_Leg
                    ,r_hat =PIN.R_Hat
                    ,l_hat =PIN.L_Hat
                    ,LHsys_delay=CONFIG.LHSYS_DELAY
                    ,flag_use=CONFIG.USE_LHSYS 
                    ,buzzer=PIN.BUZZER
                    ,buz_interval=CONFIG.BUZZER_INTERVAL
                    ,buz_sound_time=CONFIG.BUZZER_SOUND_TIME)

Ladder=SERVO.Ladder(servo_pin=PIN.LAD,adc_pin=PIN.LAD_ADC)

Elevator=SERVO.Elevator(servo_pin=PIN.ELE,adc_pin=PIN.ELE_ADC)

adc_ele=ADC(Pin(41))
adc_lad=ADC(Pin(40))



counter = 0

led=Pin(5,Pin.OUT)

while True:
    ele_adc_value = adc_ele.read_u16()
    lad_adc_value = adc_lad.read_u16()
    time.sleep_ms(1)
    counter += 1
    Ladder.mov()
    Elevator.mov()
    data[0]=ele_adc_value
    data[1]=lad_adc_value
    data[2]=Ladder._duty
    data[3]=Elevator._duty
    data[4]=SERVO.P_SW_VALUE
    data[5]=utime.ticks_ms()
    print(data)
    SDcard.write(data) #書き込み
    if counter > 50:
        data_str = ujson.dumps(data)
        uart.write(data_str)
        counter = 0
        led.toggle()
        if SDcard._flag_con:
            led2.off()
        else:
            led2.re_init(100)

    if SERVO.P_SW_VALUE == 1:  # P_SWが押されたら
        speed = uart.readline()
        if speed:
            try:
                speed = int(speed.strip())
                buzzer.sound(speed)
            except ValueError:
                print("Invalid speed value received:", speed)
        



    
    
"""
from machine import Pin,PWM
import time
import PIO

servo0 = PWM(Pin(12))
servo0.freq(50)
max_duty = 65535
servo0.duty_u16(int(max_duty*0.06))

servo1 = PWM(Pin(14))
servo1.freq(50)
servo1.duty_u16(int(max_duty*0.06))

pio=PIO.init(Pin(24),freq=120000)
pio2=PIO.init(Pin(8),id=1,freq=120000) #2つめのsmを起動するときはidを変える

while True:
    duty=pio.get_duty()
    duty2=pio2.get_duty()
    print(duty)
    print(duty2)
    time.sleep(0.1)





"""

