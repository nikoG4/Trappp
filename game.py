import json
import math
import random
import sys
from diagnostics import Diagnostics
from pathlib import Path
import pygame as pg

ROOT = Path(__file__).resolve().parent
W, H = 960, 600
DT = 1 / 120
SPEED, JUMP, GRAVITY = 310, 570, 1450
BG = (18, 24, 39)
GOLD = (255, 192, 89)
RED = (243, 90, 100)
ICE = (111, 220, 221)

def load_level():
    return json.loads((ROOT / "level.json").read_text(encoding="utf-8"))

def load_campaign():
    return json.loads((ROOT / "campaign.json").read_text(encoding="utf-8"))

class Director:
    def __init__(self, data, seed=None):
        self.data = data
        self.rng = random.Random(seed)
        self.selected = {z["id"]: 0 for z in data["zones"]}
        self.history = []
    def weight(self, z, i, cause, x):
        v = z["variants"][i]
        recent = self.history[-8:]
        uses = sum(h["variants"].get(z["id"]) == i for h in recent)
        distance = abs(z["x"] - x)
        novelty = 1 / (1 + uses)
        near = 1 if distance < 350 else 0
        return novelty * (1.8 if near and v["action"] != cause else 1.0)
    def mutate(self, cause, x):
        old = self.selected.copy()
        self.history.append({"cause": cause, "x": x, "variants": old})
        for z in self.data["zones"]:
            zid = z["id"]
            previous = z["variants"][old[zid]]
            choices = [i for i, v in enumerate(z["variants"]) if v["action"] != previous["action"]]
            self.selected[zid] = self.rng.choices(choices, weights=[self.weight(z, i, cause, x) for i in choices], k=1)[0]
        return self.selected.copy()

def validate(data):
    ids = {o["id"] for o in data["objects"]}
    assert len(ids) == len(data["objects"])
    for o in data["objects"]:
        assert 0 <= o["x"] < data["width"] and o["w"] > 0 and o["h"] > 0
    catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
    for z in data["zones"]:
        assert len({v["action"] for v in z["variants"]}) >= 2
        for v in z["variants"]:
            assert v["target_id"] in ids and v["warning"] >= .45
            assert v["action"] in catalog
            assert v["trigger"]["source_id"] == z["id"] + "_sensor"

