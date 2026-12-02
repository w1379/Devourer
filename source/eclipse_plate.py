"""Photographing the solar photosphere as it emerges at the terrestrial limb."""
from math import cos, radians, sin

import bpy
import bmesh
from mathutils import Vector


def camera_vectors(solar_direction, bearing, offset, distance, frame_x, frame_y):
    sun = Vector(solar_direction).normalized()
    frame = sun.to_track_quat('-Z','Y')
    right, up = frame @ Vector((1, 0, 0)), frame @ Vector((0, 1, 0))
    bearing = radians(bearing)
    observer = -distance*sun + offset*(cos(bearing)*right + sin(bearing)*up)
    target = right*frame_x + up*frame_y
    return observer, target


def backlit_air(scene, sun_direction):
    """A camera-visible, 91-km annulus of forward scatter for this backlit exposure."""
    mesh=bpy.data.meshes.new('Atmospheric tangent shell, radius 6462 km')
    bm=bmesh.new()
    bmesh.ops.create_uvsphere(bm,u_segments=256,v_segments=128,radius=6.462)
    bm.to_mesh(mesh);bm.free()
    atmosphere=bpy.data.objects.new('Photographic atmosphere | twilight transmission at second contact',mesh)
    scene.collection.objects.link(atmosphere)
    for polygon in atmosphere.data.polygons: polygon.use_smooth=True
    atmosphere.visible_diffuse=False;atmosphere.visible_glossy=False
    atmosphere.visible_shadow=False;atmosphere.visible_transmission=False
    mat=bpy.data.materials.new('Photosphere | forward aerosol scatter in Earth tangent paths')
    atmosphere.data.materials.append(mat);mat.use_nodes=True
    tree=mat.node_tree;tree.nodes.clear();link=tree.links.new
    def node(typ,label,x,y):
        n=tree.nodes.new(typ);n.label=label;n.location=(x,y);return n
    geo=node('ShaderNodeNewGeometry','Camera / atmospheric surface',-940,200)
    def dot(a,b,y):
        d=node('ShaderNodeVectorMath','Angular cosine',-700,y);d.operation='DOT_PRODUCT'
        link(a,d.inputs[0])
        if isinstance(b,Vector): d.inputs[1].default_value=b
        else:link(b,d.inputs[1])
        return d.outputs['Value']
    tangent=dot(geo.outputs['Incoming'],geo.outputs['Normal'],400)
    stellar=dot(geo.outputs['Incoming'],Vector(sun_direction).normalized(),100)
    def ramp(socket,values,label,x,y):
        n=node('ShaderNodeValToRGB',label,x,y)
        n.color_ramp.elements.remove(n.color_ramp.elements[-1])
        n.color_ramp.interpolation='EASE'
        for i,(p,rgb) in enumerate(values):
            el=n.color_ramp.elements.new(p) if i else n.color_ramp.elements[0]
            el.position=p;el.color=(*rgb,1)
        link(socket,n.inputs['Fac']);return n.outputs['Color']
    column=ramp(tangent,[(v,(e,e,e)) for v,e in [(0,0),(.044,.015),(.083,.15),(.116,.48),
                          (.146,1),(.157,.64),(.170,.025),(.182,0)]],
                'Optical depth of the grazing ray',-400,450)
    spectrum=ramp(tangent,[(0,(.08,.22,.7)),(.097,(.17,.40,.93)),(.129,(.54,.70,.89)),
                           (.155,(1,.37,.105)),(.177,(.57,.125,.049))],
                  'Altitude-dependent extinction',-400,690)
    phase=node('ShaderNodeMapRange','Solar elongation; forward lobe',-400,50)
    phase.clamp=True
    phase.inputs['From Min'].default_value=-1;phase.inputs['From Max'].default_value=-.960
    phase.inputs['To Min'].default_value=1.38;phase.inputs['To Max'].default_value=0.
    link(stellar,phase.inputs['Value'])
    mul=node('ShaderNodeMath','Near-side forward-scattered radiance',-120,250)
    mul.operation='MULTIPLY';link(column,mul.inputs[0]);link(phase.outputs['Result'],mul.inputs[1])
    em=node('ShaderNodeEmission','Limb radiance',100,420)
    link(spectrum,em.inputs['Color']);link(mul.outputs[0],em.inputs['Strength'])
    clear=node('ShaderNodeBsdfTransparent','Unscattered ray',100,180)
    add=node('ShaderNodeAddShader','Integrated contribution',350,390)
    link(em.outputs[0],add.inputs[0]);link(clear.outputs[0],add.inputs[1])
    output=node('ShaderNodeOutputMaterial','Atmosphere',570,390);link(add.outputs[0],output.inputs[0])
    return atmosphere


