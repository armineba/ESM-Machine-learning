import sys,shutil,os,json
src=os.path.dirname(os.path.abspath(__file__)); dst=sys.argv[1]; os.makedirs(dst,exist_ok=True)
s=open(os.path.join(src,'page.html'),encoding='utf-8').read()
core=open(os.path.join(src,'core.js'),encoding='utf-8').read().replace("if (typeof module !== 'undefined') module.exports = Core;","")
for k,f in (('/*CORE*/',None),('/*SCENE*/','scene3d.js'),('/*UI*/','ui.js')):
    s=s.replace(k, core if f is None else open(os.path.join(src,f),encoding='utf-8').read())
open(os.path.join(dst,'index.html'),'w',encoding='utf-8').write(s)
shutil.copy(sys.argv[2],os.path.join(dst,'jumeau.json'))
print('index.html %d ko, jumeau.json %d ko'%(len(s.encode())/1e3, os.path.getsize(os.path.join(dst,'jumeau.json'))/1e3))
