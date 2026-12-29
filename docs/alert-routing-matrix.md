# Matriz de routing de alertas — estado actual y destino en Keep

Generado el 2026-12-29 por `scripts/alert_routing.py matrix` desde las VMRules del
clúster `x86-k3s` y las definidas en `manifests/` (SC-1835), simulando el
matching de Alertmanager sobre `VMAlertmanagerConfig monitoring/synapse-webhook`.

**No editar a mano.** Regenerar con el script tras cualquier cambio de rutas o reglas.

**Semántica que hace falta entender:** Alertmanager entrega al receiver propio de
una ruta sólo cuando *ninguna hija encaja*.
La última hija del árbol es un catch-all (`receiver: keep`, sin
matchers): toda alerta llega a Keep, sin allowlist ni blackhole. Que haya incidente y
aviso lo decide una regla de correlación de `keep/rules/correlation-rules.yaml`
(`scripts/verify-notification-coverage.py`), no este árbol.

## Resumen

| destino hoy | series | % |
|---|---:|---:|
| keep | 402 | 97% |
| **BLACKHOLE (se descarta)** | 12 | 3% |
| **TOTAL** | **414** | 100% |

### Taxonomía de severidad realmente emitida

| valor | series | ¿lo contempla el árbol? |
|---|---:|---|
| `warning` | 255 | sí — catch-all → `keep` |
| `critical` | 146 | sí — `severity = critical` |
| `info` | 11 | **no** — cae al receiver raíz |
| `none` | 2 | **no** — cae al receiver raíz |

Seis valores distintos, de los que el árbol sólo contempla dos. `page` y `warn` no
son typos aislados: son la convención de subsistemas enteros (Labels/Valkey,
LibrePlay, Tracking) que nunca se alineó con el resto.

## Hallazgos accionables

1. **12 series (3%) no pueden notificar a nadie.**
   Descontando los heartbeats (InfoInhibitor, Watchdog), son 11
   series ciegas; 3 de ellas están disparadas ahora mismo
   (17 instancias activas).
   `Watchdog` e `InfoInhibitor` deben seguir sin notificar, pero **sí** tienen que
   llegar a Keep: son la señal de que la ingesta sigue viva.

2. **Las 0 alertas `severity: page` no notifican.** `page` es la
   convención más urgente del repo:

3. **Las 0 alertas `severity: warn` esquivan el blackhole** y llegan a
   Synapse. Inconsistente, pero al menos visibles — y por eso hay que decidirlas una
   a una al normalizar `warn → warning`: normalizadas sin criterio pasan de visibles
   a candidatas al ruido de fondo.

## Destino en Keep

Normalización que aplica la mapping rule de Keep:

| severidad emitida | → normalizada | destino |
|---|---|---|
| `critical` | `critical` | Keep → Incidente + Aurora |
| `page` | `critical` | Keep → Incidente + Aurora |
| `warning` | `warning` | Keep → Incidente + Aurora |
| `warn` | `warning` | Keep → Incidente + Aurora |
| `info` | `info` | Keep → sólo registro (sin notificación) |
| `none` | `info` | Keep → sólo registro (sin notificación) |

`page → critical` es un cambio de comportamiento deliberado: hoy esas alertas no
despiertan a nadie pese a llamarse `page`.

## Matriz completa

`firing` = instancias activas en el momento de generar. Agrupado por subsistema.

### Alertmanager (10)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `AlertmanagerClusterCrashlooping` | `critical` | keep |  |
| `AlertmanagerClusterDown` | `critical` | keep |  |
| `AlertmanagerClusterFailedToSendAlerts` | `critical` | keep |  |
| `AlertmanagerClusterFailedToSendAlerts` | `warning` | keep |  |
| `AlertmanagerConfigInconsistent` | `critical` | keep |  |
| `AlertmanagerErrors` | `warning` | keep |  |
| `AlertmanagerFailedReload` | `critical` | keep |  |
| `AlertmanagerFailedToSendAlerts` | `warning` | keep |  |
| `AlertmanagerMembersInconsistent` | `critical` | keep |  |
| `AlertmanagerWebhookDeliveryFailed` | `warning` | keep |  |

### Argo (1)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `ArgoCDAppStuckOutOfSync` | `warning` | keep |  |

### Blackbox (1)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `BlackboxProbeDown` | `warning` | keep |  |

