#5/28　脚蓋動作試験用 
#5/28の角度だし結果
#6/14 LHsys.data()を追加した
#6/18 ブザーの処理をなくした  
#6/24 5th
#7/17 ジョイスティックの丸め込みをした
#7/17 脚蓋を順番にしまるようにした
#7/18 ラダー、エレベータ修正、脚の時間差格納、ブザーのtimer化
#8th mainとサーボのみ8th  のこりは5th

"""
import SERVO
from machine import Pin
import time

class PIN:
    P_SW=Pin(26)
    L_Leg=Pin(6)
    L_Hat=Pin(8)
    R_Hat=Pin(23)
    R_Leg=Pin(25)

    LAD=Pin(17)
    LAD_ADC=Pin(27)

    ELE=Pin(10)
    ELE_ADC=Pin(28)

LH_sys=SERVO.LH_SYS(p_sw   =PIN.P_SW
                    ,r_reg =PIN.R_Leg
                    ,l_reg =PIN.L_Leg
                    ,r_hat =PIN.R_Hat
                    ,l_hat =PIN.L_Hat
                    ,LHsys_delay=1
                    ,flag_use=True )

Ladder=SERVO.Ladder(servo_pin=PIN.LAD
                    ,adc_pin =PIN.LAD_ADC)

Elevator=SERVO.Ladder(servo_pin=PIN.ELE
                    ,adc_pin =PIN.ELE_ADC)

while True:
    Ladder.mov()
    Elevator.mov()
    time.sleep(0.01)
"""

from machine import Pin,PWM,ADC,Timer

max_duty = 65535
FLAG_TAIL_CONTROL=True
FLAG_ELE_MODE=True

class DUTY:
    #7/20 尾翼角度だし
    R_HATCH_OPEN=0.09555
    R_HATCH_CLOSE=0.07445

    L_HATCH_OPEN=0.09500
    L_HATCH_CLOSE=0.07325

    R_LEG_INIT=0.08115#0.08075#
    R_LEG_FIRST=0.06375#0.06255#
    R_LEG_SECOND=0.04645#0.04645

    L_LEG_INIT=0.07125
    L_LEG_FIRST=0.08915#0.08895#
    L_LEG_SECOND=0.10675#0.11485#

    ELE_REVERSAL_FLAG=True
    ELE_MAX_0=0.09515#0.10155
    ELE_MIN_0=0.05085#0.04815
    ELE_NEU_0=0.07145

    ELE_MAX_1=0.09515#0.10155
    ELE_MIN_1=0.05085#0.04815
    ELE_NEU_1=0.07145

    LAD_REVERSAL_FLAG=True
    LAD_MAX=0.09215#0.09035
    LAD_MIN=0.06245#0.06085
    LAD_NEU=0.07725#0.072
    
#読み取ったADCの値からduty比を算出する
class ADC_to_duty:
    def __init__(self,max,min,neu,reversal,ADC_max,ADC_min,no_reac=50):
        self.ADC_max=ADC_max
        self.ADC_min=ADC_min
        self.max=max
        self.min=min
        self.neu=neu
        self.rev_flag=reversal
        self.n_reac=no_reac/200 #反応しない範囲を%で指定する10%なら±5％動かない

    #読み取ったADCの値を-1~1に正規化、反転フラグがtrueなら値反転
    def ADC_Normalization(self):
        if self.rev_flag:
            reversal=-1
        else:
            reversal=1

        if self.original_v>self.ADC_max:
            self.v=1*reversal
        if self.original_v<self.ADC_min:
            self.v=-1*reversal
        if self.ADC_min<=self.original_v<=self.ADC_max:
            #self.v=(self.original_v/self.ADC_max-0.5)*2*reversal
            self.v=((self.original_v-self.ADC_min)/(self.ADC_max-self.ADC_min)-0.5)*2*reversal #-1~1に正規化
        self.v_sign=self.v/abs(self.v)

    #直線上での値を-1~1で返す
    def linearization(self):
        if -self.n_reac<=self.v <=self.n_reac:
            self.re_v=0
        else:
            self.re_v=self.v_sign*(1-(abs(self.v)-1)*(self.n_reac-1))
    
    def soomthlinearization(self):
        if -self.n_reac <= self.v <= self.n_reac:
            self.re_v = 0
        else:
            if self.v > 0:
                # 正のデッドゾーンを超えた場合
                self.re_v = (self.v - self.n_reac) / (1 - self.n_reac)
            else:
                # 負のデッドゾーンを超えた場合
                self.re_v = (self.v + self.n_reac) / (1 - self.n_reac)

    #曲線上での値を-1~1で返す
    def quadratic_curve(self):
        if -self.n_reac <= self.v <= self.n_reac:
            self.re_v = 0
        else:
            self.re_v = self.v_sign * (abs(self.v) - self.n_reac) ** 2 / (1 - self.n_reac) ** 2

        # -1〜1に収めた後、0.1刻みにする
        self.re_v = round(self.re_v * 10) / 10


    #-1~1を受け取り適切なデューティー比を計算
    def val_to_duty(self):
        if self.re_v>0:
            self.dig=(self.max-self.neu)*self.re_v+self.neu
        elif self.re_v<0:
            self.dig=(self.neu-self.min)*self.re_v+self.neu
        else:
            self.dig=self.neu
        return self.dig

    #ADCの読み取り値からduty比を算出する
    def trans(self,ADC_read):
        self.original_v=ADC_read
        self.ADC_Normalization() #正規化
        self.soomthlinearization() #線形化
        #self.quadratic_curve()  #曲線化
        return self.val_to_duty()

