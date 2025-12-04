from machine import PWM, Pin
import PIO
import utime
import sys

# ----- PWM Servo Control -----
servo = PWM(Pin(8))
servo.freq(50)
duty_base = 65535
dig_neutral = 0.07725
servo_dig = dig_neutral
slow_step = 0.0001
fast_step = 0.0005

def set_servo(dig):
    servo.duty_u16(int(duty_base * dig))

# ----- PIOでPWM Duty読み取り -----
pio_ele = PIO.init(2, freq=120000)  # ここでPWM信号を読み取るピンを指定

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
        duty = pio_ele.get_duty()
        print(f"D:{servo_dig:.5f},T:{duty:.1f}")
        continue

    set_servo(servo_dig)
    duty = pio_ele.get_duty()
    print(f"D:{servo_dig:.5f},T:{duty:.1f}")