### Dgx (3)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `Dgx3AxisError` | `critical` | keep |  |
| `Dgx3LlmDown` | `critical` | keep | 1 |
| `Dgx3ProvisionStuck` | `critical` | keep |  |

### ImageStudio (4)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `ImageStudioErrorRateHigh` | `warning` | keep |  |
| `ImageStudioQueueStuck` | `warning` | keep |  |
| `ImageStudioStaleCurrentRecurring` | `warning` | keep |  |
| `ImageStudioWorkerDown` | `warning` | keep |  |

### Keycloak (1)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `KeycloakRoleDriftConsecutiveFailures` | `warning` | keep | 1 |

### Krea2 (3)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `Krea2TrainerErrorSpike` | `warning` | keep |  |
| `Krea2TrainerQueueStalled` | `warning` | keep |  |
| `Krea2TrainerWorkerDown` | `warning` | keep |  |

### Kube (58 — 5 ciegas)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `KubeAPIDown` | `critical` | keep |  |
| `KubeAPIErrorBudgetBurn` | `critical` | keep |  |
| `KubeAPIErrorBudgetBurn` | `warning` | keep |  |
| `KubeAPIInstanceUnreachable` | `warning` | keep |  |
| `KubeAPITerminatedRequests` | `warning` | keep |  |
| `KubeAggregatedAPIDown` | `warning` | keep |  |
| `KubeAggregatedAPIErrors` | `warning` | keep |  |
| `KubeCPUOvercommit` | `warning` | keep |  |
| `KubeCPUQuotaOvercommit` | `warning` | keep |  |
| `KubeClientCertificateExpiration` | `critical` | keep |  |
| `KubeClientCertificateExpiration` | `warning` | keep |  |
| `KubeClientErrors` | `warning` | keep |  |
| `KubeContainerWaiting` | `warning` | keep |  |
| `KubeDaemonSetMisScheduled` | `warning` | keep |  |
| `KubeDaemonSetNotScheduled` | `warning` | keep |  |
| `KubeDaemonSetRolloutStuck` | `warning` | keep |  |
| `KubeDeploymentGenerationMismatch` | `warning` | keep |  |
| `KubeDeploymentRolloutStuck` | `warning` | keep |  |
| `KubeHpaMaxedOut` | `warning` | keep |  |
| `KubeHpaReplicasMismatch` | `warning` | keep |  |
| `KubeJobNotCompleted` | `warning` | keep |  |
| `KubeMemoryOvercommit` | `warning` | keep |  |
| `KubeMemoryQuotaOvercommit` | `warning` | keep |  |
| `KubeNodeEviction` | `info` | **BLACKHOLE** |  |
| `KubeNodeNotReady` | `warning` | keep |  |
| `KubeNodePressure` | `info` | **BLACKHOLE** |  |
| `KubeNodeReadinessFlapping` | `warning` | keep |  |
| `KubeNodeUnreachable` | `warning` | keep |  |
| `KubePdbNotEnoughHealthyPods` | `warning` | keep |  |
| `KubePersistentVolumeErrors` | `critical` | keep |  |
| `KubePersistentVolumeFillingUp` | `critical` | keep |  |
| `KubePersistentVolumeFillingUp` | `warning` | keep |  |
| `KubePersistentVolumeInodesFillingUp` | `critical` | keep |  |
| `KubePersistentVolumeInodesFillingUp` | `warning` | keep |  |
| `KubePodCrashLooping` | `warning` | keep |  |
| `KubePodNotReady` | `warning` | keep |  |
| `KubeQuotaAlmostFull` | `info` | **BLACKHOLE** |  |
| `KubeQuotaExceeded` | `warning` | keep |  |
| `KubeQuotaFullyUsed` | `info` | **BLACKHOLE** |  |
| `KubeStateMetricsListErrors` | `critical` | keep |  |
| `KubeStateMetricsShardingMismatch` | `critical` | keep |  |
| `KubeStateMetricsShardsMissing` | `critical` | keep |  |
| `KubeStateMetricsWatchErrors` | `critical` | keep |  |
| `KubeStatefulSetGenerationMismatch` | `warning` | keep |  |
| `KubeStatefulSetReplicasMismatch` | `warning` | keep |  |
| `KubeStatefulSetUpdateNotRolledOut` | `warning` | keep | 1 |
| `KubeVersionMismatch` | `warning` | keep |  |
| `KubeletClientCertificateExpiration` | `critical` | keep |  |
| `KubeletClientCertificateExpiration` | `warning` | keep |  |
| `KubeletClientCertificateRenewalErrors` | `warning` | keep |  |
| `KubeletDown` | `critical` | keep |  |
| `KubeletInstanceUnreachable` | `warning` | keep |  |
| `KubeletPlegDurationHigh` | `warning` | keep |  |
| `KubeletPodStartUpLatencyHigh` | `warning` | keep |  |
| `KubeletServerCertificateExpiration` | `critical` | keep |  |
| `KubeletServerCertificateExpiration` | `warning` | keep |  |
| `KubeletServerCertificateRenewalErrors` | `warning` | keep |  |
| `KubeletTooManyPods` | `info` | **BLACKHOLE** |  |

