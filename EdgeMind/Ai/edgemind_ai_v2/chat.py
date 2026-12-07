"""Local test console: classify, validate, and print a proposed tool call only."""
import re
from decimal import Decimal
from pathlib import Path
import torch
from torch import nn
from tokenizer import encode, FEATURES, normalize, NEG_RE
from train import LABELS, decide

ROOT=Path(__file__).resolve().parent
NUM=r'[+-]?\d+(?:\.\d+)?'
DEVICE=r'(?:led|light|fan|buzzer)'
COLOR=r'(?:red|green|blue|white)'

def clean(text):
    return re.sub(r'\s+',' ',normalize(text).strip()).rstrip('?.!').strip()

def unwrap(text):
    s=clean(text)
    # Permit common polite wrappers, not arbitrary additional clauses.
    s=re.sub(r'^(?:(?:can|could|would) you |please )+', '', s)
    return re.sub(r' (?:please|now)$','',s)

def math_args(text):
    s=unwrap(text)
    s=re.sub(r'^(?:what is|how much is|calculate|compute|math) ', '', s)
    ops={'+':'add','plus':'add','-':'subtract','minus':'subtract','*':'multiply','times':'multiply','multiplied by':'multiply','/':'divide','divided by':'divide'}
    m=re.fullmatch(fr'({NUM})\s*(multiplied by|divided by|plus|minus|times|[+*/-])\s*({NUM})',s)
    if m: a,op,b=m.groups(); op=ops[op]
    else:
        m=re.fullmatch(fr'(add|multiply|divide|subtract) ({NUM}) (and|by|from) ({NUM})',s)
        if not m: return None
        op,a,join,b=m.groups()
        if join not in {'add':{'and'},'multiply':{'by'},'divide':{'by'},'subtract':{'from'}}[op]: return None
        if op=='subtract': a,b=b,a
    if len(a)>16 or len(b)>16: return None
    return {'operation':op,'a':a,'b':b}

def control_args(text):
    s=unwrap(text)
    m=re.fullmatch(fr'(?:turn|switch) (?:the )?({DEVICE}) (on|off)',s)
    if m: return {'device':m[1],'state':m[2]}
    m=re.fullmatch(fr'(?:turn|switch) (on|off) (?:the )?({DEVICE})',s)
    if m: return {'device':m[2],'state':m[1]}
    m=re.fullmatch(fr'(?:enable|disable) (?:the )?({DEVICE})',s)
    if m: return {'device':m[2],'state':'on' if m[1]=='enable' else 'off'}
    m=re.fullmatch(fr'(?:set |make |change )?(?:the )?(led|light)(?: color)?(?: to)? ({COLOR})',s)
    if m: return {'device':m[1],'color':m[2]}
    m=re.fullmatch(fr'({DEVICE}) (on|off)',s)
    if m: return {'device':m[1],'state':m[2]}
    if s=='beep': return {'device':'buzzer','action':'beep'}
    return None

def preflight(text, intent):
    s=clean(text)
    # Apply before dispatch regardless of the predicted label.
    has_control=bool(re.search(r'\b(?:turn|switch|set|enable|disable|make|change|beep)\b',s) and re.search(r'\b(?:led|light|fan|buzzer|beep)\b',s))
    if has_control and NEG_RE.search(s): return 'blocked_or_clarify',None
    if has_control and (re.search(r'\bon\b',s) and re.search(r'\boff\b',s) or re.search(r'\b(?:then|or|but|if|should)\b',s)):
        return 'clarify',None
    if intent=='unknown': return 'unknown',None
    if intent=='control':
        args=control_args(text)
        return ('control',args) if args else ('clarify',None)
    if intent=='calculator':
        args=math_args(text)
        if not args: return 'clarify',None
        if args['operation']=='divide' and Decimal(args['b'])==0: return 'calculator_error',None
        return 'calculator',args
    # Other tools are not implemented yet. A classification is not a tool result.
    return intent,None

class Assistant:
    def __init__(self):
        checkpoint=torch.load(ROOT/'edgemind_v2.pt',map_location='cpu',weights_only=True)
        if checkpoint['features']!=FEATURES or checkpoint['labels']!=LABELS:
            raise ValueError('Checkpoint schema mismatch; retrain with train.py')
        self.model=nn.Sequential(nn.Linear(128,16),nn.ReLU(),nn.Linear(16,8))
        self.model.load_state_dict(checkpoint['state_dict'])
        self.model.eval()
        self.threshold=checkpoint['threshold']; self.margin=checkpoint['min_margin']

    @torch.inference_mode()
    def classify(self,text):
        if not text.strip(): return 'unknown',0.,0.,'unknown'
        scores=self.model(torch.tensor(encode(text),dtype=torch.float32)).softmax(dim=0)
        v,i=scores.topk(2)
        score=float(v[0]); margin=float(v[0]-v[1]); raw=int(i[0]); selected=decide(raw,score,margin,self.threshold,self.margin)
        return LABELS[selected],score,margin,LABELS[raw]

    def inspect(self,text):
        intent,score,margin,raw=self.classify(text)
        result,args=preflight(text,intent)
        return {'raw_intent':raw,'intent':intent,'score':score,'margin':margin,'result':result,'arguments':args}

if __name__=='__main__':
    bot=Assistant()
    print('EdgeMind v2 | CPU prototype | no tool execution. Type exit to quit.')
    while True:
        try: q=input('\nYou: ')
        except (EOFError,KeyboardInterrupt): break
        if q.strip().lower()=='exit': break
        r=bot.inspect(q)
        print(f"Intent: {r['intent']} (raw: {r['raw_intent']}, score: {r['score']:.1%})")
        print('Preflight:',r['result'])
        if r['arguments']: print('Proposed arguments:',r['arguments'])
        if r['result']=='unknown': print('I do not know how to answer that.')
        elif r['result'] in ('clarify','blocked_or_clarify'): print('Please clarify; no action taken.')
        elif r['result']=='calculator_error': print('Cannot divide by zero.')
