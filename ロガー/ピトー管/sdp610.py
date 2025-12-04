import math
import time
from machine import I2C
 
class SDP610:
    def __init__(self, i2c: I2C, address=0x40, use_sensor=True, timeout=10):
        self._use_sensor = use_sensor
        self._initialized = False
        self._connected = False
        self._timeout = timeout
        self.airspeed = 0.0

        # センサーのスケーリング係数（仕様による）
        self.scale_factor = 240.0

        self.address = address
        self.i2c = i2c

        if self._use_sensor:
            for _ in range(self._timeout):
                try:
                    if self.address in self.i2c.scan():
                        self._initialized = True
                        self.i2c.writeto(self.address, b'\xF1')  # 連続読み出し開始（SDP610固有仕様）
                        break
                    else:
                        print("SDP610: 初期化失敗 - アドレスが見つかりません")
                except Exception as e:
                    print("SDP610: I2C通信エラー:", e)
                time.sleep_ms(10)
        else:
            print("SDP610: センサー使用が無効です")

    def read_diff_pressure(self):
        """差圧[Pa]を取得"""
        try:
            data = self.i2c.readfrom(self.address, 2)
            value = int.from_bytes(data, 'big')
            if value & 0x8000:  # 負の値の処理
                value = -((~value + 1) & 0xFFFF)
            return value / self.scale_factor
        except Exception as e:
            print("SDP610: 差圧読み取り失敗:", e)
            return None

    def read_airspeed(self, temp_c=27.0 ,magic_number=1):
        """空気速度[m/s]を計算"""
        self._connected = False
        if self._initialized:
            try:
                dp = self.read_diff_pressure()
                if dp is not None:
                    rho = 1.251 - temp_c * 0.004  # 簡易空気密度 [kg/m³]
                    if rho <= 0:
                        print("SDP610: 空気密度がゼロ以下")
                        return None
                    self.airspeed = magic_number*math.sqrt(2 * (dp * 0.75) / rho)  # 0.75: 補正係数
                    self._connected = True
                    return self.airspeed
            except Exception as e:
                
                self._connected = False
        return None
    def read_raw(self):
        """センサの生データ（int）を取得（符号付き）"""
        try:
            data = self.i2c.readfrom(self.address, 2)
            value = int.from_bytes(data, 'big')
            if value & 0x8000:
                value = -((~value + 1) & 0xFFFF)
            return value  # スケーリングしない
        except Exception as e:
            print("SDP610: 生データ読み取り失敗:", e)
            return None

    def read_diff_pressure(self):
        """差圧[Pa]を取得"""
        raw = self.read_raw()
        if raw is not None:
            return raw / self.scale_factor
        return None


