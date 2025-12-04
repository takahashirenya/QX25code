#6/9 onとoffにself._period=0を追加した
#6/26  
"""  
from machine import Pin
import LED
import time

led_pin=Pin(25)

led=LED.init(led_pin,1000)
time.sleep(5)
led.re_init(100)
time.sleep(3)
led.on()
time.sleep(3)
led.off()
"""


from machine import Pin, Timer
import micropython

# 割り込み処理中の例外を作成するための設定です
micropython.alloc_emergency_exception_buf(100)

LED = None

def LED_Func(timer):
    global LED
    LED.toggle()

class init():
    def __init__(self,led_pin,period):
        global LED
        self._led=led_pin
        self._led.init(mode=Pin.OUT)
        self._period=period

        self.LED_Timer=Timer()


        LED=self._led

        self.LED_Timer.init(mode=Timer.PERIODIC,period=self._period, callback=LED_Func)

    def re_init(self,period):
        if self._period==period:
            pass
        else:
            self.LED_Timer.deinit()
            self._period=period
            self.LED_Timer.init(mode=Timer.PERIODIC,period=self._period, callback=LED_Func)

    def off(self):
        self.LED_Timer.deinit()
        self._period=0
        self._led.value(0)

    def on(self):
        self.LED_Timer.deinit()
        self._period=0
        self._led.value(1)



