from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import random


# Global Variables

camera_pos = (0, 100, 100)
fovY = 60
GRID_LENGTH = 600
WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 800

# Game Logic
TILE_SIZE = 40
MAZE_ROWS = 15
MAZE_COLS = 15
maze_map = []
treasures = []
traps = []
enemies = []
portals = []
spiderwebs = []
bullets = []
exit_point = [0, 0, 0]

game_state = 0  # 0=Countdown, 1=Playing, 2=Game Over
start_timer = 4.0
game_timer = 120.0
last_time = 0
global_rotation = 0

# Player States
p1 = {'pos': [0,0,0], 'angle': 0, 'lives': 3, 'score': 0, 'col': (1,0,0), 'win': False, 'dmg': 0, 'explored': set(), 'kills': 0}
p2 = {'pos': [0,0,0], 'angle': 0, 'lives': 3, 'score': 0, 'col': (0,0,1), 'win': False, 'dmg': 0, 'explored': set(), 'kills': 0}
current_view_player = None
final_p1_score = 0
final_p2_score = 0


# Game Logic Functions


def generate_maze():
    global maze_map, treasures, traps, enemies, portals, exit_point, p1, p2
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
    else: # P2 Phase
        p2['pos']=[(MAZE_COLS-1.5)*TILE_SIZE, 0, (MAZE_ROWS-1.5)*TILE_SIZE]; p2['angle']=math.pi; p2['lives']=3; p2['score']=0; p2['win']=False; p2['explored']={(MAZE_ROWS-2, MAZE_COLS-2)}; p2['kills']=0

    treasures.clear(); traps.clear(); enemies.clear(); portals.clear(); spiderwebs.clear(); spots=[]
    for r in range(MAZE_ROWS):
        for c in range(MAZE_COLS):
            if maze_map[r][c]==0:
                if (r<4 and c<4) or (r>MAZE_ROWS-5 and c>MAZE_COLS-5): continue
                spots.append((c,r))
    random.shuffle(spots)

    if len(spots)>=2:
        l1=spots.pop(); l2=spots.pop()
        portals.append({'p':[l1[0]*TILE_SIZE+20,10,l1[1]*TILE_SIZE+20],'d':[l2[0]*TILE_SIZE+20,0,l2[1]*TILE_SIZE+20],'c':(0,1,1)})
        portals.append({'p':[l2[0]*TILE_SIZE+20,10,l2[1]*TILE_SIZE+20],'d':[l1[0]*TILE_SIZE+20,0,l1[1]*TILE_SIZE+20],'c':(1,0,1)})

    if spots: ex=spots.pop(len(spots)//2); exit_point=[ex[0]*TILE_SIZE+20, 10, ex[1]*TILE_SIZE+20]

    for s in spots:
        px, pz = s[0]*TILE_SIZE+20, s[1]*TILE_SIZE+20
        rn = random.random()
        if rn<0.1: treasures.append([px, 10, pz])
        elif rn<0.15: traps.append([px, 0, pz])
        elif rn<0.2: enemies.append({'p':[px,10,pz],'d':[1,0,0],'o':[px,pz],'hp':3,'dying':0})
        elif rn<0.25: spiderwebs.append([px, 2, pz])

def restart_game():
    global game_state, start_timer, game_timer, final_p1_score, final_p2_score, bullets
    game_state = 0; start_timer = 4.0; game_timer = 120.0
    final_p1_score = 0; final_p2_score = 0
    bullets.clear()
    generate_maze()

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
        glutSolidCube(1)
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
    
    glPointSize(5); glBegin(GL_POINTS)
    glColor3f(*p['col']); glVertex2f(x+(p['pos'][0]/TILE_SIZE)*cw, y+s-(p['pos'][2]/TILE_SIZE)*ch)
    ec, er = int(exit_point[0]/TILE_SIZE), int(exit_point[2]/TILE_SIZE)
    if (er, ec) in p['explored']: glColor3f(0,1,0); glVertex2f(x+ec*cw+cw/2, y+s-er*ch-ch/2)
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
        
        if not (p['dmg']>0 and int(p['dmg']*10)%2==0):
            # Torso
            glColor3f(*p['col']); glPushMatrix(); glTranslatef(0, 12, 0); glScalef(12, 14, 8); glutSolidCube(1); glColor3f(1,1,1); draw_wire_cube(1.01); glPopMatrix()
            # Head
            glPushMatrix(); glTranslatef(0, 24, 0); glColor3f(*p['col']); glutSolidCube(8); glColor3f(1,1,1); draw_wire_cube(8.1)
            # Eyes
            glColor3f(1,1,0); glPushMatrix(); glTranslatef(-2, 1, -4.1); glutSolidCube(1.5); glPopMatrix()
            glPushMatrix(); glTranslatef(2, 1, -4.1); glutSolidCube(1.5); glPopMatrix(); glPopMatrix()
            # Arms (Cylinders)
            glColor3f(0.5,0.5,0.5); glPushMatrix(); glTranslatef(-8, 12, -4); q=gluNewQuadric(); gluCylinder(q, 2, 2, 10, 8, 2); glPopMatrix()
            glPushMatrix(); glTranslatef(8, 12, -4); q=gluNewQuadric(); gluCylinder(q, 2, 2, 10, 8, 2); glPopMatrix()
        glPopMatrix()

    # 3. Draw Objects
    for t in treasures:
        glPushMatrix(); glTranslatef(t[0], 10, t[2]); glRotatef(global_rotation*3, 0, 1, 0)
        glColor3f(1, 0.8, 0); draw_wire_cube(10); glColor3f(1, 0.5, 0); glutSolidCube(5); glPopMatrix()
    for t in traps:
        glPushMatrix(); glTranslatef(t[0], 0, t[2]); glRotatef(-90, 1, 0, 0)
        glColor3f(1, 0, 0); q=gluNewQuadric(); gluCylinder(q, 8, 0, 20, 8, 2); glPopMatrix()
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
        q=gluNewQuadric(); gluSphere(q, 6, 8, 8)
        if e['dying'] <= 0:
            glColor3f(1, 1, 0); gluSphere(q, 8, 8, 8)
        glPopMatrix()
    for pt in portals:
        glPushMatrix(); glTranslatef(pt['p'][0], 15, pt['p'][2]); glRotatef(global_rotation*5, 0, 0, 1)
        glColor3f(*pt['c']); q=gluNewQuadric(); gluSphere(q, 8, 10, 10); glPopMatrix()
    for w in spiderwebs:
        draw_spiderweb(w[0], w[2])
    
    # Draw Bullets
    for b in bullets:
        glPushMatrix()
        glTranslatef(b['p'][0], 10, b['p'][2])
        glColor3f(1, 1, 0)
        glutSolidCube(4)
        glPopMatrix()
    
    glPushMatrix(); glTranslatef(exit_point[0], 15, exit_point[2]); glRotatef(global_rotation, 0, 1, 0)
    glColor3f(0, 1, 0); draw_wire_cube(15); glColor3f(0, 0.5, 0); glutSolidCube(8); glPopMatrix()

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

    step = 5
    # Check Spiderweb Slowdown
    for w in spiderwebs:
        if math.hypot(p1['pos'][0]-w[0], p1['pos'][2]-w[2]) < 15: step = 1.5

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
    step = 5
    # Check Spiderweb Slowdown
    for w in spiderwebs:
        if math.hypot(p2['pos'][0]-w[0], p2['pos'][2]-w[2]) < 15: step = 1.5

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
            # Create bullet
            angle = shooter['angle']
            bullets.append({
                'p': [shooter['pos'][0], 10, shooter['pos'][2]],
                'd': [math.sin(angle), math.cos(angle)],
                'dist': 0
            })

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
        for p in [p1, p2]:
            if p['lives'] <= 0: continue
            if p['dmg'] > 0: p['dmg'] -= dt
            for e in enemies[:]:
                # Update death animation
                if e['dying'] > 0:
                    e['dying'] -= dt
                    if e['dying'] <= 0:
                        enemies.remove(e)
                    continue
                
                e['p'][0] += e['d'][0]*30*dt; e['p'][2] += e['d'][2]*30*dt
                ec, er = int(e['p'][0]/TILE_SIZE), int(e['p'][2]/TILE_SIZE)
                if maze_map[er][ec] or math.hypot(e['p'][0]-e['o'][0], e['p'][2]-e['o'][1]) > 80:
                    e['d'][0]*=-1; e['d'][2]*=-1
                if math.hypot(p['pos'][0]-e['p'][0], p['pos'][2]-e['p'][2]) < 15 and p['dmg']<=0:
                     p['lives']-=1; p['dmg']=2.0; enemies.remove(e)
            
            # Bullet movement and collision
            for b in bullets[:]:
                b['p'][0] += b['d'][0] * 200 * dt
                b['p'][2] += b['d'][1] * 200 * dt
                b['dist'] += 200 * dt
                
                # Remove if too far
                if b['dist'] > 500:
                    bullets.remove(b)
                    continue
                
                # Check collision with enemies
                for e in enemies[:]:
                    if e['dying'] > 0: continue  # Skip dying enemies
                    if math.hypot(b['p'][0]-e['p'][0], b['p'][2]-e['p'][2]) < 10:
                        e['hp'] -= 1
                        if e['hp'] <= 0:
                            e['dying'] = 1.0  # Start death animation
                            # Track kill for active player
                            if game_state == 1: p1['kills'] += 1
                            elif game_state == 4: p2['kills'] += 1
                        if b in bullets:
                            bullets.remove(b)
                        break
            
            # Entity collisions only for active player
            active = False
            if game_state==1 and p==p1: active=True
            if game_state==4 and p==p2: active=True
            
            if active:
                for t in treasures[:]:
                    if math.hypot(p['pos'][0]-t[0], p['pos'][2]-t[2])<15: p['score']+=50; treasures.remove(t)
                for t in traps:
                    if math.hypot(p['pos'][0]-t[0], p['pos'][2]-t[2])<12 and p['dmg']<=0: p['lives']-=1; p['dmg']=2.0
                if math.hypot(p['pos'][0]-exit_point[0], p['pos'][2]-exit_point[2])<20:
                    p['win']=True; p['score']+=int(game_timer*10); 
                    if p==p1: game_state=2
                    else: game_state=5
        
        # Timeout or Death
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
    glLineWidth(4); glColor3f(1, 1, 1)
    glBegin(GL_LINES); glVertex2f(WINDOW_WIDTH/2, 0); glVertex2f(WINDOW_WIDTH/2, WINDOW_HEIGHT); glEnd(); glLineWidth(1)
    glPopMatrix(); glMatrixMode(GL_PROJECTION); glPopMatrix(); glMatrixMode(GL_MODELVIEW)
    
    draw_text(20, 770, f"P1: {p1['score']} | Lives: {p1['lives']} | Kills: {p1['kills']}")
    draw_minimap(p1, 20, 20, 140)
    draw_text(520, 770, f"P2: {p2['score']} | Lives: {p2['lives']} | Kills: {p2['kills']}")
    draw_minimap(p2, WINDOW_WIDTH-160, 20, 140)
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