### Kubernetes (3)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `KubernetesDaemonSetUnavailable` | `warning` | keep |  |
| `KubernetesDeploymentUnavailable` | `critical` | keep |  |
| `KubernetesStatefulSetUnavailable` | `critical` | keep |  |

### LabelGeneration (1)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `LabelGenerationStuck` | `critical` | keep |  |

### Labels (16)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `LabelsDeepMonitorIncident` | `warning` | keep |  |
| `LabelsDeepMonitorMissing` | `warning` | keep |  |
| `LabelsFuelFreshnessMissing` | `warning` | keep |  |
| `LabelsFuelSurchargeStale` | `warning` | keep |  |
| `LabelsFuelSyncFailed` | `warning` | keep |  |
| `LabelsFuelSyncMissing` | `warning` | keep |  |
| `LabelsJetStreamConsumerStalled` | `critical` | keep |  |
| `LabelsNatsMetricsMissing` | `warning` | keep |  |
| `LabelsValkeyEvictions` | `critical` | keep |  |
| `LabelsValkeyExporterDown` | `critical` | keep |  |
| `LabelsValkeyMasterCountInvalid` | `critical` | keep |  |
| `LabelsValkeyMemoryGrowth` | `warning` | keep |  |
| `LabelsValkeyMemoryHigh` | `warning` | keep |  |
| `LabelsValkeyMetricsMissing` | `critical` | keep |  |
| `LabelsValkeyRejectedConnections` | `critical` | keep |  |
| `LabelsValkeyScrapeTargetsLow` | `warning` | keep |  |

### Longhorn (7)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `LonghornNodeSchedulingDisabled` | `warning` | keep |  |
| `LonghornOrphanReplicasStale` | `warning` | keep |  |
| `LonghornOrphanWatchNotRunning` | `warning` | keep |  |
| `LonghornTooFewSchedulableNodes` | `warning` | keep |  |
| `LonghornVolumeAttachStuck` | `critical` | keep |  |
| `LonghornVolumeDegraded` | `warning` | keep |  |
| `LonghornVolumeFaulted` | `critical` | keep |  |

### MCP (4)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `MCPBackendCrashLooping` | `warning` | keep |  |
| `MCPBackendMemNearLimit` | `warning` | keep |  |
| `MCPBackendOOMKilled` | `critical` | keep |  |
| `MCPGatewayDown` | `critical` | keep |  |

