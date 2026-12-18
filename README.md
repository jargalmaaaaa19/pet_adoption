# Pet Adoption

Үрчлүүлэх, алга болсон, олдсон амьтдын зар нийтэлж хайх веб систем.

## Шинэ вебийг Docker дээр ажиллуулах

[Үрчилье вебийн заавар](Pet-Adoption-Local/README.md)

```powershell
cd Pet-Adoption-Local
docker compose up --build -d --wait
```

[Үрчилье нээх](http://127.0.0.1:3000/). Доорх демог тусад нь ажиллуулна. Хоёр хувилбар 3000 портыг зэрэг ашиглах боломжгүй.

## 1. Демо ажиллуулах

Репогийн үндсэн хавтсаас Python 3.11+ ашиглан ажиллуулна.

```powershell
python -m app.server
```

[Веб систем](http://127.0.0.1:3000/) нээнэ. Бүртгэл, зар, хүсэлт, сэтгэгдэл
`pet-adoption.sqlite3` файлд хадгалагдана. Docker Desktop-ийг асаагаад төслийн
үндсэн хавтсанд `docker compose up --build` ажиллуулж [Docker веб](http://127.0.0.1:3001/)
нээнэ. Нэвтрэх, бүртгэл, амьтдын зар болон жишээ каталог нэг веб серверээр ажиллана;
өгөгдөл Docker volume-д хадгалагдана. Зогсоохдоо `Ctrl+C` дарна.

[Жишээ каталог](app/catalog/index.html)-ийн 120 зарлал дээр шүүлтүүр, үнэ,
эрэмбэлэлт, хуудаслалтыг туршиж болно. [Backlog шалгалт, демо дараалал ба Done заавар](course_labs/lab16/README.md)

## 2. Код ба тестийг шалгах

| Хэсэг | Хариуцах ажил |
| --- | --- |
| [Каталогийн интерфейс](app/catalog/index.html) | Шүүлтүүрийн талбар, зарлалын карт, эрэмбэлэлт, хуудаслалт |
| [Жишээ өгөгдөл](app/catalog/demoPetListings.js) | 120 зарлал, ялгаатай ID, жишээ байршил болон үнэ |
| [Шүүлтүүр](app/catalog/petFilters.js) | Төрөл, насны интервал, байршил, үүлдэр болон зарлалын төрлийг шалгах |
| [Үнийн форматлалт](app/catalog/petListingPrice.js) | Худалдах зарлалын хүчинтэй үнийг төгрөгөөр форматлах |
| [Kubernetes](k8s/) | Minikube дээр 3 replica болон NodePort Service |
| [Мониторинг](course_labs/lab13/) | Prometheus хэмжүүр, Grafana-ийн 3 график, alert |

**JavaScript** — Node.js 24 ашиглана.

```bash
cd app/catalog
npm ci
npm run lint
npm test -- --runInBand
npm audit --audit-level=high
```

**Python** — репогийн үндсэн хавтсаас ажиллуулна.

```bash
python -m pip install -r requirements.txt
python -m pytest course_labs/lab06 course_labs/lab07/pet_models
```

[Үндсэн CI тохиргоо](.github/workflows/ci.yml) · [Docker, Minikube, Grafana-ийн туршилтын workflow](.github/workflows/lab-evidence.yml)

## 3. Лабораторийн материал

[**16 лабораторийн нэгдсэн жагсаалт**](course_labs/README.md) нь хичээлийн гарын авлагын дугаарлалтаар материал, нотолгоо болон үлдсэн ажлыг нэг дор харуулна.

- [User Story ба Sprint Backlog](course_labs/lab02/) · [Sprint төлөвлөгөө](course_labs/lab03/)
- [CI ба runtime нотолгооны холбоос](course_labs/verification.md)
- [UML ба архитектурын PDF](course_labs/lab05/online-library-uml.pdf)
- [Хамгаалалтын 6 минут 30 секундийн демо, асуулт-хариулт](course_labs/lab16/)
- [Төслийн танилцуулга](docs/pet-adoption-presentation.pptx)

## Бие даалт 8

Хангамжийн гинжний халдлагын судалгаа. Тайланд Log4Shell, xz utils, SBOM, SLSA, EU Cyber Resilience Act-ийг хамруулсан.

[PDF тайлан](Bag_08/F.CSA316_Bag08_Software_Supply_Chain_Report.pdf) · [8-р багийн Canva илтгэл](https://www.canva.com/design/DAHdUwgVABA/BcK0BQwkU2qpaF3tIY4Dxg/edit) · [Илтгэлийн ярианы ноорог](Bag_08/Bag_08_iltgeliin_yaria.docx) · [CycloneDX SBOM](Bag_08/pet-adoption-catalog.cdx.json)

Шалгалтын нотолгоо: [npm audit-ийн үр дүн](Bag_08/pet-adoption-npm-audit.json) · [CycloneDX 1.7 схемийн баталгаажуулалт](Bag_08/pet-adoption-sbom-validation.json).

## Баг

| Гишүүн | Үүрэг |
| --- | --- |
| З. Жаргалмаа | Product Owner |
| О. Доржсамбуу | Scrum Master |
| Б. Энхбаяр | Хөгжүүлэгч |
| Д. Дэлгэрмаа | Хөгжүүлэгч |
