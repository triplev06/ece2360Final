import json
from pathlib import Path
from chat import Assistant, preflight, math_args
from tokenizer import encode

assert len(encode('hello'))==128
assert encode('how are you')!=encode('how do you grow tomatoes')
assert encode('turn on the led')!=encode('do not turn on the led')
assert math_args('subtract 1 from 5')=={'operation':'subtract','a':'5','b':'1'}
assert math_args('12 times 5')=={'operation':'multiply','a':'12','b':'5'}
assert preflight('do not turn on the led','control')[0]=='blocked_or_clarify'
assert preflight('turn the fan on then off','control')[0]=='clarify'
assert preflight('divide 8 by 0','calculator')[0]=='calculator_error'
assert preflight('explain the led color mechanism','control')[0]=='clarify'
assert preflight('turn on the led','control')[0]=='control'
print('Deterministic tokenizer and preflight checks passed.')
bot=Assistant()
for c in json.loads(Path(__file__).with_name('challenge_cases.json').read_text()):
    r=bot.inspect(c['text']); print(f"{c['text']!r}: expected {c['expected']}, got {r['result']} ({r['raw_intent']}, {r['score']:.2f})")