#脚蓋サーボ用のクラス、plusで指定したduty比の角度まで動いてくれる
class SERVO_BASE:
    def __init__(self, pin, max, min, freq=50):
        self._pin = pin              # PWM信号を出力するピン番号
        self._max = max              # サーボの最大位置（制限値）
        self._min = min              # サーボの最小位置（制限値）
        self._freq = freq            # PWM信号の周波数（デフォルト50Hz）
        self._current_dig = 0        # 現在のサーボ位置を記録（0で初期化）
        self.PWM = PWM(self._pin)    # 指定ピンにPWM機能を割り当てる
        self.PWM.freq(self._freq)    # PWM周波数を設定（一般的なサーボは50Hz）

    # dig という引数で渡された値が範囲外（_maxや_minを超える）なら、制限値に丸めます。
    def plus(self,dig):
        
        if dig>self._max:
            self.dig=self._max
        elif dig <self._min:
            self.dig=self._min
        else:
            self.dig=dig

        if self.dig==self._current_dig:
            pass
        else:
            self.PWM.duty_u16(int(max_duty*dig))
            self._current_dig=self.dig

class Ladder_wl(SERVO_BASE):
    def __init__(self, servo_pin,freq=50):
        self._duty=DUTY.LAD_NEU
        super().__init__(pin=servo_pin
                         ,max=DUTY.LAD_MAX
                         ,min=DUTY.LAD_MIN)

        self.duty_calc=ADC_to_duty(max=DUTY.LAD_MAX
                                   ,min=DUTY.LAD_MIN
                                   ,neu=DUTY.LAD_NEU
                                   ,reversal=DUTY.LAD_REVERSAL_FLAG
                                   ,ADC_max=64000
                                   ,ADC_min=4000)
        
        self.plus(dig=self._duty)

    def mov(self,adc_wl):
        if FLAG_TAIL_CONTROL:
            self.ADC_read=adc_wl
            self._duty=self.duty_calc.trans(self.ADC_read)
            self.plus(self._duty)
        else:
            self.plus(DUTY.LAD_NEU)

class Elevator_wl(SERVO_BASE):
    def __init__(self, servo_pin,freq=50):
        self._duty=DUTY.ELE_NEU_0
        super().__init__(pin=servo_pin
                         ,max=max(DUTY.ELE_MAX_0,DUTY.ELE_MAX_1)
                         ,min=min(DUTY.ELE_MIN_0,DUTY.ELE_MIN_1))

        self.duty_calc_0=ADC_to_duty(max=DUTY.ELE_MAX_0
                                   ,min=DUTY.ELE_MIN_0
                                   ,neu=DUTY.ELE_NEU_0
                                   ,reversal=DUTY.ELE_REVERSAL_FLAG
                                   ,ADC_max=49300
                                   ,ADC_min=19300
                                   ,no_reac=20)
        
        self.duty_calc_1=ADC_to_duty(max=DUTY.ELE_MAX_1
                                   ,min=DUTY.ELE_MIN_1
                                   ,neu=DUTY.ELE_NEU_1
                                   ,reversal=DUTY.ELE_REVERSAL_FLAG
                                   ,ADC_max=49300
                                   ,ADC_min=19300
                                   ,no_reac=20)
        
        self.plus(dig=self._duty)


    def mov(self,adc_wl):
        if FLAG_TAIL_CONTROL:
            self.ADC_read=adc_wl
            if FLAG_ELE_MODE:
                self._duty=self.duty_calc_0.trans(self.ADC_read)
            else:
                self._duty=self.duty_calc_1.trans(self.ADC_read)
            self.plus(self._duty)
        else:
            if FLAG_ELE_MODE:
                self.plus(DUTY.ELE_NEU_0)
            else:
                self.plus(DUTY.ELE_NEU_1)

