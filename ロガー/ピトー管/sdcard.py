
"""
from machine import Pin, SPI
import sdcard
import time

# SPIピンの設定（SPI0: SCK=GP18, MOSI=GP19, MISO=GP16）
spi = SPI(0, sck=Pin(18), mosi=Pin(19), miso=Pin(20))

cs = 21  

# SDカード初期化
SDcard = sdcard.init(spi, cs, gbyte=1, filename="log_", time_out=10, flag_use=True)

# ファイル作成（/sd/log_1.txt, log_2.txt, ... となる）
SDcard.mkfile()

# 書き込むデータ
data = [0]

while True:
    data[0] += 1
    print("書き込みデータ:", data)
    SDcard.write(data)
    time.sleep(1)


"""

from micropython import const
import uos
import time
from machine import Pin



_CMD_TIMEOUT = const(100)

_R1_IDLE_STATE = const(1 << 0)
# R1_ERASE_RESET = const(1 << 1)
_R1_ILLEGAL_COMMAND = const(1 << 2)
# R1_COM_CRC_ERROR = const(1 << 3)
# R1_ERASE_SEQUENCE_ERROR = const(1 << 4)
# R1_ADDRESS_ERROR = const(1 << 5)
# R1_PARAMETER_ERROR = const(1 << 6)
_TOKEN_CMD25 = const(0xFC)
_TOKEN_STOP_TRAN = const(0xFD)
_TOKEN_DATA = const(0xFE)

def manual_spi_init(spi, cs):
    cs.value(0)  # CSをLOW
    time.sleep_us(10)
    for _ in range(16):  # 16回 × 8bit = 128クロック送信
        spi.write(b'\xFF')
    cs.value(1)  # CSをHIGH
    time.sleep_ms(1)