class World:
    def __init__(self, data=None, seed=None):
        self.data = data or load_level()
        validate(self.data)
        self.director = Director(self.data, seed)
        self.deaths = 0
        self.last = ""
        self.reset()
    def reset(self):
        self.solids = {o["id"]: pg.Rect(o["x"], o["y"], o["w"], o["h"]) for o in self.data["objects"]}
        self.original = {k: r.copy() for k, r in self.solids.items()}
        self.hidden = set()
        self.p = pg.Rect(*self.data["spawn"], 24, 38)
        self.x, self.y = map(float, self.p.topleft)
        self.vy = 0.
        self.grounded = False
        self.support = None
        self.facing = 1
        self.walk = 0.
        self.time = 0.
        self.invert_until = 0.
        self.speed_until = 0.
        self.jump_until = 0.
        self.traps = {}
        self.hazards = []
        self.dead = False
        self.won = False
        self.cause = ""
        self.events = []
    def die(self, cause):
        if not self.dead and not self.won:
            self.dead = True
            self.cause = cause
            self.deaths += 1
            self.last = cause
            self.director.mutate(cause, self.p.centerx)
    def trigger(self, z):
        if z["id"] in self.traps:
            return
        v = z["variants"][self.director.selected[z["id"]]]
        self.traps[z["id"]] = {"v": v, "at": self.time, "fired": False}
        self.events.append((z["id"], v["id"], "warning"))
    def fire(self, state):
        v = state["v"]
        a, target = v["action"], v["target_id"]
        r = self.original[target]
        d = v["direction"]
        state["fired"] = True
        state["start"] = self.time
        self.events.append((v["id"], target, a))
        if a == "open":
            self.hidden.add(target)
        elif a == "spikes":
            self.hazards.append({"kind":a,"r":pg.Rect(r.x+8,r.y-25,r.w-16,25),"vx":0,"vy":0,"ttl":1.4})
        elif a == "projectile":
            sx = r.right+170 if d < 0 else r.left-170
            self.hazards.append({"kind":a,"r":pg.Rect(sx,r.y-33,24,12),"vx":d*440,"vy":0,"ttl":1.7})
        elif a == "ceiling":
            self.hazards.append({"kind":a,"r":pg.Rect(r.centerx-27,r.y-220,54,54),"vx":0,"vy":460,"ttl":.9,"stop_y":r.y})
        elif a == "boulder":
            size = 82
            sx = r.left-140 if d > 0 else r.right+140
            self.hazards.append({"kind":a,"r":pg.Rect(sx,r.y-size,size,size),"vx":d*350,"vy":0,"ttl":1.7})
        elif a == "physics":
            if v.get("effect") == "speed":
                self.speed_until = self.time + 1.05
            elif v.get("effect") == "jump":
                self.jump_until = self.time + 1.05
            else:
                self.invert_until = self.time + 1.05
    def update_traps(self, dt):
        for state in self.traps.values():
            v = state["v"]
            if not state["fired"] and self.time-state["at"] >= v["warning"]:
                self.fire(state)
            if not state["fired"]:
                continue
            t = self.time - state["start"]
            target = v["target_id"]
            if v["action"] == "open" and t >= 1.35:
                self.hidden.discard(target)
            if v["action"] == "move":
                r = self.solids[target]
                before = r.x
                r.x = self.original[target].x + round(v["direction"]*70*max(0, min(t/.40, 1, (1.4-t)/.40)))
                if self.support == target:
                    self.x += r.x-before
                    self.p.x = round(self.x)
        for h in self.hazards:
            if "x" not in h:
                h["x"],h["y"] = map(float,h["r"].topleft)
            h["x"] += h["vx"]*dt
            h["y"] += h["vy"]*dt
            h["r"].topleft = round(h["x"]),round(h["y"])
            h["ttl"] -= dt
            if h["r"].colliderect(self.p):
                self.die(h["kind"])
            if "stop_y" in h and h["r"].bottom >= h["stop_y"]:
                h["ttl"] = 0
        self.hazards = [h for h in self.hazards if h["ttl"] > 0]
    def step(self, axis=0, jump=False, dt=DT):
        if self.dead or self.won:
            return
        self.time += dt
        if axis:
            self.facing = 1 if axis > 0 else -1
            self.walk += dt*12
        for z in self.data["zones"]:
            v = z["variants"][self.director.selected[z["id"]]]
            if v["trigger"]["x"] <= self.p.centerx <= self.original[v["target_id"]].right:
                self.trigger(z)
        self.update_traps(dt)
        if self.dead:
            return
        if self.time < self.invert_until:
            axis = -axis
        if jump and self.grounded:
            self.vy = -JUMP * (1.18 if self.time < self.jump_until else 1.0)
            self.grounded = False
            self.support = None
        solids = [(k,r) for k,r in self.solids.items() if k not in self.hidden]
        self.x = max(0, min(self.data["width"]-self.p.w, self.x+axis*SPEED*(.72 if self.time < self.speed_until else 1.0)*dt))
        self.p.x = round(self.x)
        for _, r in solids:
            if self.p.colliderect(r):
                if axis > 0: self.p.right = r.left
                elif axis < 0: self.p.left = r.right
                self.x = self.p.x
        self.vy += GRAVITY*dt
        self.y += self.vy*dt
        self.p.y = round(self.y)
        self.grounded = False
        self.support = None
        for k,r in solids:
            if self.p.colliderect(r):
                if self.vy >= 0:
                    self.p.bottom = r.top
                    self.grounded = True
                    self.support = k
                else: self.p.top = r.bottom
                self.y = self.p.y
                self.vy = 0
        if self.p.top > H+20:
            self.die("caida")
        for h in self.hazards:
            if self.p.colliderect(h["r"]):
                self.die(h["kind"])
        if not self.dead and self.p.colliderect(pg.Rect(*self.data["goal"])):
            self.won = True

