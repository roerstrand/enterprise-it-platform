# ARD-0027: Prometheus finds services through the Kubernetes API

## Status
Accepted

## Date
2026-12-23

## Context
In the cluster, Prometheus used the same fixed addresses as local development (`host.docker.internal`). Metrics from the gRPC services never arrived, and the Audit Service was missing from the list. Each service runs with two replicas, and every replica keeps its own counters.

## Decision
In Kubernetes, Prometheus discovers its targets through the Kubernetes API. Every service port named `metrics` is scraped, one target per pod, and the gateway is matched by service name and port. Prometheus runs with its own service account that can only read services, pods and endpoint slices in its namespace. `prometheus.yml` keeps fixed addresses for local development.

## Alternatives considered
- **Discovery through the Kubernetes API** — chosen; reaches every replica, and new services are found without changing Prometheus.
- **Fixed service names such as `cmdb-server:9102`** — rejected; simplest, but each scrape reaches a random replica, so counters jump between values.
- **Headless services with DNS lookup** — rejected; reaches every replica without API access, but needs an extra service and a new entry for each service.
- **Prometheus Operator** — rejected for now; common in production, but adds custom resources and an operator that a local cluster does not need.

## Consequences
- A new service is monitored when it exposes a port named `metrics`.
- `k8s/prometheus-rbac.yaml` must be applied together with the Prometheus deployment.
- The Change Service and the Notification Service do not expose metrics yet.
