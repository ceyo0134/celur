"""CELUR — low-poly 3D arcade racer, rendered from real 3D world geometry."""
import math
import random
import sys
import pygame

pygame.init()
pygame.display.set_caption("CELUR 3D")
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
W, H = screen.get_size()
clock = pygame.time.Clock()
FONT = pygame.font.Font(None, max(26, H // 22))
SMALL = pygame.font.Font(None, max(18, H // 34))

INK=(5,8,18); ROAD=(36,39,52); ASPHALT=(53,58,72); WHITE=(238,246,255)
CYAN=(35,232,255); PINK=(255,58,158); GOLD=(255,192,66); GREEN=(82,255,153)
PURPLE=(170,112,255); GRASS=(14,39,43); DARK=(13,17,25)

# Camera and perspective projection. All cars, road and scenery below are 3D meshes.
PITCH=.22
CP, SP = math.cos(PITCH), math.sin(PITCH)
FOCAL=H*1.12
CAMERA_HEIGHT=4.1
PLAYER_Z=0.0
player_offset=0.0
speed=0.0
nitro=100.0
health=3
score=0
world_time=0.0
spawn_timer=1.0
rivals=[]
pickups=[]
state="menu"
active_power="NITRO"
power_names=["NITRO","SHOCK","SHIELD"]
power_index=0
nitro_time=shield_time=shock_time=0.0
shake=0.0
held=set()
touch=set()
mouse_was_down=False

btn=int(min(W,H)*.17); by=H-btn-int(H*.035)
left_btn=pygame.Rect(int(W*.05),by,btn,btn)
right_btn=pygame.Rect(int(W*.05)+btn+12,by,btn,btn)
power_btn=pygame.Rect(W-btn-int(W*.05),by,btn,btn)


def label(s,x,y,color=WHITE,font=FONT,center=False):
    im=font.render(str(s),True,color)
    r=im.get_rect(center=(int(x),int(y))) if center else im.get_rect(topleft=(int(x),int(y)))
    screen.blit(im,r)


def road_center(z):
    return math.sin(z*.012)*7.5 + math.sin(z*.027)*2.0


def road_yaw(z):
    return math.atan((road_center(z+1)-road_center(z-1))/2)


def project(p, cam_x, cam_z):
    x,y,z=p
    dx=x-cam_x; dy=y-CAMERA_HEIGHT; dz=z-cam_z
    depth=dz*CP-dy*SP
    if depth<1.25:
        return None,depth
    vertical=dy*CP+dz*SP
    sx=W*.5 + dx*FOCAL/depth
    sy=H*.5 - vertical*FOCAL/depth
    return (int(sx),int(sy)),depth


def polygon3(points,color,cam_x,cam_z):
    projected=[]; depths=[]
    for p in points:
        q,d=project(p,cam_x,cam_z)
        if q is None: return
        projected.append(q); depths.append(d)
    if all(x < -W*3 for x,y in projected) or all(x > W*4 for x,y in projected): return
    if all(y < -H*3 for x,y in projected) or all(y > H*4 for x,y in projected): return
    pygame.draw.polygon(screen,color,projected)


def add_box(mesh,cx,cy,cz,sx,sy,sz,color):
    x0,x1=cx-sx/2,cx+sx/2; y0,y1=cy-sy/2,cy+sy/2; z0,z1=cz-sz/2,cz+sz/2
    v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
       (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    faces=[(0,1,2,3),(5,4,7,6),(4,0,3,7),(1,5,6,2),(3,2,6,7),(4,5,1,0)]
    shades=[.62,.84,.72,.92,1.08,.54]
    for face,shade in zip(faces,shades):
        c=tuple(max(0,min(255,int(k*shade))) for k in color)
        a,b,d,e=[v[i] for i in face]
        mesh.extend([(a,b,d,c),(a,d,e,c)])


def add_wheel(mesh,x,y,z,r=.34,width=.18):
    n=8
    for side in (-1,1):
        xx=x+side*width/2
        for i in range(n):
            a=2*math.pi*i/n; b=2*math.pi*(i+1)/n
            p=(xx,y+math.cos(a)*r,z+math.sin(a)*r)
            q=(xx,y+math.cos(b)*r,z+math.sin(b)*r)
            p2=(x-side*width/2,y+math.cos(a)*r,z+math.sin(a)*r)
            q2=(x-side*width/2,y+math.cos(b)*r,z+math.sin(b)*r)
            mesh.extend([(p,q,q2,(17,20,27)),(p,q2,p2,(12,14,20))])
    for i in range(n):
        a=2*math.pi*i/n; b=2*math.pi*(i+1)/n
        p=(x-width/2,y+math.cos(a)*r,z+math.sin(a)*r)
        q=(x+width/2,y+math.cos(a)*r,z+math.sin(a)*r)
        p2=(x-width/2,y+math.cos(b)*r,z+math.sin(b)*r)
        q2=(x+width/2,y+math.cos(b)*r,z+math.sin(b)*r)
        mesh.extend([(p,q,q2,(25,29,38)),(p,q2,p2,(21,24,32))])


CAR_MODELS={}
def car_model(color):
    key=tuple(color)
    if key in CAR_MODELS: return CAR_MODELS[key]
    m=[]
    # Wedge-shaped chassis, hood, cabin and rear deck, all as polygonal 3D solids.
    add_box(m,0,.48,0,1.68,.42,3.8,color)
    add_box(m,0,.78,.92,1.48,.24,1.72,color)
    add_box(m,0,.91,-.38,1.27,.22,1.50,color)
    add_box(m,0,1.17,-.36,1.05,.45,1.27,(22,39,59))
    add_box(m,0,1.43,-.39,.93,.12,1.16,color)
    # Bright rear lamps and front trim.
    add_box(m,-.48,.57,-1.92,.32,.13,.06,(255,48,58))
    add_box(m,.48,.57,-1.92,.32,.13,.06,(255,48,58))
    add_box(m,0,.39,1.92,.78,.08,.06,(210,225,236))
    for sx in (-.82,.82):
        for sz in (-1.15,1.13): add_wheel(m,sx,.36,sz)
    CAR_MODELS[key]=m
    return m


def draw_mesh(mesh,origin,yaw,cam_x,cam_z,scale=1.0):
    sy,cy=math.sin(yaw),math.cos(yaw)
    faces=[]
    for a,b,c,col in mesh:
        coords=[]; depth=[]
        for vx,vy,vz in (a,b,c):
            vx*=scale; vy*=scale; vz*=scale
            wx=origin[0]+vx*cy+vz*sy
            wz=origin[2]-vx*sy+vz*cy
            q,d=project((wx,origin[1]+vy,wz),cam_x,cam_z)
            if q is None: break
            coords.append(q); depth.append(d)
        if len(coords)==3:
            faces.append((sum(depth)/3,coords,col))
    faces.sort(key=lambda f:f[0],reverse=True)
    for _,coords,col in faces:
        if max(p[0] for p in coords)<-W or min(p[0] for p in coords)>2*W: continue
        if max(p[1] for p in coords)<-H or min(p[1] for p in coords)>2*H: continue
        pygame.draw.polygon(screen,col,coords)


def draw_box_world(x,z,w,h,l,color,cam_x,cam_z,y=0):
    m=[]; add_box(m,0,h/2,0,w,h,l,color)
    draw_mesh(m,(x,y,z),0,cam_x,cam_z)


def draw_track(cam_x,cam_z):
    screen.fill(INK)
    horizon=int(H*.5-FOCAL*math.tan(PITCH))
    pygame.draw.rect(screen,(10,17,36),(0,0,W,max(1,horizon+2)))
    # Distant skyline silhouettes.
    for i in range(22):
        x=(i*113+int(world_time*5))%W
        hh=int(H*(.025+(i%5)*.012))
        pygame.draw.rect(screen,(17,25,45),(x,horizon-hh,max(5,W//90),hh))
    # Low-poly green terrain planes and road strips, drawn from far to near.
    start=math.floor((PLAYER_Z-6)/5)*5
    end=PLAYER_Z+190
    z=start
    while z<end:
        z2=z+5
        c0,c1=road_center(z),road_center(z2)
        for side in (-1,1):
            edge0=c0+side*5.25; edge1=c1+side*5.25
            outer0=c0+side*150; outer1=c1+side*150
            polygon3([(edge0,-.08,z),(edge1,-.08,z2),(outer1,-.08,z2),(outer0,-.08,z)],GRASS,cam_x,cam_z)
        polygon3([(c0-5,-.015,z),(c0+5,-.015,z),(c1+5,-.015,z2),(c1-5,-.015,z2)],ASPHALT,cam_x,cam_z)
        # Alternating neon curb blocks at both edges.
        curb_color=CYAN if int(z//3)%2==0 else PINK
        for side in (-1,1):
            a=c0+side*5.0; b=c1+side*5.0
            a2=c0+side*5.28; b2=c1+side*5.28
            polygon3([(a,.01,z),(a2,.01,z),(b2,.01,z2),(b,.01,z2)],curb_color,cam_x,cam_z)
        # Dashed lane dividers, each a real surface on the road plane.
        if int(z//6)%2==0:
            for lane in (-1,1):
                x0=c0+lane*1.67; x1=c1+lane*1.67
                polygon3([(x0-.045,.008,z),(x0+.045,.008,z),(x1+.045,.008,z2),(x1-.045,.008,z2)],(177,189,203),cam_x,cam_z)
        z=z2
    # 3D roadside light towers and triangular neon heads.
    first=math.floor(PLAYER_Z/28)*28
    for z in range(first-28, int(PLAYER_Z+190), 28):
        if z<PLAYER_Z-5: continue
        center=road_center(z)
        for side in (-1,1):
            x=center+side*8.0
            draw_box_world(x,z,.18,5.0,.18,(45,66,85),cam_x,cam_z)
            draw_box_world(x-side*.7,z,1.5,.16,.3,CYAN if side<0 else PINK,cam_x,cam_z,y=4.85)
            draw_box_world(x-side*1.25,z,.32,.34,.36,(200,248,255),cam_x,cam_z,y=4.7)


def reset():
    global PLAYER_Z,player_offset,speed,nitro,health,score,world_time,spawn_timer
    global rivals,pickups,state,power_index,nitro_time,shield_time,shock_time,shake
    PLAYER_Z=0; player_offset=0; speed=0; nitro=100; health=3; score=0
    world_time=0; spawn_timer=.9; rivals=[]; pickups=[]; power_index=0
    nitro_time=shield_time=shock_time=shake=0; state="race"


def activate_power():
    global speed,nitro,nitro_time,shield_time,shock_time,score,shake,power_index
    kind=power_names[power_index]
    power_index=(power_index+1)%len(power_names)
    if kind=="NITRO" and nitro>=18:
        nitro-=18; nitro_time=2.0; speed=min(46,speed+11)
    elif kind=="SHOCK":
        for r in rivals[:]:
            if 0 < r[1]-PLAYER_Z < 34 and abs(road_center(r[1])+r[0]-road_center(PLAYER_Z)-player_offset)<7:
                rivals.remove(r); score+=350
        shock_time=.6; shake=.12
    elif kind=="SHIELD": shield_time=4.0


def spawn_traffic():
    global spawn_timer
    spawn_timer-=1/60
    if spawn_timer<=0:
        lane=random.choice([-3.2,0,3.2])+random.uniform(-.3,.3)
        rivals.append([lane,PLAYER_Z+random.uniform(72,142),random.choice([PINK,GOLD,PURPLE]),random.uniform(23,29)])
        if random.random()<.72:
            kind=random.choice(power_names)
            pickups.append([random.choice([-3.2,0,3.2]),PLAYER_Z+random.uniform(55,120),kind])
        spawn_timer=random.uniform(.72,1.15)*max(.6,34/max(15,speed))


def draw_pickup(item,cam_x,cam_z):
    offset,z,kind=item
    x=road_center(z)+offset
    color={"NITRO":CYAN,"SHOCK":PINK,"SHIELD":GREEN}[kind]
    # Floating 3D wireframe cube with a filled face.
    m=[]; add_box(m,0,0,0,.9,.9,.9,color)
    draw_mesh(m,(x,1.15+math.sin(world_time*3+z)*.12,z),world_time*1.4,cam_x,cam_z,.8)


def button(rect,symbol,color):
    pygame.draw.rect(screen,(16,24,43),rect,border_radius=18)
    pygame.draw.rect(screen,color,rect,3,border_radius=18)
    label(symbol,rect.centerx,rect.centery,color,FONT,True)


running=True
while running:
    dt=min(clock.tick(60)/1000,.04)
    mouse_down=pygame.mouse.get_pressed()[0]
    pointer=pygame.mouse.get_pos()
    steer=(-1 if "left" in held or "left" in touch else 0)+(1 if "right" in held or "right" in touch else 0)
    left_mouse=mouse_down and left_btn.collidepoint(pointer)
    right_mouse=mouse_down and right_btn.collidepoint(pointer)
    if left_mouse: steer-=1
    if right_mouse: steer+=1
    power_pressed=mouse_down and not mouse_was_down and power_btn.collidepoint(pointer)
    if "power" in held or "power" in touch: power_pressed=True
    for e in pygame.event.get():
        if e.type==pygame.QUIT: running=False
        if e.type==pygame.KEYDOWN:
            if e.key==pygame.K_ESCAPE: running=False
            if e.key in (pygame.K_LEFT,pygame.K_a): held.add("left")
            if e.key in (pygame.K_RIGHT,pygame.K_d): held.add("right")
            if e.key in (pygame.K_SPACE,pygame.K_UP): held.add("power")
            if e.key==pygame.K_RETURN and state in ("menu","over"): reset()
        if e.type==pygame.KEYUP:
            if e.key in (pygame.K_LEFT,pygame.K_a): held.discard("left")
            if e.key in (pygame.K_RIGHT,pygame.K_d): held.discard("right")
            if e.key in (pygame.K_SPACE,pygame.K_UP): held.discard("power")
        # Direct Android touch events, in addition to SDL mouse events.
        if e.type==pygame.FINGERDOWN:
            tx,ty=int(e.x*W),int(e.y*H)
            if left_btn.collidepoint(tx,ty): touch.add("left")
            elif right_btn.collidepoint(tx,ty): touch.add("right")
            elif power_btn.collidepoint(tx,ty): touch.add("power"); power_pressed=True
            elif state in ("menu","over"): reset()
        if e.type==pygame.FINGERUP: touch.clear()
        if e.type==pygame.MOUSEBUTTONDOWN and state in ("menu","over"): reset()
    if state=="race":
        player_offset=max(-4.05,min(4.05,player_offset+steer*6.2*dt))
        target_speed=35.0
        if nitro_time>0: nitro_time-=dt; target_speed=46.0
        speed+=(target_speed-speed)*min(1,dt*.9)
        if power_pressed: activate_power()
        nitro=min(100,nitro+dt*4.5)
        PLAYER_Z+=speed*dt
        world_time+=dt
        score+=int(speed*dt*2)
        spawn_traffic()
        for r in rivals: r[1]-=max(0,speed-r[3])*dt
        rivals=[r for r in rivals if r[1]>PLAYER_Z-12]
        for p in pickups: p[1]-=speed*dt
        pickups=[p for p in pickups if p[1]>PLAYER_Z-4]
        for r in rivals[:]:
            rx=road_center(r[1])+r[0]; px=road_center(PLAYER_Z)+player_offset
            if abs(r[1]-PLAYER_Z)<3.3 and abs(rx-px)<1.65:
                rivals.remove(r)
                if shield_time<=0: health-=1; shake=.3
                if health<=0: state="over"
        for p in pickups[:]:
            px=road_center(PLAYER_Z)+player_offset; ix=road_center(p[1])+p[0]
            if abs(p[1]-PLAYER_Z)<2.7 and abs(ix-px)<1.8:
                power_index=power_names.index(p[2]); nitro=min(100,nitro+24); pickups.remove(p)
        shield_time=max(0,shield_time-dt); shock_time=max(0,shock_time-dt); shake=max(0,shake-dt)
        if abs(player_offset)>3.85: speed=max(18,speed-7*dt)

    cam_x=road_center(PLAYER_Z)+player_offset*.56
    cam_z=PLAYER_Z-8.0
    draw_track(cam_x,cam_z)
    # Draw the nearest 3D pickup and rival meshes over the track.
    for item in sorted(pickups,key=lambda a:a[1],reverse=True): draw_pickup(item,cam_x,cam_z)
    for r in sorted(rivals,key=lambda a:a[1],reverse=True):
        z=r[1]; x=road_center(z)+r[0]
        draw_mesh(car_model(r[2]),(x,.02,z),road_yaw(z),cam_x,cam_z)
    px=road_center(PLAYER_Z)+player_offset
    draw_mesh(car_model(CYAN),(px,.02,PLAYER_Z),road_yaw(PLAYER_Z),cam_x,cam_z)
    if shield_time>0:
        q,_=project((px,1.1,PLAYER_Z),cam_x,cam_z)
        if q: pygame.draw.circle(screen,(80,230,255),q,max(10,int(H*.09)),max(2,int(H*.006)))
    if shock_time>0:
        q,_=project((px,.8,PLAYER_Z+8),cam_x,cam_z)
        if q: pygame.draw.circle(screen,PINK,q,int((.6-shock_time)*H*.7)+8,max(2,int(H*.008)))

    label(f"CELUR 3D   {score:07d}",int(W*.045),int(H*.035))
    label(f"{int(speed*3.6)} km/h",int(W*.045),int(H*.085),CYAN,SMALL)
    bar=pygame.Rect(int(W*.68),int(H*.045),int(W*.25),max(12,int(H*.018)))
    pygame.draw.rect(screen,(42,50,68),bar,border_radius=8)
    pygame.draw.rect(screen,CYAN,(bar.x,bar.y,int(bar.w*nitro/100),bar.h),border_radius=8)
    label("NITRO",bar.x,bar.bottom+3,WHITE,SMALL)
    for i in range(3): pygame.draw.circle(screen,PINK if i<health else (65,70,88),(int(W*.92)+i*int(W*.025),int(H*.105)),max(4,int(W*.008)))
    button(left_btn,"◀",CYAN); button(right_btn,"▶",CYAN); button(power_btn,"⚡",PINK)
    label(power_names[power_index],power_btn.centerx,power_btn.top-18,WHITE,SMALL,True)
    if state in ("menu","over"):
        veil=pygame.Surface((W,H),pygame.SRCALPHA); veil.fill((2,5,15,205)); screen.blit(veil,(0,0))
        label("CELUR 3D" if state=="menu" else "RACE OVER",W//2,H//2-55,CYAN if state=="menu" else PINK,FONT,True)
        label("LOW-POLY 3D ARCADE RACING",W//2,H//2-10,WHITE,SMALL,True)
        label("Tap to start" if state=="menu" else f"Score {score}  •  Tap to race again",W//2,H//2+42,CYAN,SMALL,True)
    pygame.display.flip()
    mouse_was_down=mouse_down

pygame.quit()
sys.exit()
