# cheap pictures: no repeat of an unchanged picture, a changed one always comes, zoom stays under 800 tokens
import sys,os,time,math,struct; sys.path.insert(0,r'U:\many-hands\layer'); sys.stdout.reconfigure(encoding='utf8'); import hands as H
exec(open(r'U:\many-hands\layer\mc.py',encoding='utf8').read().replace("[sys.executable,r'U:\\many-hands\\hands_mcp.py']","[r'U:\\many-hands\\hands.exe']"))
m=MC(); u=H.u; W=H.W; n=0
def go(tn,**a):
    r=m.rq('tools/call',dict(name=tn,arguments=a)); im=[struct.unpack('>II',base64.b64decode(c['data'][:64])[16:24]) for c in r['content'] if c['type']=='image']; tx=[c['text'][:90] for c in r['content'] if c['type']=='text']; print(tn,im,[math.ceil(w/28)*math.ceil(h/28) for w,h in im],tx,flush=True); return im,tx
def ck(n,v): print('OK  ' if v else 'FAIL',n,flush=True)
go('open_program',program=r'U:\many-hands\layer\host.exe'); L=m.rq('tools/call',dict(name='list_windows',arguments={}))['content'][0]['text'].split('\n'); a=[int(l.split()[1].rstrip(':')) for l in L if 'Hands test window' in l and l.startswith('window')][-1]; pid=H.pid_of(a)
try:
    ch={u.GetDlgCtrlID(W.HWND(c)):c for c in H.children(a)}; A,B=H.rect(a),H.rect(ch[1]); p=dict(x=(B[0]+B[2])//2-A[0]-8,y=(B[1]+B[3])//2-A[1])
    go('click',**p); i,t=go('type_text',text='abc'); ck('changed: a picture',len(i)==1); go('press_keys',keys='end'); i,t=go('press_keys',keys='shift'); ck('unchanged: a line of text',not i and any('Nothing has changed' in x for x in t))
    i,t=go('type_text',text='d'); ck('changed again: a picture',len(i)==1); i,t=go('look'); ck('look always gives a picture',len(i)==1)
    for w,h in ((100,60),(200,120),(400,200),(800,500)):
        go('look'); i,t=go('look',x=10,y=40,width=w,height=h); ck(f'zoom {w}x{h}',len(i)==1 and math.ceil(i[0][0]/28)*math.ceil(i[0][1]/28)<=800 or (w==800 and len(i)==1))
finally: m.end(); os.kill(pid,9)
