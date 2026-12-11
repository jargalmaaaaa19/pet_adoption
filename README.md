# Pet Adoption

Тэжээвэр амьтан үрчлүүлэх зарлалыг нэг каталогоос хайж, харьцуулах веб демо. Төслийн зорилгод төөрсөн болон олдсон амьтдыг эзэнтэй нь холбох урсгал мөн багтдаг.

## 1. Демо ажиллуулах

[Каталогийн `index.html`](app/catalog/index.html) файлыг локал хөтчөөр нээнэ. Docker ашиглах бол репогийн үндсэн хавтсаас:

```bash
docker compose up --build
```

Дараа нь `http://localhost:3000` хаягаар орно. Каталогоос амьтны **төрөл, нас, үүлдэр, байршил, зарлалын төрлөөр** шүүнэ. Эрэмбэлэлт, хуудаслалт, шүүлтүүр цэвэрлэх үйлдлийг туршиж болно. Худалдах жишээ зарлалын үнэ төгрөгөөр харагдана.

Одоогийн демо **120 жишээ зарлалтай статик каталог**. Хэрэглэгчийн бүртгэл, бодит зарлал нийтлэх, үрчлүүлэх хүсэлт илгээх, төөрсөн амьтныг эзэнтэй холбох боломжууд backlog-д бий. [Бүтээгдэхүүний backlog](https://github.com/jargalmaaaaa19/pet_adoption/issues?q=is%3Aissue)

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
