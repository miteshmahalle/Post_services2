# BRSR – End-to-End DevSecOps Implementation

An end-to-end DevSecOps project demonstrating automated CI/CD, security scanning, containerization, GitOps-based Kubernetes deployment, and infrastructure monitoring.

The BRSR application is used as the workload to implement and demonstrate the DevSecOps practices.

---

## Architecture

<!-- Add architecture diagram here -->
<!-- ![DevSecOps Architecture](docs/images/architecture.png) -->

**Workflow:**

Developer → GitHub → Jenkins CI → Security & Quality Checks → Docker Build → Trivy Image Scan → Docker Hub → Helm Configuration Update → ArgoCD → K3s on AWS EC2 → Prometheus & Grafana

## 1. Continuous Integration – Jenkins

Jenkins automates the CI pipeline whenever application changes are pushed to the configured GitHub branch.

### Pipeline stages

1. **Source Checkout** – Retrieves application source code from GitHub.
2. **Secret Scanning** – Gitleaks scans the repository for exposed credentials and secrets.
3. **Automated Testing** – Executes backend and frontend tests using pytest and Jest.
4. **Code Quality Analysis** – SonarQube analyzes code quality and security issues.
5. **Quality Gate** – Checks the SonarQube quality gate before proceeding.
6. **Filesystem Scanning** – Trivy scans the source repository for vulnerabilities and misconfigurations.
7. **Docker Build** – Builds separate backend and frontend container images.
8. **Image Scanning** – Trivy scans the generated container images.
9. **Image Push** – Pushes versioned images to Docker Hub.

<!-- Add Jenkins pipeline screenshot here -->
<!-- ![Jenkins Pipeline](docs/images/jenkins-pipeline.png) -->


<!-- Add SonarQube screenshot here -->
<!-- ![SonarQube Analysis](docs/images/sonarqube.png) -->





## 2. GitOps Continuous Deployment – ArgoCD

ArgoCD manages application deployment using the GitOps approach.

The deployment workflow:

1. Jenkins builds and scans the application images.
2. Jenkins pushes the versioned images to Docker Hub.
3. Jenkins updates the image tags in the Helm configuration stored in GitHub.
4. ArgoCD monitors the Git repository for configuration changes.
5. ArgoCD synchronizes the desired configuration with the Kubernetes cluster.

Automated synchronization, pruning, and self-healing are configured for the application deployment.

<!-- Add ArgoCD screenshot here -->
<!-- ![ArgoCD Application](docs/images/argocd.png) -->

---

## 3. Kubernetes Deployment – K3s on AWS EC2

The application is deployed on a K3s Kubernetes cluster hosted on an AWS EC2 instance.

**Implementation highlights:**

- Kubernetes deployment using Helm charts.
- Separate application components for backend and frontend.
- Namespace-based workload organization.
- Kubernetes Services for application communication.
- ArgoCD-managed deployment and reconciliation.
- Container images pulled from Docker Hub.

<!-- Add Kubernetes resources screenshot here -->
<!-- ![Kubernetes Workloads](docs/images/kubernetes-pods.png) -->

---

## 4. Monitoring – Prometheus and Grafana

A monitoring stack is deployed using the kube-prometheus-stack Helm chart.

**Monitoring components:**

- **Prometheus:** Collects and stores monitoring metrics.
- **Grafana:** Provides dashboards for metric visualization.
- **Node Exporter:** Collects host-level system metrics.
- **kube-state-metrics:** Exposes Kubernetes object and workload state metrics.
- **Alertmanager:** Handles alert management.

Monitoring currently focuses on Kubernetes and infrastructure-level metrics, including:

- Node CPU and memory utilization.
- Pod and container resource usage.
- Kubernetes workload status.
- Container restart counts.
- Prometheus target health.


<!-- Add Grafana dashboard screenshot here -->
<!-- ![Grafana Dashboard](docs/images/grafana-dashboard.png) -->

---



## Project Objective

The objective of this project is to implement a practical DevSecOps workflow by integrating security practices into CI/CD, automating container builds and vulnerability checks, managing Kubernetes deployments through GitOps, and monitoring infrastructure and application workloads.

---



