# Лаб 10. Автомат тестийн CI нотолгоо

[`pet-filter.test.js`](../../app/catalog/lab10/pet-filter.test.js)-ийн таван AAA тест нь төрөл, насны зааг, нийлмэл хайлт, хүчингүй оролт, шүүлтүүр цэвэрлэх нөхцөлийг шалгана. Шүүлтүүр гадаад API эсвэл өгөгдлийн сан дуудахгүй тул mock шаардлагагүй.

Commit `a033180`-ийн [Run №26](https://github.com/jargalmaaaaa19/pet_adoption/actions/runs/47152008268) дээр Jest job амжилттай дууссан. Энэ commit дээр локал Jest-ийн 5 багцын 40 тест бүгд давсан.

[CI screenshot](ci-jest-success.png)

```bash
cd app/catalog
npm ci
npm test -- --runInBand
```

Одоогийн зураг нь амжилттай run-ийг батална. Lab 10-ын шүүлтүүрийн тестийг зориуд эвдэж push хийсэн run энэ нотолгоонд ороогүй.
