# Cats vs Dogs on Kubernetes

A small Flask + Redis voting app, deployed and operated with Kubernetes, Helm,
GitHub Actions and Prometheus/Alertmanager/Grafana.

| Folder | Contents |
|---|---|
| `app/` | Flask application and Dockerfile |
| `tests/` | pytest unit tests |
| `k8s/` | Namespace, Deployment, Service, ConfigMap, Secret (placeholder), Redis, Job, CronJob |
| `helm/` | Helm chart and the values used for the upgrade |
| `monitoring/` | kube-prometheus-stack values, alert rules, ServiceMonitor, Grafana dashboard, Mailpit |
| `.github/workflows/` | CI/CD pipeline: build, test, publish, deploy |
| `cluster/` | kind cluster definition |

## Run it

```bash
kind create cluster --config cluster/kind-config.yaml
kubectl apply -f k8s/namespace.yaml
kubectl -n cats-dogs create secret generic db-credentials \
  --from-literal=REDIS_PASSWORD="$(openssl rand -hex 16)"
kubectl apply -f k8s/configmap.yaml -f k8s/redis.yaml -f k8s/deployment.yaml -f k8s/service.yaml
kubectl apply -f k8s/job.yaml -f k8s/cronjob.yaml
```

The app is then at <http://localhost:30080>.

## Monitoring

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
kubectl create namespace monitoring
kubectl apply -f monitoring/mailpit.yaml
helm upgrade --install monitoring prometheus-community/kube-prometheus-stack \
  --version 96.2.1 -n monitoring -f monitoring/kube-prometheus-stack-values.yaml --wait
kubectl apply -f monitoring/servicemonitor.yaml -f monitoring/alert-rules.yaml
kubectl -n monitoring create configmap cats-dogs-dashboard --from-file=monitoring/grafana-dashboard.json
kubectl -n monitoring label configmap cats-dogs-dashboard grafana_dashboard=1
```

Prometheus :30090, Alertmanager :30093, Grafana :30030, Mailpit :30025 (all on localhost).

Images: <https://hub.docker.com/r/saurabhburnwal/cats-vs-dogs>
