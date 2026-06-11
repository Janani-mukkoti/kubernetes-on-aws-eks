# Kubernetes on AWS (EKS) — Flask App with Helm & CI/CD

A complete, interview-ready reference project that deploys a containerized
Flask application to **Amazon EKS** (managed Kubernetes). The app is built into
a hardened Docker image, stored in **Amazon ECR**, deployed with a parameterized
**Helm** chart, exposed through an **AWS Application Load Balancer** (via the AWS
Load Balancer Controller), autoscaled with an **HPA**, and shipped through a
**GitHub Actions** pipeline that authenticates to AWS using OIDC (no static
keys). Infrastructure is expressed as Terraform for VPC, EKS, the managed node
group, and ECR.

## Architecture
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

## Skills / Tech
- **Containers:** Docker (multi-stage-ready, non-root, gunicorn)
- **Orchestration:** Kubernetes (Deployment, Service, Ingress, HPA, ConfigMap)
- **Packaging:** Helm (chart with values, helpers, NOTES)
- **Cloud:** AWS EKS, ECR, VPC, IAM, Application Load Balancer
- **IaC:** Terraform (>= 1.5, AWS provider ~> 5.0)
- **CI/CD:** GitHub Actions with AWS OIDC federation
- **App:** Python / Flask

## Repository layout
```
app/                     Flask app, Dockerfile, requirements
k8s/                     Raw Kubernetes manifests
helm/flask-app/          Helm chart (templates + values)
terraform/               IaC for VPC, EKS, node group, ECR (illustrative)
.github/workflows/       CI/CD pipeline (build -> ECR -> EKS via Helm)
docs/                    Architecture + deployment guides
diagrams/                Mermaid source for the architecture diagram
screenshots/             Where to drop deployment screenshots
```

## Prerequisites
- AWS account with permissions for VPC, EKS, IAM, ECR.
- Local CLIs: `aws`, `kubectl`, `helm`, `docker`, and `terraform` (or `eksctl`).
- AWS credentials configured (`aws configure`).

## Deploy / Run
A full walkthrough lives in [`docs/deployment.md`](docs/deployment.md). The
short version:

1. **Create the cluster** (Terraform or `eksctl`):
   ```bash
   cd terraform
   cp terraform.tfvars.example terraform.tfvars
   terraform init && terraform apply
   aws eks update-kubeconfig --name flask-eks --region us-east-1
   ```
2. **Install the AWS Load Balancer Controller** and the Metrics Server (see the
   deployment guide).
3. **Build & push the image to ECR:**
   ```bash
   ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
   REPO="$ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/flask-app"
   TAG=$(git rev-parse --short HEAD)
   aws ecr get-login-password --region us-east-1 \
     | docker login --username AWS --password-stdin "$ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com"
   docker build -t "$REPO:$TAG" ./app && docker push "$REPO:$TAG"
   ```
4. **Deploy with Helm:**
   ```bash
   helm upgrade --install flask-app ./helm/flask-app \
     --namespace flask-app --create-namespace \
     --set image.repository="$REPO" --set image.tag="$TAG" --wait
   ```
5. **Get the URL & test:**
   ```bash
   ALB=$(kubectl get ingress flask-app -n flask-app \
     -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')
   curl "http://$ALB/" && curl "http://$ALB/health"
   ```

### Run the app locally (optional)
```bash
cd app
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
gunicorn --bind 0.0.0.0:8000 app:app
# visit http://localhost:8000/ and http://localhost:8000/health
```

### CI/CD
On every push to `main`, `.github/workflows/deploy.yml` builds the image, pushes
it to ECR (tag = git SHA), and runs `helm upgrade --install` against EKS. Configure:
- **Secret:** `AWS_ROLE_ARN` (role assumed via GitHub OIDC)
- **Variables:** `AWS_REGION`, `ECR_REPOSITORY`, `EKS_CLUSTER_NAME`

## Teardown / Cleanup
Destroy resources to avoid ongoing charges:
```bash
# 1. Remove the app and its ALB Ingress.
helm uninstall flask-app -n flask-app
kubectl delete namespace flask-app

# 2. Uninstall the AWS Load Balancer Controller (releases the ALB).
helm uninstall aws-load-balancer-controller -n kube-system

# 3. Tear down the cluster + networking.
cd terraform && terraform destroy        # or: eksctl delete cluster --name flask-eks

# 4. Delete the ECR repository (and its images).
aws ecr delete-repository --repository-name flask-app --force --region us-east-1
```

## Cost notes
This stack is **not** free-tier. Approximate on-demand cost in `us-east-1`:
- **EKS control plane:** ~$0.10/hour (~$73/month) per cluster.
- **Worker nodes:** 2 × `t3.medium` ≈ $0.0416/hour each (~$60/month total).
- **NAT gateway:** ~$0.045/hour + data processing (~$32/month).
- **Application Load Balancer:** ~$0.0225/hour + LCUs (~$16/month).
- **ECR:** $0.10/GB-month storage; minimal for small images.

Always run the teardown steps when you are done. Use a single NAT gateway (as
configured here) and small instance types to minimize cost while testing.

## Resume bullet
> Deployed containerized applications on Amazon EKS using Kubernetes, Helm, and Docker with automated CI/CD workflows.

## License
[MIT](LICENSE) © 2026 Janani Mukkoti