class BLOCK_DEV:
    def __init__(self, spi, cs, gbyte):
        self.spi = spi
        self.cs = Pin(cs,Pin.OUT)
        self.cs.value(1)
        self.cmdbuf = bytearray(6)
        self.dummybuf = bytearray(512)
        self.tokenbuf = bytearray(1)
        for i in range(512):
            self.dummybuf[i] = 0xFF
        self.dummybuf_memoryview = memoryview(self.dummybuf)

        self.sectors=gbyte*1024*1024*1.8

        # initialise the card
        self.init_card()
        
        try:
            fsobj = uos.VfsFat(self.block_dev)
            uos.mount(fsobj, "/sd")
            uos.chdir('sd')
            self._flag_init = True
        except Exception as e:
            print("VfsFat error:", e)


    def init_spi(self, baudrate):
        try:
            master = self.spi.MASTER
        except AttributeError:
            # on ESP8266
            self.spi.init(baudrate=baudrate, phase=0, polarity=0)
        else:
            # on pyboard
            self.spi.init(master, baudrate=baudrate, phase=0, polarity=0)

    def init_card(self):
        
        manual_spi_init(self.spi, self.cs)
        # init SPI bus; use low data rate for initialisation
        self.init_spi(100000)
        self.cs.value(1)
        for _ in range(5):
            if self.cmd(0, 0, 0x95) == _R1_IDLE_STATE:
                break
        else:
            raise OSError("no SD card")

        # CMD8: determine card version
        r = self.cmd(8, 0x01AA, 0x87, 4)
        if r == _R1_IDLE_STATE:
            self.init_card_v2()
        elif r == (_R1_IDLE_STATE | _R1_ILLEGAL_COMMAND):
            self.init_card_v1()
        else:
            raise OSError("couldn't determine SD card version")

        # CMD16: set block length to 512 bytes
        if self.cmd(16, 512, 0) != 0:
            raise OSError("can't set 512 block size")

        # set to high data rate now that it's initialised
        self.init_spi(8000000)

        # clock card at least 100 cycles with cs high
        for i in range(16):
            self.spi.write(b"\xff")

        # CMD0: init card; should return _R1_IDLE_STATE (allow 5 attempts)
        # CMD0: init card; should return _R1_IDLE_STATE (allow 5 attempts)
        for _ in range(5):
            print("Sending CMD0")
            r = self.cmd(0, 0, 0x95)
            print("CMD0 response:", r)
            if r == _R1_IDLE_STATE:
                break
        else:
            print("強制的にIDLE扱いで進めます（CDスイッチ無視）")
            r = _R1_IDLE_STATE  # ←これを追加


        # CMD8: determine card version
        r = self.cmd(8, 0x01AA, 0x87, 4)
        if r == _R1_IDLE_STATE:
            self.init_card_v2()
        elif r == (_R1_IDLE_STATE | _R1_ILLEGAL_COMMAND):
            self.init_card_v1()
        else:
            raise OSError("couldn't determine SD card version")

        # CMD16: set block length to 512 bytes
        if self.cmd(16, 512, 0) != 0:
            raise OSError("can't set 512 block size")

        # set to high data rate now that it's initialised
        self.init_spi(8000000)

    def init_card_v1(self):
        for i in range(_CMD_TIMEOUT):
            self.cmd(55, 0, 0)
            if self.cmd(41, 0, 0) == 0:
                self.cdv = 512
                # print("[SDCard] v1 card")
                return
        raise OSError("timeout waiting for v1 card")

    def init_card_v2(self):
        for i in range(_CMD_TIMEOUT):
            time.sleep_ms(50)
            self.cmd(58, 0, 0, 4)
            self.cmd(55, 0, 0)
            if self.cmd(41, 0x40000000, 0) == 0:
                self.cmd(58, 0, 0, 4)
                self.cdv = 1
                # print("[SDCard] v2 card")
                return
        raise OSError("timeout waiting for v2 card")

    def cmd(self, cmd, arg, crc, final=0, release=True, skip1=False):
        self.cs.value(0)
        # create and send the command
        buf = self.cmdbuf
        buf[0] = 0x40 | cmd
        buf[1] = arg >> 24
        buf[2] = arg >> 16
        buf[3] = arg >> 8
        buf[4] = arg
        buf[5] = crc
        self.spi.write(buf)

        if skip1:
            self.spi.readinto(self.tokenbuf, 0xFF)

        # wait for the response (response[7] == 0)
        for i in range(_CMD_TIMEOUT):
            self.spi.readinto(self.tokenbuf, 0xFF)
            response = self.tokenbuf[0]
            if not (response & 0x80):
                # this could be a big-endian integer that we are getting here
                for j in range(final):
                    self.spi.write(b"\xff")
                if release:
                    self.spi.write(b"\xff")
                return response

        # timeout
        self.spi.write(b"\xff")
        self.cs.value(1)
        return -1

    def readinto(self, buf):

        # read until start byte (0xff)
        for i in range(_CMD_TIMEOUT):
            self.spi.readinto(self.tokenbuf, 0xFF)
            if self.tokenbuf[0] == _TOKEN_DATA:
                break
        else:
            raise OSError("timeout waiting for response")

        # read data
        mv = self.dummybuf_memoryview
        if len(buf) != len(mv):
            mv = mv[: len(buf)]
        self.spi.write_readinto(mv, buf)

        # read checksum
        self.spi.write(b"\xff")
        self.spi.write(b"\xff")

        self.spi.write(b"\xff")

    def write(self, token, buf):

        # send: start of block, data, checksum
        self.spi.read(1, token)
        self.spi.write(buf)
        self.spi.write(b"\xff")
        self.spi.write(b"\xff")

        # check the response
        if (self.spi.read(1, 0xFF)[0] & 0x1F) != 0x05:
            self.spi.write(b"\xff")
            return

        # wait for write to finish
        while self.spi.read(1, 0xFF)[0] == 0:
            pass

        self.spi.write(b"\xff")

    def write_token(self, token):
        self.spi.read(1, token)
        self.spi.write(b"\xff")
        # wait for write to finish
        while self.spi.read(1, 0xFF)[0] == 0x00:
            pass

        self.spi.write(b"\xff")

    def readblocks(self, block_num, buf):
        nblocks = len(buf) // 512
        assert nblocks and not len(buf) % 512, "Buffer length is invalid"
        if nblocks == 1:
            # CMD17: set read address for single block
            if self.cmd(17, block_num * self.cdv, 0, release=False) != 0:
                # release the card
                raise OSError(5)  # EIO
            # receive the data and release card
            self.readinto(buf)
        else:
            # CMD18: set read address for multiple blocks
            if self.cmd(18, block_num * self.cdv, 0, release=False) != 0:
                # release the card
                raise OSError(5)  # EIO
            offset = 0
            mv = memoryview(buf)
            while nblocks:
                # receive the data and release card
                self.readinto(mv[offset : offset + 512])
                offset += 512
                nblocks -= 1
            if self.cmd(12, 0, 0xFF, skip1=True):
                raise OSError(5)  # EIO

    def writeblocks(self, block_num, buf):
        nblocks, err = divmod(len(buf), 512)
        assert nblocks and not err, "Buffer length is invalid"
        if nblocks == 1:
            # CMD24: set write address for single block
            if self.cmd(24, block_num * self.cdv, 0) != 0:
                raise OSError(5)  # EIO

            # send the data
            self.write(_TOKEN_DATA, buf)
        else:
            # CMD25: set write address for first block
            if self.cmd(25, block_num * self.cdv, 0) != 0:
                raise OSError(5)  # EIO
            # send the data
            offset = 0
            mv = memoryview(buf)
            while nblocks:
                self.write(_TOKEN_CMD25, mv[offset : offset + 512])
                offset += 512
                nblocks -= 1
            self.write_token(_TOKEN_STOP_TRAN)

    def ioctl(self, op, arg):
        if op == 4:  # get number of blocks
            return self.sectors
        
