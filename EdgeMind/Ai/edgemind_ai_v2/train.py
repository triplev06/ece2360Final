"""Train/evaluate EdgeMind v2. No hardware commands are executed."""
import json
import random
from pathlib import Path
import torch
from torch import nn
from tokenizer import encode, FEATURES

ROOT = Path(__file__).resolve().parent
LABELS = ['sensor','calculator','control','knowledge','conversation','diagnostics','help','unknown']
UNKNOWN = LABELS.index('unknown')

def load(name):
    data = json.loads((ROOT/name).read_text(encoding='utf-8'))
    return [(q, i) for i, label in enumerate(LABELS) for q in data.get(label, [])]

def split(rows):
    # Keep exact v2 feature duplicates together within each intent.
    rng = random.Random(42)
    train, val = [], []
    for label in range(8):
        groups = {}
        for q, i in rows:
            if i == label:
                groups.setdefault(tuple(encode(q)), []).append((q,i))
        blocks = list(groups.values())
        rng.shuffle(blocks)
        n = max(1, round(len(blocks)*.2))
        val.extend(r for block in blocks[:n] for r in block)
        train.extend(r for block in blocks[n:] for r in block)
    return train, val

def fit(rows, version):
    torch.manual_seed(42)
    x = torch.tensor([encode(q, version) for q,i in rows],dtype=torch.float32)
    y = torch.tensor([i for q,i in rows])
    model = nn.Sequential(nn.Linear(x.shape[1],16),nn.ReLU(),nn.Linear(16,8))
    opt = torch.optim.Adam(model.parameters(),lr=.01)
    loss_fn=nn.CrossEntropyLoss()
    for _ in range(300):
        opt.zero_grad()
        loss=loss_fn(model(x),y)
        loss.backward()
        opt.step()
    return model.eval()

@torch.inference_mode()
def predictions(model, rows, version):
    x = torch.tensor([encode(q,version) for q,i in rows],dtype=torch.float32)
    scores=model(x).softmax(dim=1)
    top=scores.topk(2,dim=1)
    return [(q,y,int(idx[0]) if any(encode(q,1)) or version==2 else UNKNOWN,float(s[0]),float(s[0]-s[1])) for (q,y),idx,s in zip(rows,top.indices,top.values)]

def decide(pred, score, margin, threshold=0., min_margin=0.):
    return UNKNOWN if score < threshold or margin < min_margin else pred

def metrics(rows, threshold=0., min_margin=0.):
    result={label:[0,0] for label in LABELS}
    for q,y,p,s,m in rows:
        result[LABELS[y]][0] += decide(p,s,m,threshold,min_margin)==y
        result[LABELS[y]][1] += 1
    a=sum(v[0] for v in result.values()); b=sum(v[1] for v in result.values())
    supported=[a-result['unknown'][0],b-result['unknown'][1]]
    return {'overall':[a,b], 'supported':supported, **result}

def calibrate(rows):
    # Choose a rejection policy on calibration examples ONLY. Maximize
    # balanced supported accuracy and unknown recall, with conservative tie-breaks.
    best=None
    for t in [0.,.4,.5,.6,.7,.8,.85,.9,.95]:
        for m in [0.,.1,.2,.3,.4,.5,.6]:
            res=metrics(rows,t,m)
            a,b=res['supported']; c,d=res['unknown']
            rank=(.5*(a/b+c/d),c/d,a/b,t,m)
            if best is None or rank>best[0]: best=(rank,t,m)
    return best[1:]

def report(name, result):
    print('\n'+name)
    for label,(a,b) in result.items():
        print(f'{label:14s} {a:3d}/{b:3d} ({a/b:.1%})' if b else f'{label}: n/a')

def main():
    torch.set_num_threads(1)
    rows=load('dataset.json')
    train,val=split(rows)
    test=load('test_dataset.json')
    assert not ({q.lower().strip() for q,i in rows}&{q.lower().strip() for q,i in test})
    old=fit(train,1)
    new=fit(train,2)
    t,m=calibrate(predictions(new,val,2))
    results={'baseline':metrics(predictions(old,test,1)), 'v2_raw':metrics(predictions(new,test,2)), 'v2_reject':metrics(predictions(new,test,2),t,m)}
    print(f'Train: {len(train)} | Calibration: {len(val)} | Regression test: {len(test)}')
    print(f'Rejection threshold: {t}; minimum probability margin: {m}')
    for name,res in results.items(): report(name,res)
    seen={tuple(encode(q)) for q,i in train}
    novel=[r for r in test if tuple(encode(r[0])) not in seen]
    report('v2 novel feature vectors (subset of regression test)',metrics(predictions(new,novel,2),t,m))
    print('\nRejected or misclassified test cases:')
    for q,y,p,s,margin in predictions(new,test,2):
        d=decide(p,s,margin,t,m)
        if d!=y: print(f'{q!r}: expected {LABELS[y]}, got {LABELS[d]} (raw {LABELS[p]}, score {s:.3f})')
    torch.save({'state_dict':new.state_dict(),'features':FEATURES,'labels':LABELS,'threshold':t,'min_margin':m},ROOT/'edgemind_v2.pt')
    (ROOT/'metrics.json').write_text(json.dumps({'train_count':len(train),'calibration_count':len(val),'test_count':len(test),'threshold':t,'min_margin':m,'novel_count':len(novel),'results':results},indent=2))

if __name__=='__main__': main()
