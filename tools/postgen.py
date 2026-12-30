"""postgen.py: one small change to the converted code. The game asks the graphics chip to flush its write buffer and
waits until a bit clears; there is no such buffer here, so the flush counts as done at once."""
import glob
n=0
for f in glob.glob('base/src/recomp/gen/recomp_0*.c'):
    t=open(f,encoding='utf-8',newline='').read(); u=t.replace('MEM32(eax + 0x100410) = ecx;','MEM32(eax + 0x100410) = ecx & ~0x10000u; /* postgen */')
    if u!=t: n+=t.count('MEM32(eax + 0x100410) = ecx;'); open(f,'w',encoding='utf-8',newline='').write(u)
print('flushes changed:',n); assert n==2
# the calls through a pointer set eax by its real name: in the quicker code eax can be a local variable
f='base/src/recomp/gen/recomp_types.h'; t=open(f,encoding='utf-8',newline='').read(); u=t.replace('; eax = 0;','; g_eax = 0;')
print('header lines changed:',t.count('; eax = 0;')); assert t.count('; eax = 0;')==10; open(f,'w',encoding='utf-8',newline='').write(u)
