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
root.geometry("600x550")

speed_var = tk.StringVar(value="---")
max_var = tk.StringVar(value="---")
filename_var = tk.StringVar(value="speed_log")

tk.Label(root, text="現在の速さ [m/s]:", font=('MS Gothic', 12)).pack()
tk.Label(root, textvariable=speed_var, font=('MS Gothic', 16), fg='blue').pack(pady=(0, 10))

tk.Label(root, text="最高速度 [m/s]:", font=('MS Gothic', 12)).pack()
tk.Label(root, textvariable=max_var, font=('MS Gothic', 16), fg='red').pack(pady=(0, 10))

tk.Label(root, text="保存ファイル名（拡張子不要）:", font=('MS Gothic', 10)).pack()
tk.Entry(root, textvariable=filename_var, font=('MS Gothic', 10)).pack(pady=(0, 10))

# --- リセット＆保存機能 ---
def reset_and_save():
    global speed_data, time_data, max_speed, start_time

    user_filename = filename_var.get().strip()
    if not user_filename:
        user_filename = "speed_log"

    timestamp = time.strftime("_%Y%m%d_%H%M%S")
    full_filename = user_filename + timestamp + ".txt"

    if speed_data:
        with open(full_filename, "w") as f:
            for t, s in zip(time_data, speed_data):
                f.write(f"{t:.2f},{s:.2f}\n")
        messagebox.showinfo("保存完了", f"最高速度 {max_speed:.2f} m/s を\n{full_filename} に保存しました")
    else:
        messagebox.showinfo("情報", "データがありません")

    speed_data.clear()
    time_data.clear()
    max_speed = 0.0
    max_var.set("---")
    speed_var.set("---")
    start_time = time.time()
    line.set_data([], [])
    canvas.draw()

    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    ax.relim()
    ax.autoscale_view()

tk.Button(root, text="リセット＆保存", font=('MS Gothic', 10), command=reset_and_save).pack(pady=10)

# --- グラフ準備 ---
fig, ax = plt.subplots(figsize=(5, 2.5))
line, = ax.plot([], [], lw=2)
ax.set_xlabel("経過時間 [s]", fontname='MS Gothic')
ax.set_ylabel("速度 [m/s]", fontname='MS Gothic')
canvas = FigureCanvasTkAgg(fig, master=root)
canvas.get_tk_widget().pack()

def animate(i):
    if speed_data:
        line.set_data(time_data, speed_data)
        ax.set_xlim(left=0, right=max(time_data) + 1)
        ax.set_ylim(bottom=0, top=max(speed_data) + 1)
        canvas.draw()

ani = animation.FuncAnimation(fig, animate, interval=500, cache_frame_data=False)

# --- 受信スレッド ---
def read_serial():
    global max_speed
    current_speed = None

    while True:
        if ser.in_waiting:
            try:
                line = ser.readline().decode().strip()
                if line.startswith("speed[0]:"):
                    current_speed = float(line.split(":")[1])
                    if current_speed > 10.0:
                        continue  # 10 m/s 超は無視

                    elapsed = time.time() - start_time
                    speed_data.append(current_speed)
                    time_data.append(elapsed)
                    speed_var.set(f"{current_speed:.2f}")

                elif line.startswith("speed[1]:"):
                    max_speed = float(line.split(":")[1])
                    max_var.set(f"{max_speed:.2f}")

            except Exception as e:
                print("受信エラー:", e)
        time.sleep(0.05)


# --- スレッド開始・GUI起動 ---
threading.Thread(target=read_serial, daemon=True).start()
root.mainloop()
