import os
os.environ["SDL_VIDEODRIVER"]="dummy"
os.environ["SDL_AUDIODRIVER"]="dummy"
import unittest
import pygame as pg
from game import World, DT, draw_world, Campaign, validate

class Tests(unittest.TestCase):
    def setUp(self):
        self.w=World(seed=42)
    def test_mutation_and_reset(self):
        baseline={k:tuple(r) for k,r in self.w.solids.items()}
        for _ in range(50):
            prev=self.w.director.selected.copy()
            self.w.die("test")
            for z in self.w.data["zones"]:
                a=z["variants"][prev[z["id"]]]["action"]
                b=z["variants"][self.w.director.selected[z["id"]]]["action"]
                self.assertNotEqual(a,b)
            self.w.reset()
            self.assertEqual(baseline,{k:tuple(r) for k,r in self.w.solids.items()})
            self.assertFalse(self.w.hazards)
            self.assertEqual(self.w.p.topleft,tuple(self.w.data["spawn"]))
        self.assertEqual(self.w.deaths,50)
    def test_every_variant_warns_and_fires(self):
        for z in self.w.data["zones"]:
            for i,v in enumerate(z["variants"]):
                self.w.reset()
                self.w.director.selected[z["id"]]=i
                self.w.trigger(z)
                s=self.w.traps[z["id"]]
                self.w.time=v["warning"]-.01
                self.w.update_traps(DT)
                self.assertFalse(s["fired"])
                self.w.time=v["warning"]+.01
                self.w.update_traps(DT)
                self.assertTrue(s["fired"])
                a=v["action"]
                if a=="open": self.assertIn(v["target_id"],self.w.hidden)
                elif a=="physics": self.assertGreater(max(self.w.invert_until,self.w.speed_until,self.w.jump_until),self.w.time)
                elif a=="move":
                    self.w.time+=.2
                    self.w.update_traps(DT)
                    self.assertNotEqual(self.w.solids[v["target_id"]],self.w.original[v["target_id"]])
                else: self.assertTrue(self.w.hazards)
    def test_physics_jump_and_death(self):
        for _ in range(15): self.w.step()
        self.assertTrue(self.w.grounded)
        y=self.w.p.y
        for _ in range(25): self.w.step(1,True)
        self.assertLess(self.w.p.y,y)
        self.w.y=650
        self.w.step()
        self.assertTrue(self.w.dead)
    def test_goal(self):
        self.w.x=3170;self.w.y=420
        self.w.step()
        self.assertTrue(self.w.won)
    def test_campaign(self):
        c=Campaign(seed=7)
        self.assertEqual(len(c.levels),5)
        self.assertEqual(len({l["title"] for l in c.levels}),5)
        self.assertFalse(c.advance())
        for i in range(5):
            self.assertEqual(c.index,i)
            validate(c.world.data)
            c.world.die("test")
            c.world.reset()
            self.assertEqual(c.world.p.topleft,tuple(c.world.data["spawn"]))
            c.world.won=True
            self.assertEqual(c.advance(),i<4)
        self.assertTrue(c.finished)
        self.assertEqual(c.total_deaths+c.world.deaths,5)
    def test_select_level(self):
        for i in range(5):
            c=Campaign(seed=7,start_level=i)
            self.assertEqual(c.index,i)
            self.assertEqual(c.world.data,c.levels[i])
            c.world.die("test")
            c.world.reset()
            self.assertEqual(c.world.p.topleft,tuple(c.levels[i]["spawn"]))
            c.world.won=True
            self.assertEqual(c.advance(),i<4)
        for invalid in (-1,5):
            with self.assertRaises(ValueError):
                Campaign(start_level=invalid)
    def test_distinct_layouts_and_jump_envelope(self):
        c=Campaign(seed=3)
        layouts=set()
        for l in c.levels:
            objs=sorted(l["objects"],key=lambda o:o["x"])
            layouts.add(tuple((o["x"],o["y"],o["w"]) for o in objs))
            for a,b in zip(objs,objs[1:]):
                gap=max(0,b["x"]-a["x"]-a["w"])
                rise=a["y"]-b["y"]
                self.assertLessEqual(rise,80)
                self.assertLessEqual(gap,100)
            for z in l["zones"]:
                for v in z["variants"]:
                    target=next(o for o in objs if o["id"]==v["target_id"])
                    self.assertGreaterEqual(v["trigger"]["x"],target["x"]-180)
                    self.assertLess(v["trigger"]["x"],target["x"])
        self.assertEqual(len(layouts),5)
    def test_all_campaign_variants(self):
        for level in Campaign(seed=1).levels:
            w=World(level,seed=1)
            for z in level["zones"]:
                for i,v in enumerate(z["variants"]):
                    with self.subTest(level=level["title"],variant=v["id"]):
                        w.reset()
                        w.director.selected[z["id"]]=i
                        w.trigger(z)
                        w.time=v["warning"]-.001
                        w.update_traps(DT)
                        self.assertFalse(w.traps[z["id"]]["fired"])
                        w.time=v["warning"]+.001
                        w.update_traps(DT)
                        self.assertTrue(w.traps[z["id"]]["fired"])
                        if v["action"]=="physics":
                            self.assertGreater(max(w.invert_until,w.speed_until,w.jump_until),w.time)
                        if v["action"]=="boulder":
                            self.assertEqual(w.hazards[0]["r"].w,82)
    def test_physical_routes_without_traps(self):
        # Baseline traversal using actual World.step, never teleporting.
        # Disable sensors only: this is not a proof of active-trap solvability.
        for level in Campaign(seed=1).levels:
            w=World(level,seed=1)
            w.trigger=lambda z: None
            objs=sorted(w.original.values(),key=lambda r:r.x)
            landing=None
            for _ in range(120*45):
                jump=False
                axis=1
                if w.grounded and w.support:
                    landing=None
                    r=w.original[w.support]
                    nxt=next((o for o in objs if o.x>=r.right),None)
                    if nxt and (nxt.x>r.right or nxt.top<r.top):
                        jump=w.p.right>=r.right-20
                        if jump: landing=nxt
                if landing is not None and w.p.centerx>=landing.centerx:
                    axis=0
                w.step(axis,jump)
                if w.won or w.dead: break
            self.assertTrue(w.won,(level["title"],w.p.topleft,w.cause))
    def test_active_spike_reaction_and_collision(self):
        # Controlled flat arena: real sensor, warning, movement and collision.
        # Same runtime as campaign; not a claim of full campaign solvability.
        import copy
        data=copy.deepcopy(self.w.data)
        data["width"]=1000
        data["spawn"]=[70,462]
        data["goal"]=[950,462,30,38]
        data["objects"]=[
            dict(id="safe",x=0,y=500,w=300,h=100),
            dict(id="danger",x=300,y=500,w=100,h=100),
            dict(id="exit",x=400,y=500,w=600,h=100)]
        z=dict(id="reaction",x=150,variants=[
            dict(id="spike",action="spikes",target_id="danger",direction=1,
                 warning=.65,trigger=dict(event="enter_area",source_id="reaction_sensor",x=150)),
            dict(id="hole",action="open",target_id="danger",direction=1,
                 warning=.65,trigger=dict(event="enter_area",source_id="reaction_sensor",x=150))])
        data["zones"]=[z]
        w=World(data,seed=5)
        for _ in range(120):
            w.step(1)
            if w.traps: break
        self.assertIn("reaction",w.traps)
        self.assertFalse(w.traps["reaction"]["fired"])
        # Retreat on warning, let danger expire, then finish with sensors on.
        for _ in range(120): w.step(-1)
        self.assertFalse(w.dead)
        self.assertTrue(w.traps["reaction"]["fired"])
        for _ in range(240): w.step()
        self.assertFalse(w.hazards)
        for _ in range(600):
            w.step(1)
            if w.won or w.dead: break
        self.assertTrue(w.won)
        # Ignoring the warning on the same route must be lethal.
        w=World(data,seed=5)
        for _ in range(240):
            w.step(1)
            if w.dead: break
        self.assertTrue(w.dead)
        self.assertEqual(w.cause,"spikes")
        self.assertEqual(w.director.selected["reaction"],1)
        w.reset()
        self.assertFalse(w.hazards)
        self.assertEqual(w.p.topleft,tuple(data["spawn"]))

    def test_render(self):
        pg.init()
        s=pg.Surface((960,600))
        font=pg.font.Font(None,24)
        draw_world(s,self.w,font,font,True)
        pg.quit()

if __name__=="__main__": unittest.main()
