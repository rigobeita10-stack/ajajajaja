import sys, time; sys.path.insert(0, "."); from pathlib import Path
from sets import *; from chars import *
which=sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; A = Path("../../hf/assets").resolve(); F = A/"fonts/InterDisplay-Black.otf"
t0=time.time(); COL[0]=sc.collection
SH={"garage":[((0,-15,3.6),(0,0,3.6),34)],"hall":[((0,-24,8),(0,0,7.6),38)],"station":[((0,-23,4.6),(0,0,5.6),38)],"logo":[((0,-16,0),(0,0,0),45)]}[which]
def arm(n): p = P[n]; return dict(pos=p[0], bend=p[1], d=p[2], n=p[3], shape=p[4])
base = dict(ry=0, jump=0, lean=0, sway=0, squash=0, head=(0,0,0), look=(0,0), blink=0, eye=1, happy=0)
if which=="garage":
    make_garage(A,F); m=Char("mec",A); c=Char("cli",A)
    m.apply({**base,"loc":(-1.45,0,0),"ry":.2,"arms":[arm("explain"),arm("side")],"brow":(.03,.1,0),"mouth":(.6,.62,.6,0),"head":(0,.1,.04)})
    c.apply({**base,"loc":(1.45,.2,0),"ry":-.25,"arms":[arm("rest"),arm("face")],"brow":(.12,.1,0),"mouth":(.8,.4,-.2,0),"eye":1.15,"head":(0,-.15,-.05)})
if which=="hall":
    H=make_hall(A); from engine import *; e=Engine(A); rs=np.random.default_rng(1)
    e.apply(dict(th=430,vin=0,vex=0,gas=(hexc("#ff7a1a"),.35,3),fire=1,spark=.0,mix=[],flame=[(rs.uniform(-1.,1.),rs.uniform(-.1,.8),rs.uniform(6.6,8.2),rs.uniform(.5,1.2)) for _ in range(34)],smoke=[]))
    m=Char("mec",A,.8); m.apply({**base,"loc":(-4.1,-2.6,0),"ry":.5,"arms":[arm("hip"),arm("sideup")],"brow":(.03,.1,0),"mouth":(.6,.62,.6,0),"head":(.0,.4,.04)})
if which=="station":
    S=make_station(A,F); a,b=S["trucks"]; a.location=(-3.0,1.2,0); a.rotation_euler=(0,0,.42); b.location=(3.0,1.2,0); b.rotation_euler=(0,0,-.42)
    for i,g in enumerate(S["gifts"]): g.location=((-1.3,1.2,-4.6,4.7)[i],(-3.2,-3.6,-3.0,-3.2)[i],0)
if which=="logo":
    make_logo(json.loads(Path("../data/logo.json").read_text()), "/tmp/claude-0/s/591250540066/scratchpad/bl")
print("build", round(time.time()-t0,1))
sc.render.engine="CYCLES"; cy=sc.cycles; cy.samples=6; cy.use_denoising=True; cy.denoising_quality="FAST"; cy.max_bounces=4; cy.diffuse_bounces=2; cy.glossy_bounces=2; cy.transparent_max_bounces=12
sc.view_settings.view_transform="Khronos PBR Neutral"
cam = obj("cam", bpy.data.cameras.new("cam")); cam.data.sensor_fit="VERTICAL"; sc.camera=cam; sc.render.resolution_x, sc.render.resolution_y = 540, 960; sc.render.threads_mode="FIXED"; sc.render.threads=1
for i,(p,t,fv) in enumerate(SH):
    cam.location=p; cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat("-Z","Y").to_euler(); cam.data.angle_y=math.radians(fv) ; cam.data.angle=math.radians(fv)
    t0=time.time(); sc.render.filepath=f"/tmp/claude-0/s/591250540066/scratchpad/bl/s_{which}.png"; bpy.ops.render.render(write_still=True); print("render", round(time.time()-t0,1))
