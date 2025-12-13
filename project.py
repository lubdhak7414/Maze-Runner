from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import random

# ==========================================
# Global Game Config
# ==========================================
WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 800
GRID_LENGTH = 600
fovY = 60

# Maze Settings
TILE_SIZE = 40
MAZE_ROWS = 15
MAZE_COLS = 15
maze_map = []

# Game State
game_state = 0  # 0: Countdown, 1: Playing, 2: Game Over
start_timer = 4.0
game_timer = 120.0
last_time = 0
global_rotation = 0

# Game Objects
treasures = []
traps = []
enemies = []
portals = []
exit_point = [0, 0, 0]

# Player States
# P1 (Red Theme)
p1 = {'pos': [0, 0, 0], 'angle': 0, 'lives': 3, 'score': 0, 'color': (1, 0.1, 0.1), 'winner': False, 'dmg_cd': 0, 'explored': set()}
# P2 (Blue Theme)
p2 = {'pos': [0, 0, 0], 'angle': 0, 'lives': 3, 'score': 0, 'color': (0.1, 0.5, 1), 'winner': False, 'dmg_cd': 0, 'explored': set()}

# Helper to track view
current_view_player = None

# ==========================================
# Maze Logic
# ==========================================

def generate_maze():
    global maze_map, treasures, traps, enemies, portals, exit_point, p1, p2
    
    # 1. Initialize Solid Walls
    maze_map = [[1 for _ in range(MAZE_COLS)] for _ in range(MAZE_ROWS)]
    
    # 2. Generate Paths
    stack = [(1, 1)]
    maze_map[1][1] = 0
    while stack:
        x, y = stack[-1]
        neighbors = []
        for dx, dy in [(-2,0), (2,0), (0,-2), (0,2)]:
            nx, ny = x + dx, y + dy
            if 0 < nx < MAZE_COLS-1 and 0 < ny < MAZE_ROWS-1 and maze_map[ny][nx] == 1:
                neighbors.append((nx, ny))
        if neighbors:
            nx, ny = random.choice(neighbors)
            maze_map[ny][nx] = 0
            maze_map[y + (ny-y)//2][x + (nx-x)//2] = 0
            stack.append((nx, ny))
        else:
            stack.pop()

    # 3. Clear Spawn Zones
    maze_map[1][1] = 0; maze_map[1][2] = 0; maze_map[2][1] = 0
    maze_map[MAZE_ROWS-2][MAZE_COLS-2] = 0; maze_map[MAZE_ROWS-2][MAZE_COLS-3] = 0; maze_map[MAZE_ROWS-3][MAZE_COLS-2] = 0

    # 4. Reset Players
    p1['pos'] = [1.5*TILE_SIZE, 0, 1.5*TILE_SIZE]
    p1['angle'] = 0; p1['lives'] = 3; p1['score'] = 0; p1['winner'] = False; p1['explored'] = {(1,1)}
    
    p2['pos'] = [(MAZE_COLS-1.5)*TILE_SIZE, 0, (MAZE_ROWS-1.5)*TILE_SIZE]
    p2['angle'] = math.pi; p2['lives'] = 3; p2['score'] = 0; p2['winner'] = False; p2['explored'] = {(MAZE_ROWS-2, MAZE_COLS-2)}

    # 5. Spawn Objects
    treasures.clear(); traps.clear(); enemies.clear(); portals.clear()
    spots = []
    for r in range(MAZE_ROWS):
        for c in range(MAZE_COLS):
            if maze_map[r][c] == 0:
                if (r < 4 and c < 4) or (r > MAZE_ROWS-5 and c > MAZE_COLS-5): continue
                spots.append((c, r))
    random.shuffle(spots)

    if len(spots) >= 2:
        l1 = spots.pop(); l2 = spots.pop()
        portals.append({'pos': [l1[0]*TILE_SIZE+20, 10, l1[1]*TILE_SIZE+20], 'dest': [l2[0]*TILE_SIZE+20, 0, l2[1]*TILE_SIZE+20], 'col': (0,1,1)})
        portals.append({'pos': [l2[0]*TILE_SIZE+20, 10, l2[1]*TILE_SIZE+20], 'dest': [l1[0]*TILE_SIZE+20, 0, l1[1]*TILE_SIZE+20], 'col': (1,0,1)})

    if spots:
        ex = spots.pop(len(spots)//2)
        exit_point = [ex[0]*TILE_SIZE+20, 10, ex[1]*TILE_SIZE+20]

    for s in spots:
        px, pz = s[0]*TILE_SIZE+20, s[1]*TILE_SIZE+20
        rn = random.random()
        if rn < 0.1: treasures.append([px, 10, pz])
        elif rn < 0.15: traps.append([px, 0, pz])
        elif rn < 0.2: enemies.append({'pos': [px, 10, pz], 'dir': [1,0,0], 'origin': [px, pz]})

def restart_game():
    global game_state, start_timer, game_timer
    game_state = 0
    start_timer = 4.0
    game_timer = 120.0
    generate_maze()

def move_player_step(p, dx, dz):
    nx = p['pos'][0] + dx; nz = p['pos'][2] + dz
    margin = 10
    cx = int((nx + (margin if dx>0 else -margin)) / TILE_SIZE)
    rz = int(p['pos'][2] / TILE_SIZE)
    if not (0 <= rz < MAZE_ROWS and 0 <= cx < MAZE_COLS and maze_map[rz][cx] == 1): p['pos'][0] = nx
    rx = int(p['pos'][0] / TILE_SIZE)
    cz = int((nz + (margin if dz>0 else -margin)) / TILE_SIZE)
    if not (0 <= cz < MAZE_ROWS and 0 <= rx < MAZE_COLS and maze_map[cz][rx] == 1): p['pos'][2] = nz

    if dx != 0 or dz != 0: p['angle'] = math.atan2(dx, dz)
        
    c, r = int(p['pos'][0]/TILE_SIZE), int(p['pos'][2]/TILE_SIZE)
    for nr in range(r-2, r+3):
        for nc in range(c-2, c+3):
            if 0<=nr<MAZE_ROWS and 0<=nc<MAZE_COLS: p['explored'].add((nr, nc))

# ==========================================
# Drawing Functions
# ==========================================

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

def draw_maze_grid():
    glBegin(GL_QUADS)
    for r in range(MAZE_ROWS):
        for c in range(MAZE_COLS):
            x = c * TILE_SIZE; z = r * TILE_SIZE
            if (r+c)%2 == 0: glColor3f(0.1, 0.1, 0.1)
            else: glColor3f(0.05, 0.05, 0.05)
            glVertex3f(x, -1, z); glVertex3f(x+TILE_SIZE, -1, z)
            glVertex3f(x+TILE_SIZE, -1, z+TILE_SIZE); glVertex3f(x, -1, z+TILE_SIZE)
    glEnd()

    for r in range(MAZE_ROWS):
        for c in range(MAZE_COLS):
            if maze_map[r][c] == 1:
                glPushMatrix()
                glTranslatef(c*TILE_SIZE+TILE_SIZE/2, TILE_SIZE/2, r*TILE_SIZE+TILE_SIZE/2)
                glScalef(TILE_SIZE, TILE_SIZE, TILE_SIZE)
                glColor3f(0, 0, 0); glutSolidCube(1.0)
                glLineWidth(2)
                if (r+c)%2 == 0: glColor3f(0, 1, 1) 
                else: glColor3f(0.8, 0, 1)
                glutWireCube(1.001)
                glLineWidth(1)
                glPopMatrix()

def draw_player_model(p):
    if p['lives'] <= 0: return
    
    glPushMatrix()
    glTranslatef(p['pos'][0], 0, p['pos'][2])
    glRotatef(p['angle'] * 180 / math.pi + 180, 0, 1, 0)
    
    if p['dmg_cd'] > 0 and int(p['dmg_cd']*10)%2 == 0:
        pass 
    else:
        # Robot Body (Cube)
        glPushMatrix()
        glTranslatef(0, 12, 0)
        glColor3f(*p['color'])
        glScalef(14, 12, 10)
        glutSolidCube(1.0)
        glColor3f(1, 1, 1); glutWireCube(1.01) 
        glPopMatrix()

        # Neck (Cylinder)
        glColor3f(0.5, 0.5, 0.5)
        glPushMatrix()
        glTranslatef(0, 18, 0)
        glRotatef(-90, 1, 0, 0) 
        quad = gluNewQuadric()
        gluCylinder(quad, 3, 3, 6, 8, 2)
        glPopMatrix()
        
        # Head (Cube)
        glPushMatrix()
        glTranslatef(0, 26, 0)
        glColor3f(*p['color'])
        glutSolidCube(8) 
        glColor3f(1, 1, 1); glutWireCube(8.1)
        
        # Eyes
        glColor3f(1, 1, 0) 
        glPushMatrix(); glTranslatef(-2, 1, -4.1); glutSolidCube(1.5); glPopMatrix()
        glPushMatrix(); glTranslatef(2, 1, -4.1); glutSolidCube(1.5); glPopMatrix()
        glPopMatrix()

        # Arms/Cannons (Cylinder)
        glColor3f(0.3, 0.3, 0.3)
        glPushMatrix(); glTranslatef(-9, 14, -4); quad = gluNewQuadric(); gluCylinder(quad, 2, 2, 12, 8, 2)
        glTranslatef(0, 0, 12); glColor3f(0, 1, 1); glutSolidCube(3); glPopMatrix()
        
        glPushMatrix(); glTranslatef(9, 14, -4); quad = gluNewQuadric(); gluCylinder(quad, 2, 2, 12, 8, 2)
        glTranslatef(0, 0, 12); glColor3f(0, 1, 1); glutSolidCube(3); glPopMatrix()
        
    glPopMatrix()

def draw_minimap(p, x, y, s):
    glDisable(GL_DEPTH_TEST)
    cw = s / MAZE_COLS; ch = s / MAZE_ROWS
    glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity()
    gluOrtho2D(0, WINDOW_WIDTH, 0, WINDOW_HEIGHT)
    glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()
    
    glColor3f(0, 0, 0); glBegin(GL_QUADS); glVertex2f(x, y); glVertex2f(x+s, y); glVertex2f(x+s, y+s); glVertex2f(x, y+s); glEnd()
    glColor3f(1, 1, 1); glBegin(GL_LINE_LOOP); glVertex2f(x, y); glVertex2f(x+s, y); glVertex2f(x+s, y+s); glVertex2f(x, y+s); glEnd()
    
    glBegin(GL_QUADS)
    for r in range(MAZE_ROWS):
        for c in range(MAZE_COLS):
            if (r,c) not in p['explored']: glColor3f(0.1, 0.1, 0.1) 
            else:
                if maze_map[r][c] == 1: glColor3f(0.3, 0.3, 0.4) 
                else: glColor3f(0.6, 0.6, 0.6) 
            dx = x + c*cw; dy = y + s - (r+1)*ch
            glVertex2f(dx, dy); glVertex2f(dx+cw, dy); glVertex2f(dx+cw, dy+ch); glVertex2f(dx, dy+ch)
    glEnd()
    
    glPointSize(5); glBegin(GL_POINTS)
    pc, pr = p['pos'][0]/TILE_SIZE, p['pos'][2]/TILE_SIZE
    glColor3f(*p['color']); glVertex2f(x + pc*cw, y + s - pr*ch)
    ec, er = int(exit_point[0]/TILE_SIZE), int(exit_point[2]/TILE_SIZE)
    if (er, ec) in p['explored']: glColor3f(0, 1, 0); glVertex2f(x + ec*cw + cw/2, y + s - er*ch - ch/2)
    glEnd()
    
    glPopMatrix(); glMatrixMode(GL_PROJECTION); glPopMatrix(); glMatrixMode(GL_MODELVIEW)
    glEnable(GL_DEPTH_TEST)

def draw_shapes():
    draw_maze_grid()
    draw_player_model(p1)
    draw_player_model(p2)
    
    for t in treasures:
        glPushMatrix(); glTranslatef(t[0], 10, t[2]); glRotatef(global_rotation*3, 0, 1, 0)
        glColor3f(1, 0.8, 0); glutWireCube(10); glColor3f(1, 0.5, 0); glutSolidCube(4); glPopMatrix()
        
    for t in traps:
        glPushMatrix(); glTranslatef(t[0], 0, t[2]); glRotatef(-90, 1, 0, 0)
        glColor3f(1, 0, 0); glutWireCone(8, 20, 8, 8); glPopMatrix()
        
    for e in enemies:
        glPushMatrix(); glTranslatef(e['pos'][0], 10, e['pos'][2])
        glColor3f(1, 0, 0); glutSolidSphere(6, 8, 8); glColor3f(1, 1, 0); glutWireSphere(10, 8, 8); glPopMatrix()
        
    for p in portals:
        glPushMatrix(); glTranslatef(p['pos'][0], p['pos'][1], p['pos'][2]); glRotatef(global_rotation*5, 0, 0, 1)
        glColor3f(*p['col']); glutWireTorus(2, 10, 8, 12); glPopMatrix()
        
    glPushMatrix(); glTranslatef(exit_point[0], 10, exit_point[2]); glRotatef(global_rotation, 0, 1, 0)
    glColor3f(0, 1, 0); glutWireCube(15); glColor3f(0, 0.5, 0); glutSolidCube(8); glPopMatrix()

# ==========================================
# Template Functions
# ==========================================

def setupCamera():
    glMatrixMode(GL_PROJECTION); glLoadIdentity()
    gluPerspective(fovY, (WINDOW_WIDTH/2)/WINDOW_HEIGHT, 0.1, 1000)
    glMatrixMode(GL_MODELVIEW); glLoadIdentity()
    p = current_view_player
    gluLookAt(p['pos'][0], 120, p['pos'][2]+80, p['pos'][0], 0, p['pos'][2], 0, 1, 0)

def keyboardListener(key, x, y):
    global game_state
    try:
        if isinstance(key, bytes): k = key.decode('utf-8').lower()
        else: k = str(key).lower()
    except: return

    if k == 'r': restart_game(); return

    step = 5 
    if game_state == 1 and p1['lives'] > 0:
        if k == 'w': move_player_step(p1, 0, -step)
        if k == 's': move_player_step(p1, 0, step)
        if k == 'a': move_player_step(p1, -step, 0)
        if k == 'd': move_player_step(p1, step, 0)

def specialKeyListener(key, x, y):
    step = 5
    if game_state == 1 and p2['lives'] > 0:
        if key == GLUT_KEY_UP: move_player_step(p2, 0, -step)
        if key == GLUT_KEY_DOWN: move_player_step(p2, 0, step)
        if key == GLUT_KEY_LEFT: move_player_step(p2, -step, 0)
        if key == GLUT_KEY_RIGHT: move_player_step(p2, step, 0)

def mouseListener(button, state, x, y): pass

def idle():
    global game_timer, game_state, global_rotation, start_timer, last_time
    curr = glutGet(GLUT_ELAPSED_TIME); dt = (curr - last_time) / 1000.0; last_time = curr
    global_rotation += 1
    
    if game_state == 0:
        start_timer -= dt
        if start_timer <= 0: game_state = 1
    elif game_state == 1:
        game_timer -= dt
        for p in [p1, p2]:
            if p['lives'] <= 0: continue
            if p['dmg_cd'] > 0: p['dmg_cd'] -= dt
            for e in enemies:
                e['pos'][0] += e['dir'][0] * 80 * dt; e['pos'][2] += e['dir'][2] * 80 * dt
                ec, er = int(e['pos'][0]/TILE_SIZE), int(e['pos'][2]/TILE_SIZE)
                if maze_map[er][ec] == 1 or math.hypot(e['pos'][0]-e['origin'][0], e['pos'][2]-e['origin'][1]) > 80:
                    e['dir'][0] *= -1; e['dir'][2] *= -1
                if math.hypot(p['pos'][0]-e['pos'][0], p['pos'][2]-e['pos'][2]) < 15 and p['dmg_cd'] <= 0:
                     p['lives'] -= 1; p['dmg_cd'] = 2.0
            for t in treasures[:]:
                if math.hypot(p['pos'][0]-t[0], p['pos'][2]-t[2]) < 15: p['score'] += 50; treasures.remove(t)
            for t in traps:
                if math.hypot(p['pos'][0]-t[0], p['pos'][2]-t[2]) < 12 and p['dmg_cd'] <= 0:
                    p['lives'] -= 1; p['dmg_cd'] = 2.0
            if math.hypot(p['pos'][0]-exit_point[0], p['pos'][2]-exit_point[2]) < 20:
                p['winner'] = True; p['score'] += int(game_timer*10); game_state = 2
        if game_timer <= 0 or (p1['lives'] == 0 and p2['lives'] == 0): game_state = 2
    glutPostRedisplay()

def showScreen():
    global current_view_player
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    
    glViewport(0, 0, int(WINDOW_WIDTH/2), WINDOW_HEIGHT); current_view_player = p1; setupCamera(); draw_shapes()
    glViewport(int(WINDOW_WIDTH/2), 0, int(WINDOW_WIDTH/2), WINDOW_HEIGHT); current_view_player = p2; setupCamera(); draw_shapes()
    
    glViewport(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)
    
    # BORDER
    glDisable(GL_DEPTH_TEST)
    glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity(); gluOrtho2D(0, WINDOW_WIDTH, 0, WINDOW_HEIGHT)
    glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()
    glLineWidth(4); glColor3f(1, 1, 1)
    glBegin(GL_LINES); glVertex2f(WINDOW_WIDTH/2, 0); glVertex2f(WINDOW_WIDTH/2, WINDOW_HEIGHT); glEnd()
    glLineWidth(1)
    glPopMatrix(); glMatrixMode(GL_PROJECTION); glPopMatrix(); glMatrixMode(GL_MODELVIEW)
    glEnable(GL_DEPTH_TEST)
    
    draw_text(20, WINDOW_HEIGHT-30, f"P1 Score: {p1['score']} Lives: {p1['lives']}")
    draw_minimap(p1, 20, 20, 140)
    draw_text(int(WINDOW_WIDTH/2)+20, WINDOW_HEIGHT-30, f"P2 Score: {p2['score']} Lives: {p2['lives']}")
    draw_minimap(p2, WINDOW_WIDTH-160, 20, 140)
    draw_text(int(WINDOW_WIDTH/2)-40, WINDOW_HEIGHT-40, f"Time: {int(game_timer)}")
    
    # COUNTDOWN USING STANDARD BITMAP FONT
    if game_state == 0:
        val = int(start_timer)
        if val > 3: msg = "3"
        elif val > 2: msg = "2"
        elif val > 1: msg = "1"
        else: msg = "START!"
        # Drawing centered using standard draw_text (Times Roman 24)
        draw_text(int(WINDOW_WIDTH/2) - 20, int(WINDOW_HEIGHT/2), msg, GLUT_BITMAP_TIMES_ROMAN_24)

    if game_state == 2:
        draw_text(int(WINDOW_WIDTH/2)-50, int(WINDOW_HEIGHT/2), "GAME OVER")
        if p1['winner']: draw_text(int(WINDOW_WIDTH/2)-60, int(WINDOW_HEIGHT/2)-30, "PLAYER 1 WINS!")
        elif p2['winner']: draw_text(int(WINDOW_WIDTH/2)-60, int(WINDOW_HEIGHT/2)-30, "PLAYER 2 WINS!")
        else: draw_text(int(WINDOW_WIDTH/2)-30, int(WINDOW_HEIGHT/2)-30, "DRAW")
        draw_text(int(WINDOW_WIDTH/2)-70, int(WINDOW_HEIGHT/2)-60, "Press R to Restart")

    glutSwapBuffers()

def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(WINDOW_WIDTH, WINDOW_HEIGHT)
    glutInitWindowPosition(0, 0)
    wind = glutCreateWindow(b"Final Strict Maze")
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