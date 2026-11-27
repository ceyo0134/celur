"""CELUR — original mobile arcade combat-racing prototype (Python + pygame)."""
import math
import random
import sys
import pygame

pygame.init()
pygame.display.set_caption("CELUR")
flags = pygame.FULLSCREEN if pygame.display.get_driver() == "android" else 0
screen = pygame.display.set_mode((0, 0), flags)
W, H = screen.get_size()
clock = pygame.time.Clock()
FONT = pygame.font.Font(None, max(26, H // 22))
SMALL = pygame.font.Font(None, max(18, H // 34))

INK = (7, 10, 22)
ROAD = (34, 38, 53)
WHITE = (240, 246, 255)
CYAN = (36, 235, 255)
PINK = (255, 55, 155)
GOLD = (255, 195, 65)
GREEN = (92, 255, 158)
PURPLE = (172, 110, 255)

# World x is -1..1. y is perspective depth: 0 at the horizon, 1 at the player.
PLAYER_Y = .84
player_x = 0.0
speed = 0.0
nitro = 100.0
health = 3
score = 0
world_scroll = 0.0
spawn_timer = .7
rivals = []
pickups = []
shots = []
state = "menu"
held = set()
active_power = "NITRO"
power_names = ["NITRO", "SHOCK", "SHIELD"]
power_index = 0
power_time = 0.0
shield_time = 0.0
shake = 0.0

# Three large touch buttons along the bottom edge.
btn = int(min(W, H) * .17)
by = H - btn - int(H * .035)
left_btn = pygame.Rect(int(W * .05), by, btn, btn)
right_btn = pygame.Rect(int(W * .05) + btn + 12, by, btn, btn)
power_btn = pygame.Rect(W - btn - int(W * .05), by, btn, btn)


def label(s, x, y, color=WHITE, font=FONT, center=False):
    surf = font.render(str(s), True, color)
    rect = surf.get_rect(center=(int(x), int(y))) if center else surf.get_rect(topleft=(int(x), int(y)))
    screen.blit(surf, rect)


def road_at(depth):
    """Screen center and half-width for perspective depth 0..1."""
    d = max(0.0, min(1.0, depth))
    curve = math.sin(world_scroll * .00045 + d * 2.0) * W * .035
    cx = W * .5 + curve
    half = W * (.095 + .255 * d)
    return cx, half


def project(world_x, depth):
    cx, half = road_at(depth)
    return cx + world_x * half, H * (.14 + .86 * depth)


def draw_road():
    screen.fill(INK)
    # Night sky glow and distant skyline blocks.
    pygame.draw.rect(screen, (12, 17, 36), (0, 0, W, int(H * .3)))
    for i in range(13):
        x = (i * 173 + int(world_scroll * .035)) % W
        hh = int(H * (.035 + (i % 4) * .012))
        pygame.draw.rect(screen, (18, 26, 50), (x, H * .14 - hh, max(5, W // 80), hh))
    top_l = road_at(0)[0] - road_at(0)[1]
    top_r = road_at(0)[0] + road_at(0)[1]
    bot_l = road_at(1)[0] - road_at(1)[1]
    bot_r = road_at(1)[0] + road_at(1)[1]
    pygame.draw.polygon(screen, ROAD, [(top_l, H*.14), (top_r, H*.14), (bot_r, H), (bot_l, H)])
    # Neon road edges.
    pygame.draw.line(screen, CYAN, (top_l, H*.14), (bot_l, H), max(2, W//280))
    pygame.draw.line(screen, PINK, (top_r, H*.14), (bot_r, H), max(2, W//280))
    # Dashed lane dividers scroll toward the player.
    for lane in (-1/3, 1/3):
        for j in range(12):
            d0 = ((j / 12 + (world_scroll / 480) % (1/12)) % 1)
            d1 = min(1, d0 + .035 + d0 * .025)
            x0, y0 = project(lane, d0)
            x1, y1 = project(lane, d1)
            width = max(2, int(W * (.003 + d0 * .007)))
            pygame.draw.line(screen, (160, 178, 200), (x0, y0), (x1, y1), width)
    # Small roadside lights.
    for i in range(18):
        d = ((i / 18 + (world_scroll / 760) % (1/18)) % 1)
        x, y = project(-1.23 if i % 2 == 0 else 1.23, d)
        r = max(2, int(2 + d * W * .007))
        pygame.draw.circle(screen, CYAN if i % 2 == 0 else PINK, (int(x), int(y)), r)


def draw_car(x, depth, color, is_player=False, width_scale=1.0):
    px, py = project(x, depth)
    scale = .32 + depth * .85
    cw = int(W * .075 * scale * width_scale)
    ch = int(H * .11 * scale)
    rect = pygame.Rect(int(px - cw/2), int(py - ch/2), max(8,cw), max(12,ch))
    # Tires, body, windshield, lamps.
    tirew = max(3, cw // 8)
    pygame.draw.rect(screen, (9, 10, 17), (rect.x-tirew//2, rect.y+ch//5, tirew, ch//3), border_radius=3)
    pygame.draw.rect(screen, (9, 10, 17), (rect.right-tirew//2, rect.y+ch//5, tirew, ch//3), border_radius=3)
    pygame.draw.rect(screen, color, rect, border_radius=max(5, cw//5))
    glass = pygame.Rect(rect.x+cw//6, rect.y+ch//6, cw*2//3, ch//3)
    pygame.draw.rect(screen, (18, 31, 52), glass, border_radius=4)
    lampw = max(3, cw//6)
    pygame.draw.rect(screen, WHITE if is_player else GOLD,
                     (rect.x+cw//7, rect.bottom-ch//7, lampw, max(2,ch//15)), border_radius=2)
    pygame.draw.rect(screen, WHITE if is_player else GOLD,
                     (rect.right-cw//7-lampw, rect.bottom-ch//7, lampw, max(2,ch//15)), border_radius=2)
    if is_player:
        pygame.draw.rect(screen, CYAN, rect, max(2,cw//22), border_radius=7)
        if shield_time > 0:
            pygame.draw.ellipse(screen, (70, 230, 255), rect.inflate(cw//2,ch//3), max(2,cw//28))


def draw_pickup(item):
    x, y = project(item[0], item[1])
    r = max(5, int(W * (.012 + item[1] * .016)))
    color = {"NITRO": CYAN, "SHOCK": PINK, "SHIELD": GREEN}[item[2]]
    pygame.draw.circle(screen, color, (int(x),int(y)), r, max(2,r//4))
    pygame.draw.circle(screen, (255,255,255), (int(x),int(y)), max(2,r//3))


def reset():
    global player_x, speed, nitro, health, score, world_scroll, spawn_timer
    global rivals, pickups, shots, state, power_time, shield_time, shake, power_index
    player_x, speed, nitro, health, score = 0.0, 0.0, 100.0, 3, 0
    world_scroll, spawn_timer = 0.0, .7
    rivals, pickups, shots = [], [], []
    power_time = shield_time = shake = 0.0
    power_index = 0
    state = "race"


def use_power():
    global speed, nitro, score, power_time, shield_time, shots, active_power, power_index, shake
    active_power = power_names[power_index]
    power_index = (power_index + 1) % len(power_names)
    if active_power == "NITRO":
        if nitro >= 20:
            nitro -= 20
            power_time = 1.4
            speed = min(1.0, speed + .38)
    elif active_power == "SHOCK":
        # Short-range pulse clears nearby rivals.
        removed = [r for r in rivals if r[1] > PLAYER_Y - .48 and abs(r[0]-player_x) < .65]
        for r in removed:
            rivals.remove(r)
            score += 250
        shots.append([player_x, PLAYER_Y-.18, .32])
        shake = .12
    else:
        shield_time = 3.5


def spawn_world():
    global spawn_timer
    spawn_timer -= 1/60
    if spawn_timer <= 0:
        lane = random.choice([-.66, 0, .66]) + random.uniform(-.08,.08)
        rivals.append([lane, -.08, random.choice([PINK,GOLD,PURPLE]), random.uniform(.38,.57)])
        if random.random() < .65:
            pl = random.choice([-.66,0,.66]) + random.uniform(-.06,.06)
            pickups.append([pl, -.04, random.choice(power_names)])
        spawn_timer = random.uniform(.55, .95) * max(.6, 1.05-speed*.35)


running = True
mouse_was_down = False
while running:
    dt = min(clock.tick(60) / 1000.0, .04)
    pointer = pygame.mouse.get_pos()
    mouse_down = pygame.mouse.get_pressed()[0]
    steer = 0
    power_pressed = mouse_down and not mouse_was_down and power_btn.collidepoint(pointer)
    if mouse_down:
        if left_btn.collidepoint(pointer): steer -= 1
        if right_btn.collidepoint(pointer): steer += 1
        # Power activates on a tap edge; steering remains hold-to-move.
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE: running = False
            if event.key in (pygame.K_LEFT, pygame.K_a): held.add("left")
            if event.key in (pygame.K_RIGHT, pygame.K_d): held.add("right")
            if event.key in (pygame.K_SPACE, pygame.K_UP): held.add("power")
            if event.key == pygame.K_RETURN and state in ("menu", "over"): reset()
        if event.type == pygame.KEYUP:
            if event.key in (pygame.K_LEFT, pygame.K_a): held.discard("left")
            if event.key in (pygame.K_RIGHT, pygame.K_d): held.discard("right")
            if event.key in (pygame.K_SPACE, pygame.K_UP): held.discard("power")
        if event.type == pygame.MOUSEBUTTONDOWN and state in ("menu", "over"):
            reset()
    if "left" in held: steer -= 1
    if "right" in held: steer += 1
    power_pressed |= "power" in held

    if state == "race":
        player_x = max(-.91, min(.91, player_x + steer * 1.65 * dt))
        speed = min(1.0, speed + dt * .18)
        if power_time > 0:
            power_time -= dt
            speed = min(1.0, speed + dt*.28)
        else:
            speed = max(.35, speed - dt*.05)
        if power_pressed:
            use_power()
            held.discard("power")
        nitro = min(100.0, nitro + dt*6.0)
        world_scroll += (260 + speed*450) * dt
        score += int((260 + speed*450) * dt / 4)
        spawn_world()
        for rival in rivals: rival[1] += (speed-rival[3]) * dt * .65
        for pickup in pickups: pickup[1] += (speed+.2) * dt * .52
        for shot in shots: shot[2] += dt
        rivals = [r for r in rivals if r[1] < 1.12]
        pickups = [p for p in pickups if p[1] < 1.08]
        shots = [s for s in shots if s[2] < .5]
        shield_time = max(0, shield_time-dt)
        for rival in rivals[:]:
            if abs(rival[1]-PLAYER_Y) < .09 and abs(rival[0]-player_x) < .22:
                if shield_time <= 0:
                    health -= 1
                    shake = .32
                rivals.remove(rival)
                if health <= 0: state = "over"
        for pickup in pickups[:]:
            if abs(pickup[1]-PLAYER_Y) < .08 and abs(pickup[0]-player_x) < .24:
                power_index = power_names.index(pickup[2])
                nitro = min(100, nitro + 22)
                pickups.remove(pickup)
        shake = max(0, shake-dt)

    draw_road()
    # Pickups and rival cars are drawn far-to-near.
    for item in sorted(pickups, key=lambda a:a[1]): draw_pickup(item)
    for rival in sorted(rivals, key=lambda a:a[1]): draw_car(rival[0], rival[1], rival[2])
    # Shock ring effect.
    for shot in shots:
        x,y=project(shot[0],shot[1]); radius=int(W*(.04+shot[2]*.65))
        pygame.draw.circle(screen,PINK,(int(x),int(y)),radius,max(2,W//250))
    draw_car(player_x, PLAYER_Y, CYAN, True)

    label(f"CELUR  |  {score:07d}", int(W*.045), int(H*.035))
    label(f"{int(90+speed*220)} km/h", int(W*.045), int(H*.085), CYAN, SMALL)
    # Boost bar and health pips.
    bar=pygame.Rect(int(W*.67),int(H*.045),int(W*.25),max(12,int(H*.018)))
    pygame.draw.rect(screen,(45,52,70),bar,border_radius=8)
    pygame.draw.rect(screen,CYAN,(bar.x,bar.y,int(bar.w*nitro/100),bar.h),border_radius=8)
    label("NITRO",bar.x,bar.bottom+3,WHITE,SMALL)
    for i in range(3):
        pygame.draw.circle(screen,PINK if i<health else (65,70,88),(int(W*.92)+i*int(W*.025),int(H*.105)),max(4,int(W*.008)))
    # Touch controls.
    for rect,symbol,col in [(left_btn,"◀",CYAN),(right_btn,"▶",CYAN),(power_btn,"⚡",PINK)]:
        pygame.draw.rect(screen,(17,24,43),rect,border_radius=18)
        pygame.draw.rect(screen,col,rect,3,border_radius=18)
        label(symbol,rect.centerx,rect.centery,col,FONT,True)
    label(active_power,power_btn.centerx,power_btn.top-18,WHITE,SMALL,True)

    if state in ("menu","over"):
        veil=pygame.Surface((W,H),pygame.SRCALPHA); veil.fill((2,5,15,205)); screen.blit(veil,(0,0))
        title="CELUR" if state=="menu" else "RACE OVER"
        label(title,W//2,H//2-60,CYAN if state=="menu" else PINK,FONT,True)
        if state=="menu":
            label("ARCADE COMBAT RACING",W//2,H//2-15,WHITE,SMALL,True)
            label("Tap to start",W//2,H//2+42,CYAN,SMALL,True)
        else:
            label(f"Score: {score}",W//2,H//2-12,WHITE,FONT,True)
            label("Tap to race again",W//2,H//2+38,CYAN,SMALL,True)
    pygame.display.flip()
    mouse_was_down = mouse_down

pygame.quit()
sys.exit()
