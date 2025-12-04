import tkinter as tk
from tkinter import messagebox
import threading
import time
from serial import Serial
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# --- シリアル設定 ---
ser = Serial('COM27', 115200, timeout=1)
ser.reset_input_buffer()

# --- データ保持 ---
speed_data = []
time_data = []
start_time = time.time()
max_speed = 0.0

# --- tkinter ウィンドウ ---
root = tk.Tk()
root.title("乗り込み練 対地速度確認")
root.geometry("600x500")

speed_var = tk.StringVar(value="---")
max_var = tk.StringVar(value="---")

# --- UI構成（フォントを日本語対応） ---
tk.Label(root, text="現在の速さ [m/s]:", font=('MS Gothic', 12)).pack()
tk.Label(root, textvariable=speed_var, font=('MS Gothic', 16), fg='blue').pack(pady=(0, 10))

tk.Label(root, text="最高速度 [m/s]:", font=('MS Gothic', 12)).pack()
tk.Label(root, textvariable=max_var, font=('MS Gothic', 16), fg='red').pack(pady=(0, 10))

# --- リセットボタン機能 ---
def reset_and_save():
    global speed_data, time_data, max_speed, start_time
    if speed_data:
        filename = time.strftime("speed_log_%Y%m%d_%H%M%S.txt")
        with open(filename, "w") as f:
            for t, s in zip(time_data, speed_data):
                f.write(f"{t:.2f},{s:.2f}\n")
        messagebox.showinfo("保存完了", f"最高速度 {max_speed:.2f} m/s を\n{filename} に保存しました")
    else:
        messagebox.showinfo("情報", "データがありません")

    # 初期化
    speed_data.clear()
    time_data.clear()
    max_speed = 0.0
    max_var.set("---")
    speed_var.set("---")
    start_time = time.time()
    line.set_data([], [])
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    ax.relim()
    ax.autoscale_view()

tk.Button(root, text="リセット＆保存", font=('MS Gothic', 10), command=reset_and_save).pack(pady=10)

# --- グラフの準備 ---
fig, ax = plt.subplots(figsize=(5, 2.5))
line, = ax.plot([], [], lw=2)
ax.set_xlabel("経過時間 [s]", fontname='MS Gothic')
ax.set_ylabel("速度 [m/s]", fontname='MS Gothic')
canvas = FigureCanvasTkAgg(fig, master=root)
canvas.get_tk_widget().pack()

# --- グラフ更新 ---
def animate(i):
    if speed_data:
        line.set_data(time_data, speed_data)
        ax.set_xlim(left=0)
        ax.set_ylim(bottom=0)
        ax.relim()
        ax.autoscale_view()

ani = animation.FuncAnimation(fig, animate, interval=500, cache_frame_data=False)

# --- シリアル受信スレッド ---
def read_serial():
    global max_speed
    while True:
        if ser.in_waiting:
            line = ser.readline().decode().strip()
            if line.startswith("speed:"):
                try:
                    spd = float(line[6:])
                    elapsed = time.time() - start_time
                    speed_data.append(spd)
                    time_data.append(elapsed)
                    speed_var.set(f"{spd:.2f}")

                    if len(speed_data) == 1 or spd > max_speed:
                        max_speed = spd
                        max_var.set(f"{max_speed:.2f}")
                except Exception as e:
                    print(f"変換エラー: {e}")
        time.sleep(0.05)

threading.Thread(target=read_serial, daemon=True).start()
root.mainloop()
