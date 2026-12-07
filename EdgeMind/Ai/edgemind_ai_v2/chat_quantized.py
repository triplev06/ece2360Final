"""Test the actual EdgeMind v2 FPGA export. No PyTorch or NumPy required."""
import json
import math
import struct
import argparse
from pathlib import Path
from tokenizer import encode, FEATURES

ROOT = Path(__file__).resolve().parent / 'fpga_export'

class QuantizedAssistant:
    def __init__(self):
        self.meta = json.loads((ROOT / 'metadata.json').read_text(encoding='utf-8'))
        self.labels = self.meta['labels']
        if self.meta['architecture'] != [128, 16, 8] or self.meta['features'] != FEATURES or len(self.labels) != 8:
            raise ValueError('Export/tokenizer schema mismatch')
        raw = (ROOT / 'weights.bin').read_bytes()
        values = struct.unpack('<2048b16i128b8i', raw)
        self.w1 = [values[i*128:(i+1)*128] for i in range(16)]
        self.b1 = values[2048:2064]
        self.w2 = [values[2064+i*16:2064+(i+1)*16] for i in range(8)]
        self.b2 = values[2192:2200]

    def forward(self, x):
        if len(x) != 128 or any(v not in (0, 1) for v in x):
            raise ValueError('Expected 128 binary features')
        h = [max(0, b + sum(w for w, bit in zip(row, x) if bit))
             for row, b in zip(self.w1, self.b1)]
        z = [b + sum(w*v for w, v in zip(row, h))
             for row, b in zip(self.w2, self.b2)]
        return h, z

    def select(self, z):
        # The ESP32 will perform this part, not the FPGA.
        peak = max(z)
        e = [math.exp((v-peak)*self.meta['logit_scale']) for v in z]
        total = sum(e)
        p = [v/total for v in e]
        order = sorted(range(8), key=lambda i: (-p[i], i))
        raw, second = order[:2]
        score, margin = p[raw], p[raw]-p[second]
        final = self.labels.index('unknown') if (score < self.meta['threshold'] or margin < self.meta['min_margin']) else raw
        return raw, final, score, margin

    def predict(self, text):
        x = encode(text)
        h, z = self.forward(x)
        raw, final, score, margin = self.select(z)
        return {'intent': self.labels[final] if text.strip() else 'unknown', 'raw': self.labels[raw],
                'score': score, 'margin': margin, 'hidden': h, 'logits': z}

    def verify(self):
        vectors = json.loads((ROOT / 'vectors.json').read_text(encoding='utf-8'))
        passed = correct = total = 0
        for i, v in enumerate(vectors):
            h, z = self.forward(v['input'])
            raw, final, _, _ = self.select(z)
            ok = (h == v['hidden'] and z == v['logits'] and raw == v['raw_id'] and final == v['final_id'])
            if v.get('question') is not None:
                ok = ok and encode(v['question']) == v['input']
            if not ok:
                print(f'FAIL vector {i}: {v.get("question")}')
            passed += ok
            if 'expected_id' in v:
                total += 1
                correct += final == v['expected_id']
        print(f'Export verification: {passed}/{len(vectors)} exact matches')
        print(f'Regression accuracy: {correct}/{total}')
        return passed == len(vectors)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--debug', action='store_true')
    args = parser.parse_args()
    bot = QuantizedAssistant()
    if args.verify:
        raise SystemExit(0 if bot.verify() else 1)
    print('EdgeMind INT8 | CPU reference | Classification only; no tool execution.')
    while True:
        try:
            q = input('\nYou: ')
        except (EOFError, KeyboardInterrupt):
            break
        if q.strip().lower() == 'exit':
            break
        r = bot.predict(q)
        print(f"Intent: {r['intent']} (raw: {r['raw']}, score: {r['score']:.1%})")
        if args.debug:
            print('Hidden:', r['hidden'])
            print('Integer logits:', r['logits'])
