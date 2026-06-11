# Screenshots

Capture the following after deploying, and drop the images in this folder. They
make the project tangible for reviewers and hiring managers.

1. `eks-cluster.png` – The EKS cluster in the AWS console (Active status,
   Kubernetes version, node group).
2. `nodes.png` – `kubectl get nodes -o wide` showing Ready worker nodes.
3. `pods.png` – `kubectl get pods -n flask-app` showing 2+ Running pods.
4. `helm-release.png` – `helm list -n flask-app` showing the deployed release.
5. `ingress-alb.png` – `kubectl get ingress -n flask-app` with the ALB address,
   plus the EC2 console Load Balancers view.
6. `app-response.png` – Browser/`curl` hitting the ALB DNS name returning the
   app's JSON from `/` and `/health`.
7. `hpa.png` – `kubectl get hpa -n flask-app` showing current/target CPU.
8. `ecr-images.png` – The ECR repository showing pushed image tags (git SHAs).
9. `github-actions.png` – A successful run of the **Build and Deploy to EKS**
   workflow in the GitHub Actions tab.
