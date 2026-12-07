"""Strict parsers from the v2 preflight; no PyTorch dependency."""
import re
from decimal import Decimal
from tokenizer import normalize, NEG_RE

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
    ops={'+':'add','plus':'add','-':'subtract','minus':'subtract','*':'multiply','x':'multiply','×':'multiply','times':'multiply','multiplied by':'multiply','/':'divide','divided by':'divide'}
    m=re.fullmatch(fr'({NUM})\s*(multiplied by|divided by|plus|minus|times|[+*/x×-])\s*({NUM})',s)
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

