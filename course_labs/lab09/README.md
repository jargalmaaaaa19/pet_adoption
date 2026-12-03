# Лаборатори 9 — Minikube Deployment ба Service

```bash
minikube start
kubectl get nodes
minikube image build -t pet-adoption:1.0 .
kubectl apply -f k8s/
kubectl get deployment,service,pods
kubectl get pods -w
minikube service pet-adoption --url
```

`k8s/deployment.yaml` нь 3 replica үүсгэнэ. Өөрийн нэг pod-ийг устгаж self-healing шалгана:

```bash
kubectl delete pod <pet-adoption-pod-name>
kubectl get pods -w
```

Deployment controller шинэ pod эхлүүлж, 3 replica Ready болсныг screenshot-оор баталгаажуулна.

## Ажиллуулсан нотолгоо

[Lab runtime evidence](../../.github/workflows/lab-evidence.yml) workflow-ийн `lab08-09-runtime-evidence` artifact дотор 3 Pod Ready үеийн `lab09/three-ready.png`, устсан Pod-ийг орлуулсны дараах `lab09/self-healing.png`, kubectl-ийн эх гаралт байна.
