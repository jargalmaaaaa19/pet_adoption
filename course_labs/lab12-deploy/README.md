# Лаб 12. Тасралтгүй байршуулалт (Continuous Deployment)

**Зорилго:** Аппыг staging болон production орчинд автоматаар байршуулах.

Үрчилье-ийн каталог (`app/catalog`) болон нэвтрэх хэсэг (`course_labs/lab11-ui`) нь main руу орж CI-г давмагц GitHub Actions-ээр **GitHub Pages** дээр байршина.

| Орчин | Хаяг | Хэзээ шинэчлэгдэх вэ |
| --- | --- | --- |
| **Staging** | https://jargalmaaaaa19.github.io/pet_adoption/staging/ | main руу орж, CI давсан бүрт автоматаар |
| **Production** | https://jargalmaaaaa19.github.io/pet_adoption/ | staging-ийн smoke test давж, хүн баталсны дараа |

Сайт дотор нэвтрэх хуудас `/account/` хаягаар нээгдэнэ. Staging дээр каталогийн баруун дээд буланд шар **"Staging · commit"** шошго гардаг бөгөөд хайлтын системд бүртгэгдэхгүй (`noindex`).

## Урсгал

```mermaid
flowchart TD
    A[main руу push / PR merge] --> B[CI Pipeline<br/>Python, Jest, lint, аудит]
    B -- унавал --> X[Зогсоно, байршуулахгүй]
    B -- давсан --> C[prepare<br/>commit-уудыг сонгох]
    C --> D[build-staging → deploy-staging<br/>/staging/ руу байршуулах]
    D --> E{Smoke test}
    E -- унавал --> X
    E -- давсан --> F[/Хүн баталгаажуулна<br/>Review deployments → Approve/]
    F --> G[build-production → deploy-production<br/>/ руу байршуулах]
    G --> H{Smoke test}
    H -- давсан --> I[production, release-* tag тавих]
    H -- унавал --> J[Өмнөх production руу<br/>автоматаар буцаах]
```

| Алхам | Юу хийдэг вэ |
| --- | --- |
| **CI Pipeline** (`ci.yml`) | Одоо байгаа тест, lint, аудит. Унавал байршуулалт эхлэхгүй. |
| **prepare** | Staging-д тавих commit, шинэ болон одоогийн production commit-ийг тодорхойлно. |
| **build-staging → deploy-staging** | Production-ийг хэвээр үлдээж, staging-ийг шинэ commit-оор угсарна. Дараагийн job нь байршуулж, smoke test ажиллуулна. |
| **Баталгаажуулалт** | `production` орчинд Required reviewers тохируулсан тул Actions хуудсанд **Review deployments** товч гарч, хүн батлах хүртэл хүлээнэ. |
| **build-production → deploy-production** | Шинэ production болон буцаах хувилбарыг урьдчилан угсарна. Баталгааны дараа байршуулж, smoke test ажиллуулна. Амжилттай бол `production` болон `release-YYYYMMDD-HHMMSS` tag тавина. |
| **Автомат буцаалт** | Production-ийн smoke test унавал өмнөх `production` tag-ийн хувилбарыг шууд дахин байршуулна. |

## Файлууд

| Файл | Үүрэг |
| --- | --- |
| [`.github/workflows/deploy.yml`](../../.github/workflows/deploy.yml) | CD workflow |
| [`scripts/build-site.sh`](scripts/build-site.sh) | Нэг commit-оос сайт угсрах: каталог + `/account/`, холбоос засах, staging шошго, `version.json` |
| [`scripts/assemble-pages.sh`](scripts/assemble-pages.sh) | Production (`/`) болон staging (`/staging/`)-ийг нэг Pages artifact-д нийлүүлэх |
| [`scripts/smoke-test.sh`](scripts/smoke-test.sh) | Байршсан commit таарч байгаа эсэх, хуудас ба JS/CSS файлууд нээгдэж байгаа эсэхийг шалгах |
| [`scripts/wait-artifact.sh`](scripts/wait-artifact.sh) | Угсарсан artifact-ийг GitHub бүртгэж дуустал хүлээх (доорх "Тулгарсан асуудал"-ыг үз) |

**Яагаад хоёр орчныг нэг сайтад багтаасан бэ?** GitHub Pages нь нэг репод нэг л сайт өгдөг. Тиймээс байршуулалт бүрт хоёр орчныг хоёуланг нь дахин угсардаг: production-д `production` tag-ийн commit, staging-д main-ийн сүүлийн commit. Ингэснээр staging шинэчлэгдэхэд production өөрчлөгдөхгүй.

## Нэг удаагийн тохиргоо (репогийн эзэн)

