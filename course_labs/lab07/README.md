# Лаб 7. GitHub Actions CI

Workflow нь push болон main руу чиглэсэн pull request дээр checkout, орчин тохируулах, хамаарал суулгах, тест ажиллуулах алхмуудтай. Одоогийн хувилбар Jest, Python тест болон хамаарлын шалгалт ажиллуулна.

| Нотолгоо | Үр дүн |
| --- | --- |
| [Run №1](https://github.com/jargalmaaaaa19/pet_adoption/actions/runs/39884478811) · [Screenshot](ci-failure.png) | PR №16 дээр `build-and-test` job-ын `Run tests` алхам exit code 1-тэй унасан. Нийтийн хураангуйгаас яг аль assertion унасан, санаатай үүсгэсэн эсэх нь тогтоогдохгүй. |
| [Run №2](https://github.com/jargalmaaaaa19/pet_adoption/actions/runs/39885255226) · [Screenshot](ci-success.png) | Ижил PR шинэ commit авсны дараа build-and-test job амжилттай болсон. |

[Одоогийн workflow](../../.github/workflows/ci.yml) · [PR №16](https://github.com/jargalmaaaaa19/pet_adoption/pull/16)
