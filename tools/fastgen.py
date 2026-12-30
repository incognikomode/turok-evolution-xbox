"""fastgen.py <gen dir> <out dir>: the lifted C with the guest's registers and x87 stack as local variables.
Registers go to g_cpu before every call and return (only those that may have changed) and are read back after a call.
The x87 stack: the depth each statement works at is known in the function, so its values are plain doubles; what
lies deeper (a caller's or a callee's value) stays in g_cpu. A function that does something unusual is left as it was."""
import re, sys, os, glob, collections
from multiprocessing import Pool
REGS=['eax','ecx','edx','esp','ebx','esi','edi']; EXTRA=['g_fp_cmp','g_fp_cc','g_fp_control_word']
PURE=re.compile(r'^(S?MEM(8|16|32|64)|MEMF|MEMD|PUSH32|POP32|CMP_\w+|TEST_\w+|LO8|HI8|LO16|SET_\w+|RECOMP_FP_PC|RECOMP_FCMP(_CC)?|RECOMP_PARITY8|RECOMP_BACKEDGE|RECOMP_DF_STEP|XBOX_PTR|[ZS]X(8|16)|memcpy|memset|memmove|MMX_\w+|XMM_\w+|RECOMP_I?DIV_CHECK|fabs|sqrt|sin|cos|tan|atan2|ldexp|log2|exp2|floor|ceil|recomp_frndint|recomp_f80_load|recomp_f80_store|recomp_cvttss2si|recomp_cvtss2si|recomp_cvtsd2si|recomp_cvttsd2si|recomp_fist|RO[LR](8|16|32)|RC_ROT|BSWAP(16|32)|fp_push|fp_pop|fp_top|fp_st1?|if|while|for|do|switch|sizeof|return|int8_t|int16_t|int32_t|int64_t|uint8_t|uint16_t|uint32_t|uint64_t|float|double|void|volatile|int|unsigned|isnan|recomp_fxam)$')
CALL=re.compile(r'\b([A-Za-z_]\w*)\s*\(')
class Odd(Exception): pass
def paren(s,i):   # index after the group that opens at i
    d=0
    while True:
        if i>=len(s): raise Odd('paren')
        d+=(s[i]=='(')-(s[i]==')'); i+=1
        if d==0: return i
def strip(s): return re.sub(r'/\*.*?\*/',' ',s)
def writes(t):
    w=set()
    for r in REGS+EXTRA:
        if r not in t: continue
        if re.search(r'(?<![\w.>])'+r+r'\s*(?:\+\+|--|(?:[-+*/%|&^]|<<|>>)?=(?!=))',t) or re.search(r'(\+\+|--|&\s*)'+r+r'\b',t) or re.search(r'\bSET_\w+\(\s*'+r+r'\b',t) or re.search(r'\bPOP32\([^;]*\b'+r+r'\b',t) or re.search(r'\bPUSH32\(\s*'+r+r'\b',t): w.add(r)
        if r in EXTRA[:2] and 'RECOMP_FCMP' in t: w.add(r)
    return w
def statements(body):
    """(text) pieces: one per simple statement at brace depth 0, whole lines for anything with braces"""
    out=[]; lines=body.split('\n'); k=0
    while k<len(lines):
        l=lines[k]; k+=1
        t=strip(l)
        if '/*' in t and '*/' not in t:      # comment over several lines
            while '*/' not in lines[k]: l+='\n'+lines[k]; k+=1
            l+='\n'+lines[k]; k+=1; t=strip(re.sub(r'/\*.*?\*/',' ',l,flags=re.S))
        if t.lstrip().startswith('#'):
            while l.endswith('\\'): l+='\n'+lines[k]; k+=1
            out.append(('raw',l)); continue
        while t.count('{')!=t.count('}') or t.count('(')!=t.count(')'):
            if k>=len(lines): raise Odd('braces')
            l+='\n'+lines[k]; t=strip(re.sub(r'/\*.*?\*/',' ',l,flags=re.S)); k+=1
        t=re.sub(r'/\*.*?\*/',' ',l,flags=re.S).strip()
        if not t: continue
        m=re.match(r'^(loc_\w+)\s*:\s*;?$',t)
        if m: out.append(('label',m[1])); continue
        if '{' in t or re.match(r'(else|for|while|do|switch)\b',t): out.append(('block',t)); continue
        # simple statements in one line
        i=0; d=0; a=0
        while i<len(t):
            c=t[i]; d+=(c=='(')-(c==')')
            if c==';' and d==0: s=t[a:i+1].strip(); a=i+1; s!=';' and out.append(('stmt',s))
            i+=1
        if t[a:].strip(): out.append(('stmt',t[a:].strip()))
    return out
