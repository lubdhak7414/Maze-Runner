from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import random


# Global Variables

fovY = 60
WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 800

# Game Logic
TILE_SIZE = 50
MAZE_ROWS = 21
MAZE_COLS = 21
maze_map = []
treasures = []
traps = []
enemies = []
portals = []
spiderwebs = []
powerups = []
bullets = []
exit_point = [0, 0, 0]

game_state = 0  # 0=Countdown, 1=Playing, 2=Game Over
start_timer = 4.0
game_timer = 120.0
last_time = 0
global_rotation = 0

# Player States
p1 = {
    'pos': [0,0,0], 'angle': 0, 'lives': 3, 'score': 0, 'col': (1,0,0),
    'win': False, 'dmg': 0, 'explored': set(), 'kills': 0,
    'ammo': 10, 'max_ammo': 6, 'reload': 0, 'reload_dur': 1.8,
    'speed_boost': 0, 'slow': 0, 'shield': 0, 'portal_cooldown': 0
}
p2 = {
    'pos': [0,0,0], 'angle': 0, 'lives': 3, 'score': 0, 'col': (0,0,1),
    'win': False, 'dmg': 0, 'explored': set(), 'kills': 0,
    'ammo': 10, 'max_ammo': 6, 'reload': 0, 'reload_dur': 1.8,
    'speed_boost': 0, 'slow': 0, 'shield': 0, 'portal_cooldown': 0
}
current_view_player = None


# Game Logic Functions


