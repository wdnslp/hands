# read-only: list win32u.dll exports related to input and show whether each is a plain syscall stub
import ctypes, struct
p = r'C:\Windows\System32\win32u.dll'
d = open(p,'rb').read()
pe = struct.unpack_from('<I',d,0x3c)[0]
nsec = struct.unpack_from('<H',d,pe+6)[0]; opt = struct.unpack_from('<H',d,pe+20)[0]
exp_rva = struct.unpack_from('<I',d,pe+24+112)[0]
secs=[]
for i in range(nsec):
    o=pe+24+opt+40*i
    vs,va,rs,ro=struct.unpack_from('<IIII',d,o+8); secs.append((va,max(vs,rs),ro))
def off(r):
    for va,s,ro in secs:
        if va<=r<va+s: return r-va+ro
e=off(exp_rva)
nf,nn=struct.unpack_from('<II',d,e+20); af,an,ao=struct.unpack_from('<III',d,e+28)
names={}
for i in range(nn):
    nr=struct.unpack_from('<I',d,off(an)+4*i)[0]; s=d[off(nr):d.index(b'\0',off(nr))].decode()
    o=struct.unpack_from('<H',d,off(ao)+2*i)[0]; names[s]=struct.unpack_from('<I',d,off(af)+4*o)[0]
user=[n for n in names if n.startswith('NtUser')]
stub=[n for n in user if d[off(names[n]):off(names[n])+4]==b'\x4c\x8b\xd1\xb8']
print('exports',len(names),'NtUser*',len(user),'plain stubs',len(stub))
keys=['Cursor','KeyState','Foreground','Capture','GetMessage','PeekMessage','WaitMessage','MsgWait','DragDetect','TrackPopup','TrackMouse','SetFocus','SetActive','GetThreadState','GetGUIThread','Pointer','RawInput','MouseMove','SendInput','Dispatch','Translate','QueueStatus','InputMessageSource','MessageCall','WindowFromPoint','DragObject','ShowCaret','CreateCaret','GetAsync']
for k in keys: print(k,':',', '.join(sorted(n for n in user if k.lower() in n.lower())))
