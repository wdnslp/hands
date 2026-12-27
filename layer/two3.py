# two agents carry two files at the very same moment
import sys; sys.path.insert(0,r'U:\many-hands\rust\tests'); sys.argv=['x','none']
exec(open(r'U:\many-hands\rust\tests\suite.py',encoding='utf8').read().split("if on('")[0])
for n in range(4):
    refill(); a,b=MC(),MC(); h,p,r=explorer(a); b('use_window',window=h); A,B=at('фото3.png'),at('заметка1.txt'); t=time.time()
    k=[threading.Thread(target=lambda:a('drag',**A,to_x=620,to_y=180,look=False)),threading.Thread(target=lambda:b('drag',**B,to_x=620,to_y=208,look=False))]; [x.start() for x in k]; [x.join() for x in k]; t=time.time()-t
    ck('at the same moment',until(lambda:'фото3.png' in ls(r'\Картинки') and 'заметка1.txt' in ls(r'\Тексты')),(round(t,2),ls(r'\Картинки'),ls(r'\Тексты'))); a.end(); b.end(); time.sleep(1); close(p)
