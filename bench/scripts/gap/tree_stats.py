import os, sys
root = sys.argv[1]
os.chdir(root)
files=nonascii=utf8nonascii=invalid=binary=0; total=0; lines=0
for dp,dns,fns in os.walk('.'):
    if '.git' in dns: dns.remove('.git')
    for f in fns:
        p=os.path.join(dp,f)
        if os.path.islink(p): continue
        b=open(p,'rb').read(); files+=1; total+=len(b); lines+=b.count(b'\n')
        if b'\0' in b[:8192]: binary+=1
        if any(x>=128 for x in b):
            nonascii+=1
            try: b.decode('utf-8'); utf8nonascii+=1
            except: invalid+=1
print(dict(files=files,bytes=total,lines=lines,files_with_nonascii=nonascii,utf8_nonascii=utf8nonascii,nonascii_invalid_utf8=invalid,binary=binary))
