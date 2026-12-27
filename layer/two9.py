# first carries in a fresh window, with a pause after opening
import sys; sys.path.insert(0,r'U:\many-hands\rust\tests'); WAIT=float(sys.argv[1]); TT=float(sys.argv[2]); WHO=sys.argv[3]; sys.argv=['x','none']
exec(open(r'U:\many-hands\rust\tests\suite.py',encoding='utf8').read().split("if on('")[0])
def go(m,n,y,A):
    for i in range(4):
        r=str(m('drag',**(A if not i else at(n)),to_x=620,to_y=y,look=False))
        if 'not pressed' not in r: return
        time.sleep(.6)
T=time.time(); g=n=0; bad=[]
while time.time()-T<TT:
    refill(); a,b=MC(),MC(); h,p,r=explorer(a); b('use_window',window=h); q=H.Pipe(p); q('trace 1'); q('trace 2'); time.sleep(WAIT); A,B=at('фото1.png'),at('заметка1.txt')
    if WHO=='both':
        k=[threading.Thread(target=go,args=x) for x in ((a,'фото1.png',180,A),(b,'заметка1.txt',208,B))]; [x.start() for x in k]; [x.join() for x in k]
    else: go(a,'фото1.png',180,A); time.sleep(.8); go(a,'заметка1.txt',208,at('заметка1.txt'))
    ok=until(lambda:'фото1.png' in ls(r'\Картинки') and 'заметка1.txt' in ls(r'\Тексты'),3); n+=1; g+=ok
    if not ok: print('BAD',p,[q(f'state {i}')[:150] for i in (1,2,3,4)]); a.end(); b.end(); close(p); break
    if not ok: bad.append((ls(r'\Картинки'),ls(r'\Тексты')))
    a.end(); b.end(); time.sleep(1.5); close(p)
print(WHO,'pause',WAIT,g,'of',n,bad)
