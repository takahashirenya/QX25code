import matplotlib.pyplot as plt

# ファイルパスを指定
file_path = r"log_1.txt"


# タイムスタンプと2番目の値を格納するリスト
timestamps = []
y_values = []

# ファイルを開いて1行ずつ読み込み
with open(file_path, 'r') as file:
    for line in file:
        parts = line.strip().split(',')
        if len(parts) >= 2:
            try:
                timestamps.append(int(parts[0]))
                y_values.append(int(parts[1]))
            except ValueError:
                continue  # 数値変換できない行はスキップ

# グラフを描画
plt.figure(figsize=(12, 6))
plt.plot(timestamps, y_values, label='2nd Value', color='blue')
plt.xlabel('Timestamp')
plt.ylabel('Value (2nd Column)')
plt.title('Log Plot: Timestamp vs 2nd Value')
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.show()