class Campaign:
    def __init__(self, seed=None, start_level=0):
        self.levels = load_campaign()
        if not 0 <= start_level < len(self.levels):
            raise ValueError('Invalid start level')
        self.index = start_level
        self.seed = random.SystemRandom().randrange(2**32) if seed is None else seed
        self.total_deaths = 0
        self.finished = False
        self.world = World(self.levels[self.index], self.seed+self.index)
    def advance(self):
        if not self.world.won or self.finished:
            return False
        if self.index == len(self.levels)-1:
            self.finished = True
            return False
        self.total_deaths += self.world.deaths
        self.index += 1
        self.world = World(self.levels[self.index], self.seed+self.index)
        return True

def draw_world(screen, world, font, small, debug=False, campaign=None):
    cam = max(0, min(world.data["width"]-W, world.p.centerx-300))
    palette=tuple(world.data.get('palette', BG))
    screen.fill(palette)
    tint=lambda amount: tuple(max(0,min(255,c+amount)) for c in palette)
    theme=campaign.index if campaign else 0
    for i in range(7):
        bx=(i*260-int(cam*.12))%(W+260)-130
        if theme in (1,3):
            pg.draw.polygon(screen,tint(12),[(bx,75),(bx+110,75),(bx+175,510),(bx-55,510)])
        elif theme in (2,4):
            pg.draw.line(screen,tint(25),(bx,75),(bx+170,520),8)
            pg.draw.line(screen,tint(18),(bx+170,75),(bx,520),5)
        else:
            pg.draw.rect(screen,tint(12),(bx,100,110,420),border_radius=12)
    for i in range(9):
        bx = (i*230-int(cam*.23))% (W+250)-100
        pg.draw.rect(screen,tint(9),(bx,110+(i%3)*43,130,390))
        pg.draw.rect(screen,tint(20),(bx+25,160+(i%3)*43,12,90))
    for x in range(-int(cam*.55)%160,W,160):
        pg.draw.line(screen,tint(22),(x,75),(x,520),2)
    for k,r in world.solids.items():
        if k in world.hidden: continue
        q=r.move(-cam,0)
        if q.right<0 or q.left>W: continue
        pg.draw.rect(screen,tint(39),q,border_radius=4)
        pg.draw.rect(screen,tint(78),(q.x,q.y,q.w,8),border_radius=3)
        for yy in range(q.y+22,q.bottom,28):
            pg.draw.line(screen,tint(29),(q.left,yy),(q.right,yy),2)
            for xx in range(q.x+((yy//28)%2)*24,q.right,48):
                pg.draw.line(screen,tint(29),(xx,yy),(xx,min(q.bottom,yy+28)),2)
        for x in range(q.x+12,q.right-6,32):
            pg.draw.line(screen,(44,56,75),(x,q.y+12),(x,min(q.bottom,q.y+36)),2)
    for state in world.traps.values():
        v=state["v"]
        if state["fired"]: continue
        r=world.original[v["target_id"]].move(-cam,0)
        blink = GOLD if int(world.time*16)%2 else RED
        pg.draw.rect(screen,blink,r.inflate(4,4),3,border_radius=4)
        a=v["action"]
        if a=="projectile":
            pg.draw.line(screen,blink,(r.left-180,r.y-27),(r.right+180,r.y-27),2)
        elif a=="ceiling":
            pg.draw.rect(screen,blink,(r.centerx-27,r.y-220,54,54),3)
            pg.draw.line(screen,blink,(r.centerx,r.y-160),(r.centerx,r.y-12),2)
        elif a=="boulder":
            x=r.left-140 if v["direction"]>0 else r.right+140
            pg.draw.circle(screen,blink,(x+41,r.y-41),41,3)
        elif a=="physics":
            screen.blit(small.render({"speed":"! LENTITUD !","jump":"! SALTO ALTO !"}.get(v.get("effect"),"! CONTROLES !"),True,blink),(r.x,r.y-48))
        else:
            screen.blit(font.render("!",True,blink),(r.centerx-5,r.y-42))
    for h in world.hazards:
        r=h["r"].move(-cam,0)
        if h["kind"]=="spikes":
            for x in range(r.x,r.right-4,15):
                pg.draw.polygon(screen,RED,[(x,r.bottom),(x+7,r.top),(min(x+15,r.right),r.bottom)])
        elif h["kind"]=="boulder":
            pg.draw.circle(screen,(135,115,121),r.center,r.w//2)
            pg.draw.circle(screen,RED,r.center,r.w//2,3)
            pg.draw.line(screen,(82,66,78),r.center,(r.centerx+18,r.centery-20),4)
        elif h["kind"]=="projectile":
            pg.draw.ellipse(screen,GOLD,r)
            pg.draw.line(screen,RED,r.midleft,r.midright,3)
        else:
            pg.draw.rect(screen,RED,r,border_radius=6)
            pg.draw.rect(screen,(255,152,145),r.inflate(-14,-14),3,border_radius=4)
    goal=pg.Rect(*world.data["goal"]).move(-cam,0)
    pg.draw.rect(screen,ICE,goal,border_radius=8)
    pg.draw.rect(screen,(26,55,64),goal.inflate(-8,-8),border_radius=5)
    pg.draw.circle(screen,GOLD,(goal.right-11,goal.centery),3)
    p=world.p.move(-cam,0)
    x,y=p.centerx,p.top
    swing=math.sin(world.walk)*6 if world.grounded else 4
    ink=(220,236,238)
    pg.draw.ellipse(screen,(10,16,25),(p.x-5,p.bottom-3,34,8))
    pg.draw.line(screen,ink,(x,y+24),(x+int(swing),y+36),5)
    pg.draw.line(screen,ink,(x,y+24),(x-int(swing),y+36),5)
    pg.draw.rect(screen,ICE,(x-8,y+11,16,17),border_radius=5)
    pg.draw.line(screen,ink,(x,y+15),(x+world.facing*12,y+22),4)
    pg.draw.circle(screen,ink,(x,y+7),8)
    pg.draw.circle(screen,BG,(x+world.facing*4,y+6),2)
    pg.draw.rect(screen,(13,20,32),(0,0,W,68))
    screen.blit(font.render(f"TRAPPP / {campaign.index+1 if campaign else 1}/5 / {world.data.get('title', 'La confianza es la trampa')}",True,ink),(18,11))
    screen.blit(small.render(f"Intento {world.deaths+1}  |  Muertes {world.deaths}  |  A/D o flechas + ESPACIO  |  F3 debug",True,ICE),(18,40))
    pg.draw.rect(screen,(55,68,84),(W-215,20,190,8),border_radius=4)
    pg.draw.rect(screen,ICE,(W-215,20,round(190*world.p.centerx/world.data["width"]),8),border_radius=4)
    zone=next((z for z in reversed(world.data["zones"]) if world.p.centerx>=z["x"]),"")
    if zone:
        screen.blit(small.render(zone["name"],True,GOLD),(18,82))
    effect = "LENTITUD" if world.time < world.speed_until else "SALTO ALTO" if world.time < world.jump_until else "CONTROLES INVERTIDOS" if world.time < world.invert_until else ""
    if effect:
        screen.blit(small.render(effect,True,GOLD),(W-240,82))
    if debug:
        for i,z in enumerate(world.data["zones"]):
            v=z["variants"][world.director.selected[z["id"]]]
            screen.blit(small.render(z["id"]+": "+v["action"],True,ink),(18,110+i*20))
    if world.dead or world.won:
        overlay=pg.Surface((W,H),pg.SRCALPHA);overlay.fill((8,12,20,175));screen.blit(overlay,(0,0))
        msg=("CAMPAÑA COMPLETADA" if campaign and campaign.index==len(campaign.levels)-1 else "NIVEL SUPERADO") if world.won else "EL NIVEL HA CAMBIADO"
        text=font.render(msg,True,ICE if world.won else RED)
        screen.blit(text,text.get_rect(center=(W//2,H//2)))
        sub=small.render(("R para nueva partida" if not campaign or campaign.index==len(campaign.levels)-1 else "Siguiente nivel...") if world.won else "Volviendo al inicio...",True,ink)
        screen.blit(sub,sub.get_rect(center=(W//2,H//2+35)))

def main():
    pg.init()
    screen=pg.display.set_mode((W,H))
    pg.display.set_caption("Trappp - MVP")
    font=pg.font.SysFont("segoeui",22,bold=True)
    small=pg.font.SysFont("segoeui",16)
    clock=pg.time.Clock()
    campaign=Campaign()
    world=campaign.world
    acc=0.; death_timer=0.; win_timer=0.; debug=False
    diagnostics=Diagnostics()
    report_status=''
    running=True
    menu=True
    paused=False
    while running:
        elapsed=min(clock.tick(60)/1000,.1)
        for e in pg.event.get():
            if e.type==pg.QUIT: running=False
            elif e.type==pg.KEYDOWN:
                if e.key==pg.K_F8:
                    report_status=diagnostics.export()
                elif e.key==pg.K_ESCAPE:
                    if menu: running=False
                    else: menu=True; paused=False; acc=0.
                elif menu:
                    if e.key==pg.K_RETURN or pg.K_1<=e.key<=pg.K_5:
                        start=0 if e.key==pg.K_RETURN else e.key-pg.K_1
                        campaign=Campaign(start_level=start);world=campaign.world
                        diagnostics.start(campaign.seed, campaign.index, world)
                        menu=False;paused=False;acc=death_timer=win_timer=0.
                elif e.key==pg.K_p:
                    paused=not paused;acc=0.
                elif e.key==pg.K_F3: debug=not debug
                elif e.key==pg.K_r:
                    if world.won and campaign.index==len(campaign.levels)-1:
                        campaign=Campaign();world=campaign.world;win_timer=0.
                        diagnostics.start(campaign.seed, campaign.index, world)
                    elif not world.dead: world.die("reinicio")
        if menu or paused:
            screen.fill(BG)
            lines=["TRAPPP", "ENTER: campaña completa"] + [
                f"{i+1}: {level['title']}" for i,level in enumerate(campaign.levels)
            ] + ["ESC: salir"] if menu else ["PAUSA", "P: continuar", "ESC: menú principal"]
            for i,line in enumerate(lines):
                label=(font if i==0 else small).render(line,True,ICE if i==0 else GOLD)
                screen.blit(label,label.get_rect(center=(W//2,100+i*48)))
            screen.blit(small.render('F8: exportar diagnóstico',True,ICE),(18,H-48))
            screen.blit(small.render(report_status,True,GOLD),(18,H-25))
            pg.display.flip()
            continue
        keys=pg.key.get_pressed()
        axis=int(keys[pg.K_d] or keys[pg.K_RIGHT])-int(keys[pg.K_a] or keys[pg.K_LEFT])
        jump=keys[pg.K_SPACE] or keys[pg.K_w] or keys[pg.K_UP]
        acc+=elapsed
        while acc>=DT:
            world.step(axis,jump)
            diagnostics.observe(world,axis,jump)
            acc-=DT
        if world.dead:
            death_timer+=elapsed
            if death_timer>=.7:
                world.reset();death_timer=0.
                diagnostics.start(campaign.seed, campaign.index, world)
        if world.won and not campaign.finished:
            win_timer+=elapsed
            if win_timer>=1.2:
                advanced=campaign.advance();world=campaign.world;win_timer=0.
                if advanced: diagnostics.start(campaign.seed, campaign.index, world)
        draw_world(screen,world,font,small,debug,campaign)
        if report_status:
            screen.blit(small.render(report_status,True,GOLD),(18,H-25))
        pg.display.flip()
    pg.quit()

if __name__=="__main__":
    main()