### Node (35 — 3 ciegas)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `NodeBecomesReadonlyIn3Days` | `warning` | keep |  |
| `NodeBondingDegraded` | `warning` | keep |  |
| `NodeCPUHighUsage` | `info` | **BLACKHOLE** |  |
| `NodeCPUHighUsage` | `warning` | keep |  |
| `NodeClockNotSynchronising` | `warning` | keep |  |
| `NodeClockSkewDetected` | `warning` | keep |  |
| `NodeDiskFilling` | `warning` | keep |  |
| `NodeDiskIOSaturation` | `warning` | keep |  |
| `NodeDiskNearEviction` | `critical` | keep |  |
| `NodeDiskPressure` | `critical` | keep |  |
| `NodeFileDescriptorLimit` | `critical` | keep |  |
| `NodeFileDescriptorLimit` | `warning` | keep |  |
| `NodeFilesystemAlmostOutOfFiles` | `critical` | keep |  |
| `NodeFilesystemAlmostOutOfFiles` | `warning` | keep |  |
| `NodeFilesystemAlmostOutOfSpace` | `critical` | keep |  |
| `NodeFilesystemAlmostOutOfSpace` | `warning` | keep |  |
| `NodeFilesystemFilesFillingUp` | `critical` | keep |  |
| `NodeFilesystemFilesFillingUp` | `warning` | keep |  |
| `NodeFilesystemSpaceFillingUp` | `critical` | keep |  |
| `NodeFilesystemSpaceFillingUp` | `warning` | keep |  |
| `NodeHighNumberConntrackEntriesUsed` | `warning` | keep |  |
| `NodeMemoryHighUtilization` | `warning` | keep |  |
| `NodeMemoryMajorPagesFaults` | `warning` | keep |  |
| `NodeModelServerDiskPredicted` | `info` | **BLACKHOLE** |  |
| `NodeNetworkInterfaceFlapping` | `warning` | keep |  |
| `NodeNetworkReceiveErrs` | `warning` | keep |  |
| `NodeNetworkTransmitErrs` | `warning` | keep |  |
| `NodeRAIDDegraded` | `critical` | keep |  |
| `NodeRAIDDiskFailure` | `warning` | keep |  |
| `NodeRootDiskLowOrFilling` | `critical` | keep |  |
| `NodeSystemSaturation` | `warning` | keep |  |
| `NodeSystemSaturationCompute` | `info` | **BLACKHOLE** |  |
| `NodeSystemdServiceCrashlooping` | `warning` | keep |  |
| `NodeSystemdServiceFailed` | `warning` | keep |  |
| `NodeTextFileCollectorScrapeError` | `warning` | keep |  |

### Postgres (11)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `PostgresSharedBackendsWaiting` | `warning` | keep |  |
| `PostgresSharedBackupFailed` | `critical` | keep |  |
| `PostgresSharedBackupMetricMissing` | `critical` | keep |  |
| `PostgresSharedBackupStale` | `critical` | keep |  |
| `PostgresSharedConnectionsCritical` | `critical` | keep |  |
| `PostgresSharedConnectionsHigh` | `warning` | keep | 1 |
| `PostgresSharedIdleInTransaction` | `warning` | keep |  |
| `PostgresSharedInstancesNotReady` | `critical` | keep |  |
| `PostgresSharedMetricsMissing` | `warning` | keep |  |
| `PostgresSharedOldestIdleSession` | `warning` | keep |  |
| `PostgresSharedRoleConnectionsHigh` | `warning` | keep |  |

### Rabbitmq (16)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `RabbitmqClusterPartition` | `critical` | keep |  |
| `RabbitmqClusterSizeBelowExpected` | `critical` | keep |  |
| `RabbitmqContactSyncBacklogAfterWindow` | `warning` | keep |  |
| `RabbitmqDlqGrowth` | `warning` | keep |  |
| `RabbitmqExpensesBacklogAfterWindow` | `warning` | keep |  |
| `RabbitmqFunctionalQueueNoConsumer` | `warning` | keep |  |
| `RabbitmqHeadMessageStale` | `critical` | keep |  |
| `RabbitmqMemoryAlarmActive` | `critical` | keep |  |
| `RabbitmqMemoryHigh` | `critical` | keep |  |
| `RabbitmqMessagingMediaBacklogAfterWindow` | `warning` | keep |  |
| `RabbitmqMnesiaPartitionStuck` | `critical` | keep |  |
| `RabbitmqNodeScrapeBlackout` | `critical` | keep |  |
| `RabbitmqPeersMetricMissing` | `critical` | keep |  |
| `RabbitmqQueueBacklogHigh` | `warning` | keep |  |
| `RabbitmqScrapeMissing` | `critical` | keep |  |
| `RabbitmqUnackedStuck` | `critical` | keep |  |

### Request (1)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `RequestErrorsToAPI` | `warning` | keep |  |

### Scrape (1)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `ScrapePathGap` | `critical` | keep |  |

### ScrapePool (1)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `ScrapePoolHasNoTargets` | `warning` | keep |  |

### Sii (6)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `SiiInvoicingCronStale` | `critical` | keep |  |
| `SiiInvoicingFunctionalFailure` | `warning` | keep |  |
| `SiiInvoicingTelemetryMissing` | `warning` | keep |  |
| `SiiMonthlyReportCronStale` | `critical` | keep |  |
| `SiiMonthlyReportFailed` | `warning` | keep |  |
| `SiiMonthlyReportTelemetryMissing` | `warning` | keep |  |

