# 注意事項
# comポートの設定はちゃんとしよう。コマンドプロンプト開いて,modeって打つと接続されているものがわかります。
# たまに値がしゅとくできないときがありますが、thonnyに接続されているなどのことがおおいです。何回かthonnyを開いて閉じてをやるとつながります。PC再起動したらかくじつにできます。
# pico側にsetDig_pico.pyをmain.pyとして書き込んでおく必要があります。

import tkinter as tk
from serial import Serial
import threading

ser = Serial('COM12', 115200, timeout=1)
ser.reset_input_buffer()
 # COMポート番号は環境に応じて
root = tk.Tk()
root.title("Pico サーボ制御")                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     
root.geometry("400x400")

# 状態変数
dig_value = tk.StringVar(value="---")
torque_value = tk.StringVar(value="---")

def send_cmd(cmd):
    ser.write((cmd + '\n').encode())

def move(cmd):
    send_cmd(cmd)

def update_loop():
    send_cmd("GET")
    try:
        while ser.in_waiting:
            line = ser.readline().decode().strip()
            if line.startswith("D:") and ",T:" in line:
                parts = line.split(",T:")
                dig_value.set(parts[0][2:])
                torque_value.set(parts[1])
    except Exception as e:
        print(f"受信エラー: {e}")
    root.after(200, update_loop)

# --- 状態表示部 ---
tk.Label(root, text="現在の Duty 比:").pack(pady=(15, 0))
tk.Label(root, textvariable=dig_value, font=('Arial', 16), fg='blue').pack()

tk.Label(root, text="現在の トルク:").pack(pady=(10, 0))
tk.Label(root, textvariable=torque_value, font=('Arial', 16), fg='green').pack()

# --- Duty比入力部 ---
entry_frame = tk.Frame(root)
entry_frame.pack(pady=10)


# --- ボタン部（中央配置） ---
btn_frame = tk.Frame(root)
btn_frame.pack(pady=15)

tk.Button(btn_frame, text="← 遅", width=10, command=lambda: move("LEFT_SLOW")).grid(row=0, column=0, padx=10)
tk.Button(btn_frame, text="→ 遅", width=10, command=lambda: move("RIGHT_SLOW")).grid(row=0, column=1, padx=10)

tk.Button(btn_frame, text="← 速", width=10, command=lambda: move("LEFT_FAST")).grid(row=1, column=0, padx=10, pady=5)
tk.Button(btn_frame, text="→ 速", width=10, command=lambda: move("RIGHT_FAST")).grid(row=1, column=1, padx=10, pady=5)

tk.Button(root, text="中央へ戻す", width=25, command=lambda: move("NEUTRAL")).pack(pady=10)

# 更新開始
root.after(200, update_loop)
root.mainloop()