def calls(t): return [m[1] for m in CALL.finditer(t) if not PURE.match(m[1])]
FPT=re.compile(r'\bfp_(push|pop|top|st1|st)\b\s*\(')
def convert(name,body,single=False):
    F0='float' if single else 'double'
    if 'setjmp' in body or 'longjmp' in body or 'recomp_eflags' in body or 'fnsave' in body or 'frstor' in body or '__try' in body: raise Odd('special')
    body=re.sub(r'\bg_(eax|ecx|edx|esp|ebx|esi|edi)\b',r'\1',body)
    body=re.sub(r'\bg_fp_stack\[\(g_fp_top \+ (\d+)\) & 7\]',r'fp_st(\1)',body)
    body=re.sub(r'\{ double _t = (fp_\w+\(\d*\)); fp_push\(_t\); \}',r'fp_push(\1);',body)
    P=[p for p in statements(body) if not (p[0]=='raw' and re.match(r'\s*#\s*(define|undef)\s+fp_',p[1]))]
    for k,t in P:
        if k=='raw' and not t.strip().startswith('#undef'): raise Odd('directive')
        if 'g_fp_stack' in t or ('g_fp_top' in t and '((g_fp_top & 7u) << 11)' not in t): raise Odd('fp internals')
        if k=='block' and re.search(r'\bfp_(push|pop)\b',t) and re.search(r'\b(if|else|for|while|do|goto|return)\b',t): raise Odd('fp in block')
        if k=='block' and re.search(r'\bgoto\b',t) and re.search(r'\bfp_',t): raise Odd('fp goto block')
        if k=='stmt' and re.match(r'if\b',t) and re.search(r'\bfp_(push|pop)\b',t): raise Odd('fp under if')
    used=[r for r in REGS+EXTRA if re.search(r'\b'+r+r'\b',body) or (r in EXTRA[:2] and 'RECOMP_FCMP' in body) or (r==EXTRA[2] and 'RECOMP_FP_PC' in body and not single)]
    maxd=[0]
    def fp(t,d):
        """the statement with the stack at depth d, and the depth after"""
        o='';
        m=FPT.search(t)
        while m:
            o+=t[:m.start()]; e=paren(t,m.end()-1); arg=t[m.end():e-1]; t=t[e:]; w=m[1]
            if w=='push':
                v,d2=fp(arg,d)
                if d2!=d: raise Odd('nested push')
                if d>=8: raise Odd('deep')
                o+=f'_f{d} = ({F0})({v})'; d+=1; maxd[0]=max(maxd[0],d)
            elif w=='pop':
                if d: d-=1; o+='((void)0)'
                else: o+='(_c->r_fp_top = (_c->r_fp_top + 1) & 7)'
            else:
                i={'top':0,'st1':1}.get(w)
                if i is None:
                    if not re.match(r'^\s*\d+u?\s*$',arg): raise Odd('st index')
                    i=int(arg.strip().rstrip('u'))
                o+=f'_f{d-1-i}' if i<d else f'_c->r_fp_stack[(_c->r_fp_top + {i-d}) & 7]'
            m=FPT.search(t)
        return (o+t).replace('(g_fp_top & 7u)',f'((uint32_t)(_c->r_fp_top - {d}) & 7u)'),d
    def flush(d): return ''.join(f'_c->r_fp_top = (_c->r_fp_top + 7) & 7; _c->r_fp_stack[_c->r_fp_top] = _f{i}; ' for i in range(d))
    F=lambda r:'_c->r_'+(r[2:] if r in EXTRA else r)
    order=lambda s:[r for r in REGS+EXTRA if r in s and r in used]
    spill=lambda dirty:''.join(f'{F(r)} = {r}; ' for r in order(dirty))
    reload=''.join(f'{r} = {F(r)}; ' for r in used)
    labels={t:i for i,(k,t) in enumerate(P) if k=='label'}
    inD={}; inW=collections.defaultdict(set)
    def jump(t,d,w):   # flow into the labels a statement goes to
        ch=False
        for g in re.findall(r'\bgoto\s+(\w+)',t):
            if g not in labels: raise Odd('goto out')
            ch|=flow(g,d,w)
        return ch
    def flow(g,d,w):
        ch=False
        if g not in inD: inD[g]=d; ch=True
        elif inD[g]!=d and inD[g]!=0: inD[g]=0; ch=True
        if not w<=inW[g]: inW[g]|=w; ch=True
        return ch
    def ends(t): return re.match(r'(goto|return)\b',t) is not None
    def run(emit):
        d=0; w=set(); live=True; ch=False; o=[]
        for i,(k,t) in enumerate(P):
            if k=='raw': continue
            if k=='label':
                if live:
                    ch|=flow(t,d,w)
                    if emit and inD[t]!=d: o.append('    '+flush(d))
                if t not in inD:
                    if emit: o.append(f'{t}: ;')
                    live=False; d=0; w=set(); continue     # nothing (yet) leads here
                live=True; d=inD[t]; w=set(inW[t]);
                if emit: o.append(f'{t}: ;')
                continue
            if not live:
                if emit and re.search(r'\b(u?int\d*_t|int|double|float)\s+\w+\s*(=|;|\[)',t) and not re.match(r'if',t): raise Odd('declaration in dead code')
                continue
            c=calls(t); cond=k=='block' or re.match(r'if\b',t) is not None
            if c and k=='stmt' and writes(t)&set(REGS): raise Odd('result of a call')   # the reload after it would lose it
            if c or re.search(r'\breturn\b',t):
                if cond:
                    if d and emit: o.append('    '+flush(d))
                    d=0; w1=w|writes(t)
                    if emit:
                        if k=='stmt':
                            e=paren(t,t.index('(')); h=t[:e]; r=t[e:].strip()
                            if calls(h): raise Odd('call in condition')
                            if re.match(r'return\b',r): o.append(f'    {h} {{ {spill(w)}{r} }}')
                            else: o.append(f'    {h} {{ {spill(w)}{fp(r,0)[0]} {reload}}}')
                        else:
                            # inside a block: put every register away before and fetch them after each call statement
                            def one(m): return m
                            s=t; res=''; a=0; dd=0; j=0
                            segs=re.split(r'([;{}])',s); buf=''; outb=''
                            q=''; depth=0
                            for g in segs:
                                q+=g
                                if g in '{}' and g: outb+=q; q=''; continue
                                if g==';':
                                    if q.count('(')!=q.count(')'): continue
                                    if calls(q) or re.search(r'\breturn\b',q):
                                        m=re.match(r'^(\s*(?:else\s+)?(?:if\s*(?=\()))',q)
                                        h=''
                                        if m: e=paren(q,m.end()); h=q[:e]; q=q[e:]
                                        elif re.match(r'^\s*(else|for|while|do)\b',q): raise Odd('call in loop header')
                                        if calls(h): raise Odd('call in condition')
                                        if re.match(r'\s*return\b',q): outb+=f'{h} {{ {spill(used)}{q} }}'
                                        elif re.match(r'\s*(u?int\d*_t|int|double|float)\s+\w+',q): outb+=f'{h} {spill(used)}{q} {reload}'
                                        else: outb+=f'{h} {{ {spill(used)}{q} {reload}}}'
                                        if h and False: pass
                                    else: outb+=q
                                    q=''
                            outb+=q
                            if re.search(r'\bfp_',outb): outb=fp(outb,0)[0]
                            o.append('    '+outb)
                    w=w1|(set(used) if k=='block' else set()); ch|=jump(t,d,w); continue
                if emit:
                    if re.match(r'return\b',t): o.append(f'    {flush(d)}{spill(w)}{t}')
                    else: o.append(f'    {flush(d)}{spill(w)}{fp(t,0)[0]} {reload}')
                if re.match(r'return\b',t): live=False
                d=0; w=set(); ch|=jump(t,d,w)
                w|=writes(t)&set(used) if re.search(r'=\s*recomp',t) else set()
                continue
            s,d2=fp(t,d)
            if d!=d2 and cond: pass
            w=w|(writes(t)&set(used))
            g=re.findall(r'\bgoto\s+(\w+)',t)
            if g:
                ch|=jump(t,d2,w)
                if emit and any(inD[x]!=d2 for x in g):
                    if len(g)>1 or k=='block': raise Odd('uneven jumps')
                    s=re.sub(r'\bgoto\s+\w+\s*;',lambda m:'{ '+flush(d2)+m[0]+' }',s)
            if emit: o.append('    '+s)
            d=d2
            if ends(t): live=False
        if emit and live: o.append('    '+flush(d)+spill(w))
        return ch,o
    for _ in range(200):
        if not run(False)[0]: break
    else: raise Odd('no end')
    o=run(True)[1]
    head=['    struct recomp_cpu *const _c = &g_cpu;']+[f'    uint32_t {r} = {F(r)};' for r in used if r in REGS]+[f'    int {r} = {F(r)};' for r in used if r=='g_fp_cmp']+[f'    uint16_t {r} = {F(r)};' for r in used if r in EXTRA[1:]]
    if maxd[0]: head.append(f'    {F0} '+', '.join(f'_f{i} = 0' for i in range(maxd[0]))+';')
    return '\n'.join(head+['    (void)_c;']+o)
