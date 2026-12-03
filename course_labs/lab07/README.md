# Лаб 7. GitHub Actions CI

Workflow нь push болон main руу чиглэсэн pull request дээр checkout, орчин тохируулах, хамаарал суулгах, тест ажиллуулах алхмуудтай. Одоогийн хувилбар Jest, Python тест болон хамаарлын шалгалт ажиллуулна.

| Нотолгоо | Үр дүн |
| --- | --- |
| [Run №1](https://github.com/jargalmaaaaa19/pet_adoption/actions/runs/39884478811) · [Screenshot](ci-failure.png) | PR №16 дээр `build-and-test` job-ын `Run tests` алхам exit code 1-тэй унасан. Нийтийн хураангуйгаас яг аль assertion унасан, санаатай үүсгэсэн эсэх нь тогтоогдохгүй. |
| [Run №2](https://github.com/jargalmaaaaa19/pet_adoption/actions/runs/39885255226) · [Screenshot](ci-success.png) | Ижил PR шинэ commit авсны дараа build-and-test job амжилттай болсон. |

[Одоогийн workflow](../../.github/workflows/ci.yml) · [PR №16](https://github.com/jargalmaaaaa19/pet_adoption/pull/16)


## Зориуд унагааж, дахин амжилттай ажиллуулсан туршилт

Туршилтыг `lab07/ci-red-green` салбарт хийсэн. Шүүлтүүр нохойн ID **[1, 3]** буцаадаг. Эхний commit-д тестийн хүлээгдсэн хариуг зориуд **[1]** болгоход `Run Jest tests` унасан. Lint болон npm аудит амжилттай байсан. Дараагийн commit хүлээгдсэн хариуг **[1, 3]** болгож сэргээхэд CI амжилттай дууссан.

| Алхам | Commit | Actions үр дүн |
| --- | --- | --- |
| Хүлээгдсэн хариуг зориуд өөрчилсөн | [`20b35e8`](https://github.com/jargalmaaaaa19/pet_adoption/commit/20b35e8) | [Улаан run](https://github.com/jargalmaaaaa19/pet_adoption/actions/runs/47166285010) · [Зураг](ci-demo-red.png) |
| Зөв хариуг сэргээсэн | [`f06ba46`](https://github.com/jargalmaaaaa19/pet_adoption/commit/f06ba46) | [Ногоон run](https://github.com/jargalmaaaaa19/pet_adoption/actions/runs/47166299996) · [Зураг](ci-demo-green.png) |