def generate_maze():
    global maze_map, treasures, traps, enemies, portals, exit_point, p1, p2, powerups
    maze_map = [[1 for _ in range(MAZE_COLS)] for _ in range(MAZE_ROWS)]
    stack = [(1, 1)]; maze_map[1][1] = 0
    while stack:
        x, y = stack[-1]
        ns = []
        for dx, dy in [(-2,0), (2,0), (0,-2), (0,2)]:
            nx, ny = x+dx, y+dy
            if 0<nx<MAZE_COLS-1 and 0<ny<MAZE_ROWS-1 and maze_map[ny][nx]==1: ns.append((nx, ny))
        if ns:
            nx, ny = random.choice(ns)
            maze_map[ny][nx]=0; maze_map[y+(ny-y)//2][x+(nx-x)//2]=0
            stack.append((nx, ny))
        else: stack.pop()

    maze_map[1][1]=0; maze_map[1][2]=0; maze_map[2][1]=0
    maze_map[MAZE_ROWS-2][MAZE_COLS-2]=0; maze_map[MAZE_ROWS-2][MAZE_COLS-3]=0; maze_map[MAZE_ROWS-3][MAZE_COLS-2]=0


    # If starting P1 turn (or full reset), reset P1. If starting P2 turn, reset P2.
    if game_state <= 2: # P1 Phase
        p1['pos']=[1.5*TILE_SIZE, 0, 1.5*TILE_SIZE]; p1['angle']=0; p1['lives']=3; p1['score']=0; p1['win']=False; p1['explored']={(1,1)}; p1['kills']=0
        p1['ammo']=p1['max_ammo']; p1['reload']=0; p1['speed_boost']=0; p1['slow']=0; p1['shield']=0; p1['dmg']=0; p1['portal_cooldown']=0
    else: # P2 Phase
        p2['pos']=[(MAZE_COLS-1.5)*TILE_SIZE, 0, (MAZE_ROWS-1.5)*TILE_SIZE]; p2['angle']=math.pi; p2['lives']=3; p2['score']=0; p2['win']=False; p2['explored']={(MAZE_ROWS-2, MAZE_COLS-2)}; p2['kills']=0
        p2['ammo']=p2['max_ammo']; p2['reload']=0; p2['speed_boost']=0; p2['slow']=0; p2['shield']=0; p2['dmg']=0; p2['portal_cooldown']=0

    treasures.clear(); traps.clear(); enemies.clear(); portals.clear(); spiderwebs.clear(); powerups.clear(); spots=[]
    for r in range(MAZE_ROWS):
        for c in range(MAZE_COLS):
            if maze_map[r][c]==0:
                if (r<4 and c<4) or (r>MAZE_ROWS-5 and c>MAZE_COLS-5): continue
                spots.append((c,r))
    random.shuffle(spots)

    if len(spots)>=2:
        l1=spots.pop(); l2=spots.pop()
        portals.append({'p':[l1[0]*TILE_SIZE+20,10,l1[1]*TILE_SIZE+20],'d':[l2[0]*TILE_SIZE+20,0,l2[1]*TILE_SIZE+20],'c':(0,1,1),'cooldown':0,'pair':0})
        portals.append({'p':[l2[0]*TILE_SIZE+20,10,l2[1]*TILE_SIZE+20],'d':[l1[0]*TILE_SIZE+20,0,l1[1]*TILE_SIZE+20],'c':(1,0,1),'cooldown':0,'pair':0})

    if spots: ex=spots.pop(len(spots)//2); exit_point=[ex[0]*TILE_SIZE+20, 10, ex[1]*TILE_SIZE+20]

    for s in spots:
        px, pz = s[0]*TILE_SIZE+20, s[1]*TILE_SIZE+20
        rn = random.random()
        if rn<0.05: treasures.append({'p':[px, 10, pz], 'v':100, 'c':(0,1,1)})  # Cyan = 100
        elif rn<0.1: treasures.append({'p':[px, 10, pz], 'v':50, 'c':(1,0.8,0)})  # Gold = 50
        elif rn<0.12: treasures.append({'p':[px, 10, pz], 'v':25, 'c':(0.8,0,0.8)})  # Purple = 25
        elif rn<0.14: traps.append({'p':[px, 0, pz], 'active':True, 'cooldown':0})
        elif rn<0.2:
            etype = random.choice(['normal','fast','tank'])
            if etype == 'fast':
                enemies.append({'p':[px,10,pz],'d':[1,0,0],'o':[px,pz],'hp':2,'dying':0,'state':'patrol','type':'fast','spd':45})
            elif etype == 'tank':
                enemies.append({'p':[px,10,pz],'d':[1,0,0],'o':[px,pz],'hp':5,'dying':0,'state':'patrol','type':'tank','spd':20})
            else:
                enemies.append({'p':[px,10,pz],'d':[1,0,0],'o':[px,pz],'hp':3,'dying':0,'state':'patrol','type':'normal','spd':30})
        elif rn<0.25: spiderwebs.append([px, 2, pz])
        elif rn<0.3:
            ptype = random.choice(['speed','shield','ammo','curse'])
            powerups.append({'p':[px, 8, pz], 't': ptype})

def move_player_step(p, dx, dz):
    nx, nz = p['pos'][0]+dx, p['pos'][2]+dz
    cx, rz = int((nx+(10 if dx>0 else -10))/TILE_SIZE), int(p['pos'][2]/TILE_SIZE)
    if not (0<=rz<MAZE_ROWS and 0<=cx<MAZE_COLS and maze_map[rz][cx]): p['pos'][0] = nx
    rx, cz = int(p['pos'][0]/TILE_SIZE), int((nz+(10 if dz>0 else -10))/TILE_SIZE)
    if not (0<=cz<MAZE_ROWS and 0<=rx<MAZE_COLS and maze_map[cz][rx]): p['pos'][2] = nz
    if dx!=0 or dz!=0: p['angle'] = math.atan2(dx, dz)
    c, r = int(p['pos'][0]/TILE_SIZE), int(p['pos'][2]/TILE_SIZE)
    for nr in range(r-2, r+3):
        for nc in range(c-2, c+3):
            if 0<=nr<MAZE_ROWS and 0<=nc<MAZE_COLS: p['explored'].add((nr, nc))


# Rendering Helpers (Called by draw_shapes)


def draw_wire_cube(size):
    # Draws a wireframe cube manually
    s = size / 2.0
    glBegin(GL_LINES)
    # Front Face
    glVertex3f(-s, -s, s); glVertex3f(s, -s, s)
    glVertex3f(s, -s, s); glVertex3f(s, s, s)
    glVertex3f(s, s, s); glVertex3f(-s, s, s)
    glVertex3f(-s, s, s); glVertex3f(-s, -s, s)
    # Back Face
    glVertex3f(-s, -s, -s); glVertex3f(s, -s, -s)
    glVertex3f(s, -s, -s); glVertex3f(s, s, -s)
    glVertex3f(s, s, -s); glVertex3f(-s, s, -s)
    glVertex3f(-s, s, -s); glVertex3f(-s, -s, -s)
    # Connectors
    glVertex3f(-s, -s, s); glVertex3f(-s, -s, -s)
    glVertex3f(s, -s, s); glVertex3f(s, -s, -s)
    glVertex3f(s, s, s); glVertex3f(s, s, -s)
    glVertex3f(-s, s, s); glVertex3f(-s, s, -s)
    glEnd()

def draw_solid_cube(size):
    # Draws a solid cube centered at origin using quads
    s = size / 2.0
    glBegin(GL_QUADS)
    # Front
    glVertex3f(-s, -s, s); glVertex3f(s, -s, s); glVertex3f(s, s, s); glVertex3f(-s, s, s)
    # Back
    glVertex3f(-s, -s, -s); glVertex3f(-s, s, -s); glVertex3f(s, s, -s); glVertex3f(s, -s, -s)
    # Left
    glVertex3f(-s, -s, -s); glVertex3f(-s, -s, s); glVertex3f(-s, s, s); glVertex3f(-s, s, -s)
    # Right
    glVertex3f(s, -s, -s); glVertex3f(s, s, -s); glVertex3f(s, s, s); glVertex3f(s, -s, s)
    # Top
    glVertex3f(-s, s, s); glVertex3f(s, s, s); glVertex3f(s, s, -s); glVertex3f(-s, s, -s)
    # Bottom
    glVertex3f(-s, -s, s); glVertex3f(-s, -s, -s); glVertex3f(s, -s, -s); glVertex3f(s, -s, s)
    glEnd()

def draw_spiderweb(x, z):
    # Draws the spiderweb pattern
    glPushMatrix()
    glTranslatef(x, 2, z)
    glColor3f(0.8, 0.8, 0.9) # Web Color
    glBegin(GL_LINES)
    # Radial lines
    r = 15
    for i in range(8):
        ang = i * math.pi / 4
        glVertex3f(0, 0, 0)
        glVertex3f(math.cos(ang)*r, 0, math.sin(ang)*r)
    # Concentric loops (octagon approximation)
    for rad in [5, 10, 15]:
        for i in range(8):
            a1 = i * math.pi / 4
            a2 = (i+1) * math.pi / 4
            glVertex3f(math.cos(a1)*rad, 0, math.sin(a1)*rad)
            glVertex3f(math.cos(a2)*rad, 0, math.sin(a2)*rad)
    glEnd()
    glPopMatrix()

def build_3d_text(char):
    # Constructs 3D numbers using cubes
    glPushMatrix()
    glScalef(5, 5, 5) # BIG SCALE
    glColor3f(1, 1, 0) # Yellow
    
    # 3D Pixel Logic
    pts = []
    if char == "3": pts = [(0,2),(1,2),(2,2),(2,1),(1,1),(2,0),(2,-1),(1,-1),(0,-1)]
    elif char == "2": pts = [(0,2),(1,2),(2,2),(2,1),(2,0),(1,0),(0,0),(0,-1),(0,-2),(1,-2),(2,-2)]
    elif char == "1": pts = [(1,2),(1,1),(1,0),(1,-1),(1,-2)]
    elif char == "GO": pts = [(-1,1),(0,1),(1,1), (-1,0), (1,0), (-1,-1),(0,-1),(1,-1)]
    elif char == "RDY": pts = [(0,1)] # Placeholder for "Ready" if needed
    
    for x, y in pts:
        glPushMatrix()
        glTranslatef(x*1.1, y*1.1, 0) # 1.1 spacing
        draw_solid_cube(1)
        glPopMatrix()
    glPopMatrix()

def draw_minimap(p, x, y, s):
    glDisable(GL_DEPTH_TEST) # Force 2D overlay
    cw = s/MAZE_COLS; ch = s/MAZE_ROWS
    glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity()
    gluOrtho2D(0, WINDOW_WIDTH, 0, WINDOW_HEIGHT)
    glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()
    
    glColor3f(0,0,0); glBegin(GL_QUADS); glVertex2f(x, y); glVertex2f(x+s, y); glVertex2f(x+s, y+s); glVertex2f(x, y+s); glEnd()
    glColor3f(1,1,1); glBegin(GL_LINE_LOOP); glVertex2f(x, y); glVertex2f(x+s, y); glVertex2f(x+s, y+s); glVertex2f(x, y+s); glEnd()

    glBegin(GL_QUADS)
    for r in range(MAZE_ROWS):
        for c in range(MAZE_COLS):
            if (r,c) not in p['explored']: glColor3f(0.1,0.1,0.1)
            else: glColor3f(0.3,0.3,0.4) if maze_map[r][c] else glColor3f(0.6,0.6,0.6)
            dx, dy = x+c*cw, y+s-(r+1)*ch
            glVertex2f(dx, dy); glVertex2f(dx+cw, dy); glVertex2f(dx+cw, dy+ch); glVertex2f(dx, dy+ch)
    glEnd()
    
    # Player marker as a small quad
    mx = x+(p['pos'][0]/TILE_SIZE)*cw; my = y+s-(p['pos'][2]/TILE_SIZE)*ch
    size = max(2.0, min(4.0, cw*0.2))
    glColor3f(*p['col'])
    glBegin(GL_QUADS)
    glVertex2f(mx-size, my-size); glVertex2f(mx+size, my-size); glVertex2f(mx+size, my+size); glVertex2f(mx-size, my+size)
    glEnd()
    # Exit marker if explored
    ec, er = int(exit_point[0]/TILE_SIZE), int(exit_point[2]/TILE_SIZE)
    if (er, ec) in p['explored']:
        exm = x+ec*cw+cw/2; eym = y+s-er*ch-ch/2
        glColor3f(0,1,0)
        glBegin(GL_QUADS)
        glVertex2f(exm-size, eym-size); glVertex2f(exm+size, eym-size); glVertex2f(exm+size, eym+size); glVertex2f(exm-size, eym+size)
        glEnd()

    glPopMatrix(); glMatrixMode(GL_PROJECTION); glPopMatrix(); glMatrixMode(GL_MODELVIEW)
    glEnable(GL_DEPTH_TEST)


# Template Functions


def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18):
    glDisable(GL_DEPTH_TEST)
    glColor3f(1, 1, 1)
    glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity()
    gluOrtho2D(0, WINDOW_WIDTH, 0, WINDOW_HEIGHT)
    glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()
    glRasterPos2f(x, y)
    for ch in text: glutBitmapCharacter(font, ord(ch))
    glPopMatrix(); glMatrixMode(GL_PROJECTION); glPopMatrix(); glMatrixMode(GL_MODELVIEW)
    glEnable(GL_DEPTH_TEST)

def draw_shapes():
    # 0. Draw Sky Background
    glDisable(GL_DEPTH_TEST)
    glPushMatrix()
    glLoadIdentity()
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    glBegin(GL_QUADS)
    glColor3f(0.1, 0.2, 0.4)  # Dark blue at bottom
    glVertex3f(-1, -1, -0.999)
    glVertex3f(1, -1, -0.999)
    glColor3f(0.3, 0.5, 0.8)  # Lighter blue at top
    glVertex3f(1, 1, -0.999)
    glVertex3f(-1, 1, -0.999)
    glEnd()
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)
    glPopMatrix()
    glEnable(GL_DEPTH_TEST)
    
    # 1. Draw Maze
    glBegin(GL_QUADS)
    for r in range(MAZE_ROWS):
        for c in range(MAZE_COLS):
            x, z = c*TILE_SIZE, r*TILE_SIZE
            if (r+c)%2==0: glColor3f(0.1,0.1,0.1)
            else: glColor3f(0.15,0.15,0.2)
            glVertex3f(x, -5, z); glVertex3f(x+TILE_SIZE, -5, z)
            glVertex3f(x+TILE_SIZE, -5, z+TILE_SIZE); glVertex3f(x, -5, z+TILE_SIZE)
    glEnd()

    for r in range(MAZE_ROWS):
        for c in range(MAZE_COLS):
            if maze_map[r][c] == 1:
                glPushMatrix()
                glTranslatef(c*TILE_SIZE+20, 20, r*TILE_SIZE+20); glScalef(TILE_SIZE, 40, TILE_SIZE)
                glColor3f(0, 0, 0.4) if (r+c)%2==0 else glColor3f(0, 0.2, 0.5)
                glutSolidCube(1.0)
                glColor3f(0, 1, 1); draw_wire_cube(1.01)
                glPopMatrix()

    # 2. Draw Players 
    for p in [p1, p2]:
        if p['lives']<=0: continue
        glPushMatrix()
        glTranslatef(p['pos'][0], 0, p['pos'][2])
        glRotatef(p['angle']*180/math.pi+180, 0, 1, 0)

        # Slight glow when shielded to telegraph protection
        base_col = p['col']
        if p['shield']>0:
            glow_col = (min(1, base_col[0]+0.3), min(1, base_col[1]+0.3), min(1, base_col[2]+0.3))
        else:
            glow_col = base_col
        
        if not (p['dmg']>0 and int(p['dmg']*10)%2==0):
            # Torso
            glColor3f(*glow_col); glPushMatrix(); glTranslatef(0, 12, 0); glScalef(12, 14, 8); draw_solid_cube(1); glColor3f(1,1,1); draw_wire_cube(1.01); glPopMatrix()
            # Head
            glPushMatrix(); glTranslatef(0, 24, 0); glColor3f(*glow_col); draw_solid_cube(8); glColor3f(1,1,1); draw_wire_cube(8.1)
            # Eyes
            glColor3f(1,1,0); glPushMatrix(); glTranslatef(-2, 1, -4.1); draw_solid_cube(1.5); glPopMatrix()
            glPushMatrix(); glTranslatef(2, 1, -4.1); draw_solid_cube(1.5); glPopMatrix(); glPopMatrix()
            # Arms (Cylinders)
            glColor3f(0.5,0.5,0.5); glPushMatrix(); glTranslatef(-8, 12, -4); q=gluNewQuadric(); gluCylinder(q, 2, 2, 10, 8, 2); glPopMatrix()
            glPushMatrix(); glTranslatef(8, 12, -4); q=gluNewQuadric(); gluCylinder(q, 2, 2, 10, 8, 2); glPopMatrix()
        glPopMatrix()

    # 3. Draw Objects
    for t in treasures:
        glPushMatrix(); glTranslatef(t['p'][0], 10, t['p'][2]); glRotatef(global_rotation*3, 0, 1, 0)
        glColor3f(*t['c']); draw_wire_cube(10); draw_solid_cube(5); glPopMatrix()
    for t in traps:
        glPushMatrix(); glTranslatef(t['p'][0], 0, t['p'][2]); glRotatef(-90, 1, 0, 0)
        if t['active']:
            glColor3f(1, 0, 0)
        else:
            glColor3f(0.3, 0.3, 0.3)
        q=gluNewQuadric(); gluCylinder(q, 8, 0, 20, 8, 2); glPopMatrix()
    for e in enemies:
        glPushMatrix(); glTranslatef(e['p'][0], 10, e['p'][2])
        if e['dying'] > 0:
            # Blinking red death animation
            if int(e['dying']*10) % 2 == 0:
                glColor3f(1, 0, 0)
            else:
                glColor3f(0.5, 0, 0)
        else:
            glColor3f(1, 0, 0)
        q=gluNewQuadric()
        # Size and outer color by type
        etype = e.get('type','normal')
        core_r = 6
        outer_r = 8
        outer_col = (1,1,0)
        if etype == 'fast':
            core_r = 5; outer_r = 7; outer_col = (1,0.3,0)
        elif etype == 'tank':
            core_r = 7; outer_r = 10; outer_col = (0.9,0.6,0)
        gluSphere(q, core_r, 8, 8)
        if e['dying'] <= 0:
            glColor3f(*outer_col); gluSphere(q, outer_r, 8, 8)
            # Health indicators
            for i in range(e['hp']):
                glPushMatrix()
                glTranslatef((i-1)*5, 15, 0)
                glColor3f(0, 1, 0)
                gluSphere(q, 2, 6, 6)
                glPopMatrix()
        glPopMatrix()
    for pt in portals:
        glPushMatrix(); glTranslatef(pt['p'][0], 15, pt['p'][2]); glRotatef(global_rotation*5, 0, 0, 1)
        glColor3f(*pt['c']); q=gluNewQuadric(); gluSphere(q, 8, 10, 10); glPopMatrix()
    for w in spiderwebs:
        draw_spiderweb(w[0], w[2])
    for pu in powerups:
        glPushMatrix(); glTranslatef(pu['p'][0], 8, pu['p'][2]); glRotatef(global_rotation*4, 0, 1, 0)
        if pu['t']=='speed': glColor3f(0,1,0)
        elif pu['t']=='shield': glColor3f(0,0.7,1)
        elif pu['t']=='ammo': glColor3f(1,1,0)
        else: glColor3f(0.6,0,0.8)
        draw_solid_cube(6); glColor3f(1,1,1); draw_wire_cube(6.6)
        glPopMatrix()
    
    # Draw Bullets
    for b in bullets:
        glPushMatrix()
        glTranslatef(b['p'][0], 10, b['p'][2])
        glColor3f(1, 1, 0)
        draw_solid_cube(4)
        glPopMatrix()
    
    glPushMatrix(); glTranslatef(exit_point[0], 15, exit_point[2]); glRotatef(global_rotation, 0, 1, 0)
    glColor3f(0, 1, 0); draw_wire_cube(15); glColor3f(0, 0.5, 0); draw_solid_cube(8); glPopMatrix()

    # 4. BIG 3D COUNTDOWN
    if game_state == 0 and current_view_player:
        glPushMatrix()
        # Position floating above the player
        p = current_view_player
        glTranslatef(p['pos'][0], 60, p['pos'][2])
        glRotatef(global_rotation*2, 0, 1, 0)
        
        val = int(start_timer)
        if val > 3: build_3d_text("3")
        elif val > 2: build_3d_text("2")
        elif val > 1: build_3d_text("1")
        else: build_3d_text("GO")
        glPopMatrix()

    # P2 Countdown
    if game_state == 3 and current_view_player == p2:
        glPushMatrix()
        p = p2
        glTranslatef(p['pos'][0], 60, p['pos'][2])
        glRotatef(global_rotation*2, 0, 1, 0)
        val = int(start_timer)
        if val > 3: build_3d_text("3")
        elif val > 2: build_3d_text("2")
        elif val > 1: build_3d_text("1")
        else: build_3d_text("GO")
        glPopMatrix()

