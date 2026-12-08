# Лаб 13. Prometheus ба Grafana

Pet Adoption каталогийг ажиллуулах Node HTTP сервис нь `/metrics`-ээр нийт хүсэлт, хариу өгөх хугацааны нийлбэр ба тоо, 5xx хариуны тоог гаргана. Prometheus 5 секунд тутам хурааж, Grafana-д **нийт хүсэлт**, **секундэд ногдох хүсэлт**, **дундаж хариуны хугацаа** гэсэн 3 график гарна. Prometheus-ийн `PetAdoptionDown` дүрэм metrics endpoint 15 секунд тасарвал firing төлөвт орно.

## Локал ажиллуулах

Репогийн үндсэн хавтсаас:

```bash
docker compose -f course_labs/lab13/docker-compose.yml up --build
```

- Веб каталог `http://localhost:3000`, хэмжүүр `http://localhost:3000/metrics`.
- Prometheus `http://localhost:9090/targets`, дохиолол `http://localhost:9090/alerts`.
- Grafana самбар `http://localhost:3001/d/pet-adoption/pet-adoption-monitoring`.

50 орчим хүсэлт илгээж, нийт хүсэлт болон хүсэлтийн хурд өөрчлөгдсөнийг харна. Дохиоллыг туршихдаа Compose-ийн `app` сервисийг түр зогсоож, Prometheus-ийн Alerts хэсгийг шалгана. Энэ стек локал демод зориулагдсан. Grafana-ийн Viewer эрхтэй хандалт зөвхөн localhost-д нээлттэй.

## CI нотолгоо

[`Lab runtime evidence` workflow](../../.github/workflows/lab-evidence.yml) нь апп, Prometheus, Grafana-г ажиллуулж, scrape амжилттай эсэх, 50 хүсэлтийн дараах өсөлт, гурван panel болон alert-ийн firing төлөвийг шалгана. `lab13-monitoring-evidence` artifact-д dashboard-ийн өмнөх/дараах зураг, хэмжүүрийн утга ба alert-ийн JSON орно.

### Grafana, хэмжүүр ба alert

[dashboard-before.png](evidence/dashboard-before.png) · [dashboard-after.png](evidence/dashboard-after.png) · [metrics-before.txt](evidence/metrics-before.txt) · [metrics-after.txt](evidence/metrics-after.txt) · [alert.json](evidence/alert.json)

[Runtime run №6](https://github.com/jargalmaaaaa19/pet_adoption/actions/runs/47960966120) · commit `3413c5d`
