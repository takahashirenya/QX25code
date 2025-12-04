#6/16 pitchの値を
#6/26 値確定
#7/18　値更新 

""" 
from machine import Pin, PWM
import BUZZER
import time

buzzer=BUZZER.init(Pin(0))
#pitch=音の高さ100~5000  period=周期(ms)

while True:
    buzzer.sound(8000)
    time.sleep(0.01)
"""


from machine import Pin, PWM,Timer
import micropython
from utime import sleep

micropython.alloc_emergency_exception_buf(100)

class CONS():
    #7/18
    PITCH_HIGH=4700
    PITCH_LOW =1000

    FAST_high=12
    FAST_low =11.5
    SLOW_high=9.5
    SLOW_low =6

    PERIOD_MINI=100
    PERIOD_MAX =500


BUZZER_PIN=None
FLAG_PROCESS=False
DUTY=10000  #音の大きさ、このぐらいで最大になる
PITCH=0     #音の高さ、100~5000(freq)
BuzzerStopTimer=Timer()

#ブザーのパルスを止める
def sound_stop(timer):
    global FLAG_PROCESS
    global BUZZER_PIN
    BUZZER_PIN.deinit()
    FLAG_PROCESS=False


#ブザーを鳴らす
def sound_buzzer(timer):
    global BUZZER_PIN,BuzzerStopTimer

    BUZZER_PIN.freq(PITCH)
    BUZZER_PIN.duty_u16(DUTY)

    BuzzerStopTimer.init(mode=Timer.ONE_SHOT, period=100, callback=sound_stop)

class init:
    def __init__(self,pin):
        global BUZZER_PIN,DUTY
        self._pin=pin
        self._buzzer=PWM(self._pin)
        self.duty=10000 #音の大きさ、このぐらいで最大になる
        self.period=0   #音を鳴らす周期
        self.timer=Timer()
        self._val=0
        
        BUZZER_PIN=self._buzzer
        DUTY=self.duty

    #pitch=音の高さ100~5000  period=周期(ms)
    def sound(self,val):
        self._val=val
        if FLAG_PROCESS:
            self.sound_condct()
        else:
            self.sound_condct()


    def sound_condct(self):
        global FLAG_PROCESS,PITCH

        if self._val>CONS.FAST_low:
            PITCH=CONS.PITCH_HIGH
            self.period=self.calc_fast_period()
            FLAG_PROCESS=True
            #print(self.period)
            self.timer.init(mode=Timer.ONE_SHOT, period=self.period, callback=sound_buzzer)

        if CONS.SLOW_high<=self._val<=CONS.FAST_low:
            pass

        if CONS.SLOW_low<self._val<CONS.SLOW_high:
            PITCH=CONS.PITCH_LOW
            self.period=self.calc_slow_period()
            FLAG_PROCESS=True
            #print(self.period)
            self.timer.init(mode=Timer.ONE_SHOT, period=self.period, callback=sound_buzzer)
        
        if self._val<CONS.SLOW_low:
            pass

    def calc_fast_period(self):
        if self._val>=CONS.FAST_high:
            return CONS.PERIOD_MINI
        v=(self._val-CONS.FAST_low)/(CONS.FAST_high-CONS.FAST_low)
        period=(CONS.PERIOD_MAX-CONS.PERIOD_MINI)*(1-v)+CONS.PERIOD_MINI
        return int(period)
    
    def calc_slow_period(self):
        if self._val<CONS.SLOW_low:
            return CONS.PERIOD_MINI
        v=(self._val-CONS.SLOW_low)/(CONS.SLOW_high-CONS.SLOW_low)
        period=(CONS.PERIOD_MAX-CONS.PERIOD_MINI)*v+CONS.PERIOD_MINI
        return int(period)


