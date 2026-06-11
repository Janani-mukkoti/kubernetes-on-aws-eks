# Architecture

## Overview
This project packages a small Flask web service into a container, stores the
image in Amazon ECR, and runs it on an Amazon EKS (managed Kubernetes) cluster.
Traffic reaches the pods through an AWS Application Load Balancer provisioned by
the AWS Load Balancer Controller from a Kubernetes `Ingress`. A GitHub Actions
workflow builds, pushes, and deploys the application via Helm on every push to
`main`.

## Diagram
```mermaid
flowchart LR
    Dev[Developer] -->|git push| GH[GitHub<br/>Actions CI/CD]
    GH -->|docker build| Docker[Docker Image]
    Docker -->|push tag=git sha| ECR[(Amazon ECR)]
    GH -->|helm upgrade --install| EKS

    subgraph EKS[Amazon EKS Cluster]
        direction TB
        Helm[Helm Release] --> Deploy[Deployment<br/>2+ replicas]
        Deploy --> Pods[Flask Pods<br/>gunicorn :8000]
        HPA[HPA<br/>CPU target] -.scales.-> Deploy
        SVC[Service<br/>ClusterIP] --> Pods
        ING[Ingress<br/>AWS LB Controller] --> SVC
    end

    ECR -.image pull.-> Pods
    ALB[Application<br/>Load Balancer] --> ING
    User[End User] -->|HTTP| ALB
```

## Components
- **Flask app (`app/`)** – Two endpoints (`/`, `/health`), served by gunicorn,
  built into a hardened, non-root container image.
- **Amazon ECR** – Private registry for the application image. Images are tagged
  with the git SHA and scanned on push; a lifecycle policy prunes old images.
- **Amazon EKS** – Managed Kubernetes control plane with a managed node group of
  worker nodes running in private subnets.
- **Networking (VPC)** – A VPC with public and private subnets across two AZs,
  an internet gateway, and a NAT gateway. Subnets carry the
  `kubernetes.io/role/elb` and `internal-elb` tags so the AWS Load Balancer
  Controller can auto-discover them.
- **Kubernetes workloads** – `Deployment` (2 replicas, probes, resource
  requests/limits), `Service` (ClusterIP), `Ingress` (ALB), `HPA` (CPU target),
  and a `ConfigMap` for non-sensitive configuration.
- **Helm chart (`helm/flask-app`)** – Parameterized templates for all of the
  above, driven by `values.yaml`.
- **CI/CD (GitHub Actions)** – OIDC-based authentication to AWS (no static
  keys), ECR login, image build/push, and `helm upgrade --install`.

## Kubernetes resources
| Resource | Purpose |
| --- | --- |
| Namespace `flask-app` | Logical isolation for the workload. |
| Deployment | Runs 2+ replicas with liveness/readiness probes on `/health`. |
| Service (ClusterIP) | Stable in-cluster endpoint for the pods. |
| Ingress (ALB) | Internet-facing entry point via the AWS Load Balancer Controller. |
| HPA | Scales replicas based on CPU utilization. |
| ConfigMap | Injects `APP_*` environment variables. |

## Notes
- The `terraform/` directory is **illustrative** infrastructure-as-code; see the
  note in [`deployment.md`](./deployment.md).
- The application stores no state; scaling is purely horizontal.