### Synapse (42 — 1 ciegas)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `Synapse2CompanyConsumerAsleep` | `warning` | keep |  |
| `Synapse2CompanyDlqBacklog` | `warning` | keep |  |
| `SynapseAdapterOrcaDlq` | `warning` | keep |  |
| `SynapseAdapterTargetDown` | `warning` | keep |  |
| `SynapseCompanyConsumerAsleep` | `warning` | keep |  |
| `SynapseCompanyDlqBacklog` | `warning` | keep |  |
| `SynapseCoreAbsent` | `critical` | keep |  |
| `SynapseDLQBacklog` | `warning` | keep |  |
| `SynapseDispatcherNotPublishing` | `critical` | keep |  |
| `SynapseDown` | `critical` | keep |  |
| `SynapseDurableRetryBacklogOld` | `critical` | keep |  |
| `SynapseDurableRetryPending` | `warning` | keep |  |
| `SynapseGmailWatchExpired` | `critical` | keep |  |
| `SynapseGmailWatchRenewerStale` | `critical` | keep |  |
| `SynapseJanitorArchiveFailing` | `warning` | keep |  |
| `SynapseJanitorStalled` | `warning` | keep |  |
| `SynapseLegacyUnitResurrected` | `critical` | keep |  |
| `SynapseOperatorRestarts` | `critical` | keep |  |
| `SynapseOrphanIndexEntries` | `critical` | keep |  |
| `SynapseOutboxExhausted` | `warning` | keep |  |
| `SynapseOutboxOldestStale` | `warning` | keep |  |
| `SynapsePollFaultedBacklog` | `warning` | keep |  |
| `SynapseReconcileApplyFailed` | `critical` | keep |  |
| `SynapseReconcileApplyPartial` | `critical` | keep |  |
| `SynapseReconcileRevertFailed` | `critical` | keep |  |
| `SynapseRelojAtrasado` | `warning` | keep |  |
| `SynapseRelojInterrumpida` | `warning` | keep |  |
| `SynapseRelojParado` | `critical` | keep |  |
| `SynapseRelojRechazado` | `warning` | keep |  |
| `SynapseRelojSaltaActivo` | `warning` | keep |  |
| `SynapseRelojSinResultado` | `warning` | keep |  |
| `SynapseRelojTablaVieja` | `warning` | keep |  |
| `SynapseRelojVencidoExterno` | `critical` | keep |  |
| `SynapseRelojVencidoRepetido` | `warning` | keep |  |
| `SynapseScheduledWorkflowRunStalledMonthly` | `warning` | keep |  |
| `SynapseScheduledWorkflowStalled` | `warning` | keep |  |
| `SynapseScheduledWorkflowStalledDaily` | `warning` | keep |  |
| `SynapseScheduledWorkflowStalledWeekly` | `warning` | keep |  |
| `SynapseTopologyDrift` | `info` | **BLACKHOLE** | 7 |
| `SynapseUnroutableMessages` | `warning` | keep |  |
| `SynapseWorkflowFailed` | `critical` | keep |  |
| `SynapseWorkflowFailed` | `warning` | keep |  |

### Target (1)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `TargetDown` | `warning` | keep |  |

### TooMany (7)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `TooManyLogs` | `warning` | keep |  |
| `TooManyMissedIterations` | `warning` | keep |  |
| `TooManyRemoteWriteErrors` | `warning` | keep |  |
| `TooManyRestarts` | `critical` | keep |  |
| `TooManyScrapeErrors` | `warning` | keep |  |
| `TooManyTSIDMisses` | `critical` | keep |  |
| `TooManyWriteErrors` | `warning` | keep |  |

### Tracking (7)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `TrackingIngestionBacklog` | `warning` | keep |  |
| `TrackingIngestionBacklogStuck` | `warning` | keep |  |
| `TrackingIngestionBadEvents` | `warning` | keep |  |
| `TrackingIngestionNatsDown` | `critical` | keep |  |
| `TrackingIngestionResubscribeStorm` | `warning` | keep |  |
| `TrackingIngestionSilent` | `warning` | keep |  |
| `TrackingPage404Spike` | `critical` | keep |  |