def photograph(scene):
    """Per-photograph optics, driven solely by rendered high-radiance pixels."""
    world = scene.world.node_tree.nodes
    solar = next(n for n in world if n.label == 'Solar disk in the camera negative')
    solar.inputs['Strength'].default_value = 650.
    fill = next(n for n in world if n.label.startswith('Diffuse exposure floor'))
    fill.inputs['Strength'].default_value = .12
    tree=scene.compositing_node_group
    base=next(n for n in tree.nodes if n.type=='R_LAYERS')
    end=next(n for n in tree.nodes if n.type=='GROUP_OUTPUT')
    previous=end.inputs[0].links[0].from_socket
    raw=base.outputs['Image']
    def scatter(kind, size, power):
        op=tree.nodes.new('CompositorNodeGlare')
        op.inputs['Type'].default_value=kind
        op.inputs['Quality'].default_value='High'
        op.inputs['Size'].default_value=size
        op.inputs['Threshold'].default_value=28
        op.inputs['Smoothness'].default_value=.08
        op.inputs['Strength'].default_value=power
        tree.links.new(raw,op.inputs['Image'])
        return op
    bloom=scatter('Fog Glow',.81,.42)
    bloom.label='Photospheric scatter in the lens'
    bloom.location=(240,-120)
    streak=scatter('Streaks',.78,.055)
    streak.label='Six iris diffraction rays'
    streak.location=(240,-460)
    streak.inputs['Streaks'].default_value=6
    streak.inputs['Streaks Angle'].default_value=radians(19)
    streak.inputs['Iterations'].default_value=3
    streak.inputs['Fade'].default_value=.89
    streak.inputs['Color Modulation'].default_value=.03
    def blur(fraction,label,x):
        node=tree.nodes.new('CompositorNodeBlur')
        node.label=label;node.location=(250,x)
        tree.links.new(bloom.outputs['Highlights'],node.inputs['Image'])
        socket=node.inputs['Size']
        for axis in [0,1]:
            fc=socket.driver_add('default_value',axis)
            driver=fc.driver
            for name,path in [('width','render.resolution_x'),('percent','render.resolution_percentage')]:
                var=driver.variables.new();var.name=name;var.type='SINGLE_PROP'
                var.targets[0].id_type='SCENE';var.targets[0].id=scene
                var.targets[0].data_path=path
            driver.expression=f'width*percent*{fraction*.01:.7f}'
        return node
    veil=blur(.105,'Wide-angle veiling from the exposed photosphere',-850)
    halo=blur(.035,'Inner solar aureole',-1060)
    for op,socket,weight,x in [(bloom,'Glare',.42,550),(streak,'Glare',.054,790),
                               (halo,'Image',.055,1030),(veil,'Image',.20,1270)]:
        add=tree.nodes.new('ShaderNodeMix');add.data_type='RGBA';add.blend_type='ADD'
        add.label='Add latent solar scatter';add.location=(x,0)
        add.inputs[0].default_value=weight
        tree.links.new(previous,add.inputs[6]);tree.links.new(op.outputs[socket],add.inputs[7])
        previous=add.outputs[2]
    end.location=(1520,0);tree.links.new(previous,end.inputs[0])


SCENE_NAME='04  |  Second Contact'
CAMERA_NAME='06  |  Second Contact'
RASTER=(4096,2230)


def install(source_scene):
    """Create a separately exposed still scene sharing all original model collections."""
    import cinematography as c
    photo=source_scene.copy()
    photo.name=SCENE_NAME
    photo.world=source_scene.world.copy()
    photo.world.name='Second contact | high-dynamic-range solar sky'
    photo.compositing_node_group=source_scene.compositing_node_group.copy()
    photo.compositing_node_group.name='Second contact | solar optics'
    for node in photo.compositing_node_group.nodes:
        if node.type=='R_LAYERS':
            node.scene=photo
    group=bpy.data.collections.new('06  /  Eclipse photography')
    photo.collection.children.link(group)
    loc,aim=camera_vectors(c.SUN,132,6.30,21.3,-5.85,.76)
    photo.camera=c.camera(CAMERA_NAME,group,loc,aim,-18,22)
    photo.camera['raster']=list(RASTER)
    photo.camera['solar_impact_parameter_km']=6300.
    photo.render.resolution_x,photo.render.resolution_y=RASTER
    photo.render.resolution_percentage=100
    photo.render.use_sequencer=False
    photo.render.filepath='//stills/06_Second_Contact.png'
    backlit_air(photo,c.SUN)
    photograph(photo)
    return photo
