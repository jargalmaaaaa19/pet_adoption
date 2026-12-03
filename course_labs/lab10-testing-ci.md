# Лаборатори 10 — Автомат тест ба CI

`lab4/lab10/pet-filter.test.js` нь `filterPets` цэвэр функцийг AAA дарааллаар шалгана: төрөл, насны inclusive boundary, нийлмэл шүүлтүүр, буруу оролт, filter reset. Функц гаднын сан/API ашиглахгүй тул mock шаардлагагүй. `lab4`-ийн бусад Jest тестүүд filter-ийн нэмэлт тохиолдлуудыг үргэлжлүүлэн шалгана.

Локал ажиллуулах:

```bash
cd lab4
npm ci
npm test
```

`.github/workflows/ci.yml` push болон pull request бүрд Python `lab7` тест, `lab4` доторх бүх Jest тест, dependency audit ажиллуулна. Шинэ unit тест CI-д хамрагдаж байгаа нь **Actions** tab дахь ногоон run-аар баталгаажна.
