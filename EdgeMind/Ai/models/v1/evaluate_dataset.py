"""Train/evaluate the original EdgeMind classifier. No tools or hardware actions are executed."""
import json
import re
from pathlib import Path
from collections import defaultdict
import torch
from torch import nn

ROOT = Path(__file__).resolve().parent
VOCAB = '''temperature temp hot warm cold humidity humid online
light bright dark room sensor level reading num
calculate math plus add minus subtract times multiply
divide sum + - * / how you
led red green blue white color on off
turn set buzzer beep fan enable disable doing
explain define capacitor resistor voltage current pwm adc
hello hi hey thanks name status diagnostics help'''.split()
LABELS = ['sensor', 'calculator', 'control', 'knowledge', 'conversation',
          'diagnostics', 'help', 'unknown']
assert len(VOCAB) == 64

def encode(text):
    tokens = re.findall(r'[a-z]+|\d+(?:\.\d+)?|[+*/-]', text.lower())
    tokens = {'num' if t[0].isdigit() else t for t in tokens}
    return torch.tensor([float(w in tokens) for w in VOCAB])

def load(name):
    data = json.loads((ROOT / name).read_text(encoding='utf-8'))
    assert list(data) == LABELS
    return [(q, i) for i, label in enumerate(LABELS) for q in data[label]]

def main():
    torch.manual_seed(42)
    torch.set_num_threads(1)
    train, test = load('dataset.json'), load('test_dataset.json')
    X = torch.stack([encode(q) for q, _ in train])
    y = torch.tensor([i for _, i in train])
    model = nn.Sequential(nn.Linear(64, 16), nn.ReLU(), nn.Linear(16, 8))
    opt = torch.optim.Adam(model.parameters(), lr=0.01)
    loss_fn = nn.CrossEntropyLoss()
    for _ in range(300):
        opt.zero_grad()
        loss = loss_fn(model(X), y)
        loss.backward()
        opt.step()
    model.eval()
    seen = {tuple(v.tolist()) for v in X}
    totals = defaultdict(lambda: [0, 0])
    with torch.inference_mode():
        for q, target in test:
            x = encode(q)
            pred = model(x).argmax().item() if x.any() else 7
            split = 'seen_vector' if tuple(x.tolist()) in seen else 'novel_vector'
            for name in ('overall', split, LABELS[target]):
                totals[name][0] += pred == target
                totals[name][1] += 1
            if pred != target:
                print(f'Wrong: {q!r}: expected {LABELS[target]}, got {LABELS[pred]}')
    print('\nTest results (same original tokenizer and float model):')
    for name in ['overall', 'seen_vector', 'novel_vector'] + LABELS:
        a, b = totals[name]
        print(f'{name:15s} {a:3d}/{b:3d} ({a/b:.1%})' if b else f'{name}: no examples')
    print(f'\nTraining examples: {len(train)}; distinct feature vectors: {len(seen)}')
    print('Test examples are synthetic/curated, not evidence of real-world or FPGA accuracy.')

if __name__ == '__main__':
    main()
