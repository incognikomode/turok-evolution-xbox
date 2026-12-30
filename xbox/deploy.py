"""deploy.py <ip> install <msix> <version> | launch | stop | get <file> <local> | shot <png> | state   - only touches our own HomeDev.TurokEvolution app"""
import base64, http.cookiejar, json, sys, time, ssl, urllib.error, urllib.parse, urllib.request
ip, cmd, *a = sys.argv[1:]; ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
jar = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx), urllib.request.HTTPCookieProcessor(jar)); bd = 'dmboundary'; b64 = lambda s: urllib.parse.quote(base64.b64encode(s.encode()).decode(), safe='')
def call(path, data=None, headers=None, method=None, t=60):
    tok = next((c.value for c in jar if c.name == 'CSRF-Token'), ''); q = urllib.request.Request(f'https://{ip}:11443' + path, data=data, headers={'X-CSRF-Token': tok, **(headers or {})}, method=method)
    try:
        with op.open(q, timeout=t) as r: return r.status, r.read()
    except urllib.error.HTTPError as e: return e.code, e.read()
def pkgs(): return [p for p in json.loads(call('/api/app/packagemanager/packages')[1])['InstalledPackages'] if p['PackageFullName'].startswith('HomeDev.TurokEvolution_')]
def pkg():   # the version the signed-in user has: a new version can sit beside it, installed for the default account only
    return next((p for p in pkgs() if any('UserMgr' in u['UserDisplayName'] for u in p['RegisteredUsers'])), None) or next(iter(pkgs()), None)
call('/'); p = pkg(); full = p and p['PackageFullName']
if cmd == 'install':
    if full: call('/api/taskmanager/app?package=' + b64(full), method='DELETE')
    d = f'--{bd}\r\nContent-Disposition: form-data; name="turok.msix"; filename="turok.msix"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode() + open(a[0], 'rb').read() + f'\r\n--{bd}--\r\n'.encode()
    print('install', *call('/api/app/packagemanager/package?package=turok.msix', d, {'Content-Type': f'multipart/form-data; boundary={bd}'}, t=300))
    seen = None; t = time.time()     # the state can still be that of an older install: only the new version, or an error, counts
    while time.time() - t < 60:
        s, r = call('/api/app/packagemanager/state'); r = r.decode(errors='replace').strip()[:600]
        if (s, r) != seen: print(f'{time.time() - t:.0f}s state', s, r); seen = (s, r)
        p = pkg()
        if p and f'_{a[1]}_' in p['PackageFullName']: print('installed', p['PackageFullName']); break
        if s != 204 and '"Success" : true' not in r: sys.exit('install failed')
        if s == 200 and time.time() - t > 12: print('installed (list not updated yet)'); break
        time.sleep(.5)
    else: sys.exit('the new version did not appear')
elif cmd == 'remove':    # our own app only
    for p in pkgs(): print('remove', p['PackageFullName'], *call('/api/app/packagemanager/package?package=' + p['PackageFullName'], method='DELETE')); time.sleep(5)
    print('left:', [p['PackageFullName'] for p in pkgs()])
elif cmd == 'launch': print('launch', *call(f"/api/taskmanager/app?appid={b64(p['PackageRelativeId'])}&package={b64(full)}", b''))
elif cmd == 'stop': print('stop', *call('/api/taskmanager/app?package=' + b64(full), method='DELETE'))
elif cmd == 'get':
    s, d = call(f'/api/filesystem/apps/file?knownfolderid=LocalAppData&packagefullname={full}&path=%5C%5CLocalState' + (''.join('%5C%5C' + x for x in a[2].split('/')) if len(a) > 2 else '') + '&filename=' + urllib.parse.quote(a[0]), t=120); print(s, len(d)); open(a[1], 'wb').write(d)
elif cmd == 'send':    # send <folder on the console> <file>...: large files, straight from disk
    import os
    for f in a[1:]:
        n = os.path.basename(f); h = f'--{bd}\r\nContent-Disposition: form-data; name="{n}"; filename="{n}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode(); e = f'\r\n--{bd}--\r\n'.encode(); t0 = time.time(); z = os.path.getsize(f)
        def body(f=f, h=h, e=e):
            yield h
            with open(f, 'rb') as g:
                while c := g.read(1 << 20): yield c
            yield e
        fo = ''.join('%5C%5C' + x for x in a[0].split('/')); s = call(f'/api/filesystem/apps/file?knownfolderid=LocalAppData&packagefullname={full}&path=%5C%5CLocalState{fo}', body(), {'Content-Type': f'multipart/form-data; boundary={bd}', 'Content-Length': str(len(h) + z + len(e))}, t=300)[0]; print('send', n, s, f'{z / 1048576:.1f} MB in {time.time() - t0:.0f} s', flush=True)
elif cmd == 'delete': print('delete', *call(f'/api/filesystem/apps/file?knownfolderid=LocalAppData&packagefullname={full}&path=%5C%5CLocalState' + ''.join('%5C%5C' + x for x in a[1].split('/')) + '&filename=' + a[0], method='DELETE'))
elif cmd == 'put':
    d = f'--{bd}\r\nContent-Disposition: form-data; name="{a[1]}"; filename="{a[1]}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode() + open(a[0], 'rb').read() + f'\r\n--{bd}--\r\n'.encode()
    print('put', *call(f'/api/filesystem/apps/file?knownfolderid=LocalAppData&packagefullname={full}&path=%5C%5CLocalState{''.join(chr(37)+'5C'+chr(37)+'5C'+x for x in a[2].split('/')) if len(a) > 2 else ''}', d, {'Content-Type': f'multipart/form-data; boundary={bd}'}))
elif cmd == 'shot': s, d = call('/ext/screenshot?download=true'); print('shot', s, len(d)); open(a[0], 'wb').write(d)
elif cmd == 'state': print(full, [x['ImageName'] for x in json.loads(call('/api/resourcemanager/processes')[1])['Processes'] if x.get('PackageFullName')])