def keyboardListener(key, x, y):
    global game_state, start_timer, game_timer
    try: k = key.decode('utf-8').lower()
    except: return

    if k == 'r': 
        game_state=0; start_timer=4.0; game_timer=120.0; generate_maze()
        return

    step = 6
    # Check Spiderweb Slowdown
    for w in spiderwebs:
        if math.hypot(p1['pos'][0]-w[0], p1['pos'][2]-w[2]) < 15: step = 1.5
    if p1['speed_boost']>0: step*=1.5
    if p1['slow']>0: step*=0.7

    if game_state == 2:
        if k == ' ': # SPACE to start P2
            game_state = 3; start_timer = 4.0; game_timer = 120.0
            generate_maze()
            return
            
    if game_state == 1 and p1['lives'] > 0:
        if k == 'w': move_player_step(p1, 0, -step)
        if k == 's': move_player_step(p1, 0, step)
        if k == 'a': move_player_step(p1, -step, 0)
        if k == 'd': move_player_step(p1, step, 0)

def specialKeyListener(key, x, y):
    step = 6
    # Check Spiderweb Slowdown
    for w in spiderwebs:
        if math.hypot(p2['pos'][0]-w[0], p2['pos'][2]-w[2]) < 15: step = 1.5
    if p2['speed_boost']>0: step*=1.5
    if p2['slow']>0: step*=0.7

    if game_state == 4 and p2['lives'] > 0:
        if key == GLUT_KEY_UP: move_player_step(p2, 0, -step)
        if key == GLUT_KEY_DOWN: move_player_step(p2, 0, step)
        if key == GLUT_KEY_LEFT: move_player_step(p2, -step, 0)
        if key == GLUT_KEY_RIGHT: move_player_step(p2, step, 0)

