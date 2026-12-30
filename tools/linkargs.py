import json,re
c=[x for x in json.load(open('../fastlink.json')) if x.get('output','').replace('\\','/')=='turok_recomp.exe'][0]['command']; a=re.split(r'\\link\.exe"?\s',c)[-1].split(' && ')[0].rstrip().rstrip('"')
a=re.sub(r'CMakeFiles\\turok_recomp\.dir\\src\\recomp\\gen\\(recomp_00\d+\.c)\.obj',r'..\\fastobj\\\1.obj',a); a=re.sub(r'turok_recomp\.(exe|pdb|lib|map)',r'turok_fast.\1',a)
open('../fastlink.rsp','w').write('\n'.join(a.split()))
