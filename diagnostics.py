"""Local, bounded gameplay diagnostics; no network or personal identifiers."""
import json
import os
from pathlib import Path
from collections import deque
from datetime import datetime
from zipfile import ZipFile, ZIP_DEFLATED

class Diagnostics:
    def __init__(self, directory=None):
        self.directory = Path(directory) if directory is not None else Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Trappp" / "diagnostics"
        self.rows = deque(maxlen=12000)
        self.cursor = 0
        self.last_input = None
        self.last_terminal = None
        self.next_sample = 0
    def record(self, kind, **fields):
        self.rows.append(json.dumps({"event":kind, **fields}, ensure_ascii=False))
    def start(self, seed, level, world):
        self.cursor = 0
        self.last_input = self.last_terminal = None
        self.next_sample = 0
        self.record("attempt", version="0.2-dev", seed=seed, level=level+1,
                    attempt=world.deaths+1, variants=world.director.selected.copy())
    def observe(self, world, axis, jump):
        t=round(world.time, 4)
        for event in world.events[self.cursor:]:
            self.record("trap", t=t, detail=event)
        self.cursor=len(world.events)
        inputs=(axis,bool(jump))
        if inputs != self.last_input or t >= self.next_sample:
            self.record("input", t=t, axis=axis, jump=bool(jump), position=list(world.p.topleft))
            self.last_input=inputs
            self.next_sample=t+.25
        terminal="death" if world.dead else "goal" if world.won else None
        if terminal and terminal != self.last_terminal:
            self.record(terminal,t=t,cause=world.cause,position=list(world.p.topleft),
                        variants=world.director.selected.copy())
        self.last_terminal=terminal
    def export(self):
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            path=self.directory / ("Trappp-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f")+".zip")
            with ZipFile(path,"w",ZIP_DEFLATED) as archive:
                archive.writestr("gameplay.jsonl","\n".join(self.rows)+"\n")
            return "ZIP guardado: "+path.name+" (Trappp/diagnostics)"
        except OSError:
            return "No se pudo guardar el diagnóstico"
