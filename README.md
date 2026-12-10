# Trappp — La confianza es la trampa

MVP de plataformas 2D con Python 3.14 y Pygame-CE. Campaña de cinco niveles con seis zonas mutantes por nivel, personaje humanoide animado y salida. No usa Godot ni recursos externos.

## Jugar
```powershell
py -3.14 -m pip install -r requirements.txt
py -3.14 game.py
```
A/D o flechas para caminar, espacio/W/arriba para saltar (mantener repite), R para reiniciar y mutar, F3 para depurar, P para pausar, Escape para volver al menú (o salir desde el menú). Enter inicia campaña; 1–5 permiten comenzar directamente en cualquier nivel.

## Arquitectura
- campaign.json: cinco mapas con geometría fija y transición automática.
- level.json: objetos con IDs, sensores y variantes por zona.
- catalog.json: siete acciones interpretables por el runtime.
- Director: conserva historial de causa y posición; al morir cambia la familia de trampa de cada zona, sin cambiar la geometría original. Selección local ponderada por historial reciente, causa y proximidad; no LLM.
- World: física a 120 Hz, colisiones, avisos de 550–850 ms, activación, respawn y meta.
- test_game.py: regresiones de mutación, reinicio, acciones, física, meta y render.
- Actions: pruebas y empaquetado Windows portable.

## Limitaciones MVP
El aviso es un mínimo temporal, no una prueba formal de que todas las combinaciones sean superables. Los cinco mapas tienen geometrías y perfiles de altura diferenciados; falta validar recorridos completos con trampas activas. Falta playtesting completo y audio. La IA queda fuera del MVP. Las variantes físicas incluyen inversión, lentitud y salto alto; la prueba de recorrido base desactiva sensores explícitamente. La geometría es fija; los objetos dinámicos pueden moverse o desaparecer durante el intento y vuelven a su posición al reiniciar.

## Diagnóstico local
F8 exporta un ZIP con gameplay.jsonl en %LOCALAPPDATA%/Trappp/diagnostics (o carpeta de usuario como respaldo). Incluye semilla, nivel, variantes, entradas de juego resumidas, posición y causas de muerte; no incluye datos personales ni usa red. El historial está limitado a 12000 eventos y se conserva en memoria hasta exportarlo.