def mouseListener(button, state, x, y):
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        # Determine active player
        shooter = None
        if game_state == 1 and p1['lives'] > 0: shooter = p1
        elif game_state == 4 and p2['lives'] > 0: shooter = p2
        
        if shooter:
            if shooter['reload']<=0 and shooter['ammo']>0:
                # Forward shot only (disallowed functions removed)
                angle = shooter['angle']
                bullets.append({'p':[shooter['pos'][0],10,shooter['pos'][2]], 'd':[math.sin(angle), math.cos(angle)], 'dist':0})
                shooter['ammo']-=1
                if shooter['ammo']<=0:
                    shooter['reload']=shooter['reload_dur']
            elif shooter['ammo']<=0 and shooter['reload']<=0:
                shooter['reload']=shooter['reload_dur']

def setupCamera():
    glMatrixMode(GL_PROJECTION); glLoadIdentity()
    gluPerspective(fovY, (WINDOW_WIDTH/2)/WINDOW_HEIGHT, 0.1, 1500)
    glMatrixMode(GL_MODELVIEW); glLoadIdentity()
    if current_view_player:
        p = current_view_player
        gluLookAt(p['pos'][0], 120, p['pos'][2]+80, p['pos'][0], 0, p['pos'][2], 0, 1, 0)

def idle():
    global game_timer, game_state, global_rotation, start_timer, last_time
    curr = glutGet(GLUT_ELAPSED_TIME); dt = (curr - last_time) / 1000.0; last_time = curr
    global_rotation += 1
    
    if game_state == 0 or game_state == 3:
        start_timer -= dt
        if start_timer <= 0: game_state += 1
    elif game_state == 1 or game_state == 4:
        game_timer -= dt
        # Dynamic difficulty: enemies move faster as time runs out
        difficulty = 1 + (120 - game_timer) / 120.0
        if difficulty < 1.0:
            difficulty = 1.0
        active_player = p1 if game_state == 1 else p2
        passive_player = p2 if active_player == p1 else p1

        for p in [p1, p2]:
            if p['reload'] > 0:
                p['reload'] -= dt
                if p['reload'] <= 0: p['ammo'] = p['max_ammo']
            if p['speed_boost'] > 0: p['speed_boost'] -= dt
            if p['slow'] > 0: p['slow'] -= dt
            if p['shield'] > 0: p['shield'] -= dt
            if p['dmg'] > 0: p['dmg'] -= dt
            if p['portal_cooldown'] > 0: p['portal_cooldown'] -= dt
        
        for pt in portals:
            if pt['cooldown'] > 0: pt['cooldown'] -= dt
        
        for t in traps:
            if t['cooldown'] > 0:
                t['cooldown'] -= dt
                if t['cooldown'] <= 0: t['active'] = True

        for e in enemies[:]:
            # Update death animation
            if e['dying'] > 0:
                e['dying'] -= dt
                if e['dying'] <= 0: enemies.remove(e)
                continue

            target = None
            if active_player and active_player['lives'] > 0: target = active_player
            elif passive_player and passive_player['lives'] > 0: target = passive_player

            if target:
                dist = math.hypot(target['pos'][0]-e['p'][0], target['pos'][2]-e['p'][2])
                if dist < 120:
                    e['state'] = 'chase'
                    if dist > 0:
                        e['d'][0] = (target['pos'][0]-e['p'][0]) / dist
                        e['d'][2] = (target['pos'][2]-e['p'][2]) / dist
                else:
                    e['state'] = 'patrol'

            # Blend in simple repulsion from nearby enemies to avoid overlaps
            sep_x, sep_z = 0.0, 0.0
            for o in enemies:
                if o is e or o.get('dying',0) > 0: continue
                dx = e['p'][0] - o['p'][0]
                dz = e['p'][2] - o['p'][2]
                d = math.hypot(dx, dz)
                if d > 0 and d < 12:
                    force = (12 - d) / 12.0
                    sep_x += (dx / d) * force
                    sep_z += (dz / d) * force

            # Desired direction including separation
            dirx = e['d'][0] + sep_x
            dirz = e['d'][2] + sep_z
            dn = math.hypot(dirx, dirz)
            if dn > 0:
                dirx /= dn; dirz /= dn
            else:
                dirx, dirz = e['d'][0], e['d'][2]

            # Movement with axis sliding against walls
            speed = e.get('spd', 30)
            nx = e['p'][0] + dirx*speed*difficulty*dt
            nz = e['p'][2] + dirz*speed*difficulty*dt

            def is_free(px, pz):
                ec = int(px / TILE_SIZE); er = int(pz / TILE_SIZE)
                return (0<=er<MAZE_ROWS and 0<=ec<MAZE_COLS and maze_map[er][ec]==0)

            # Allow wider roam when chasing
            max_roam = 80 if e.get('state','patrol') != 'chase' else 200
            moved = False
            if is_free(nx, e['p'][2]) and math.hypot(nx - e['o'][0], e['p'][2] - e['o'][1]) <= max_roam:
                e['p'][0] = nx; moved = True
            if is_free(e['p'][0], nz) and math.hypot(e['p'][0] - e['o'][0], nz - e['o'][1]) <= max_roam:
                e['p'][2] = nz; moved = True

            if not moved:
                # Bounce with slight random jitter to escape corners
                bx = -dirx + random.uniform(-0.3, 0.3)
                bz = -dirz + random.uniform(-0.3, 0.3)
                bn = math.hypot(bx, bz)
                if bn > 0:
                    e['d'][0], e['d'][2] = bx/bn, bz/bn
                else:
                    e['d'][0]*=-1; e['d'][2]*=-1
            else:
                # Persist updated direction
                e['d'][0], e['d'][2] = dirx, dirz

            if active_player and math.hypot(active_player['pos'][0]-e['p'][0], active_player['pos'][2]-e['p'][2]) < 15 and active_player['dmg']<=0:
                if active_player['shield']<=0:
                    active_player['lives']-=1; active_player['dmg']=2.0; game_timer = max(0, game_timer - 5)
                    enemies.remove(e)

        # Bullet movement and collision
        for b in bullets[:]:
            b['p'][0] += b['d'][0] * 200 * dt
            b['p'][2] += b['d'][1] * 200 * dt
            b['dist'] += 200 * dt
            if b['dist'] > 500:
                bullets.remove(b)
                continue
            hit = False
            for e in enemies[:]:
                if e['dying'] > 0: continue
                if math.hypot(b['p'][0]-e['p'][0], b['p'][2]-e['p'][2]) < 10:
                    e['hp'] -= 1
                    if e['hp'] <= 0:
                        e['dying'] = 1.0
                        if game_state == 1: p1['kills'] += 1
                        elif game_state == 4: p2['kills'] += 1
                    if b in bullets: bullets.remove(b)
                    hit = True
                    break
            if not hit:
                for t in traps:
                    if t['active'] and math.hypot(b['p'][0]-t['p'][0], b['p'][2]-t['p'][2]) < 12:
                        t['active'] = False
                        t['cooldown'] = 3.0
                        if b in bullets: bullets.remove(b)
                        break

        if active_player:
            for t in treasures[:]:
                if math.hypot(active_player['pos'][0]-t['p'][0], active_player['pos'][2]-t['p'][2])<15:
                    active_player['score']+=t['v']; treasures.remove(t)
            for t in traps:
                if t['active'] and math.hypot(active_player['pos'][0]-t['p'][0], active_player['pos'][2]-t['p'][2])<12 and active_player['dmg']<=0:
                    # Stronger traps: apply slow even if shielded
                    active_player['slow'] = 3.0
                    if active_player['shield']<=0:
                        active_player['lives']-=1; active_player['dmg']=2.0; game_timer = max(0, game_timer - 5)
            for pu in powerups[:]:
                if math.hypot(active_player['pos'][0]-pu['p'][0], active_player['pos'][2]-pu['p'][2])<12:
                    if pu['t']=='speed': active_player['speed_boost']=5.0
                    elif pu['t']=='shield': active_player['shield']=5.0
                    elif pu['t']=='ammo': active_player['ammo']=active_player['max_ammo']; active_player['reload']=0
                    else:
                        active_player['score']=max(0, active_player['score']-30); active_player['slow']=4.0
                    powerups.remove(pu)
            for pt in portals:
                if pt['cooldown'] <= 0 and math.hypot(active_player['pos'][0]-pt['p'][0], active_player['pos'][2]-pt['p'][2])<15:
                    active_player['pos'][0] = pt['d'][0]
                    active_player['pos'][2] = pt['d'][2]
                    for p in portals:
                        if p['pair'] == pt['pair']:
                            p['cooldown'] = 3.0
                    break
            if math.hypot(active_player['pos'][0]-exit_point[0], active_player['pos'][2]-exit_point[2])<20:
                active_player['win']=True; active_player['score']+=int(game_timer*10); 
                if active_player==p1: game_state=2
                else: game_state=5
        
        # Late-game enemy respawn to keep tension
        if game_timer < 60 and random.random() < 0.005:
            open_spots = []
            for r in range(MAZE_ROWS):
                for c in range(MAZE_COLS):
                    if maze_map[r][c] == 0 and not ((r < 4 and c < 4) or (r > MAZE_ROWS-5 and c > MAZE_COLS-5)):
                        open_spots.append((c, r))
            if open_spots:
                sc, sr = random.choice(open_spots)
                sx, sz = sc*TILE_SIZE+20, sr*TILE_SIZE+20
                etype = random.choice(['normal','fast','tank'])
                if etype == 'fast':
                    enemies.append({'p':[sx,10,sz],'d':[1,0,0],'o':[sx,sz],'hp':2,'dying':0,'state':'patrol','type':'fast','spd':45})
                elif etype == 'tank':
                    enemies.append({'p':[sx,10,sz],'d':[1,0,0],'o':[sx,sz],'hp':5,'dying':0,'state':'patrol','type':'tank','spd':20})
                else:
                    enemies.append({'p':[sx,10,sz],'d':[1,0,0],'o':[sx,sz],'hp':3,'dying':0,'state':'patrol','type':'normal','spd':30})

        if game_state==1 and (game_timer<=0 or p1['lives']<=0): game_state=2
        if game_state==4 and (game_timer<=0 or p2['lives']<=0): game_state=5
    glutPostRedisplay()

