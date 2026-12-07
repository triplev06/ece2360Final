"""Fixed binary features; no ML runtime needed for tokenization."""
import re

VOCAB_V1 = '''temperature temp hot warm cold humidity humid online
light bright dark room sensor level reading num
calculate math plus add minus subtract times multiply
divide sum + - * / how you
led red green blue white color on off
turn set buzzer beep fan enable disable doing
explain define capacitor resistor voltage current pwm adc
hello hi hey thanks name status diagnostics help'''.split()
EXTRA = '''what is are do does can could would please the
me my your i it in of for to and
read show check get current ambient brightness warmer
make switch change divided multiplied compute
gpio transistor inductor logic gate circuit work mean
commands options menu interface remote bluetooth'''.split()
# 'current' already appears in the original vocabulary; replace duplicate.
EXTRA[EXTRA.index('current')] = 'system'
VOCAB = VOCAB_V1 + EXTRA
PHRASES = ['how are', 'what can', 'turn on', 'turn off', 'how does', 'what is', 'do not', 'your name']
STATS = ['unknown_ge1', 'unknown_ge3', 'words_ge4', 'words_ge7', 'numbers_ge1', 'numbers_ge2', 'question_mark', 'negation']
FEATURES = VOCAB + ['phrase:'+p for p in PHRASES] + STATS
assert len(VOCAB_V1)==64 and len(EXTRA)==48 and len(FEATURES)==128 and len(set(FEATURES))==128, (len(EXTRA),len(FEATURES))
TOKEN_RE = re.compile(r"[a-z]+|\d+(?:\.\d+)?|[+*/-]", re.ASCII)
NEG_RE = re.compile(r"\b(?:not|never|no|don't|dont|cannot|can't|cant|won't|wont|shouldn't|shouldnt|stop)\b")

def normalize(text):
    return text.lower().replace('’', "'")

def tokens(text):
    return TOKEN_RE.findall(normalize(text))

def encode(text, version=2):
    t = tokens(text)
    normalized = ['num' if x[0].isdigit() else x for x in t]
    present = set(normalized)
    if version==1:
        return [int(w in present) for w in VOCAB_V1]
    unknown = sum(w not in VOCAB for w in normalized)
    words = sum(w[0].isalpha() for w in t)
    numbers = sum(w[0].isdigit() for w in t)
    pairs = {a+' '+b for a,b in zip(t,t[1:])}
    return ([int(w in present) for w in VOCAB] + [int(p in pairs) for p in PHRASES] +
            [int(v) for v in [unknown>=1, unknown>=3, words>=4, words>=7, numbers>=1, numbers>=2, '?' in text, bool(NEG_RE.search(normalize(text)))]])