### Velero (1)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `VeleroBackupStale` | `warning` | keep |  |

### otros (173 — 3 ciegas)

| alertname | sev | destino hoy | firing |
|---|---|---|---:|
| `AffiliateAppHealthLatencyHigh` | `warning` | keep |  |
| `AffiliateAppMemoryHigh` | `warning` | keep |  |
| `AffiliateAppNotReady` | `critical` | keep |  |
| `AffiliateAppOOMKilled` | `critical` | keep |  |
| `AffiliateAppPublicDown` | `critical` | keep |  |
| `AffiliateAppRestartSpike` | `critical` | keep |  |
| `AffiliateAttributionFailure` | `warning` | keep |  |
| `AffiliateNoConversions` | `warning` | keep |  |
| `AgentGatewayRouteErrorRateHigh` | `warning` | keep |  |
| `AlertingRulesError` | `warning` | keep |  |
| `AnalisisPuertaCerrada` | `warning` | keep |  |
| `AnalisisRevisorParado` | `warning` | keep | 1 |
| `AnalisisSinMetricas` | `warning` | keep |  |
| `AtlassianMcpToolDown` | `critical` | keep |  |
| `AuroraRcaCoverageAbsent` | `warning` | keep |  |
| `AuroraRcaCoverageLow` | `warning` | keep |  |
| `BackupRecoveryKitStale` | `critical` | keep |  |
| `BackupWeeklySnapshotStale` | `critical` | keep |  |
| `BgePoolLatencyAboveGate` | `critical` | keep |  |
| `BrainWindowsLlmStalled` | `warning` | keep |  |
| `BrainWindowsMassDeleteRefused` | `warning` | keep |  |
| `BuildkitAmd64CacheHigh` | `critical` | keep |  |
| `BuildkitAmd64CacheOverLimit` | `warning` | keep |  |
| `CIPoolSaturated` | `warning` | keep |  |
| `CIQueueExporterBlind` | `warning` | keep |  |
| `CIQueueJobQueuedTooLong` | `warning` | keep | 3 |
| `CIQueueLabelWithoutPool` | `warning` | keep |  |
| `CIQueueNexusMacQueueStuck` | `warning` | keep |  |
| `CIQueueSelfHostedJobQueuedTooLong` | `warning` | keep |  |
| `CIRunnerNoJobsStarted` | `warning` | keep |  |
| `CIRunnerNoProgress` | `warning` | keep | 2 |
| `CPUThrottlingHigh` | `info` | **BLACKHOLE** | 6 |
| `CertManagerCertificateMetricsMissing` | `critical` | keep |  |
| `CertificateExpiresSoon` | `warning` | keep |  |
| `CertificateNotReady` | `critical` | keep |  |
| `ClaudeCuentasRenovarFallo` | `warning` | keep |  |
| `ClaudeKeySinCuentas` | `warning` | keep |  |
| `ClaudeRcStatusMemoryHeadroomLow` | `warning` | keep |  |
| `CompaniaSupervisorSinMetricas` | `critical` | keep |  |
| `CompaniaSynapseSinPublicar` | `critical` | keep |  |
| `CompanyContainerRestart` | `warning` | keep |  |
| `ConcurrentInsertsHitTheLimit` | `warning` | keep |  |
| `ConfigurationReloadFailure` | `warning` | keep |  |
| `CorreoTokenInvalido` | `warning` | keep |  |
| `DashProductorAusente` | `warning` | keep | 23 |
| `DeepSeekTpSpinWaitSuspected` | `critical` | keep |  |
| `DiskRunsOutOfSpace` | `critical` | keep |  |
| `DiskRunsOutOfSpaceIn3Days` | `critical` | keep |  |
| `EdaniDnsPublicAnswer` | `warning` | keep |  |
| `ExternalSecretsMetricsAbsent` | `warning` | keep |  |
| `FrigateAlmacenamientoLleno` | `warning` | keep |  |
| `FrigateCaido` | `warning` | keep |  |
| `FrigateCamaraSinFps` | `warning` | keep |  |
| `FrigateDetectorLento` | `warning` | keep |  |
| `GmailTokenInvalid` | `warning` | keep |  |
| `GpuArbiterResidentRestoreStuck` | `critical` | keep |  |
| `GpuArbiterStateObservationUnavailable` | `warning` | keep |  |
| `Gx10ThermalHaltImminent` | `warning` | keep |  |
| `HighQueueDepth` | `warning` | keep |  |
| `HomeControlPlaneTCPFailing` | `warning` | keep |  |
| `IndexDBRecordsDrop` | `critical` | keep |  |
| `InfoInhibitor` | `none` | **BLACKHOLE** | 8 |
| `K8sCronJobFailed` | `warning` | keep | 6 |
| `KeepBackendAbsent` | `critical` | keep |  |
| `KeepBackendNotSpread` | `warning` | keep |  |
| `KeepIngestionDown` | `critical` | keep |  |
| `KeepIngestionSilent` | `warning` | keep |  |
| `LangfuseClickhousePvcFillingEarly` | `warning` | keep |  |
| `LitellmNotReady` | `critical` | keep |  |
| `LlmPodRestartLoop` | `critical` | keep |  |
| `LlmPoolCapabilityUnavailable` | `critical` | keep |  |
| `LlmResidentDeploymentUnavailable` | `critical` | keep |  |
| `LlmResidentScaledToZero` | `critical` | keep |  |
| `LogErrors` | `warning` | keep |  |
| `MacBuildDiskLowOrFilling` | `critical` | keep |  |
| `MacBuildDiskMetricStale` | `critical` | keep |  |
| `MacBuildLivenessProbeStale` | `warning` | keep |  |
| `MacBuildUnreachable` | `warning` | keep |  |
| `MacBuildUnreachableOrBridgeDown` | `critical` | keep |  |
| `MetadataCacheUtilizationIsTooHigh` | `warning` | keep |  |
| `MetricNameStatsCacheUtilizationIsTooHigh` | `warning` | keep |  |
| `OnePasswordQuotaBurn` | `warning` | keep |  |
| `OnePasswordSyncMetricsAbsent` | `warning` | keep |  |
| `OrcaAvisosPendientesAntiguos` | `warning` | keep | 1 |
| `OrcaHomeMensajeHumanoEnEspera` | `warning` | keep |  |
| `OrcaRespaldoParado` | `warning` | keep |  |
| `PersistentQueueForReadsIsSaturated` | `warning` | keep |  |
| `PersistentQueueForWritesIsSaturated` | `warning` | keep |  |
| `PersistentQueueIsDroppingData` | `critical` | keep |  |
| `PersistentQueueRunsOutOfSpaceIn12Hours` | `warning` | keep |  |
| `PersistentQueueRunsOutOfSpaceIn4Hours` | `critical` | keep |  |
| `PickerSignalsNeverRan` | `warning` | keep |  |
| `PickerSignalsStale` | `warning` | keep |  |
| `PlaudDoneWithoutSegments` | `warning` | keep |  |
| `PlaudMcpPVCFull` | `warning` | keep |  |
| `PlaudMetricsAbsent` | `warning` | keep |  |
| `PlaudRecordingsStuck` | `warning` | keep |  |
| `PlaudRefreshTokenStale` | `warning` | keep |  |
| `PlaudSyncStalled` | `warning` | keep |  |
| `PlaudTokenExpired` | `critical` | keep |  |
| `PlaywrightMCPBrowserLeak` | `critical` | keep |  |
| `PlaywrightMCPCPUThrottled` | `warning` | keep |  |
| `PlaywrightMCPRestarting` | `warning` | keep |  |
| `ProcessNearFDLimits` | `critical` | keep |  |
| `Qwen38SpeculationWedged` | `critical` | keep |  |
| `Qwen38ZombieRequests` | `critical` | keep |  |
| `RPCErrors` | `warning` | keep |  |
| `RagCatalogoWebhookStale` | `warning` | keep |  |
| `ReconcileErrors` | `warning` | keep |  |
| `RecordingRulesError` | `warning` | keep |  |
| `RecordingRulesNoData` | `info` | **BLACKHOLE** | 4 |
| `RejectedRemoteWriteDataBlocksAreDropped` | `warning` | keep |  |
| `RemoteWriteConnectionIsSaturated` | `warning` | keep |  |
| `RemoteWriteDroppingData` | `critical` | keep |  |
| `RemoteWriteErrors` | `warning` | keep |  |
| `RemoteWriteQueueHighUsage` | `warning` | keep |  |
| `RowsRejectedOnIngestion` | `warning` | keep |  |
| `SeriesLimitDayReached` | `critical` | keep |  |
| `SeriesLimitHourReached` | `critical` | keep |  |
| `ServiceDown` | `critical` | keep |  |
| `SharedDatastoreCoLocated` | `warning` | keep |  |
| `SharedDatastoreUnreachable` | `critical` | keep |  |
| `SharedDatastoreUnreachableFromSauvage` | `critical` | keep |  |
| `SharedValkeyAofUnhealthy` | `critical` | keep |  |
| `SharedValkeyEvictions` | `warning` | keep |  |
| `SharedValkeyExporterDown` | `critical` | keep |  |
| `SharedValkeyMasterCountInvalid` | `critical` | keep |  |
| `SharedValkeyMemoryHigh` | `warning` | keep |  |
| `SharedValkeyMetricsMissing` | `critical` | keep |  |
| `SharedValkeyRejectedConnections` | `critical` | keep |  |
| `SharedValkeyReplicaCountLow` | `critical` | keep |  |
| `SharedValkeyScrapeTargetsLow` | `warning` | keep |  |
| `ShopifyPicqerAuditFindings` | `warning` | keep |  |
| `SkirmbooksInvoicingChainStalled` | `critical` | keep |  |
| `SkirmbooksInvoicingChainTelemetryMissing` | `warning` | keep |  |
| `SkirmshopAppOOMKilled` | `critical` | keep |  |
| `SkirmshopAppRestartSpike` | `critical` | keep |  |
| `SliServiceDown` | `warning` | keep |  |
| `SparkCx7LinkDown` | `warning` | keep |  |
| `SparkGpuClockStuckLow` | `warning` | keep |  |
| `SparkGpuMemoryRetained` | `critical` | keep |  |
| `SparkUsbPdFwExportStale` | `warning` | keep |  |
| `SparkUsbPdSafeMode` | `warning` | keep |  |
| `StreamAggrDedupFlushTimeout` | `warning` | keep |  |
| `StreamAggrFlushTimeout` | `warning` | keep |  |
| `Studio3dJobsStuckWaitingGpu` | `warning` | keep |  |
| `SynchronousReplicationDegraded` | `warning` | keep |  |
| `TooHighCPUUsage` | `critical` | keep |  |
| `TooHighChurnRate` | `warning` | keep |  |
| `TooHighChurnRate24h` | `warning` | keep | 2 |
| `TooHighGoroutineSchedulingLatency` | `critical` | keep |  |
| `TooHighQueryLoad` | `warning` | keep |  |
| `TooHighSlowInsertsRate` | `warning` | keep |  |
| `UPSBatteryLow` | `critical` | keep |  |
| `UPSLowCharge` | `critical` | keep |  |
| `UPSMetricsAbsent` | `critical` | keep | 1 |
| `UPSOnBattery` | `critical` | keep |  |
| `UPSReplaceBattery` | `critical` | keep |  |
| `UpdateWatchDailyMissing` | `warning` | keep |  |
| `UpdateWatchDailyStale` | `warning` | keep |  |
| `VmagentRemoteWriteFailing` | `critical` | keep |  |
| `VminsertVmstorageConnectionIsSaturated` | `warning` | keep |  |
| `VmsingleIndexdbFillsDiskIn14Days` | `warning` | keep |  |
| `VmsingleIndexdbSustainedGrowth` | `warning` | keep |  |
| `VmsingleMemoryMargin` | `warning` | keep |  |
| `VmsingleMemoryOOMRisk` | `critical` | keep |  |
| `VmsingleSeriesChurnHigh` | `warning` | keep |  |
| `Watchdog` | `none` | keep | 1 |
| `WeightResolverDown` | `critical` | keep |  |
| `WeightResolverMetricMissing` | `critical` | keep |  |
| `WeightResolverRestartSpike` | `critical` | keep |  |
| `WhatsAppConnectionFailure` | `critical` | keep |  |
| `X86Silencioso` | `critical` | keep |  |

---

Fuera de esta matriz quedan las alertas que no son VMRules y se empujan
directo a Keep por `POST /alerts/event` (ArgoCD Notifications, familias x86
de ops-watch): se mantienen a mano en
[alert-routing-pushed-families.md](alert-routing-pushed-families.md).