def showScreen():
    global current_view_player
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    
    # Left (P1)
    glViewport(0, 0, int(WINDOW_WIDTH/2), WINDOW_HEIGHT)
    if game_state <= 2: # P1 Turn or Intermission
        current_view_player = p1; setupCamera(); draw_shapes()
    else: # P2 Turn (Show P1 score only)
        glDisable(GL_DEPTH_TEST); draw_text(100, 400, "P1 FINISHED"); draw_text(100, 350, f"SCORE: {p1['score']}"); glEnable(GL_DEPTH_TEST)

    # Right (P2)
    glViewport(int(WINDOW_WIDTH/2), 0, int(WINDOW_WIDTH/2), WINDOW_HEIGHT)
    if game_state >= 3: # P2 Turn
        current_view_player = p2; setupCamera(); draw_shapes()
    else: # P1 Turn (Waiting)
        glDisable(GL_DEPTH_TEST); draw_text(int(WINDOW_WIDTH/2)+100, 400, "PLAYER 2 WAITING..."); glEnable(GL_DEPTH_TEST)

    # HUD / 2D Overlay
    glViewport(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)
    
    # Border
    glDisable(GL_DEPTH_TEST)
    glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity(); gluOrtho2D(0, WINDOW_WIDTH, 0, WINDOW_HEIGHT)
    glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()
    glColor3f(1, 1, 1)
    glBegin(GL_LINES); glVertex2f(WINDOW_WIDTH/2, 0); glVertex2f(WINDOW_WIDTH/2, WINDOW_HEIGHT); glEnd()
    glPopMatrix(); glMatrixMode(GL_PROJECTION); glPopMatrix(); glMatrixMode(GL_MODELVIEW)
    
    p1_reload_txt = " (reloading)" if p1['reload']>0 else ""
    draw_text(20, 770, f"P1: {p1['score']} | Lives: {p1['lives']} | Kills: {p1['kills']} | Ammo: {p1['ammo']}{p1_reload_txt}")
    p1_effects = []
    if p1['speed_boost']>0: p1_effects.append(f"Speed ({int(p1['speed_boost'])}s)")
    if p1['shield']>0: p1_effects.append(f"Shield ({int(p1['shield'])}s)")
    if p1['slow']>0: p1_effects.append(f"Slow ({int(p1['slow'])}s)")
    if p1_effects: draw_text(20, 740, "Powerups: " + ", ".join(p1_effects))
    draw_minimap(p1, 20, 20, 180)
    p2_reload_txt = " (reloading)" if p2['reload']>0 else ""
    draw_text(520, 770, f"P2: {p2['score']} | Lives: {p2['lives']} | Kills: {p2['kills']} | Ammo: {p2['ammo']}{p2_reload_txt}")
    p2_effects = []
    if p2['speed_boost']>0: p2_effects.append(f"Speed ({int(p2['speed_boost'])}s)")
    if p2['shield']>0: p2_effects.append(f"Shield ({int(p2['shield'])}s)")
    if p2['slow']>0: p2_effects.append(f"Slow ({int(p2['slow'])}s)")
    if p2_effects: draw_text(520, 740, "Powerups: " + ", ".join(p2_effects))
    draw_minimap(p2, WINDOW_WIDTH-200, 20, 180)
    draw_text(480, 750, f"Time: {int(game_timer)}")
    
    if game_state == 2:
        draw_text(400, 400, "PLAYER 1 FINISHED")
        draw_text(380, 370, "PRESS SPACE FOR PLAYER 2")

    if game_state == 5:
        draw_text(450, 400, "GAME OVER")
        res = "DRAW"
        if p1['score'] > p2['score']: res = "P1 WINS!"
        elif p2['score'] > p1['score']: res = "P2 WINS!"
        elif p1['lives'] > 0 and p2['lives'] <=0: res = "P1 WINS!" # Survival tiebreaker
        elif p2['lives'] > 0 and p1['lives'] <=0: res = "P2 WINS!"
        draw_text(450, 370, res)
        draw_text(420, 340, "Press R to Restart")

    glutSwapBuffers()

def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(WINDOW_WIDTH, WINDOW_HEIGHT)
    glutInitWindowPosition(0, 0)
    wind = glutCreateWindow(b"Strict Maze Template")
    glEnable(GL_DEPTH_TEST)
    generate_maze()
    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)
    glutIdleFunc(idle)
    glutMainLoop()

if __name__ == "__main__":
    main()