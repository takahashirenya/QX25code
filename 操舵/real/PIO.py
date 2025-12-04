#PIOをモジュール化した
#パルスが入力されていないOR値読み取り中は0を返す
#6/24 5th  
#8th 
""" 
from machine import Pin,PWM
import time
import PIO

servo0 = PWM(Pin(0))
servo0.freq(50)
max_duty = 65535
servo0.duty_u16(int(max_duty*0.4))

servo1 = PWM(Pin(1))
servo1.freq(50)
servo1.duty_u16(int(max_duty*0.6))

pio=PIO.init(Pin(2))
#pio2=PIO.init(Pin(3),id=1) #2つめのsmを起動するときはidを変える

while True:
    duty=pio.get_duty()
    #duty2=pio2.get_duty()
    print(duty)
    time.sleep(0.3)
"""
import rp2
from rp2 import asm_pio

@asm_pio()
def measure_duty():
    pull(block)
    mov(y, osr)

    label("mainloop")
    mov(x,y)

    label("wait_0")  #wait(0, gpio, 15)
    jmp(pin, "wait_0_loop")
    jmp(0, "wait_0_exit")
    label("wait_0_loop")
    jmp(0, "wait_0")
    label("wait_0_exit")

    label("wait_1")   #wait(1, gpio, 15)
    jmp(pin, "wait_1_exit")
    jmp(0, "wait_1")
    label("wait_1_exit")

    label("highloop")
    jmp(pin, "count")
    jmp(0, "exitloop")
    label("count")
    jmp(x_dec, "highloop")
    label("exitloop")

    mov(isr, x)    
    push(block)

    jmp(0,"mainloop")

class init():
    def __init__(self, pin,id=0,freq=5000):
        self._pin=pin
        self._id=id
        self._freq=freq #50HzのPWMのduty比見る際はfreq=5000
        self._sm = rp2.StateMachine(self._id, measure_duty, freq=self._freq, in_base=self._pin,jmp_pin=self._pin)
        self._sm.active(1)
        self._sm.put(100)
    
    def get_duty(self):
        if self._sm.rx_fifo()>0:
            self._v = self._sm.get()
            return (100-self._v+1)*0.2*2/20
        else:
            return 0