class Ladder(SERVO_BASE):
    def __init__(self, servo_pin,adc_pin,freq=50):
        self._adc=adc_pin
        self._ADC=ADC(self._adc)
        self._duty=DUTY.LAD_NEU

        super().__init__(pin=servo_pin
                         ,max=DUTY.LAD_MAX
                         ,min=DUTY.LAD_MIN)

        self.duty_calc=ADC_to_duty(max=DUTY.LAD_MAX
                                   ,min=DUTY.LAD_MIN
                                   ,neu=DUTY.LAD_NEU
                                   ,reversal=DUTY.LAD_REVERSAL_FLAG
                                   ,ADC_max=65000
                                   ,ADC_min=400)
        
        self.plus(dig=self._duty)

    def mov(self):
        if FLAG_TAIL_CONTROL:
            self.ADC_read=self._ADC.read_u16()
            self._duty=self.duty_calc.trans(self.ADC_read)
            self.plus(self._duty)
        else:
            self.plus(DUTY.LAD_NEU)

class Elevator(SERVO_BASE):
    def __init__(self, servo_pin,adc_pin,freq=50):
        self._adc=adc_pin
        self._ADC=ADC(self._adc)
        self._duty=DUTY.ELE_NEU_0

        super().__init__(pin=servo_pin
                         ,max=max(DUTY.ELE_MAX_0,DUTY.ELE_MAX_1)
                         ,min=min(DUTY.ELE_MIN_0,DUTY.ELE_MIN_1))

        self.duty_calc_0=ADC_to_duty(max=DUTY.ELE_MAX_0
                                   ,min=DUTY.ELE_MIN_0
                                   ,neu=DUTY.ELE_NEU_0
                                   ,reversal=DUTY.ELE_REVERSAL_FLAG
                                   ,ADC_max=49300
                                   ,ADC_min=19300
                                   ,no_reac=20)
        
        self.duty_calc_1=ADC_to_duty(max=DUTY.ELE_MAX_1
                                   ,min=DUTY.ELE_MIN_1
                                   ,neu=DUTY.ELE_NEU_1
                                   ,reversal=DUTY.ELE_REVERSAL_FLAG
                                   ,ADC_max=49300
                                   ,ADC_min=19300
                                   ,no_reac=20)
        
        self.plus(dig=self._duty)


    def mov(self):
        if FLAG_TAIL_CONTROL:
            self.ADC_read=self._ADC.read_u16()
            if FLAG_ELE_MODE:
                self._duty=self.duty_calc_0.trans(self.ADC_read)
            else:
                self._duty=self.duty_calc_1.trans(self.ADC_read)
            self.plus(self._duty)
        else:
            if FLAG_ELE_MODE:
                self.plus(DUTY.ELE_NEU_0)
            else:
                self.plus(DUTY.ELE_NEU_1)

