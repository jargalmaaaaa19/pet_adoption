# Лаб 11. Статик шинжилгээ ба хамаарлын аудит

2026-12-04-нд Pet Adoption-ийн JavaScript каталогийн `app/catalog` багцыг шалгав. Аудитын өмнөх тайлан нь `e1adc30` commit-ийн lockfile-д, дараах тайлан нь шинэ lockfile-д харгалзана.

| Шалгалт | Өмнө | Дараа |
| --- | --- | --- |
| ESLint | 1 алдаа, 0 анхааруулга | 0 алдаа, 0 анхааруулга |
| npm audit, Critical | 1 | 0 |
| npm audit, High | 0 | 0 |
| npm audit, Moderate | 18 | 18 |
| npm audit, Low | 0 | 0 |

## Lint

ESLint flat config нь `app/catalog` доторх JavaScript модуль, Jest тестүүдийг шалгана. Jest-ийн global нэрсийг тестийн файлд зөвшөөрсөн. `index.html` доторх inline скрипт энэ lint-ийн хамрах хүрээнд ороогүй.

`demoPetListings.js` дахь `Array.from` callback-д ашиглагдаагүй параметр байсан. Жагсаалтыг нэг давталтаар үүсгэдэг болгож засав. ID, дараалал, тоо ба өгөгдлийн өмнөх зан төлөвийг Jest-ээр шалгасан.

- [Өмнөх lint гаралт](lint-before.json)
- [Дараах lint гаралт](lint-after.json)

## Хамаарлын аудит

Critical ангиллын `cross-spawn` нь хөгжүүлэлтийн дам хамаарал. Төслийн lockfile-д орсон 7.0.6 хувилбарыг `overrides` ашиглан 7.1.2 болгож, npm аудит ба Jest-ийг дахин ажиллуулав. [GHSA-ghv9-86vm-4v8m](https://github.com/advisories/GHSA-ghv9-86vm-4v8m)

Үлдсэн 18 Moderate бүртгэлд `glob` ба `minimatch` зөвлөмжүүд болон тэдгээрээс хамаарсан Jest-ийн багцууд орно. npm нь өртсөн Jest гинжид одоогийн declared range-ээс гадуурх хувилбар санал болгосон. Critical/High нөхцөл арилсан тул Jest 30.5.2 хувилбарыг хадгалж, Moderate багцуудыг дараагийн dependency шинэчлэлтээр дахин шалгахаар бүртгэв. Nginx image зөвхөн статик веб файлуудыг хуулдаг.

- [Өмнөх аудитын JSON](audit-before.json)
- [Дараах аудитын JSON](audit-after.json)

## Дахин ажиллуулах

Node.js 24-тэй орчинд:

```bash
cd app/catalog
npm ci
npm run lint
npm test -- --runInBand
npm audit --json
npm audit --audit-level=high
```

`CI Pipeline`-ийн JavaScript job нь lint, аудит, Jest гурвыг push болон main руу чиглэсэн PR бүрд ажиллуулна. Critical эсвэл High бүртгэл илэрвэл аудитын алхам CI-г унагана. Node.js хамаарлыг lockfile-оос суулгана.