# --- SDカード初期化 & ファイル管理 ---
        
class init:
        def __init__(self, spi, cs, gbyte,filename, time_out=1, flag_use=True):
            self._flag_use = flag_use
            self._flag_init = False
            self._flag_con = False
            self._time_out = time_out
            self._filename_prefix = filename

            if self._flag_use:
                for i in range(self._time_out):
                    try:
                        self.spi = spi
                        self.cs = cs
                        self._gbyte = gbyte
                        self.block_dev = BLOCK_DEV(self.spi, self.cs, self._gbyte)
                        fsobj = uos.VfsFat(self.block_dev)
                        uos.mount(fsobj, "/sd")
                        uos.chdir('sd')
                        self._flag_init = True
                        break
                    except Exception as e:
                        print("SDcard:INIT ERROR:", e)
                        time.sleep_ms(10)
            else:
                print("SDcard:USE ERROR")
        
        def set_filename_prefix(self, filename_prefix):
            self._filename_prefix = filename_prefix

        def mkfile(self):
            if self._flag_init:
                for i in range(1, 100):
                    try:
                        self._filepath = uos.getcwd() + '/' + self._filename_prefix + str(i) + '.txt'
                        self._file = open(self._filepath, 'x')
                        print(self._filepath)
                        self._flag_con = True
                        break
                    except:
                        i += 1
            else:
                print("SDcard:INIT ERROR")

        def write(self, data):
            self._flag_con = False
            if self._flag_init:
                try:
                    try:
                        self._file.write(str(data) + "\n")
                    except OSError as e:
                        print("SDcard:REOPEN FILE:", e)
                        self._file = open(self._filepath, 'a')
                        self._file.write(str(data) + "\n")

                    # flush() を10回に1回だけ行う
                    self._write_counter = getattr(self, "_write_counter", 0) + 1
                    if self._write_counter % 10 == 0:
                        self._file.flush()

                    self._flag_con = True
                except Exception as e:
                    print("SDcard:CONN ERROR:", e)
            else:
                print("SDcard:USE/INIT failed")



# class init:
#         def __init__(self, spi, cs, gbyte, time_out=1, flag_use=True):
#             self._flag_use=flag_use
#             self._flag_init=False
#             self._flag_con=False
#             self._time_out=time_out

#             if self._flag_use:
#                 for i in range(self._time_out):
#                     try:
#                         self.spi = spi
#                         self.cs = cs
#                         self._gbyte=gbyte
#                         self.block_dev=BLOCK_DEV(self.spi, self.cs, self._gbyte)
#                         fsobj = uos.VfsFat(self.block_dev)
#                         uos.mount(fsobj, "/sd")
#                         uos.chdir('sd')
#                         self._flag_init=True
#                         break
#                     except:
#                         print("SDcard:INIT ERROR")
#                         time.sleep_ms(10)
#             else:
#                 print("SDcard:USE ERROR")
        
#         def mkfile(self,filename="TF_0618_STEER"):
#             self._filename=filename

#             if self._flag_init:

#                 for i in range(1,100):
#                     try:
#                         self._filepath = uos.getcwd() + '/' + self._filename+ str(i) + '.txt'
#                         self._file = open(self._filepath, 'x')
#                         print(self._filepath)
#                         self._flag_con=True
#                         break
#                     except:
#                         i += 1
#             else:
#                 print("SDcard:INIT ERROR")

#         def write(self,data):
#             self._flag_con=False
#             if self._flag_init:
#                 try:
#                     self._file.write(str(data) + "\n")
#                     self._file.flush()
#                     self._flag_con=True
#                 except:
#                     print("SDcard:CONN ERROR")
#             else:
#                 print("SDcard:USE/INIT failed")
















