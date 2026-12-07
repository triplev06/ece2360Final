"""Run beside EdgeMind v2 train.py. Export signed fixed-point FPGA weights."""
import json
import math
import struct
from pathlib import Path
import torch
from tokenizer import encode, FEATURES
from train import LABELS, load, decide

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'fpga_export'

def quantize(weights):
    scale = float(weights.abs().max()) / 127 or 1.0
    return torch.round(weights / scale).clamp(-127,127).to(torch.int64).tolist(), scale

def forward(x, w1, b1, w2, b2):
    assert len(x)==128 and all(v in (0,1) for v in x)
    hidden = [max(0, b+sum(w*v for w,v in zip(row,x))) for row,b in zip(w1,b1)]
    logits = [b+sum(w*v for w,v in zip(row,hidden)) for row,b in zip(w2,b2)]
    return hidden, logits

def write_hex(path, values, bits):
    path.write_text(''.join(f'{v & ((1<<bits)-1):0{bits//4}x}\n' for v in values),encoding='ascii')

def main():
    torch.set_num_threads(1)
    ckpt=torch.load(ROOT/'edgemind_v2.pt',map_location='cpu',weights_only=True)
    assert ckpt['features']==FEATURES and ckpt['labels']==LABELS
    p=ckpt['state_dict']
    assert tuple(p['0.weight'].shape)==(16,128) and tuple(p['2.weight'].shape)==(8,16)
    assert all(torch.isfinite(t).all() for t in p.values())
    w1,s1=quantize(p['0.weight']); w2,s2=quantize(p['2.weight'])
    b1=torch.round(p['0.bias'].double()/s1).to(torch.int64).tolist()
    b2=torch.round(p['2.bias'].double()/(s1*s2)).to(torch.int64).tolist()
    # Bounds over ALL binary input vectors, including ones never seen in training.
    lo=[b+sum(min(0,w) for w in row) for row,b in zip(w1,b1)]
    hi=[b+sum(max(0,w) for w in row) for row,b in zip(w1,b1)]
    hb=[max(0,h) for h in hi]
    # Absolute sum bounds also protect intermediate accumulations.
    a1=max(abs(b)+sum(abs(w) for w in row) for row,b in zip(w1,b1))
    a2=max(abs(b)+sum(abs(w)*h for w,h in zip(row,hb)) for row,b in zip(w2,b2))
    assert a1 < 2**31 and a2 < 2**31, '32-bit accumulator would overflow'
    assert max(hb)<2**15, 'Hidden activation will not fit signed 16 bits'
    OUT.mkdir(exist_ok=True)
    fw1=[w for row in w1 for w in row]; fw2=[w for row in w2 for w in row]
    for name,vals,bits in [('w1',fw1,8),('b1',b1,32),('w2',fw2,8),('b2',b2,32)]:
        write_hex(OUT/f'{name}.hex',vals,bits)
    raw=struct.pack('<2048b16i128b8i',*fw1,*b1,*fw2,*b2)
    assert len(raw)==2272
    (OUT/'weights.bin').write_bytes(raw)
    model=torch.nn.Sequential(torch.nn.Linear(128,16),torch.nn.ReLU(),torch.nn.Linear(16,8))
    model.load_state_dict(p); model.eval()
    def selection(z):
        probs=torch.tensor(z,dtype=torch.float64).softmax(0)
        # Stable ties: lowest ID wins. Softmax and rejection belong on ESP32.
        i=max(range(8),key=lambda i: float(probs[i]))
        second=max(float(probs[j]) for j in range(8) if j!=i)
        return i,decide(i,float(probs[i]),float(probs[i])-second,ckpt['threshold'],ckpt['min_margin'])
    rows=load('test_dataset.json'); vectors=[]; agree=accf=accq=rawagree=0
    with torch.inference_mode():
        for q,y in rows:
            x=encode(q); h,z=forward(x,w1,b1,w2,b2)
            f=model(torch.tensor(x,dtype=torch.float32)).tolist()
            fi,fd=selection(f); qi,qd=selection([v*s1*s2 for v in z])
            agree+=fd==qd; rawagree+=fi==qi; accf+=fd==y; accq+=qd==y
            vectors.append({'question':q,'input':x,'hidden':h,'logits':z,'raw_id':qi,'final_id':qd,'expected_id':y})
        # Extra hardware checks: zero, all ones, alternating patterns and one-hot inputs.
        for x in [[0]*128,[1]*128,[i%2 for i in range(128)],[1-i%2 for i in range(128)]]+[[int(i==j) for i in range(128)] for j in range(128)]:
            h,z=forward(x,w1,b1,w2,b2); qi,qd=selection([v*s1*s2 for v in z])
            vectors.append({'question':None,'input':x,'hidden':h,'logits':z,'raw_id':qi,'final_id':qd})
    (OUT/'vectors.json').write_text(json.dumps(vectors,indent=2))
    write_hex(OUT/'inputs.hex',[sum(b<<i for i,b in enumerate(v['input'])) for v in vectors],128)
    write_hex(OUT/'expected_logits.hex',[z for v in vectors for z in v['logits']],32)
    write_hex(OUT/'expected_hidden.hex',[h for v in vectors for h in v['hidden']],16)
    metadata={'architecture':[128,16,8],'features':FEATURES,'labels':LABELS,'scale1':s1,'scale2':s2,'logit_scale':s1*s2,'threshold':ckpt['threshold'],'min_margin':ckpt['min_margin'],'max_hidden_bound':max(hb),'accumulator1_abs_bound':a1,'accumulator2_abs_bound':a2,'weight_bytes':len(raw),'vector_count':len(vectors),'regression_count':len(rows),'float_correct':accf,'quantized_correct':accq,'raw_agreement':rawagree,'final_agreement':agree}
    (OUT/'metadata.json').write_text(json.dumps(metadata,indent=2))
    print(f'Float accuracy: {accf}/{len(rows)} | Integer accuracy: {accq}/{len(rows)}')
    print(f'Raw intent agreement: {rawagree}/{len(rows)} | Final decision agreement: {agree}/{len(rows)}')
    print(f'Weights: {len(raw)} bytes | Maximum hidden bound: {max(hb)} | Accumulator bound: {a2}')
    print(f'Exported {len(vectors)} verification vectors to {OUT}')

if __name__=='__main__': main()
