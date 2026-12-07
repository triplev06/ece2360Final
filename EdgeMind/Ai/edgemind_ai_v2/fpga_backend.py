"""EdgeMind desktop launcher: CPU or physical Tang Nano UART inference."""
import argparse
import struct
import sys
import time

from chat_quantized import QuantizedAssistant
from tokenizer import encode
from assistant import EdgeMind


class FPGAError(RuntimeError):
    pass


def crc8(data):
    c = 0
    for b in data:
        c ^= b
        for _ in range(8):
            c = ((c << 1) ^ (0x07 if c & 0x80 else 0)) & 0xff
    return c


class FPGAAssistant(QuantizedAssistant):
    def __init__(self, port):
        super().__init__()  # Reuse the exact metadata and rejection policy.
        self.seq = 0
        self.ser = None
        try:
            import serial
        except ImportError as exc:
            raise FPGAError('Install pyserial: python -m pip install pyserial') from exc
        try:
            self.ser = serial.Serial(port, 115200, timeout=1, write_timeout=1,
                                     bytesize=8, parity='N', stopbits=1,
                                     xonxoff=False, rtscts=False, dsrdtr=False)
            time.sleep(0.1)
            self.ser.reset_input_buffer()
        except OSError as exc:
            self.close()
            raise FPGAError(f'Cannot open {port}: {exc}') from exc

    def close(self):
        if self.ser is not None:
            self.ser.close()
            self.ser = None

    def forward(self, x):
        if len(x) != 128 or any(v not in (0, 1) for v in x):
            raise ValueError('Expected 128 binary features')
        if self.ser is None:
            raise FPGAError('Serial connection closed')
        seq = self.seq
        self.seq = (seq + 1) & 0xff
        packed = sum(int(bit) << i for i, bit in enumerate(x)).to_bytes(16, 'little')
        body = bytes([seq]) + packed
        packet = b'\xa5\x5a' + body + bytes([crc8(body)])
        try:
            self.ser.reset_input_buffer()
            start = time.perf_counter()
            self.ser.write(packet)
            self.ser.flush()
            response = self.ser.read(36)
            self.last_ms = (time.perf_counter() - start) * 1000
        except OSError as exc:
            raise FPGAError(f'Serial I/O failed: {exc}') from exc
        if len(response) != 36:
            raise FPGAError(f'Received {len(response)}/36 bytes')
        if response[:3] != bytes([0x5a, 0xa5, seq]):
            raise FPGAError('Response header or sequence mismatch')
        if crc8(response[2:-1]) != response[-1]:
            raise FPGAError('Response CRC mismatch')
        time.sleep(0.005)
        return None, list(struct.unpack('<8i', response[3:35]))

    def predict(self, text):
        # Parent predict calls our overridden forward, not CPU inference.
        return super().predict(text)


class RoutedModel:
    def __init__(self, backend, port, debug=False):
        self.mode = backend
        self.debug = debug
        self.fpga = None
        self.cpu = None
        if backend != 'cpu':
            try:
                self.fpga = FPGAAssistant(port)
            except FPGAError as exc:
                if backend == 'fpga':
                    raise
                print(f'[FPGA unavailable: {exc}; using CPU]', file=sys.stderr)
        if self.fpga is None:
            self.cpu = QuantizedAssistant()

    def predict(self, text):
        if self.fpga is not None:
            try:
                result = self.fpga.predict(text)
                if self.debug:
                    print(f'[Backend=FPGA | UART round trip={self.fpga.last_ms:.2f} ms]')
                return result
            except FPGAError as exc:
                if self.mode == 'fpga':
                    raise
                print(f'[FPGA failed: {exc}; switching to CPU]', file=sys.stderr)
                self.close()
                self.cpu = QuantizedAssistant()
        result = self.cpu.predict(text)
        if self.debug:
            print('[Backend=CPU]')
        return result

    def close(self):
        if self.fpga is not None:
            self.fpga.close()
            self.fpga = None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--backend', choices=('cpu', 'fpga', 'auto'), default='fpga')
    p.add_argument('--port', default='COM5')
    p.add_argument('--debug', action='store_true')
    args = p.parse_args()
    try:
        model = RoutedModel(args.backend, args.port, args.debug)
    except (FPGAError, OSError, ValueError) as exc:
        print(f'Cannot start: {exc}', file=sys.stderr)
        return 1
    try:
        bot = EdgeMind(model=model)
        active = f'FPGA on {args.port}' if model.fpga is not None else 'CPU'
        print(f'EdgeMind | {active} selected | simulated sensors and GPIO | exit to quit')
        while True:
            try:
                text = input('\nYou: ')
            except (EOFError, KeyboardInterrupt):
                break
            if text.strip().lower() == 'exit':
                break
            try:
                print('EdgeMind:', bot.respond(text, args.debug))
            except FPGAError as exc:
                print(f'FPGA inference failed: {exc}. No tool executed for this request.')
    finally:
        model.close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
