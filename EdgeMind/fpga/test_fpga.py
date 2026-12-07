"""Verify EdgeMind FPGA UART against the same hex vectors as tb_uart.v."""
import argparse
import struct
import time
from pathlib import Path


def crc8(data):
    c = 0
    for b in data:
        c ^= b
        for _ in range(8):
            c = ((c << 1) ^ (0x07 if c & 0x80 else 0)) & 0xff
    return c


def read_hex(path):
    return [int(word, 16) for line in path.read_text().splitlines()
            for word in line.split('//', 1)[0].split()]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('port', help='Windows COM port, e.g. COM4')
    p.add_argument('--count', type=int, default=1, help='Number of vectors (default 1)')
    p.add_argument('--vectors', type=Path, default=Path(__file__).resolve().parent / 'vectors')
    args = p.parse_args()
    inputs = read_hex(args.vectors / 'inputs.hex')
    words = read_hex(args.vectors / 'expected_logits.hex')
    if not inputs or len(words) != 8 * len(inputs):
        p.error('Input and expected logit vector counts do not match')
    if not 1 <= args.count <= len(inputs):
        p.error(f'--count must be 1..{len(inputs)}')
    assert crc8(b'\x01') == 7 and crc8(b'123456789') == 0xf4
    import serial
    indices = [0] if args.count == 1 else [i * (len(inputs)-1) // (args.count-1) for i in range(args.count)]
    times = []
    try:
        with serial.Serial(args.port, 115200, timeout=1, write_timeout=1,
                           bytesize=8, parity='N', stopbits=1,
                           xonxoff=False, rtscts=False, dsrdtr=False) as ser:
            time.sleep(0.1)
            ser.reset_input_buffer()
            for i, index in enumerate(indices):
                seq = i & 0xff
                body = bytes([seq]) + inputs[index].to_bytes(16, 'little')
                packet = b'\xa5\x5a' + body + bytes([crc8(body)])
                start = time.perf_counter()
                ser.write(packet)
                ser.flush()
                response = ser.read(36)
                elapsed = (time.perf_counter()-start)*1000
                if len(response) != 36:
                    print(f'FAIL vector {index}: received {len(response)}/36 bytes: {response.hex(" ")}')
                    return 1
                if response[:3] != bytes([0x5a, 0xa5, seq]) or crc8(response[2:-1]) != response[-1]:
                    print(f'FAIL vector {index}: header, sequence or CRC mismatch: {response.hex(" ")}')
                    return 1
                got = struct.unpack('<8i', response[3:35])
                expected = tuple(w if w < 0x80000000 else w-0x100000000 for w in words[index*8:index*8+8])
                if got != expected:
                    print(f'FAIL vector {index}\nExpected: {expected}\nReceived: {got}')
                    return 1
                times.append(elapsed)
                print(f'PASS {i+1}/{args.count} | vector {index} | {elapsed:.2f} ms round trip')
                if i == 0:
                    print(f'Logits: {got}')
                time.sleep(0.005)
    except serial.SerialException as e:
        print(f'Serial error: {e}')
        return 1
    print(f'SUCCESS: {len(times)}/{args.count} UART transactions matched exactly.')
    print(f'Mean host round trip: {sum(times)/len(times):.2f} ms (not FPGA-only inference time)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
