# Лаб 11. Статик шинжилгээ, эмзэг байдал илрүүлэх

**Хэрэгсэл:** ESLint 10, npm audit, Jest 30, GitHub Actions, Dependabot

**Шалгасан код:** «Үрчилье» төслийн нэвтрэх, бүртгүүлэх интерфэйс ([`course_labs/lab11-ui`](../lab11-ui/)). Үрчилье нь төөрсөн, олдсон болон үрчлүүлэх тэжээвэр амьтдын зарлалыг нэг дор цуглуулдаг систем. Энэ хэсэгт хэрэглэгчийн бүртгэл, нууц үгийн хэш, нэвтрэлтийн түгжээ, профайл багтдаг. Иймд аюулгүй байдлын шалгалт хамгийн их ач холбогдолтой хэсэг юм.

## Үр дүн

| Шалгалт | Өмнө | Дараа |
| --- | --- | --- |
| ESLint алдаа | **16** | **0** |
| npm audit: Critical / High | 0 / 0 | 0 / 0 |
| npm audit: Moderate | **18** | **0** |
| npm audit: Low | 0 | 0 |
| Jest unit тест | байгаагүй | 11 тест давсан, `auth-core.js` мөрийн 95.6% |
| Playwright UI шалгалт (`ui-check.py`) | давсан | давсан, консолд алдаа 0 |

Тайлангууд:
- Lint: [өмнөх](ui/lint-before.json), [дараах](ui/lint-after.json)
- Audit: [өмнөх](ui/audit-before.json), [дараах](ui/audit-after.json)

## Алхмууд

| № | Алхам | Хийсэн ажил |
| --- | --- | --- |
| 1 | Linter суулгах | `npm install --save-dev eslint @eslint/js globals` ([package.json](../lab11-ui/package.json)) |
| 2 | Тохиргоо үүсгэх | [`eslint.config.mjs`](../lab11-ui/eslint.config.mjs) (ESLint 9-өөс хойш `.eslintrc`-ийн оронд flat config ашигладаг). `recommended` дүрмүүд дээр кодын чанарын 6 дүрэм, аюулгүй байдлын 7 дүрэм нэмсэн |
| 3 | Linter ажиллуулах | `npx eslint .` ажиллуулахад 16 алдаа гарсан |
| 4 | Асуудлыг засах | 16 алдааг бүгдийг зассан. Зан төлөв өөрчлөгдөөгүйг Jest болон Playwright-ээр шалгасан |
| 5 | Dependency scan | `npm audit`-аар 18 Moderate илэрсэн. [Dependabot](../../.github/dependabot.yml)-ийг долоо хоног бүр ажиллахаар тохируулсан |
| 6 | Ангилах | Доорх хүснэгтэд Critical/High/Moderate/Low-оор ангилж, засах шийдвэр гаргасан |
| 7 | CI-д нэгтгэх | [`ci.yml`](../../.github/workflows/ci.yml)-д `ui-quality` job нэмсэн: lint → audit → Jest. Push болон PR бүрд ажиллана |

## ESLint-ийн дүрэм

| Ангилал | Дүрэм | Яагаад |
| --- | --- | --- |
| Чанар | `no-unused-vars`, `no-var`, `prefer-const`, `eqeqeq` | Ашиглагдаагүй хувьсагч, хуучин `var`, сул харьцуулалт |
| Чанар | `no-param-reassign` | Параметрийг дахин онооход дуудсан талын утга санамсаргүй өөрчлөгдөх эрсдэлтэй |
| Чанар | `consistent-return` | Функц заримдаа утга буцааж, заримдаа буцаахгүй байхаас сэргийлнэ |
| Чанар | `no-use-before-define` | Хувьсагчийг зарлахаас өмнө ашиглах (TDZ) алдаанаас сэргийлнэ |
| Аюулгүй байдал | `no-eval`, `no-implied-eval`, `no-new-func`, `no-script-url` | Мөрийг код болгож ажиллуулах (code injection) |
| Аюулгүй байдал | `no-restricted-properties` (`innerHTML`, `outerHTML`), `insertAdjacentHTML` | XSS: хэрэглэгчийн оруулсан текст HTML болж ажиллах эрсдэл |
| Аюулгүй байдал | `no-alert` | `alert`/`confirm` нь UX-ийг блоклодог, фишингт ашиглагдаж болно |

## Илэрсэн асуудал ба засвар

