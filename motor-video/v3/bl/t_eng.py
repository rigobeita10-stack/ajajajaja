import sys, time; sys.path.insert(0, "."); from pathlib import Path
from engine import *
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
t0=time.time(); A = Path("../../hf/assets"); e = Engine(A); print("build", time.time()-t0)
rs=np.random.default_rng(1)
top = e.apply(dict(th=70, vin=1, vex=0, gas=(hexc("#38b6ff"),.18,.7), fire=0, spark=.0, mix=[(rs.uniform(-1.2,1.2),rs.uniform(0,.8),rs.uniform(6.6,7.7),1) for _ in range(60)], flame=[], smoke=[]))
print("top",top,"deck",DECK)
prim("fl","plane",mat("floor","#6d6a72",.3),size=(80,80,1)); prim("wall","plane",mat("wall","#17386f",.8),loc=(0,22,10),rot=(math.pi/2,0,0),size=(80,50,1))
area("key",(-9,-13,15),(0,0,5),4200,5,"#ffe2bd"); area("rim",(10,6,12),(0,0,6),3000,4,"#ff9d4a"); area("fill",(11,-14,6),(0,0,5),1500,8,"#9cc4ff")
W = bpy.data.worlds.new("w"); sc.world = W; W.use_nodes=True; W.node_tree.nodes["Background"].inputs[0].default_value=(.25,.35,.6,1); W.node_tree.nodes["Background"].inputs[1].default_value=.6
sc.render.engine="CYCLES"; cy=sc.cycles; cy.samples=8; cy.use_denoising=True; cy.denoising_quality="FAST"; cy.max_bounces=4; cy.diffuse_bounces=2; cy.glossy_bounces=2; cy.transparent_max_bounces=12
sc.view_settings.view_transform="Khronos PBR Neutral"
cam = obj("cam", bpy.data.cameras.new("cam")); cam.data.lens=50; cam.data.sensor_width=36; cam.data.sensor_fit="VERTICAL"; cam.data.sensor_height=36; sc.camera=cam
sc.render.resolution_x, sc.render.resolution_y = 540, 960
for i,(p,t,L) in enumerate((((0,-23,7.5),(0,0,6.3),0),((-17,-15,9),(0,4,5.0),15))):
    cam.location=p; cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat("-Z","Y").to_euler(); e.rear.location.z=L; set_vis(e.rear,L<13)
    t0=time.time(); sc.render.filepath=f"/tmp/claude-0/s/591250540066/scratchpad/bl/eng{i}.png"; bpy.ops.render.render(write_still=True); print("render", time.time()-t0)
