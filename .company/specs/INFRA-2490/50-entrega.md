Rol: developer · Fecha: 2027-01-02T11:42Z · Sesión: bb2ee5fc-2f9e-4040-b700-b60e85a9e1bd · Estado: LISTO

# INFRA-2490 — entrega

## Hecho

- `manifests/rules.yaml`: retirada la VMRule `qwen38-flash-next-runtime-health` (ns `monitoring`) con su único grupo `qwen38-flash-next.runtime-health` (4 recording rules `qwen38:*` y las alertas `Qwen38SpeculationWedged`, `Qwen38ZombieRequests`). No se toca ninguna otra VMRule ni regla.
- Confirmado en vivo antes del cambio:
  - DGX-2548 «Fuera llm-qwen y qwen38» está en estado QA.
  - `kubectl -n llm get deploy qwen38-flash-next qwen38-flash-next-head` → NotFound (no hay pods qwen38 en `llm`).
  - La VMRule `qwen38-flash-next-runtime-health` seguía viva en `monitoring` (generation 4), por lo que su grupo sin series disparaba `RecordingRulesNoData`.

## PR

- https://github.com/pocharlies-org/k8s-observability-pocharlies/pull/369 (rama `INFRA-2490-developer` → `main`, commit 8a75523)
- Cambio: 1 fichero, 153 líneas eliminadas.

## Comprobaciones (local, rama)

```
$ python3 -m unittest discover -s tests
Ran 293 tests in 35.899s
OK (skipped=10)

$ kustomize build .
OK (sin errores)

$ python3 -c "yaml.safe_load_all('manifests/rules.yaml')"
26 VMRule; ninguna qwen38
```

## Checklist del 00-spec

- [x] Confirmado qwen38-flash-next retirado (DGX-2548 en QA; sin Deployment vivo en `llm`) y VMRule `qwen38-flash-next-runtime-health` retirada por GitOps en `manifests/rules.yaml` — evidencia en «Hecho» y PR #369.
- [ ] Evidencia en vivo tras merge y sync de ArgoCD `k8s-observability`: `kubectl -n monitoring get vmrule qwen38-flash-next-runtime-health` → NotFound; `ALERTS{alertname="RecordingRulesNoData"}` sin series para `qwen38-flash-next.runtime-health`; `monitoring-degraded` sin disparo por estas reglas (Keep MON-25017 deja de sostenerse) — **pendiente de la verificación post-merge** (release/qa).
- [ ] No tocar otras reglas de monitoring ni alertas de otros grupos — hecho (solo se elimina el documento VMRule qwen38); anotar el ticket en SC-7789 — comentario añadido por el developer.

## Pendiente tras el sync

- Regenerar `docs/alert-routing-matrix.md` con `scripts/alert_routing.py matrix` cuando ArgoCD haya sincronizado (el script toma la unión de VMRules del clúster y de `manifests/`; hoy el clúster aún tiene la VMRule y por eso la matriz sigue listando `Qwen38SpeculationWedged` y `Qwen38ZombieRequests` en las líneas 547-548). No se edita a mano.

## Barrido de código muerto

- Sin consumidores huérfanos de las recording rules `qwen38:*` ni de las dos alertas en dashboards, tests, scripts, Keep, Alertmanager ni CI.
- Única referencia desfasada: `docs/alert-routing-matrix.md:547-548` (documento generado; ver «Pendiente tras el sync»).

## Reutilizado

- `manifests/rules.yaml` existente; sin ficheros nuevos ni cambios de kustomization (la VMRule vivía en ese mismo fichero).
- Se dejan intactas las exclusiones `qwen38-flash-next.*` de `KubernetesDeploymentUnavailable`/`LlmResidentDeploymentUnavailable` en `pocharlies-service-visibility` (otro grupo y ámbito).