| # | Файл:мөр | Дүрэм | Ач холбогдол | Засвар |
| --- | --- | --- | --- | --- |
| 1 | `app.js:74` | `no-restricted-properties` | **Өндөр** (XSS загвар) | Товчны spinner-ийг `innerHTML`-ээр биш `createElement` болон `replaceChildren`-ээр үүсгэдэг болгосон. Одоогийн мөр тогтмол байсан ч дараа нь хувьсагч орвол XSS болох загвар байсан |
| 2 | `app.js:480` | `no-alert` | Дунд | `window.confirm()` нөөц хувилбарыг болон `fake-confirm` event-ийг хассан. `<dialog>` бүх орчин үеийн хөтөчид ажилладаг |
| 3 | `app.js:142` | `no-use-before-define` | Дунд | `registerStep`-ийг зарлахаас өмнө `showAuth()`-д ашиглаж байсан. Зарлалтыг төлөвийн хувьсагчдын хамт дээш зөөсөн |
| 4–7 | `app.js:432, 441, 447, 464` | `consistent-return` | Бага | Submit handler-т `return route();` болон `return;` холилдсон байсан. `route(); return;` болгосон |
| 8–11 | `auth-core.js:32, 38, 44, 50` | `no-param-reassign` | Бага | Validator-ууд `v` параметрийг дахин оноож байсан. `const v = (value \|\| '').trim()` болгосон |
| 12 | `auth-core.js:98` | `no-param-reassign` | Бага | `deviceLabel(ua)`: `const ua = userAgent \|\| ''` |
| 13 | `auth-core.js:138` | `no-param-reassign` | Бага | `createStore(options)`: `const config = options \|\| {}` |
| 14 | `auth-core.js:204` | `no-param-reassign` | Бага | `login(..., options)`: `const opts = options \|\| {}` |
| 15–16 | `auth-core.js:118, 132` | `no-unused-vars` | Бага | `catch (e)` доторх `e` ашиглагдаагүй байсан. `catch {` болгож, яагаад алдааг залгидгийг тайлбар болгон бичсэн |

**Баталгаажуулалт.** Засвараас өмнө `auth-core.js`-д 11 Jest тест бичиж ([auth-core.test.js](../lab11-ui/js/auth-core.test.js)), засвараас өмнө ба дараа давуулсан. Тестүүд validator, бүртгэл, нэвтрэлт, 5 удаагийн буруу оролдлогын түгжээ, түүх, нууц үг солих, бүртгэл устгах, эвдэрсэн storage-ийг хамарна. `app.js`-ийн өөрчлөлтийг `ui-check.py` (Playwright, компьютер болон гар утас) шалгасан.

## Хамаарлын аудит ба ангилал

| Ангилал | Тоо | Багц | Шийдвэр |
| --- | --- | --- | --- |
| Critical | 0 | | |
| High | 0 | | |
| Moderate | 18 | `glob` 10.5.0 ба 13.0.7 ([GHSA-3g3m-2fjr-6pw4](https://github.com/advisories/GHSA-3g3m-2fjr-6pw4), [GHSA-qxr8-q827-836c](https://github.com/advisories/GHSA-qxr8-q827-836c), [GHSA-c6wh-w8c3-cv3g](https://github.com/advisories/GHSA-c6wh-w8c3-cv3g)), `minimatch` 9.0.9 ба 10.2.6 ([GHSA-g3hv-75wg-m249](https://github.com/advisories/GHSA-g3hv-75wg-m249), [GHSA-c859-jr93-m5j4](https://github.com/advisories/GHSA-c859-jr93-m5j4)). Үлдсэн 14 нь эдгээрийг ашигладаг Jest-ийн багцууд | **Зассан** |
| Low | 0 | | |

Бүгд Jest-ээр дамжиж орж ирсэн хөгжүүлэлтийн дам хамаарал. Хөтөчид ачаалагддаг `index.html`, `js/*.js` нь гуравдагч талын сан огт ашигладаггүй. Тиймээс хэрэглэгчид шууд аюул учруулахгүй, гэхдээ CI орчинд (DoS, filesystem traversal) эрсдэлтэй.

`npm audit fix --force` нь Jest-ийг 30.4.2 руу буулгах semver-major өөрчлөлт санал болгосон. Үүний оронд Jest-ийг хэвээр үлдээж, зөвхөн эмзэг хоёр багцыг [`overrides`](../lab11-ui/package.json)-оор засварласан хувилбарт шилжүүлсэн: `glob` → 15.0.3, `minimatch` → 11.0.12. Дараа нь Jest coverage горимоор (glob ашигладаг `test-exclude`-ийг ажиллуулдаг) шалгахад тест, coverage хоёулаа зөв ажилласан. `npm audit`-ийн үр дүн: **0 vulnerabilities**.

## CI

`CI Pipeline` → `UI lint, audit and tests (Lab 11)`:

```yaml
- run: npm ci                         # lockfile-оос яг ижил хувилбар
- run: npm run lint                   # eslint . --max-warnings 0
- run: npm audit --audit-level=high   # High/Critical илэрвэл CI унана
- run: npm test                       # Jest
```

Аль нэг алхам унавал PR болон commit дээр улаан тэмдэг гарч, имэйл мэдэгдэл явна (`notify-on-failure`). Branch protection-д энэ job-ийг required check болгосон бол merge хийх боломжгүй болно.

## Дахин ажиллуулах

Node.js 20 буюу түүнээс дээш хувилбар шаардлагатай (CI нь 24 ашигладаг).

```bash
cd course_labs/lab11-ui
npm ci
npm run lint
npm test
npm audit --audit-level=high
python3 ui-check.py "$(pwd)/index.html" evidence   # Playwright шаардлагатай
```

## Нэмэлт: каталогийн код (`app/catalog`)

Каталогийг мөн адил шалгасан: ESLint 1 алдаа (`demoPetListings.js`-ийн ашиглагдаагүй `_` параметр) → 0. `npm audit`: Critical `cross-spawn` 7.0.6 ([GHSA-ghv9-86vm-4v8m](https://github.com/advisories/GHSA-ghv9-86vm-4v8m)) → `overrides`-оор 7.1.2. Тайлангууд: [lint өмнө](lint-before.json), [lint дараа](lint-after.json), [audit өмнө](audit-before.json), [audit дараа](audit-after.json). CI-ийн `Jest tests` job дээр ажилладаг.