def floats(b):
    """only singles go onto the stack, and nothing sets the precision"""
    if re.search(r'\bMEMD\(|SMEM64|MEM64|g_fp_control_word|log2|exp2|ldexp|frndint|f80|fxam|atan2|\btan\(',b): return False
    b=re.sub(r'\{ double _t = (.*?); fp_push\(_t\); \}',r'fp_push(\1);',b); i=0
    b='\n'.join(l for l in b.split('\n') if not re.match(r'\s*(#|g_fp_top = \(g_fp_top \+ 7u|g_fp_stack\[g_fp_top\] = _fp_v)',l))
    for m in re.finditer(r'\bfp_push\(',b):
        a=b[m.end():paren(b,m.end()-1)-1].strip()
        if not re.match(r'^(MEMF\(.*\)|fp_\w+\(\d*\)|g_fp_stack\[.*\]|[01](\.0)?|\(double\)MEMF\(.*\))$',a): return False
    return True
FN=re.compile(r'^(static )?void (\w+)\(void\)\n\{\n(.*?)^\}$',re.S|re.M)
def dynamic(s): return re.sub(r'\bg_fp_(cmp|cc|control_word)\b',r'g_cpu.r_fp_\1',re.sub(r'(?<![\w#])(eax|ecx|edx|esp|ebx|esi|edi)\b',r'g_\1',s.replace('RECOMP_FP_PC(','RECOMP_FP_PC_G(')))
def one(a):
    p,q=a; s=open(p,encoding='utf-8').read(); st=collections.Counter(); out=[]; pos=0
    for m in FN.finditer(s):
        out.append(re.sub(r'^/\*\*.*?\*/\n','',s[pos:m.start()],flags=re.S|re.M)); pos=m.end()
        try:
            b=convert(m[2],m[3]); st['ok']+=1
            if 'RECOMP_FP_PC' in m[3] and floats(m[3]):
                f=convert(m[2],m[3],True).replace('RECOMP_FP_PC(','RECOMP_FP_SINGLE(').replace('fabs(','fabsf('); st['also as float']+=1
                out.append(f'static void {m[2]}_single(void)\n{{\n{f}\n}}\n')
                b=f'    if (RECOMP_IS_SINGLE()) {{ {m[2]}_single(); return; }}\n'+b
        except Odd as e: st[str(e)]+=1; b=dynamic(m[3])
        out.append(f'{m[1] or ""}void {m[2]}(void)\n{{\n{b}\n}}')
    out.append(s[pos:]); t=''.join(out)
    i=t.index('#include "recomp_funcs.h"')+len('#include "recomp_funcs.h"')
    t=t[:i]+'\n#undef eax\n#undef ecx\n#undef edx\n#undef esp\n#undef ebx\n#undef esi\n#undef edi\n#undef g_fp_cmp\n#undef g_fp_cc\n#undef g_fp_control_word\n#define RECOMP_IS_SINGLE() (!(g_cpu.r_fp_control_word & 0x300u))\n#define RECOMP_FP_PC_G(x) ((g_cpu.r_fp_control_word & 0x300u) ? (double)(x) : (double)(float)(x))\n#define RECOMP_FP_SINGLE(x) ((float)(x))\n#define recomp_fp_round24(x) ((double)(float)(x))\n'+t[i:]
    if not os.path.exists(q) or open(q,encoding='utf-8').read()!=t: open(q,'w',encoding='utf-8',newline='\n').write(t)
    return st
if __name__=='__main__':
    src,dst=sys.argv[1:3]; os.makedirs(dst,exist_ok=True); L=sorted(glob.glob(src+'/recomp_0*.c')); T=collections.Counter()
    with Pool(8) as p:
        for c in p.imap_unordered(one,[(f,os.path.join(dst,os.path.basename(f))) for f in L]): T+=c
    print(T.most_common())
