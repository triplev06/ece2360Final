import json,struct,sys
from pathlib import Path
p=Path(sys.argv[1]); m=json.loads((p/'metadata.json').read_text()); v=json.loads((p/'vectors.json').read_text()); assert m['architecture']==[128,16,8]; assert len(m['features'])==128
w=struct.unpack('<2048b16i128b8i',(p/'weights.bin').read_bytes())
def arr(name,typ,vals): return 'static const '+typ+' '+name+'[] = {'+','.join(map(str,vals))+'};\n'
def strings(name,vals): return 'static const char* const '+name+'[] = {'+','.join(json.dumps(x,ensure_ascii=True) for x in vals)+'};\n'
root=Path(__file__).parent
(root/'model.h').write_text('#pragma once\n#include <stdint.h>\n'+arr('NN_W1','int8_t',w[:2048])+arr('NN_B1','int32_t',w[2048:2064])+arr('NN_W2','int8_t',w[2064:2192])+arr('NN_B2','int32_t',w[2192:])+strings('VOCAB',m['features'][:112])+strings('PHRASES',[x.removeprefix('phrase:') for x in m['features'][112:120]])+strings('LABELS',m['labels'])+'static constexpr double SCALE='+str(m['logit_scale'])+', THRESHOLD='+str(m['threshold'])+', MARGIN='+str(m['min_margin'])+';\n')
with (root/'vectors.h').open('w') as f:
 f.write('#pragma once\n#include <stdint.h>\nstruct Vector { const char* question; uint8_t x[128]; int16_t h[16]; int32_t z[8]; int raw, final; };\nstatic const Vector VECTORS[] = {\n')
 for r in v:
  q='nullptr' if r['question'] is None else json.dumps(r['question'],ensure_ascii=True)
  f.write('{'+q+','+','.join('{'+','.join(map(str,r[k]))+'}' for k in ('input','hidden','logits'))+','+str(r['raw_id'])+','+str(r['final_id'])+'},\n')
 f.write('};\n')
print(f'Generated model.h and vectors.h ({len(v)} vectors)')
