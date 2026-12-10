# Progreso — 8 diciembre, ronda 1

- HEAD inicial 5226b0c: Actions 48052377015 verde, artefacto 16164162247 (16.8 MB), pruebas y empaquetado confirmados por pasos CI.
- Añadida campaña de cinco mapas, transición automática, victoria final, reinicio del mismo nivel y prueba de transición/respawn. Mapas todavía derivados del primero, con cambios de alturas, separaciones y paleta; no afirmar que sean cinco diseños completos ni que estén validados físicamente.
- CI empaqueta campaign.json. Pruebas nuevas pendientes de ejecución en Actions.
- Siguiente ronda: sustituir mapas derivados por recorridos realmente distintos y validar saltos (alcance vertical ~112 px y horizontal ~244 px), corregir sensores demasiado tempranos, implementar selección ponderada e identificar zona responsable. Comprobar CI antes de otro push.

## 9 diciembre — ronda 3
- HEAD 13edd394: Actions 48209708594 verde, artefacto 16240017467 confirmado no expirado.
- Cuatro mapas rediseñados con perfiles, distancias, alturas y nombres propios; se conserva el primero. Sensores por variante, avisos escalonados 850–550 ms y selección ponderada por historial, causa y proximidad. Roca acelerada.
- Añadida prueba de envolvente geométrica conservadora y sensores. No equivale a recorrido completo; CI pendiente. Siguiente: probar recorridos con física real, corregir obstáculos y añadir variedad visual/mecánica. Revisar CI antes de otro push.

## 9 diciembre — ronda 5
- HEAD 49f05a8: Actions 48224856823 verde, artefacto 16247351706 no expirado, pruebas y empaquetado confirmados.
- Añadidos efectos de lentitud y salto alto, indicador visible, roca de 82 px y límite espacial de sensores. Pruebas de activación para todas las variantes de los cinco mapas y recorrido físico base sin sensores, sin teletransporte. Nuevas pruebas pendientes de CI; si falla el recorrido, revisar posición de salto y geometría antes de afirmar solvabilidad.
- Siguiente: corregir resultados CI, probar recorridos con trampas activas y pulir arte visual. No se integra IA.

## 9 diciembre — ronda 6
- HEAD 81f3b3d: CI 48240315204 falló exclusivamente en recorrido base de Las catacumbas (1523,625, caída); 8/9 pruebas pasaron, sin artefacto nuevo. Artefacto estable 16247351706 confirmado vigente.
- Corregido piloto de prueba para frenar en centro de plataforma objetivo en vez de mantener avance durante todo salto descendente; conserva física real, sin teletransporte ni cambios de geometría. Simulación auxiliar JS reprodujo cinco recorridos exitosos; falta confirmación pygame. Mejoras de fondos y materiales por tema.
- Siguiente: revisar CI y corregir cualquier ruta restante; probar rutas con trampas activas y verificar artefacto final.

## 9 diciembre — ronda 7
- HEAD dca711a: Actions 48249020387 verde; pruebas unittest y empaquetado confirmados, artefacto 16257013382 vigente (16840362 bytes). Los cinco recorridos base sin trampas pasan en Pygame.
- Añadida prueba física de reacción con sensor y púas activos en arena controlada: retroceder ante aviso, esperar y alcanzar meta; ignorar aviso causa muerte y mutación. No equivale a recorrido completo de campaña con trampas activas. CI de esta prueba pendiente.
- Última ronda: verificar CI, corregir si falla y entregar último artefacto verde. No introducir cambios arriesgados.

## 10 diciembre — segunda noche
- HEAD bc7e527: Actions 48257633523 verde; pasos unittest, PyInstaller y subida confirmados. Artefacto 16261297825 vigente, 16839729 bytes.
- Menú inicial, selección directa 1–5, pausa P y regreso con Escape; prueba de selección, respawn y transición. Se conserva campaña y geometría. Pruebas nuevas pendientes de CI; no ejecutadas localmente.
- Siguiente: revisar CI, diagnóstico exportable y recorridos con trampas activas; no afirmar solvabilidad completa.

## 10 diciembre — diagnóstico
- HEAD d8071db: Actions 48484379229 verde; unittest, PyInstaller y subida exitosos; artefacto 16371559179 vigente (16839894 bytes).
- Añadido diagnóstico local acotado, exportación F8 a ZIP, semilla explícita reproducible y prueba de exportación/deduplicación. Sin cambios de geometría. Prueba nueva pendiente de CI; no ejecutada localmente.
- Siguiente: comprobar CI y artefacto, corregir regresiones y validar recorridos activos. El diagnóstico no prueba solvabilidad ni captura excepciones de proceso.
