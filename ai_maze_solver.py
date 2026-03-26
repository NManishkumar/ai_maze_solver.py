

import pygame
import sys
import math
import time
import random
from collections import deque
import heapq

pygame.init()

WIN_W    = 1280
WIN_H    = 720
TOPBAR_H = 52
FPS      = 60

ROWS  = 20
COLS  = 34
CELL  = 24
GAP   = 2
GRID_W = COLS * (CELL + GAP) + GAP
GRID_H = ROWS * (CELL + GAP) + GAP
SIDE_W = WIN_W - GRID_W

M3_CELL  = 14
M3_GAP   = 1
M3_COLS  = COLS
M3_ROWS  = ROWS
M3_GW    = M3_COLS * (M3_CELL + M3_GAP) + M3_GAP
M3_GH    = M3_ROWS * (M3_CELL + M3_GAP) + M3_GAP
M3_PAD_X = (WIN_W - 3 * M3_GW - 2 * 12) // 2
M3_PAD_Y = TOPBAR_H + 40

ANIM_MED  = 16
ANIM_SLOW = 30

C = {
    "bg"         : (  5,   7,  15),
    "topbar"     : (  9,  11,  21),
    "sidebar"    : ( 11,  13,  23),
    "grid_bg"    : ( 12,  15,  27),
    "footer"     : (  7,   9,  17),
    "card"       : ( 14,  17,  31),
    "card_border": ( 26,  32,  55),
    "divider"    : ( 22,  28,  48),
    "empty"      : ( 18,  22,  40),
    "wall"       : (  8,   9,  16),
    "wall_hi"    : ( 36,  42,  64),
    "start"      : (  0, 240, 160),
    "start_dim"  : (  0,  90,  60),
    "goal"       : (255,  55,  90),
    "goal_dim"   : (110,  20,  40),
    "bfs_c"      : ( 50, 160, 255),
    "bfs_dim"    : ( 15,  55, 110),
    "bfs_path"   : (130, 210, 255),
    "dfs_c"      : (185,  75, 255),
    "dfs_dim"    : ( 60,  20,  90),
    "dfs_path"   : (220, 160, 255),
    "astar_c"    : (255, 155,  35),
    "astar_dim"  : (100,  55,   5),
    "astar_path" : (255, 220, 100),
    "path"       : (255, 205,  30),
    "path_hi"    : (255, 248, 140),
    "white"      : (220, 228, 252),
    "muted"      : ( 78,  88, 122),
    "accent"     : ( 50, 160, 255),
    "green"      : (  0, 220, 130),
}

EMPTY    = 0
WALL     = 1
START    = 2
GOAL     = 3
EXPLORED = 4
PATH     = 5


def _font(names, size, bold=False):
    for n in names:
        try:
            f = pygame.font.SysFont(n, size, bold=bold)
            if f: return f
        except Exception:
            pass
    return pygame.font.SysFont(None, size, bold=bold)

SAN = ["sfprotext", "helveticaneue", "segoeui", "ubuntu", "tahoma"]
MON = ["sfmono", "menlo", "consolas", "couriernew"]

F = {
    "huge"  : _font(SAN, 34, bold=True),
    "big"   : _font(SAN, 22, bold=True),
    "title" : _font(SAN, 17, bold=True),
    "label" : _font(SAN, 14, bold=True),
    "body"  : _font(SAN, 13),
    "small" : _font(SAN, 11),
    "tiny"  : _font(SAN, 10),
    "mono"  : _font(MON, 13, bold=True),
    "mono_s": _font(MON, 11),
    "mono_t": _font(MON, 10),
}


def rrect(surf, color, rect, r=6, bw=0, bc=None):
    pygame.draw.rect(surf, color, rect, border_radius=r)
    if bw and bc:
        pygame.draw.rect(surf, bc, rect, bw, border_radius=r)


