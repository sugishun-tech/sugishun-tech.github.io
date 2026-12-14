"""Optional asset build: blender -b -t 5 -P gold.py"""
import bpy as b, math,os
from mathutils import Vector
m=math
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES';s.cycles.samples=5;s.cycles.max_bounces=4;s.cycles.use_denoising=False
s.render.resolution_x=260;s.render.resolution_y=260;s.render.resolution_percentage=100
s.render.film_transparent=True
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=b.data.worlds.new('Studio')
s.world.color=(.35,.31,.23)
def material(color,rough,metal=1):
    mat=b.data.materials.new('brass');mat.use_nodes=True
    v=mat.node_tree.nodes.get('Principled BSDF').inputs
    v['Base Color'].default_value=(*color,1)
    v['Metallic'].default_value=metal
    v['Roughness'].default_value=rough
    return mat
gold=material((1,.55,.055),.207)
trim=material((1,.72,.19),.135)
water=material((.04,.61,.97),.1,.43)
hub=b.data.objects.new('Bowl',None);s.collection.objects.link(hub)
def finish(ob,mat):
    ob.parent=hub;ob.data.materials.append(mat)
    for p in ob.data.polygons:p.use_smooth=True
def box(x,y,z,w,d,h,mat=gold,rad=.08):
    b.ops.mesh.primitive_cube_add(size=2,location=(x,y,z));ob=b.context.object
    ob.scale=(w/2,d/2,h/2)
    b.ops.object.transform_apply(location=False,rotation=False,scale=True)
    bev=ob.modifiers.new('Round','BEVEL');bev.width=rad;bev.segments=4
    ob.modifiers.new('Normals','WEIGHTED_NORMAL');finish(ob,mat)
def lathe(profile,y,elong,mat=gold):
    vs=[];faces=[]
    for i,(z,r) in enumerate(profile):
        for j in range(64):
            a=j*m.pi/32;vs.append((r*m.cos(a),y+r*elong*m.sin(a),z))
            a0=64*i+j;a1=64*i+(j+1)%64
            if i:faces.append((a0-64,a1-64,a1,a0))
    geo=b.data.meshes.new('Basin');geo.from_pydata(vs,[],faces)
    ob=b.data.objects.new('Basin',geo);s.collection.objects.link(ob);finish(ob,mat)
lathe([(0,.01),(0,.53),(.04,.57),(.11,.57),(.14,.55),(.24,.47),(.49,.4),(.64,.43),(.77,.61),(.94,.77),(1.12,.85),(1.27,.86),(1.31,.84),(1.31,.7),(1.25,.68),(1.12,.63),(.95,.53),(.78,.17),(.78,0)],-.16,1.32)
lathe([(1.34,.85),(1.37,.89),(1.43,.88),(1.46,.85),(1.47,.68),(1.43,.65),(1.37,.66),(1.34,.68),(1.34,.85)],-.16,1.32,trim)
lathe([(1,.55),(1,.001)],-.16,1.32,water)
box(0,.69,.84,1.05,.86,1.49);box(0,.97,1.89,1.65,.62,1.17)
box(0,.97,2.48,1.72,.68,.14,trim)
box(-.65,.636,2.26,.25,.13,.09,trim,.04)
box(0,.96,2.57,.27,.16,.035,trim,.01)
b.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=28,location=(0,.45,2.33))
o=b.context.object;o.scale=(.857,.089,1.023);o.rotation_euler.x=-.1;finish(o,gold)
b.ops.mesh.primitive_torus_add(major_segments=64,minor_segments=12,major_radius=.795,minor_radius=.034,location=(0,.41,2.33))
o=b.context.object;o.scale.y=1.201;o.rotation_euler.x=m.pi/2-.1;finish(o,trim)
target=Vector((0,0,1.64))
def aim(o):o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
for pos,w,pow,col in [((-4,-4,7),4,900,(1,.96,.78)),((4,2,4),3,1130,(1,.76,.4)),((1,-3,.5),1.2,130,(1,.67,.3)),((-2,2,3),1.3,710,(.8,.91,1)),((3,-4,4),2,480,(1,1,1))]:
    b.ops.object.light_add(type='AREA',location=pos);o=b.context.object;aim(o)
    o.data.energy=pow;o.data.color=col;o.data.shape='RECTANGLE';o.data.size=w;o.data.size_y=w*.42
b.ops.object.camera_add(location=(0,-10,5.1))
s.camera=b.context.object;aim(s.camera)
s.camera.data.type='ORTHO';s.camera.data.ortho_scale=4.05
os.makedirs('assets/turn',exist_ok=True)
for i in range(96):
    hub.rotation_euler.z=2*math.pi*i/96-.67
    s.render.filepath=os.path.abspath('assets/turn/%02d.png'%i)
    b.ops.render.render(write_still=True)

