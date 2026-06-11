# Deployment Guide

This guide walks through provisioning an EKS cluster, installing the AWS Load
Balancer Controller, and deploying the Flask app with Helm.

> **Important:** The `terraform/` directory is **illustrative**. It shows how the
> VPC, EKS cluster, managed node group, and ECR repository can be expressed as
> code, but it is intentionally simplified and has **not** been applied. Review,
> adapt, and validate it against your account/security requirements before
> running `terraform apply`. You can alternatively use `eksctl` (commands below)
> to stand up a cluster quickly.

## Prerequisites
- AWS account and credentials configured locally (`aws configure`).
- CLIs installed: `aws`, `kubectl`, `helm`, `docker`, and either `terraform` or
  `eksctl`.
- Sufficient IAM permissions to create VPC, EKS, IAM, and ECR resources.

## 1. Create the EKS cluster

### Option A — Terraform (illustrative)
```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # edit as needed
terraform init
terraform plan
terraform apply        # creates VPC, EKS, node group, ECR
```
Then capture outputs:
```bash
terraform output
aws eks update-kubeconfig --name "$(terraform output -raw cluster_name)" --region us-east-1
```

### Option B — eksctl (fastest path)
```bash
eksctl create cluster \
  --name flask-eks \
  --region us-east-1 \
  --version 1.30 \
  --nodegroup-name flask-eks-ng \
  --node-type t3.medium \
  --nodes 2 --nodes-min 2 --nodes-max 4 \
  --managed
```

## 2. Create the ECR repository (if not using Terraform)
```bash
aws ecr create-repository --repository-name flask-app --region us-east-1
```

## 3. Install the AWS Load Balancer Controller
The `Ingress` manifest/chart relies on the AWS Load Balancer Controller to
provision an ALB. Install it once per cluster.

```bash
# Associate an IAM OIDC provider with the cluster (eksctl example).
eksctl utils associate-iam-oidc-provider --cluster flask-eks --approve

# Download and create the IAM policy the controller needs.
curl -fsSL -o iam-policy.json \
  https://raw.githubusercontent.com/kubernetes-sigs/aws-load-balancer-controller/main/docs/install/iam_policy.json
aws iam create-policy \
  --policy-name AWSLoadBalancerControllerIAMPolicy \
  --policy-document file://iam-policy.json

# Create a service account bound to that policy.
eksctl create iamserviceaccount \
  --cluster flask-eks \
  --namespace kube-system \
  --name aws-load-balancer-controller \
  --attach-policy-arn arn:aws:iam::<ACCOUNT_ID>:policy/AWSLoadBalancerControllerIAMPolicy \
  --approve

# Install the controller via Helm.
helm repo add eks https://aws.github.io/eks-charts
helm repo update
helm install aws-load-balancer-controller eks/aws-load-balancer-controller \
  -n kube-system \
  --set clusterName=flask-eks \
  --set serviceAccount.create=false \
  --set serviceAccount.name=aws-load-balancer-controller
```

> Install the Kubernetes **Metrics Server** as well so the HPA can read CPU
> metrics:
> `kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml`

## 4. Build and push the image
```bash
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
REGION=us-east-1
REPO="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/flask-app"
TAG=$(git rev-parse --short HEAD)

aws ecr get-login-password --region $REGION \
  | docker login --username AWS --password-stdin "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com"

docker build -t "$REPO:$TAG" ./app
docker push "$REPO:$TAG"
```

## 5. Deploy with Helm
```bash
helm upgrade --install flask-app ./helm/flask-app \
  --namespace flask-app --create-namespace \
  --set image.repository="$REPO" \
  --set image.tag="$TAG" \
  --wait
```

## 6. Verify
```bash
kubectl get pods -n flask-app
kubectl get svc,ingress,hpa -n flask-app

# Grab the ALB address (allow a minute for provisioning):
ALB=$(kubectl get ingress flask-app -n flask-app \
  -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')
curl "http://$ALB/"
curl "http://$ALB/health"
```

## Alternative: raw manifests
Instead of Helm you can apply the raw manifests in `k8s/` (edit the image in
`k8s/deployment.yaml` first):
```bash
kubectl apply -f k8s/
```

## CI/CD via GitHub Actions
`.github/workflows/deploy.yml` runs on every push to `main`. Configure the
following in the repository settings:

Secrets:
- `AWS_ROLE_ARN` – IAM role ARN that GitHub OIDC assumes (trust policy must
  allow `token.actions.githubusercontent.com`).

Variables:
- `AWS_REGION` – e.g. `us-east-1`.
- `ECR_REPOSITORY` – e.g. `flask-app`.
- `EKS_CLUSTER_NAME` – e.g. `flask-eks`.

## Teardown
See the [README](../README.md#teardown--cleanup) for full cleanup steps. In
short: `helm uninstall`, delete the ALB Ingress, uninstall the controller, then
`terraform destroy` (or `eksctl delete cluster`) and delete the ECR repository.
