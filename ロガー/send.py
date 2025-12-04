import struct

def send(uart, payload):
    print("payload: {0}".format(payload))

    # payload が単一の int や float の場合、リストに変換
    if isinstance(payload, (int, float)):
        payload = [payload]

    for data in payload:
        if isinstance(data, int):
            bdata = struct.pack("<i", data)
        elif isinstance(data, float):
            bdata = struct.pack("<f", data)
        else:
            raise TypeError(f"Unsupported data type: {type(data)}")
        uart.write(bdata)

    print("SENT\n")