#エレベーターを固定舵角にするかどうか、２５では使わない予定
class Tail_SW():
    def __init__(self,tail_sw):
        self._tail_sw=tail_sw
        self._tail_sw.init(mode=Pin.IN,pull=Pin.PULL_UP)
        self._sw_count=0
        self._sw_val=0
        self._sw_val_old=0
        self._sw_val_new=0
        self._flag_tail_control=True
        self._flag_ele_mode=True
        self._mode=1
        self._mode_before=0

        if self._tail_sw.value()==1:
            self._mode=1
            self._sw_val_old=1
        else:
            self._mode=0
        self.mode()

    def mode(self):
        if self._mode>3:
            self._mode=0
        if self._sw_val==0 and self._mode==1:
            self._mode=0
        if self._sw_val==0 and self._mode==3:
            self._mode=0
        if self._sw_val==1 and self._mode==0:
            self._mode=1
        if self._sw_val==1 and self._mode==2:
            self._mode=1
        
        if self._mode != self._mode_before:
            if self._mode==0:
                self.mode_0()
            if self._mode==1:
                self.mode_1()
            if self._mode==2:
                self.mode_2()
            if self._mode==3:
                self.mode_3()
            self._mode_before=self._mode
        else:
            pass

    def mode_0(self):
        global FLAG_TAIL_CONTROL,FLAG_ELE_MODE
        self._flag_tail_control=True
        self._flag_ele_mode=True
        FLAG_TAIL_CONTROL=self._flag_tail_control
        FLAG_ELE_MODE=self._flag_ele_mode

    def mode_1(self):
        global FLAG_TAIL_CONTROL,FLAG_ELE_MODE
        self._flag_tail_control=True
        self._flag_ele_mode=False
        FLAG_TAIL_CONTROL=self._flag_tail_control
        FLAG_ELE_MODE=self._flag_ele_mode

    def mode_2(self):
        global FLAG_TAIL_CONTROL,FLAG_ELE_MODE
        self._flag_tail_control=False
        self._flag_ele_mode=True
        FLAG_TAIL_CONTROL=self._flag_tail_control
        FLAG_ELE_MODE=self._flag_ele_mode

    def mode_3(self):
        global FLAG_TAIL_CONTROL,FLAG_ELE_MODE
        self._flag_tail_control=False
        self._flag_ele_mode=False
        FLAG_TAIL_CONTROL=self._flag_tail_control
        FLAG_ELE_MODE=self._flag_ele_mode
    
    def data(self):
        self._sw_val_new=self._tail_sw.value()

        if self._sw_val_old==self._sw_val_new:
            self._sw_count+=1
        else:
            self._sw_count=0
        
        self._sw_val_old=self._sw_val_new

        if self._sw_count==7:
            self._sw_count=0
            
            if self._sw_val != self._sw_val_new:
                self._mode+=1
                self._sw_val=self._sw_val_new
                self.mode()
            else:
                pass

class LH_SYS:

    P_SW_Timer=Timer()
    Leg_Timer=Timer()
    Hat_Timer=Timer()
    LH_Finish_Timer=Timer()
    P_BUZZER_Timer=Timer()

    def __init__(self,p_sw,r_reg,l_reg,r_hat,l_hat,LHsys_delay,flag_use,buzzer,buz_interval,buz_sound_time):
        global R_LEG,L_LEG,R_HAT,L_HAT,P_SW,LHSYS_DELAY,BUZZER,BUZ_INTERVAL,BUZ_SOUND_TIME

        #インスタンス変数の初期化
        self._r_leg=SERVO_BASE(r_reg,0.12,0.04)
        self._l_leg=SERVO_BASE(l_reg,0.12,0.04)
        self._r_hat=SERVO_BASE(r_hat,0.09,0.03)
        self._l_hat=SERVO_BASE(l_hat,0.09,0.03)
        self._buzzer=buzzer
        self._buzzer.init(mode=Pin.OUT)
        self._buzzer.value(0)
        self._p_sw=p_sw
        self._p_sw.init(mode=Pin.IN,pull=Pin.PULL_UP)
        self._buz_interval=buz_interval
        self._buz_sound_time=buz_sound_time


        self._flag_LHsys_process=False
        self._flag_LHsys_finish=False
        self._p_sw_value=0
        self._buzzer_ok = 0

        self._flag_use=flag_use
        self._LHsys_delay=LHsys_delay

        #グローバルピンの初期化
        P_SW=self._p_sw
        R_LEG=self._r_leg
        L_LEG=self._l_leg
        R_HAT=self._r_hat
        L_HAT=self._l_hat
        LHSYS_DELAY=self._LHsys_delay
        BUZZER=self._buzzer
        BUZ_INTERVAL=buz_interval
        BUZ_SOUND_TIME=buz_sound_time

        #初期角度を出す
        self._r_leg.plus(DUTY.R_LEG_INIT)
        self._l_leg.plus(DUTY.L_LEG_INIT)
        self._r_hat.plus(DUTY.R_HATCH_OPEN)
        self._l_hat.plus(DUTY.L_HATCH_OPEN)

        #P_SW読み取りタイマー開始
        
        if self._flag_use:
            self.P_SW_Timer.init(mode=Timer.PERIODIC,period=10, callback=P_SW_Func)
        self.P_BUZZER_Timer.init (mode = Timer.ONE_SHOT, period =10, callback =buzzer_stop)

    def data(self):
        global flag_LHsys_process,flag_LHsys_finish,P_SW_VALUE,BUZZER_OK
        self._flag_LHsys_process=flag_LHsys_process
        self._flag_LHsys_finish=flag_LHsys_finish
        self._p_sw_value=P_SW_VALUE
        self._buzzer_ok = BUZZER_OK

