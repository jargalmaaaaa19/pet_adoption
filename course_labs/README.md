# Лаборатори 8–10

Энэ багц зөвхөн шинэ гарын авлагын Lab 8, 9, 10-ын deliverable-уудыг агуулна. Өмнөх лабораторийн файлуудыг өөрчлөхгүй.

| Лаб | Агуулга | Файл |
|---|---|---|
| 8 | Веб демог Docker image болгож, Docker Compose-оор ажиллуулах | `Dockerfile`, `docker-compose.yml`, `lab08-docker.md` |
| 9 | Minikube дээр 3 replica Deployment, Service; self-healing | `k8s/`, `lab09-minikube.md` |
| 10 | AAA unit test, CI-д тест холбох | `lab4/lab10/`, `.github/workflows/ci.yml`, `lab10-testing-ci.md` |

Тестийг локал ажиллуулах:

```bash
cd lab4
npm ci
npm test
```

Гаднын орчинд хийсэн Docker build, Minikube self-healing, GitHub Actions run-уудын screenshot/link-ийг бодитоор ажиллуулсны дараа тайландаа хавсаргана.
