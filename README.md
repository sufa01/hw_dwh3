# HW02 — DDS аптечной сети «Аптека 108»

## Что изменилось
Часть 1 сохранена в исходных миграциях и генераторе. Добавлены Greenplum 7.1, новый пакетный Raw consumer, dimensional DDS, SQL contract_dwh, SCD2, fixture, журнал, ER и ADR. Исправлены фильтры Debezium, внешний listener Kafka и соответствие SKU партии в генераторе. Старые compose-файлы и PostgreSQL Raw оставлены для справки; не запускайте их вместе с новой конфигурацией.

## 1. Подготовка
Docker Desktop / Docker Engine с Compose v2, Python 3.10+. Рекомендуется выделить Docker не менее 8–12 ГБ RAM (ориентир, не измерение). На Mac с Apple Silicon используется доступный arm64 образ Greenplum; остальные образы проверьте по платформе. Если порт 5432/5544/9092/8083 занят, освободите его либо согласованно поменяйте конфигурацию. В `hw02_submission.yaml` замените оба REPLACE_LOGIN на настоящие GitHub login. Пароли в compose демонстрационные, не используйте их для реальных данных.

## 2. Запуск
Из корня репозитория (там, где compose.yaml):
```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
docker compose config --quiet
docker compose up -d --build
docker compose ps -a
docker compose logs -f hw02-dds-init
```
Успешная инициализация: `DDS_READY`, сервис hw02-dds-init завершается с кодом 0. Сначала seed, потом регистрация коннекторов, snapshot, Raw и первая загрузка. Первое наполнение может быть долгим. Не запускайте seed повторно на заполненном стенде. Для чистого повторного эксперимента (ТОЛЬКО локальный учебный стенд, удаляются данные): `docker compose down -v`, затем `docker compose up -d --build`. Если Greenplum сохраняется через анонимный volume, down -v удаляет его. Не выполняйте это для чужого стенда.

## 3. Проверка
```bash
source env.hw02.local.sh
python3 hw02_check.py --self-test
python3 hw02_check.py --submission hw02_submission.yaml --json static.json --timeout 180
python3 hw02_check.py --submission hw02_submission.yaml --scenario --json scenario.json --timeout 180
```
Сценарий сам запускает fixture delta, load, replay, history, privacy. Не создавайте дельту вручную параллельно. Проверка выводит до 13 автоматических баллов; ещё 7 проверяет преподаватель, бонусы не реализованы. Цель — 20 базовых баллов, не гарантия оценки.

## 4. SQL диагностика
В DBeaver подключитесь к Greenplum: localhost:5544, demo, gpadmin, gp_local_password. Выполните `hw02_role2/checks.sql`. Ожидается 60 400 строк продаж (60 000 продажных позиций + 400 возвратов), 6 000 закупок, 22 000 движений, 600 SKU, 2 500 клиентов, 40 аптек, 4 000 партий, 20 поставщиков, 4 РЦ, 1 800 цен до scenario. После сценария тестовые записи меняют эти числа. Это расчёт из генератора, не измеренный результат.

## 5. Журнал и сдача
Сохраните `docker compose logs --no-color hw02-dds-init > initial_run.txt`, `static.json`, `scenario.json`, `load_runs.jsonl`. Заполните docs/load_journal.md реальными метриками. Перенесите содержимое этой папки в корень вашего приватного репозитория ДЗ1 в ветке `hw2` (не в дополнительную папку hw02, если корень репозитория уже содержит миграции). Проверьте git diff, затем commit/push, предоставьте доступ преподавателю mgcrp и сдайте форму https://forms.gle/2a9zTVDMiraTXAqo8. Не загружайте .venv, volumes, реальные секреты. Официальное условие: https://github.com/mgcrp/hse_ftda_dwh_course_2026/tree/master/hw02.

## Ограничения
Стенд Docker/Greenplum не запускался в среде подготовки. SQL и интеграция требуют реального smoke test. Проверка Python compileall и self-test чекера не заменяют scenario. SCD2 рассчитан на последовательные изменения; произвольный backdating, hard delete SKU и смена бизнес-ключей не являются проверенными сценариями. Логическая анонимизация не удаляет исторические псевдонимные BK из закрытого Raw. Не публикуйте реальные клиентские данные.


## HW03 integration

This repository also contains the integrated HW03 implementation under `hw03/` and `compose.override.yaml`. The override starts Airflow/Grafana and makes `hw02-dds-init` wait until HW03 datamart/readiness DDL has been applied. The HW02 loader refreshes `datamart.dds_readiness` for purchases, deliveries and sales in the same successful load transaction. See `hw03/README.md` for DAG, fixture, verification and dashboard commands.

The local static checks (`python hw03/check.py` and `python hw03/self_checker/hw03_check.py --self-test`) are not a substitute for running Docker/Greenplum. This prepared archive has not been smoke-tested against a live Greenplum instance.
