import sys, time; sys.path.insert(0, "."); from pathlib import Path
from chars import *
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
t0=time.time(); A = Path("../../hf/assets"); m = Char("mec", A); c = Char("cli", A); print("build", time.time()-t0)
def arm(n): p = P[n]; return dict(pos=p[0], bend=p[1], d=p[2], n=p[3], shape=p[4])
base = dict(ry=0, jump=0, lean=0, sway=0, squash=0, head=(0,0,0), look=(0,0), blink=0, eye=1, happy=0)
m.apply({**base, "loc": (-1.5,0,0), "ry": .25, "arms":[arm("explain"),arm("hold")], "brow":(.03,.1,0), "mouth":(.6,.62,.6,0), "look":(.3,0), "head":(.0,.12,.04)})
c.apply({**base, "loc": (1.5,.1,0), "ry": -.25, "arms":[arm("rest"),arm("shrug")], "brow":(.06,-.1,0), "mouth":(.0,.5,.8,0), "look":(-.6,0), "head":(0,-.15,-.05)})
w = m.wrench; w.parent = m.hands[1][0]; w.location = (0,-.13,.2); w.rotation_euler = (0, 1.35, 0)
gm = mat("floor","#6d6a72",.35); prim("fl","plane",gm,size=(40,40,1)); prim("wall","plane",mat("wall","#2a5cae",.8),loc=(0,5,5),rot=(math.pi/2,0,0),size=(40,20,1))
area("key",(-5,-7,7),(0,0,2.5),900,3,"#ffe2bd"); area("rim",(5,4,6),(0,0,2.5),700,2,"#ff9d4a"); area("fill",(6,-7,3),(0,0,2.5),220,5,"#9cc4ff")
W = bpy.data.worlds.new("w"); sc.world = W; W.use_nodes=True; W.node_tree.nodes["Background"].inputs[0].default_value=(.25,.35,.6,1); W.node_tree.nodes["Background"].inputs[1].default_value=.5
cam = obj("cam", bpy.data.cameras.new("cam"), None, (0,-13,3.1), (math.radians(88.5),0,0)); cam.data.lens=50; cam.data.sensor_width=36; sc.camera=cam
sc.render.engine="CYCLES"; cy=sc.cycles; cy.samples=int(sys.argv[1]) if len(sys.argv)>1 else 12; cy.use_denoising=True; cy.denoising_quality="FAST"; cy.max_bounces=4; cy.diffuse_bounces=2; cy.glossy_bounces=2
sc.view_settings.view_transform="Khronos PBR Neutral"
sc.render.resolution_x, sc.render.resolution_y = 1100, 900; sc.render.filepath="/tmp/claude-0/s/591250540066/scratchpad/bl/char.png"
t0=time.time(); bpy.ops.render.render(write_still=True); print("render", time.time()-t0)
