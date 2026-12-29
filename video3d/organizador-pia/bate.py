"""Acha peça atravessando a esponja, quadro a quadro. Rode dentro desta pasta: python3 bate.py (nada impresso = sem batida)."""
import sys; sys.path.insert(0,'.'); sys.argv=['x']
import importlib.util,bpy,numpy as np
sp=importlib.util.spec_from_file_location('c','cena.py');c=importlib.util.module_from_spec(sp);sp.loader.exec_module(c)
F=c.Filme()
cache={}
def verts(o):
    if o.name not in cache or o.name.startswith('agua'):
        n=len(o.data.vertices);a=np.empty(n*3,np.float32);o.data.vertices.foreach_get('co',a);a=a.reshape(-1,3)
        if len(a)>200: pass
        cache[o.name]=np.c_[a,np.ones(len(a))]
    return cache[o.name]
# densifica arames retos
import bmesh
for o in F.s.p+F.pia:
    bm=bmesh.new();bm.from_mesh(o.data)
    for _ in range(5):
        es=[e for e in bm.edges if e.calc_length()>.05]
        if not es or len(bm.verts)>60000:break
        bmesh.ops.subdivide_edges(bm,edges=es,cuts=1)
    bm.to_mesh(o.data);bm.free()
T=c.TOTAL
grupos={'e1':F.e1,'e2':F.e2}
outros=F.s.p+F.pia+[o for i in F.louca for o in i.pecas()]+[o for i,_ in F.itens for o in i.pecas()]+[F.pano.o]
for f in list(range(0,80))+list(range(186,T)):
    F.pose(f);bpy.context.view_layer.update()
    for n,e in grupos.items():
        if e.p[0].hide_render: continue
        inv=np.array(e.r.matrix_world.inverted())
        for o in outros+(F.e2.p if n=='e1' else []):
            if o.hide_render: continue
            v=(verts(o)@np.array(o.matrix_world).T)@inv.T
            d=np.minimum(np.minimum(.16-abs(v[:,0]),.36-abs(v[:,1])),.5-abs(v[:,2])).max()
            if d>.012: print(f,n,o.name,round(float(d),3))
