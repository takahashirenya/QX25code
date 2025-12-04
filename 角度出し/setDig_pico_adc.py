from machine import PWM, Pin, ADC
import utime
import sys

# ----- PWM Servo Control -----
servo = PWM(Pin(22))
servo.freq(50)
duty_base = 65535
dig_neutral = 0.07725
servo_dig = dig_neutral
slow_step = 0.0001
fast_step = 0.0005

def set_servo(dig):
    servo.duty_u16(int(duty_base * dig))

# ----- ADC初期化（例：GPIO26 = ADC0）-----
adc = ADC(Pin(40))  # 必要に応じてピン番号変更

def read_torque():
    raw = adc.read_u16()
    voltage = 3.3 * raw / 65535  # 0〜3.3Vに換算
    return voltage * 100  # 任意のスケーリング（例：トルクっぽく表示）

# ----- Main Loop -----
set_servo(servo_dig)

while True:
    line = sys.stdin.readline().strip()
    if line == "LEFT_SLOW":
        servo_dig -= slow_step
    elif line == "RIGHT_SLOW":
        servo_dig += slow_step
    elif line == "LEFT_FAST":
        servo_dig -= fast_step
    elif line == "RIGHT_FAST":
        servo_dig += fast_step
    elif line == "NEUTRAL":
        servo_dig = dig_neutral
    elif line == "GET":
        torque = read_torque()
        print(f"D:{servo_dig:.5f},T:{torque:.1f}")
        continue

    set_servo(servo_dig)
    torque = read_torque()
    print(f"D:{servo_dig:.5f},T:{torque:.1f}")