def txt(surf, s, font, color, cx, cy, anchor="center"):
    surf2 = font.render(str(s), True, color)
    if anchor == "center":
        surf.blit(surf2, (cx - surf2.get_width()//2, cy - surf2.get_height()//2))
    elif anchor == "left":
        surf.blit(surf2, (cx, cy - surf2.get_height()//2))
    elif anchor == "right":
        surf.blit(surf2, (cx - surf2.get_width(), cy - surf2.get_height()//2))
    return surf2.get_width()


def lerp_c(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i]-a[i])*t) for i in range(3))


def pulse(t, spd=2.5):
    return (math.sin(t * spd) + 1) / 2


def neon_bar(surf, x, y, w, h, val, maxv, color):
    rrect(surf, C["card"], pygame.Rect(x, y, w, h), r=3)
    if maxv > 0 and val > 0:
        fw = max(3, int((val/maxv)*w))
        rrect(surf, color, pygame.Rect(x, y, fw, h), r=3)
        if fw >= 4:
            edge = lerp_c(color, C["white"], 0.6)
            pygame.draw.rect(surf, edge, pygame.Rect(x+fw-2, y+1, 2, h-2), border_radius=2)
    pygame.draw.rect(surf, C["card_border"], pygame.Rect(x, y, w, h), 1, border_radius=3)


def make_grid():
    return [[EMPTY]*COLS for _ in range(ROWS)]


def cell_rect(r, c, ox=0, oy=TOPBAR_H, cell=CELL, gap=GAP):
    x = ox + gap + c*(cell+gap)
    y = oy + gap + r*(cell+gap)
    return pygame.Rect(x, y, cell, cell)


def px_to_cell(mx, my, ox=0, oy=TOPBAR_H):
    gx, gy = mx-ox-GAP, my-oy-GAP
    if gx < 0 or gy < 0: return None
    c, r = gx//(CELL+GAP), gy//(CELL+GAP)
    if 0 <= r < ROWS and 0 <= c < COLS:
        if gx - c*(CELL+GAP) < CELL and gy - r*(CELL+GAP) < CELL:
            return r, c
    return None


def nbrs(grid, r, c):
    res = []
    for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
        nr, nc = r+dr, c+dc
        if 0<=nr<ROWS and 0<=nc<COLS and grid[nr][nc] != WALL:
            res.append((nr, nc))
    return res


def manhattan(a, b):
    return abs(a[0]-b[0]) + abs(a[1]-b[1])


def reconstruct(came, start, goal):
    path, cur = [], goal
    while cur:
        path.append(cur)
        cur = came[cur]
    path.reverse()
    return path


def reset_vis(grid):
    for r in range(ROWS):
        for c in range(COLS):
            if grid[r][c] in (EXPLORED, PATH):
                grid[r][c] = EMPTY


def generate_maze():
    g = [[WALL]*COLS for _ in range(ROWS)]
    vis = [[False]*COLS for _ in range(ROWS)]

    def carve(r, c):
        vis[r][c] = True; g[r][c] = EMPTY
        dirs = [(0,2),(0,-2),(2,0),(-2,0)]; random.shuffle(dirs)
        for dr, dc in dirs:
            nr, nc = r+dr, c+dc
            if 0<=nr<ROWS and 0<=nc<COLS and not vis[nr][nc]:
                g[r+dr//2][c+dc//2] = EMPTY
                carve(nr, nc)

    carve(1, 1)
    for r in range(ROWS): g[r][0] = g[r][COLS-1] = WALL
    for c in range(COLS): g[0][c] = g[ROWS-1][c] = WALL
    return g, (1,1), (ROWS-2, COLS-2)


def run_bfs(grid, start, goal):
    q = deque([start]); came = {start: None}; order = []
    while q:
        cur = q.popleft()
        if cur == goal: return order, reconstruct(came, start, goal)
        for nb in nbrs(grid, *cur):
            if nb not in came:
                came[nb] = cur; q.append(nb)
                if nb not in (start, goal): order.append(nb)
    return order, []


def run_dfs(grid, start, goal):
    stack = [start]; came = {start: None}; order = []
    while stack:
        cur = stack.pop()
        if cur == goal: return order, reconstruct(came, start, goal)
        for nb in nbrs(grid, *cur):
            if nb not in came:
                came[nb] = cur; stack.append(nb)
                if nb not in (start, goal): order.append(nb)
    return order, []


def run_astar(grid, start, goal):
    heap = []; heapq.heappush(heap, (0, 0, start))
    came = {start: None}; gscore = {start: 0}; order = []
    while heap:
        _, g, cur = heapq.heappop(heap)
        if cur == goal: return order, reconstruct(came, start, goal)
        for nb in nbrs(grid, *cur):
            tg = g + 1
            if tg < gscore.get(nb, 1e9):
                came[nb] = cur; gscore[nb] = tg
                heapq.heappush(heap, (tg + manhattan(nb, goal), tg, nb))
                if nb not in (start, goal): order.append(nb)
    return order, []


def timed_run(fn, grid, start, goal):
    t0 = time.perf_counter()
    order, path = fn([row[:] for row in grid], start, goal)
    ms = (time.perf_counter() - t0) * 1000
    return ms, len(order), len(path), path


ALGO_INFO = {
    "BFS": {
        "color" : C["bfs_c"],
        "fn"    : run_bfs,
        "title" : "Breadth-First Search",
        "desc"  : [
            "Explores nodes level by level,",
            "like ripples in water.",
            "Guarantees the SHORTEST path.",
            "Uses a queue (FIFO).",
        ],
        "tag"   : "Optimal  |  Complete",
    },
    "DFS": {
        "color" : C["dfs_c"],
        "fn"    : run_dfs,
        "title" : "Depth-First Search",
        "desc"  : [
            "Dives deep into one branch",
            "before backtracking.",
            "Does NOT guarantee shortest path.",
            "Uses a stack (LIFO).",
        ],
        "tag"   : "Not Optimal  |  Complete",
    },
    "A*": {
        "color" : C["astar_c"],
        "fn"    : run_astar,
        "title" : "A* Search",
        "desc"  : [
            "Uses heuristic (Manhattan dist)",
            "to aim directly toward goal.",
            "Optimal & usually fastest.",
            "Uses a priority queue.",
        ],
        "tag"   : "Optimal  |  Heuristic",
    },
}


def draw_algo_explanation(surf, sx, py, algo_key, side_w):
    info = ALGO_INFO[algo_key]
    col  = info["color"]
    card = pygame.Rect(sx+6, py, side_w-12, 108)
    rrect(surf, C["card"], card, r=7, bw=1, bc=col)
    pygame.draw.rect(surf, col, pygame.Rect(sx+6, py, side_w-12, 3), border_radius=7)
    txt(surf, info["title"], F["label"], col, sx+14, py+14, anchor="left")
    txt(surf, info["tag"],   F["tiny"],  C["muted"], sx+side_w-14, py+14, anchor="right")
    for i, line in enumerate(info["desc"]):
        txt(surf, line, F["small"], C["white"], sx+14, py+34+i*16, anchor="left")
    return py + 116


def draw_topbar(surf, active, t):
    pygame.draw.rect(surf, C["topbar"], (0, 0, WIN_W, TOPBAR_H))
    pygame.draw.line(surf, C["divider"], (0, TOPBAR_H-1), (WIN_W, TOPBAR_H-1), 1)
    labels = [("1","MANUAL PLAYGROUND",C["bfs_c"]),
              ("2","BENCHMARK LAB",     C["dfs_c"]),
              ("3","AI STRATEGY VISUALIZER", C["astar_c"])]
    bw = WIN_W // 3
    for i,(key,label,col) in enumerate(labels):
        x = i*bw
        is_act = (i==active)
        bg = tuple(max(0,c//5) for c in col) if is_act else C["topbar"]
        rrect(surf, bg, pygame.Rect(x+2,4,bw-4,TOPBAR_H-8), r=7,
              bw=1 if is_act else 0, bc=col)
        if is_act:
            pygame.draw.line(surf, col, (x+2,TOPBAR_H-1),(x+bw-2,TOPBAR_H-1), 2)
        kc = col if is_act else C["muted"]
        txt(surf, f"[{key}]", F["small"], kc, x+22, TOPBAR_H//2, anchor="left")
        txt(surf, label, F["label"] if is_act else F["body"],
            col if is_act else C["muted"], x+54, TOPBAR_H//2, anchor="left")
    txt(surf, "TAB / 1 / 2 / 3  to switch", F["tiny"], C["muted"],
        WIN_W-10, TOPBAR_H//2, anchor="right")


def draw_footer(surf, status, accent_col):
    pygame.draw.rect(surf, C["footer"], (0, WIN_H-32, WIN_W, 32))
    pygame.draw.line(surf, C["divider"], (0,WIN_H-32),(WIN_W,WIN_H-32), 1)
    pygame.draw.rect(surf, accent_col, (0,WIN_H-32,3,32))
    txt(surf, status, F["body"], C["white"], 16, WIN_H-16, anchor="left")


class ModeManual:
    def __init__(self, surf, clock):
        self.surf  = surf
        self.clock = clock
        self._reset()

    def _reset(self):
        self.grid       = make_grid()
        self.start      = None
        self.goal       = None
        self.algorithm  = "BFS"
        self.place_mode = None
        self.status     = "Draw walls  •  S/G = place start/goal  •  SPACE = run"
        self.stats      = {"ms": 0, "exp": 0, "plen": 0}

    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN:
            k = ev.key
            if   k == pygame.K_s:     self.place_mode = "start"; self.status = "Click → START"
            elif k == pygame.K_g:     self.place_mode = "goal";  self.status = "Click → GOAL"
            elif k == pygame.K_b:     self.algorithm = "BFS";  self.status = "BFS selected"
            elif k == pygame.K_d:     self.algorithm = "DFS";  self.status = "DFS selected"
            elif k == pygame.K_a:     self.algorithm = "A*";   self.status = "A* selected"
            elif k == pygame.K_c:     self._reset()
            elif k == pygame.K_r:     self._random_maze()
            elif k == pygame.K_t:     self._speed_test()
            elif k == pygame.K_SPACE: self._run()

        elif ev.type == pygame.MOUSEBUTTONDOWN:
            cell = px_to_cell(*ev.pos)
            if cell is None: return
            r, c = cell
            if self.place_mode == "start":
                if self.start: self.grid[self.start[0]][self.start[1]] = EMPTY
                self.start = cell; self.grid[r][c] = START
                self.place_mode = None; self.status = "Start placed"
            elif self.place_mode == "goal":
                if self.goal: self.grid[self.goal[0]][self.goal[1]] = EMPTY
                self.goal = cell; self.grid[r][c] = GOAL
                self.place_mode = None; self.status = "Goal placed"
            elif ev.button == 1:
                if self.grid[r][c] not in (START, GOAL): self.grid[r][c] = WALL
            elif ev.button == 3:
                if self.grid[r][c] == WALL: self.grid[r][c] = EMPTY

        elif ev.type == pygame.MOUSEMOTION and self.place_mode is None:
            btns = pygame.mouse.get_pressed()
            cell = px_to_cell(*ev.pos)
            if cell:
                r, c = cell
                if btns[0] and self.grid[r][c] not in (START,GOAL): self.grid[r][c] = WALL
                elif btns[2] and self.grid[r][c] == WALL:            self.grid[r][c] = EMPTY

    def _random_maze(self):
        self.grid, self.start, self.goal = generate_maze()
        self.grid[self.start[0]][self.start[1]] = START
        self.grid[self.goal[0]][self.goal[1]]   = GOAL
        self.stats = {"ms": 0, "exp": 0, "plen": 0}
        self.status = "Random maze — SPACE to run"

    def _run(self):
        if not self.start or not self.goal:
            self.status = "Place START (S) and GOAL (G) first!"; return
        reset_vis(self.grid)
        self.stats = {"ms": 0, "exp": 0, "plen": 0}
        fn = ALGO_INFO[self.algorithm]["fn"]
        ms, exp, plen, _ = timed_run(fn, self.grid, self.start, self.goal)
        order, path = fn(self.grid, self.start, self.goal)

        for cell in order:
            self.grid[cell[0]][cell[1]] = EXPLORED
            self._tick(); pygame.time.delay(ANIM_MED)

        for cell in path:
            if cell not in (self.start, self.goal):
                self.grid[cell[0]][cell[1]] = PATH
                self._tick(); pygame.time.delay(22)

        self.stats = {"ms": ms, "exp": exp, "plen": plen}
        if path:
            self.status = f"{self.algorithm} done — {exp} explored  path={plen}  {ms:.3f}ms"
        else:
            self.status = f"{self.algorithm}: no path found ({exp} nodes)"

    def _speed_test(self):
        if not self.start or not self.goal:
            self.status = "Need START and GOAL for speed test"; return
        reset_vis(self.grid)
        parts = []
        for key in ("BFS","DFS","A*"):
            ms, exp, plen, _ = timed_run(ALGO_INFO[key]["fn"], self.grid, self.start, self.goal)
            parts.append(f"{key}: {ms:.2f}ms | {exp} nodes | path={plen}")
        self.status = "  ·  ".join(parts)

    def _tick(self):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: pygame.quit(); sys.exit()
        self.draw(time.time())
        pygame.display.flip()
        self.clock.tick(120)

    def draw(self, t):
        s  = self.surf
        sx = GRID_W
        acc = ALGO_INFO[self.algorithm]["color"]

        pygame.draw.rect(s, C["grid_bg"], (0, TOPBAR_H, GRID_W, WIN_H-TOPBAR_H))

        for r in range(ROWS):
            for c in range(COLS):
                rc = cell_rect(r, c)
                st = self.grid[r][c]
                if st == WALL:
                    rrect(s, C["wall"], rc, r=3)
                    pygame.draw.line(s, C["wall_hi"], (rc.x+2,rc.y+1),(rc.x+rc.w-3,rc.y+1))
                elif st == EXPLORED:
                    dim = {"BFS":C["bfs_dim"],"DFS":C["dfs_dim"],"A*":C["astar_dim"]}[self.algorithm]
                    rrect(s, dim, rc, r=3)
                    pygame.draw.circle(s, acc, rc.center, CELL//5)
                elif st == PATH:
                    rrect(s, C["path"], rc, r=4)
                    pygame.draw.circle(s, C["path_hi"], rc.center, CELL//5)
                else:
                    rrect(s, C["empty"], rc, r=3)

        if self.start:
            rc = cell_rect(*self.start)
            rrect(s, lerp_c(C["start_dim"],C["start"],pulse(t)), rc, r=6)
            pygame.draw.circle(s, C["white"], rc.center, CELL//4)
        if self.goal:
            rc = cell_rect(*self.goal)
            rrect(s, lerp_c(C["goal_dim"],C["goal"],pulse(t+1.2)), rc, r=6)
            cx,cy=rc.center; sz=CELL//5
            pygame.draw.polygon(s,C["white"],[(cx,cy-sz),(cx+sz,cy),(cx,cy+sz),(cx-sz,cy)])

        pygame.draw.rect(s, C["sidebar"], (sx, TOPBAR_H, SIDE_W, WIN_H-TOPBAR_H))
        pygame.draw.line(s, C["divider"], (sx,TOPBAR_H),(sx,WIN_H), 1)

        py = TOPBAR_H + 14
        txt(s, "ALGORITHM", F["small"], C["muted"], sx+SIDE_W//2, py); py+=20
        for alg in ("BFS","DFS","A*"):
            col   = ALGO_INFO[alg]["color"]
            is_on = (alg == self.algorithm)
            bg    = tuple(max(0,x//4) for x in col) if is_on else C["card"]
            rrect(s, bg, pygame.Rect(sx+8, py, SIDE_W-16, 36), r=7,
                  bw=1 if is_on else 0, bc=col)
            txt(s, alg, F["label"], col if is_on else C["muted"], sx+SIDE_W//2, py+18)
            py += 42

        py += 4
        pygame.draw.line(s, C["divider"], (sx+8,py),(sx+SIDE_W-8,py),1); py+=12
        txt(s, "HOW IT WORKS", F["small"], C["muted"], sx+SIDE_W//2, py); py+=10
        py = draw_algo_explanation(s, sx, py, self.algorithm, SIDE_W)

        py += 4
        pygame.draw.line(s, C["divider"], (sx+8,py),(sx+SIDE_W-8,py),1); py+=12
        txt(s, "PERFORMANCE", F["small"], C["muted"], sx+SIDE_W//2, py); py+=14

        st = self.stats
        for lbl,val,vc in [("Explored", st["exp"] or "—", acc),
                            ("Path len", st["plen"] or "—", C["path"]),
                            ("Time",     f"{st['ms']:.3f}ms" if st["ms"] else "—", C["green"])]:
            txt(s, lbl,      F["small"],  C["muted"],  sx+12,        py, anchor="left")
            txt(s, str(val), F["mono_s"], vc,          sx+SIDE_W-12, py, anchor="right")
            py += 20

        if st["ms"]:
            neon_bar(s, sx+8, py+4, SIDE_W-16, 8, st["ms"], 50.0, acc); py += 18

        py += 4
        pygame.draw.line(s, C["divider"], (sx+8,py),(sx+SIDE_W-8,py),1); py+=12
        txt(s, "CONTROLS", F["small"], C["muted"], sx+SIDE_W//2, py); py+=16
        for k, d in [("S","place start"),("G","place goal"),("B/D/A","select algo"),
                     ("SPC","run"),("T","speed test all"),("R","random"),("C","clear")]:
            txt(s, k, F["tiny"], acc,       sx+12, py, anchor="left")
            txt(s, d, F["tiny"], C["muted"],sx+52, py, anchor="left")
            py += 15

        if self.place_mode:
            bc = C["start"] if self.place_mode == "start" else C["goal"]
            rrect(s, tuple(max(0,x//5) for x in bc),
                  pygame.Rect(sx, WIN_H-54, SIDE_W, 54), r=0, bw=1, bc=bc)
            txt(s, f"Click grid → {self.place_mode.upper()}", F["body"], bc,
                sx+SIDE_W//2, WIN_H-27)

        draw_footer(s, self.status, acc)

class ModeBenchmark:
    def __init__(self, surf, clock):
        self.surf      = surf
        self.clock     = clock
        self.results   = []
        self.anim_grid = None
        self.anim_data = None
        self.anim_step = 0
        self.anim_done = False
        self.running   = False
        self.cur_start = None
        self.cur_goal  = None
        self.status    = "Press SPACE to generate & benchmark a random maze"
        self.run_count = 0

    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_SPACE, pygame.K_g, pygame.K_t):
                self._new_run()
            elif ev.key == pygame.K_c:
                self.results = []; self.anim_grid = None
                self.status = "History cleared"

    def _new_run(self):
        grid, start, goal = generate_maze()
        self.cur_start = start; self.cur_goal = goal
        self.run_count += 1
        row = {"run": self.run_count}
        for key in ("BFS","DFS","A*"):
            ms, exp, plen, _ = timed_run(ALGO_INFO[key]["fn"], grid, start, goal)
            row[key] = {"ms": ms, "exp": exp, "plen": plen}
        self.results.append(row)
        if len(self.results) > 8: self.results.pop(0)

        bo, _  = run_bfs([r[:] for r in grid], start, goal)
        _, bp  = run_bfs([r[:] for r in grid], start, goal)
        self.anim_grid = [r[:] for r in grid]
        self.anim_grid[start[0]][start[1]] = START
        self.anim_grid[goal[0]][goal[1]]   = GOAL
        self.anim_data = (bo, bp)
        self.anim_step = 0; self.anim_done = False; self.running = True

        last = row
        self.status = (f"Run #{self.run_count}  —  "
                       f"BFS {last['BFS']['ms']:.2f}ms  "
                       f"DFS {last['DFS']['ms']:.2f}ms  "
                       f"A* {last['A*']['ms']:.2f}ms")

    def update(self):
        if not self.running or self.anim_done: return
        bo, bp = self.anim_data
        for _ in range(4):
            if self.anim_step < len(bo):
                c = bo[self.anim_step]
                if self.anim_grid[c[0]][c[1]] == EMPTY:
                    self.anim_grid[c[0]][c[1]] = EXPLORED
                self.anim_step += 1
            else:
                for p in bp:
                    if p not in (self.cur_start, self.cur_goal):
                        self.anim_grid[p[0]][p[1]] = PATH
                self.anim_done = True; self.running = False; break

    def draw(self, t):
        s  = self.surf
        sx = GRID_W
        pygame.draw.rect(s, C["grid_bg"], (0, TOPBAR_H, GRID_W, WIN_H-TOPBAR_H))

        if self.anim_grid:
            for r in range(ROWS):
                for c in range(COLS):
                    rc = cell_rect(r, c)
                    st = self.anim_grid[r][c]
                    if st == WALL:
                        rrect(s, C["wall"], rc, r=3)
                        pygame.draw.line(s,C["wall_hi"],(rc.x+2,rc.y+1),(rc.x+rc.w-3,rc.y+1))
                    elif st == EXPLORED:
                        rrect(s, C["bfs_dim"], rc, r=3)
                        pygame.draw.circle(s, C["bfs_c"], rc.center, CELL//5)
                    elif st == PATH:
                        rrect(s, C["path"], rc, r=4)
                        pygame.draw.circle(s, C["path_hi"], rc.center, CELL//5)
                    elif st == START:
                        rrect(s, lerp_c(C["start_dim"],C["start"],pulse(t)), rc, r=6)
                        pygame.draw.circle(s, C["white"], rc.center, CELL//4)
                    elif st == GOAL:
                        rrect(s, lerp_c(C["goal_dim"],C["goal"],pulse(t+1.2)), rc, r=6)
                        cx,cy=rc.center;sz=CELL//5
                        pygame.draw.polygon(s,C["white"],[(cx,cy-sz),(cx+sz,cy),(cx,cy+sz),(cx-sz,cy)])
                    else:
                        rrect(s, C["empty"], rc, r=3)
        else:
            txt(s, "Press SPACE to generate a random maze", F["label"],
                C["muted"], GRID_W//2, WIN_H//2)

        pygame.draw.rect(s, C["sidebar"], (sx, TOPBAR_H, SIDE_W, WIN_H-TOPBAR_H))
        pygame.draw.line(s, C["divider"], (sx,TOPBAR_H),(sx,WIN_H), 1)

        py = TOPBAR_H + 14
        txt(s, "BENCHMARK RESULTS", F["small"], C["muted"], sx+SIDE_W//2, py); py+=20

        if not self.results:
            txt(s, "No runs yet — press SPACE", F["small"], C["muted"], sx+SIDE_W//2, py+20)
        else:
            last = self.results[-1]
            max_ms = max(last[k]["ms"] for k in ("BFS","DFS","A*")) or 1

            for key in ("BFS","DFS","A*"):
                d   = last[key]
                col = ALGO_INFO[key]["color"]
                card = pygame.Rect(sx+6, py, SIDE_W-12, 62)
                rrect(s, tuple(max(0,x//5) for x in col), card, r=7, bw=1, bc=col)
                txt(s, key, F["label"], col, sx+18, py+12, anchor="left")
                txt(s, f"{d['ms']:.3f} ms", F["mono"], C["white"], sx+SIDE_W-14, py+12, anchor="right")
                txt(s, f"explored: {d['exp']}", F["tiny"], C["muted"], sx+18, py+30, anchor="left")
                p_str = str(d['plen']) if d['plen'] else "—"
                txt(s, f"path: {p_str}", F["tiny"], C["muted"], sx+18, py+44, anchor="left")
                neon_bar(s, sx+18+80, py+38, SIDE_W-100, 8, d["ms"], max_ms, col)
                py += 70

            best = min(("BFS","DFS","A*"), key=lambda k: last[k]["ms"])
            txt(s, f"★  {best} was fastest", F["small"],
                ALGO_INFO[best]["color"], sx+SIDE_W//2, py+10); py+=28

            pygame.draw.line(s, C["divider"], (sx+8,py),(sx+SIDE_W-8,py),1); py+=12
            txt(s, "HISTORY", F["tiny"], C["muted"], sx+SIDE_W//2, py); py+=14

            for key in ("BFS","DFS","A*"):
                col  = ALGO_INFO[key]["color"]
                hist = [r[key]["ms"] for r in self.results]
                mx2  = max(hist) or 1
                n    = len(hist)
                bw2  = (SIDE_W-16)//max(n,1) - 1
                bh   = 18
                txt(s, key, F["tiny"], col, sx+10, py+bh//2, anchor="left")
                for i, val in enumerate(hist):
                    h2 = max(2, int((val/mx2)*bh))
                    rrect(s, col, pygame.Rect(sx+38+i*(bw2+1), py+bh-h2, max(2,bw2), h2), r=1)
                py += bh + 6

        draw_footer(s, self.status, C["dfs_c"])
        txt(s, "SPACE=new  C=clear", F["tiny"], C["muted"], WIN_W-10, WIN_H-16, anchor="right")



class ModeVisualizer:


    STEP_FRAMES = 1  # steps advanced per frame (increase to speed up)

    def __init__(self, surf, clock):
        self.surf  = surf
        self.clock = clock
        self._init()

    def _init(self):
        self.grid, self.start, self.goal = generate_maze()

        self.orders   = {}
        self.paths    = {}
        self.times    = {}
        self.exp_cnt  = {}
        self.path_len = {}

        for key in ("BFS","DFS","A*"):
            fn = ALGO_INFO[key]["fn"]
            ms, exp, plen, path = timed_run(fn, self.grid, self.start, self.goal)
            order, _ = fn([r[:] for r in self.grid], self.start, self.goal)
            self.orders[key]   = order
            self.paths[key]    = path
            self.times[key]    = ms
            self.exp_cnt[key]  = exp
            self.path_len[key] = plen

        # One animated grid per algorithm
        self.anim_grids = {}
        for key in ("BFS","DFS","A*"):
            g = [r[:] for r in self.grid]
            g[self.start[0]][self.start[1]] = START
            g[self.goal[0]][self.goal[1]]   = GOAL
            self.anim_grids[key] = g

        self.step      = 0
        self.done      = False
        self.show_path = {k: False for k in ("BFS","DFS","A*")}
        self.paused    = False
        self.status    = "BFS · DFS · A* racing on the same maze — R=new maze  P=pause"

    def _max_steps(self):
        return max(len(self.orders[k]) for k in ("BFS","DFS","A*"))

    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_r, pygame.K_SPACE): self._init()
            elif ev.key == pygame.K_p:
                self.paused = not self.paused
                self.status = "PAUSED — P to resume" if self.paused else "Resumed"

    def update(self):
        if self.paused or self.done: return
        max_steps = self._max_steps()
        for _ in range(self.STEP_FRAMES):
            if self.step < max_steps:
                for key in ("BFS","DFS","A*"):
                    if self.step < len(self.orders[key]):
                        r, c = self.orders[key][self.step]
                        g = self.anim_grids[key]
                        if g[r][c] == EMPTY:
                            g[r][c] = EXPLORED
                self.step += 1
            else:
                for key in ("BFS","DFS","A*"):
                    if not self.show_path[key]:
                        self.show_path[key] = True
                        g = self.anim_grids[key]
                        for r, c in self.paths[key]:
                            if (r,c) not in (self.start, self.goal):
                                g[r][c] = PATH
                self.done = True
                self.status = ("All done!  BFS={:.3f}ms  DFS={:.3f}ms  A*={:.3f}ms"
                               "  —  R=new maze").format(
                    self.times["BFS"], self.times["DFS"], self.times["A*"])
                break

    def _grid_origin(self, idx):
        ox = M3_PAD_X + idx * (M3_GW + 12)
        oy = M3_PAD_Y
        return ox, oy

    def _draw_subgrid(self, surf, key, idx, t):
        col    = ALGO_INFO[key]["color"]
        dimcol = {"BFS":C["bfs_dim"],"DFS":C["dfs_dim"],"A*":C["astar_dim"]}[key]
        pathcol= {"BFS":C["bfs_path"],"DFS":C["dfs_path"],"A*":C["astar_path"]}[key]
        ox, oy = self._grid_origin(idx)
        g = self.anim_grids[key]

    
        border = pygame.Rect(ox-3, oy-3, M3_GW+6, M3_GH+6)
        rrect(surf, tuple(max(0,x//6) for x in col), border, r=6, bw=2, bc=col)

        for r in range(M3_ROWS):
            for c in range(M3_COLS):
                rc = cell_rect(r, c, ox=ox, oy=oy, cell=M3_CELL, gap=M3_GAP)
                st = g[r][c]
                if st == WALL:
                    rrect(surf, C["wall"], rc, r=2)
                    pygame.draw.line(surf,C["wall_hi"],(rc.x+1,rc.y+1),(rc.x+rc.w-2,rc.y+1))
                elif st == EXPLORED:
                    rrect(surf, dimcol, rc, r=2)
                    pygame.draw.circle(surf, col, rc.center, M3_CELL//4)
                elif st == PATH:
                    rrect(surf, pathcol, rc, r=2)
                    pygame.draw.circle(surf, C["white"], rc.center, M3_CELL//5)
                elif st == START:
                    rrect(surf, lerp_c(C["start_dim"],C["start"],pulse(t)), rc, r=3)
                    pygame.draw.circle(surf, C["white"], rc.center, M3_CELL//3)
                elif st == GOAL:
                    rrect(surf, lerp_c(C["goal_dim"],C["goal"],pulse(t+1.2)), rc, r=3)
                    cx,cy=rc.center; sz=M3_CELL//4
                    pygame.draw.polygon(surf,C["white"],[(cx,cy-sz),(cx+sz,cy),(cx,cy+sz),(cx-sz,cy)])
                else:
                    rrect(surf, C["empty"], rc, r=2)

        
        txt(surf, key, F["title"], col, ox + M3_GW//2, oy - 22)
       
        desc = {"BFS":"Level-by-level","DFS":"Depth-first dive","A*":"Heuristic aim"}[key]
        txt(surf, desc, F["tiny"], C["muted"], ox + M3_GW//2, oy - 8)

    
        explored_now = sum(
            1 for rr in range(M3_ROWS) for cc in range(M3_COLS)
            if g[rr][cc] in (EXPLORED, PATH)
        )
        txt(surf, f"{explored_now} nodes", F["tiny"], C["muted"],
            ox + M3_GW//2, oy + M3_GH + 13)

    def draw(self, t):
        s = self.surf
        pygame.draw.rect(s, C["bg"], (0, TOPBAR_H, WIN_W, WIN_H-TOPBAR_H))

      
        txt(s, "AI STRATEGY VISUALIZER  —  Same maze · Three algorithms · Live comparison",
            F["body"], C["muted"], WIN_W//2, TOPBAR_H+18)

       
        for idx, key in enumerate(("BFS","DFS","A*")):
            self._draw_subgrid(s, key, idx, t)

       
        panel_y = M3_PAD_Y + M3_GH + 32
        panel_h = WIN_H - 32 - panel_y
        panel   = pygame.Rect(8, panel_y, WIN_W-16, panel_h)
        rrect(s, C["sidebar"], panel, r=8, bw=1, bc=C["card_border"])

        col_x = [panel.x+14, panel.x+100, panel.x+230, panel.x+360, panel.x+470, panel.x+560]
        hdr_y = panel_y + 11
        for lbl, cx in zip(["ALGO","TIME (ms)","NODES EXPLORED","PATH LENGTH","EFFICIENCY","SPEED BAR"], col_x):
            txt(s, lbl, F["tiny"], C["muted"], cx, hdr_y, anchor="left")
        pygame.draw.line(s, C["divider"],
                         (panel.x+8, hdr_y+9), (panel.x+panel.w-8, hdr_y+9), 1)

        row_y   = hdr_y + 18
        max_ms  = max(self.times.values()) or 1
        min_ms  = min(v for v in self.times.values() if v > 0) or 0.001

        for key in ("BFS","DFS","A*"):
            col   = ALGO_INFO[key]["color"]
            ms    = self.times[key]
            exp   = self.exp_cnt[key]
            plen  = self.path_len[key]
            is_fast = (ms == min_ms)

            
            chip = pygame.Rect(col_x[0], row_y-8, 40, 20)
            rrect(s, tuple(max(0,x//4) for x in col), chip, r=4, bw=1, bc=col)
            txt(s, key, F["mono_s"], col, col_x[0]+20, row_y+2)

           
            t_col = C["green"] if is_fast else C["white"]
            t_str = f"{ms:.4f}" if ms < 1.0 else f"{ms:.3f}"
            label = f"★ {t_str}" if is_fast else t_str
            txt(s, label, F["mono_s"], t_col, col_x[1], row_y+2, anchor="left")

          
            txt(s, str(exp), F["mono_s"], C["white"], col_x[2], row_y+2, anchor="left")

           
            txt(s, str(plen) if plen else "—", F["mono_s"], C["white"],
                col_x[3], row_y+2, anchor="left")

            
            eff = f"{plen/max(exp,1)*100:.1f}%" if plen else "—"
            txt(s, eff, F["mono_s"], col, col_x[4], row_y+2, anchor="left")

           
            bar_w = panel.w - (col_x[5] - panel.x) - 18
            neon_bar(s, col_x[5], row_y-5, bar_w, 14, ms, max_ms, col)

            row_y += 24

      
        leg_y = panel_y + panel_h - 36
        pygame.draw.line(s, C["divider"],
                         (panel.x+8, leg_y-6), (panel.x+panel.w-8, leg_y-6), 1)

        txt(s, "LEGEND:", F["tiny"], C["muted"], panel.x+12, leg_y, anchor="left")
        lx = panel.x + 72
        legend_items = [
            (C["bfs_c"],  "BFS explored"),
            (C["dfs_c"],  "DFS explored"),
            (C["astar_c"],"A* explored"),
            (C["white"],  "Path"),
            (C["start"],  "Start"),
            (C["goal"],   "Goal"),
        ]
        for col, label in legend_items:
            pygame.draw.rect(s, col, pygame.Rect(lx, leg_y-4, 10, 10), border_radius=2)
            txt(s, label, F["tiny"], C["muted"], lx+13, leg_y, anchor="left")
            lx += len(label)*6 + 26

        
        desc_y = leg_y + 14
        ex_w   = (WIN_W - 32) // 3
        for i, key in enumerate(("BFS","DFS","A*")):
            info = ALGO_INFO[key]
            ex   = panel.x + i*ex_w
            txt(s, info["title"], F["small"], info["color"], ex+6, desc_y, anchor="left")
            txt(s, info["desc"][0]+" "+info["desc"][1], F["tiny"], C["muted"],
                ex+6, desc_y+13, anchor="left")

        
        if not self.done:
            prog = self.step / max(self._max_steps(), 1)
            neon_bar(s, panel.x+8, panel_y+panel_h-8,
                     panel.w-16, 4, prog, 1.0, C["accent"])

        draw_footer(s, self.status, C["astar_c"])
        txt(s, "SPACE / R = new maze    P = pause/resume", F["tiny"], C["muted"],
            WIN_W-10, WIN_H-16, anchor="right")



def main():
    surf  = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption("AI Maze Solver — Academic Edition v3.0")
    clock = pygame.time.Clock()

    modes  = [ModeManual(surf, clock), ModeBenchmark(surf, clock), ModeVisualizer(surf, clock)]
    active = 0
    t0     = time.time()

    while True:
        t = time.time() - t0

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN:
                if   ev.key == pygame.K_TAB: active = (active+1) % 3
                elif ev.key == pygame.K_1:   active = 0
                elif ev.key == pygame.K_2:   active = 1
                elif ev.key == pygame.K_3:   active = 2
                else: modes[active].handle_event(ev)
            else:
                modes[active].handle_event(ev)

        if active == 1: modes[1].update()
        if active == 2: modes[2].update()

        surf.fill(C["bg"])
        modes[active].draw(t)
        draw_topbar(surf, active, t)

        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()
