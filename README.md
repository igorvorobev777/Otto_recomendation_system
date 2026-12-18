# OTTO — рекомендации по сессии

Из корня проекта в Docker Desktop с Linux-контейнерами выполнить по очереди

```powershell
docker compose up -d --build --wait mlflow
docker compose run --build --rm otto python train.py
docker compose up -d otto
```

[MLflow](http://localhost:5000) → Experiments → OTTO. Выберите три запуска и нажмите Compare.
В recent_0 → Artifacts → eda лежат графики, сводка и таблица. В каждом запуске есть
модель и scores_sample.csv с метриками первых 100 сессий. Повтор обучения создаёт ещё три версии.

[Swagger](http://localhost:8001/docs) → POST /process → Try it out → {"session": 0} → Execute.
Или в PowerShell

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8001/process -ContentType application/json -Body '{"session":0}' | ConvertTo-Json
```

Ответ содержит номер версии и 20 уникальных aid. Для неизвестной сессии выдаётся топ популярных.

## Что сравниваем

В data/otto_sample.parquet 3 481 129 событий, 200 000 сессий, пропусков нет.
Около 90% событий — клики. Прогнозируем интерес к товару по любому событию, включая повторные просмотры.
Только по 22–25 августа 2022 UTC считаем популярность по числу событий и запоминаем последние
разные товары сессии. Сначала рекомендуем 0, 1 или 10 таких товаров, затем дополняем топ популярными.
Из 87 244 сессий 26 августа у 72 634 есть история. Остальные тоже участвуют в оценке.

| Последних товаров | Recall@20 | Precision@20 | Hit Rate@20 |
|---|---:|---:|---:|
| 0 | 0,89% | 0,14% | 2,79% |
| 1 | 6,83% | 0,81% | 15,78% |
| 10 | 14,18% | 2,22% | 30,19% |
