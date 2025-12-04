import struct
import setting

def recv(uart):
    payload = bytes()

    while True:
        count = uart.any()
        if count != 0:
            payload += uart.read()
        elif count == 0 and len(payload) != 0:
            if setting.Argrssi:
                rssi = int(payload[-1]) - 256
                payload = payload[:-1]

            # 4バイトずつ float にデコード
            float_values = []
            for i in range(0, len(payload), 4):
                chunk = payload[i:i+4]
                if len(chunk) == 4:
                    value = struct.unpack("<f", chunk)[0]
                    float_values.append(value)
                else:
                    print(f"Skipped incomplete chunk: {chunk}")

            break


    # 1個なら単体で返す、複数ならリスト
    if len(float_values) == 1:
        return float_values[0]
    else:
        return float_values