1. **Settings → Pages → Build and deployment → Source:** **GitHub Actions** сонгоно.
2. **Settings → Environments → New environment** хэсэгт `staging` болон `production` гэсэн хоёр орчин үүсгэнэ.
3. `production` орчинд **Required reviewers**-ийг сонгоод өөрийгөө (эсвэл багийн гишүүдийг) нэмж **Save protection rules** дарна. Мөн **Deployment branches and tags → Selected branches** хэсэгт `main`-ийг нэмбэл зөвхөн main-ээс production руу гаргана.

> Анхаар: 3-р алхмыг workflow анх ажиллахаас **өмнө** хийнэ. Үгүй бол `production` орчин хамгаалалтгүйгээр автоматаар үүсч, баталгаа хүлээлгүй байршина.

## Ашиглах

**Шинэ хувилбар гаргах:** Ердийнхөөрөө PR нээж, main руу merge хийнэ. Дараа нь:

1. **Actions → Deploy (CD)** дээр шинэ run гарна. Staging автоматаар байршина.
2. Staging хаягийг нээж шалгана.
3. Run хуудсанд **Review deployments → production → Approve and deploy** дарна.

**Гараар буцаах (rollback):**

1. **Code → Tags** хэсгээс өмнөх `release-...` tag-ийн нэрийг хуулна.
2. **Actions → Deploy (CD) → Run workflow** дарж, `rollback_to` талбарт tag-ийн нэрийг оруулна.
3. Баталгаажуулсны дараа production тэр хувилбар руу буцна. Staging хэвээр үлдэнэ.

## Нотолгоо

### Локал туршилт (2026-12-10)

Скриптүүдийг GitHub Pages-тэй адил `/pet_adoption/` дэд замтай локал сервер дээр туршсан:

| Тохиолдол | Хүлээгдсэн | Үр дүн |
| --- | --- | --- |
| Анхны байршуулалт (production tag алга) | Production-д түр хуудас, staging-д шинэ хувилбар | ✅ |
| Production = хуучин commit (`cf51709`, lab11-ui-гүй), staging = шинэ | Хоёр орчин өөр commit харуулна | ✅ |
| Staging smoke test | 8 шалгалт давна | ✅ |
| Буруу commit хүлээх | Хугацаа дуусаад унана (exit 1) | ✅ |
| `account/js/app.js` дутуу | 404 илрүүлж унана (exit 1) | ✅ |
| Каталог → Нэвтрэх → бүртгүүлэх → Зарлалууд → каталог | Холбоосууд дэд зам дээр зөв ажиллана | ✅ |
| `actionlint` + `shellcheck` | Алдаагүй | ✅ |

| Production түр хуудас | Staging каталог |
| --- | --- |
| ![](evidence/local-production-placeholder.png) | ![](evidence/local-staging-catalog.png) |

### GitHub дээрх бодит ажиллагаа

Анхны бодит run-ий дараа дараах зургуудыг `evidence/` хавтсанд нэмнэ:

- [ ] `actions-run.png`: CI → staging → approval → production дараалал ногоон
- [ ] `review-deployments.png`: "Review deployments" баталгаажуулах цонх
- [ ] `staging-live.png`, `production-live.png`: хоёр хаяг дээрх сайт
- [ ] `environments.png`: репогийн нүүрний Deployments хэсэг (staging, production)
- [ ] `rollback.png`: `rollback_to`-оор буцаасан run

## Тулгарсан асуудал ба шийдэл

Анхны бодит run-д staging амжилттай гарсан ч production-ийн алхам `No artifacts named "pages-production" were found for this workflow run` алдаагаар унасан.

**Шалтгаан:** Эхний хувилбарт нэг job дотроо сайтаа угсарч (`upload-pages-artifact`), 1 секундын дараа шууд байршуулж (`deploy-pages`) байсан. Дөнгөж upload хийсэн artifact GitHub-ийн жагсаалтад хэдэн секундын дараа гарч ирдэг тул `deploy-pages` түүнийг олоогүй. Staging-ийн үед ажилласан нь санамсаргүй хугацааны таарамж байсан.

**Шийдэл:**
1. Угсрах (`build-*`) ба байршуулах (`deploy-*`) алхмыг тусдаа job болгосон. Production-ийн хувьд artifact баталгаажуулалтаас өмнө бэлэн болно.
2. Байршуулахын өмнө `wait-artifact.sh` нь GitHub API-аас artifact гарч иртэл хүлээнэ.
3. Буцаах хувилбарыг ч урьдчилан угсарна. Smoke test унахад шууд байршуулах боломжтой.

## DORA хэмжүүртэй холбоо

Байршуулалт бүр `release-*` tag үлдээдэг тул [Лаб 14](../lab14/)-ийн **Deployment frequency** болон **Lead time for changes**-ийг tag-ийн огноо, commit-ийн огнооноос тооцоолж болно. Автомат буцаалт нь **Change failure rate** болон **MTTR**-ийг бууруулна.
