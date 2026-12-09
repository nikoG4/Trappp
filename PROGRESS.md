# Progreso — 8 diciembre, ronda 1

- HEAD inicial 5226b0c: Actions 48052377015 verde, artefacto 16164162247 (16.8 MB), pruebas y empaquetado confirmados por pasos CI.
- Añadida campaña de cinco mapas, transición automática, victoria final, reinicio del mismo nivel y prueba de transición/respawn. Mapas todavía derivados del primero, con cambios de alturas, separaciones y paleta; no afirmar que sean cinco diseños completos ni que estén validados físicamente.
- CI empaqueta campaign.json. Pruebas nuevas pendientes de ejecución en Actions.
- Siguiente ronda: sustituir mapas derivados por recorridos realmente distintos y validar saltos (alcance vertical ~112 px y horizontal ~244 px), corregir sensores demasiado tempranos, implementar selección ponderada e identificar zona responsable. Comprobar CI antes de otro push.

## 9 diciembre — ronda 3
- HEAD 13edd394: Actions 48209708594 verde, artefacto 16240017467 confirmado no expirado.
- Cuatro mapas rediseñados con perfiles, distancias, alturas y nombres propios; se conserva el primero. Sensores por variante, avisos escalonados 850–550 ms y selección ponderada por historial, causa y proximidad. Roca acelerada.
- Añadida prueba de envolvente geométrica conservadora y sensores. No equivale a recorrido completo; CI pendiente. Siguiente: probar recorridos con física real, corregir obstáculos y añadir variedad visual/mecánica. Revisar CI antes de otro push.