P_SW=None
R_LEG=None
L_LEG=None
R_HAT=None
L_HAT=None
BUZZER=None

flag_LHsys_process=False
flag_LHsys_finish=False
P_SW_VALUE=0
BUZZER_OK = 0
LHSYS_DELAY=0
BUZ_INTERVAL=1.5
BUZ_SOUND_TIME=0.1

P_SW_count=0
def P_SW_Func(timer):
    global P_SW
    global P_SW_count,flag_LHsys_P_SW,flag_LHsys_process,P_SW_VALUE 
    P_SW_VALUE=P_SW.value()
    
    if P_SW_VALUE== 1 :
        P_SW_count+=1
    else:
        P_SW_count=0
        
    
    if P_SW_count==7:
        flag_LHsys_P_SW=True
        LH_SYS.P_SW_Timer.deinit()
        if flag_LHsys_process==False and\
           flag_LHsys_finish==False:
            LHsys_init()


def LHsys_init():   #脚蓋システム開始処理
    global flag_LHsys_process
    flag_LHsys_process=True
    LHsys_delay_ms=int(LHSYS_DELAY*1000)
    LH_SYS.P_BUZZER_Timer.deinit()
    BUZZER.value(1)
    LH_SYS.P_BUZZER_Timer.init (mode = Timer.ONE_SHOT, period =1000, callback =buzzer_stop)
    LH_SYS.Leg_Timer.init (mode = Timer.ONE_SHOT, period =LHsys_delay_ms+400, callback =r_leg_1)
    
def r_leg_1(timer):  #脚一段階目
    print(1)
    global R_LEG , BUZZER_OK
    R_LEG.plus(DUTY.R_LEG_FIRST)
    LH_SYS.Leg_Timer.init (mode = Timer.ONE_SHOT, period =1, callback =l_leg_1)
    BUZZER_OK = 1 

def r_leg_2(timer):  #脚二段階目
    global R_LEG
    print(2)
    R_LEG.plus(DUTY.R_LEG_SECOND)
    LH_SYS.Leg_Timer.init (mode = Timer.ONE_SHOT, period =1, callback =l_leg_2)

def l_leg_1(timer):  #脚一段階目
    global L_LEG
    print(3)
    L_LEG.plus(DUTY.L_LEG_FIRST)
    LH_SYS.Leg_Timer.init (mode = Timer.ONE_SHOT, period =500, callback =r_leg_2)

def l_leg_2(timer):  #脚二段階目
    global L_LEG
    print(4)
    L_LEG.plus(DUTY.L_LEG_SECOND)
    LH_SYS.Hat_Timer.init (mode = Timer.ONE_SHOT, period =500, callback =hatch_1)

def hatch_1(timer):  #蓋1段階目
    global L_HAT
    L_HAT.plus(DUTY.L_HATCH_CLOSE)
    LH_SYS.Hat_Timer.init (mode = Timer.ONE_SHOT, period =500, callback =hatch_2)

def hatch_2(timer):  #蓋2段階目
    global R_HAT
    R_HAT.plus(DUTY.R_HATCH_CLOSE)
    LH_SYS.LH_Finish_Timer.init (mode = Timer.ONE_SHOT, period =400, callback = LHsys_finish)

def LHsys_finish(timer):  #脚蓋システム終了処理
    global flag_LHsys_finish,flag_LHsys_process, BUZZER
    flag_LHsys_finish=True 
    flag_LHsys_process=False

def buzzer_start(timer):
    global BUZZER
    BUZZER.value(1)
    LH_SYS.P_BUZZER_Timer.init (mode = Timer.ONE_SHOT, period =int(BUZ_SOUND_TIME*1000), callback =  buzzer_stop)

def buzzer_stop(timer):
    global BUZZER
    BUZZER.value(0)
    if flag_LHsys_process==False and flag_LHsys_finish==False:
        LH_SYS.P_BUZZER_Timer.init (mode = Timer.ONE_SHOT, period =int(BUZ_INTERVAL*1000), callback =  buzzer_start)





























