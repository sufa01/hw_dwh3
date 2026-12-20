# HW03 · Часть 1 · запуск на Mac

Папка интегрирована с HW02: в корне находятся compose.yaml, docker-compose.hw2.yaml, hw02_role1, hw02_role2, scripts и migrations. HW03 использует физическую DDS из HW02, а не отдельную базу. Общий дедлайн 20 декабря 2026, 23:59:59 МСК. Если времени мало, запусти стенд и запиши работающие отчёты, пока напарник завершает сценарии. Независимые части оцениваются отдельно.

## Разделение

В этой интегрированной сборке присутствуют все три DAG (закупки, доставка, продажи), автоматическая регистрация readiness в HW02 loader, fixture-команда и три Grafana-дашборда. Для полного зачёта остаётся запустить стенд на своей машине, провести сценарий на отдельной копии и сохранить реальные run_id/логи/измерения. Имена объектов зафиксированы в hw03_submission.yaml. Бонусы dbt/DQ не заявлены.

## 1. Подготовка

Открой Docker Desktop и дождись готовности. Нужны Docker Compose v2, Python 3.10+, Git. Для набора сервисов желательно выделить 12 ГБ RAM, если доступны.

Распакуй архив в Загрузки. В Terminal перейди в папку проекта:

    cd ~/Downloads/homework_dwh1_hw03_integrated
    git status
    docker compose config --services

Проверь, что Docker Desktop запущен. В архиве сохранены исходные файлы HW02; не запускай второй экземпляр проекта с теми же фиксированными именами контейнеров, если исходный стенд уже работает. Сначала останови старый Compose без удаления томов либо используй его рабочую папку.

## 2. Запуск

Если заполненный ДЗ2 уже работает, подними только дополнение, чтобы не повторять генерацию.

    docker compose up -d airflow-scheduler airflow-web grafana

Для чистого стенда вместо предыдущей команды используй полный запуск, дождись DDS_READY. При первом запуске загрузка может занять десятки минут.

    docker compose up -d --build
    docker compose logs -f hw02-dds-init

Ctrl+C завершает просмотр логов. Не удаляй тома и не выполняй down -v. В обоих случаях проверь:

    docker compose ps -a
    docker compose logs --tail=60 air-init
    bash hw03/run.sh info

Для air-init ожидается Exited (0). Команда info выводит диапазон дат заказов, число строк, последние batch_id и ошибки импорта. Если таблица пуста, проверь логи hw02-dds-init и hw02-raw-consumer. Если Mac сообщает no matching manifest для образа, проверь поддержку amd64 в Docker Desktop и добавь platform: linux/amd64 только к этому сервису. Не меняй версию Airflow на 3.x.

## 3. Первый запуск закупок

После DDS_READY выполни `bash hw03/run.sh info` и выбери дату, для которой в `datamart.dds_readiness` есть статус ready. Интегрированный `hw02_role2/load_dds.py` автоматически регистрирует точные дневные количества по трём наборам в транзакции успешной загрузки, используя реальный batch_id из `dwh_detailed.load_batches`.

    printf 'Дата: '; read DT
    bash hw03/run.sh run "$DT"
    bash hw03/run.sh status-all

Команда `ready DATE BATCH` оставлена как ручной инструмент восстановления/отладки для уже существующей порции, но в обычном интегрированном запуске её выполнять не нужно. Если сенсор ждёт, проверь `datamart.dds_readiness`, статус указанного loader_batch и успешность загрузчика.

Открой http://localhost:8088, логин admin, пароль hw03local. DAG `dm_purchase_full` должен быть включён. В Grid открой `manual_buy_...`, дождись зелёных `wait_for_dds` и `publish`. Для доставки и продаж используй `bash hw03/run.sh run-delivery "$DT"` и `bash hw03/run.sh run-sales "$DT"`; для списка всех запусков — `status-all`. Проверка:

    bash hw03/run.sh verify "$DT"

Ожидается bad_groups = 0 и суммы по валютам. Для проверки повтора повтори run с тем же DT, дождись success и сравни verify. На тестовой копии для искусственного сбоя выполни bash hw03/run.sh retry "$DT". Первая попытка publish падает после commit, вторая повторяет запись. Проверь логи обеих попыток, одну успешную запись на run_id и bad_groups = 0. Не выдавай эти ожидаемые результаты за измерения.

## 4. Grafana и видео

Открой http://localhost:3000, admin / hw03local. Dashboards → Аптека 108. Прямые адреса /d/hw03-buy, /d/hw03-ship, /d/hw03-sales. В правом верхнем углу задай абсолютный диапазон МСК с 00:00:00 первого дня до 23:59:59 последнего. По умолчанию выбран год, валюта RUB. В остальных фильтрах All означает весь набор. Выбери поставщика, затем верни All. Вверху отдельно показана дата последнего успешного запуска. Если пусто, проверь диапазон, валюту и журнал. После интеграции доступны все три отчёта; проверь права `bi_hw03` и нажми Refresh.

После объединения с напарником сверь три строки итогов за тот же период без дополнительных фильтров. Введи первую дату, DT уже задана выше.

    printf 'От: '; read START
    bash hw03/run.sh bi "$START" "$DT" RUB

Сценарий записи экрана в docs/VIDEO.md. На Mac нажми Shift+Cmd+5. Не записывай пароли. JSON в boards уже готовы, build.py нужен только при изменениях. После его запуска из hw03 обнови страницы. Если Grafana не подхватила файлы, проверь docker compose logs grafana и перезапусти docker compose restart grafana.

## 5. Проверки и сдача

    python3 -m venv .venv03
    source .venv03/bin/activate
    cd hw03
    python -m pip install -r self_checker/requirements.txt
    python check.py
    python self_checker/hw03_check.py --self-test

check.py проверяет YAML, синтаксис Python и адаптированные запросы SQLite. Не проверяет Greenplum, макросы и отображение Grafana. Self-test проверяет сам чекер. Только после интеграции трёх DAG, готовности всех данных на одну DT и создания fixture:

    export HW03_DWH_DSN='postgresql://gpadmin:gp_local_password@localhost:5544/demo'
    python self_checker/hw03_check.py --submission hw03_submission.yaml --business-date "$DT" --json report.json

Для сценария нужна отдельная одноразовая копия без общих томов, с отключёнными фоновыми загрузчиками. Одного нового имени проекта недостаточно при фиксированных портах и container_name. Сверь DSN, Compose и fixture с копией. Только в её манифесте установи disposable: true. Сценарий меняет DDS!

    python self_checker/hw03_check.py --submission hw03_submission.yaml --business-date "$DT" --scenario --json scenario.json

Без серверного аудита стратегия может быть unverified. Сохрани SQL, записи Airflow и логи Greenplum по протоколу. Заполни docs/run_journal.md фактическими run_id, временем, результатами и доказательствами, дополни карту. Из hw03 вернись в корень командой cd .. . Проверь git status и добавь только нужные файлы. Не коммить .venv03, __pycache__, видео, данные контейнеров и секреты. Проверь приватность репозитория, ветку hw3, доступ @mgcrp, отправь форму https://forms.gle/M2j7Eu7BxhYbP9x77 и ссылку на видео. Условия в TASK.md.


## Часть 2: доставка и продажи

Добавлены DAG `dm_delivery_partition` и `dm_pharmacy_sales_incremental`, SQL агрегации, физические таблицы и contract VIEW в `sql/init.sql`. Команды запуска: `bash run.sh run-delivery YYYY-MM-DD` и `bash run.sh run-sales YYYY-MM-DD`; retry после искусственного сбоя — `retry-delivery` / `retry-sales`. Перед запуском примените DDL повторно через `docker compose run --rm --no-deps air-init` после старта Compose.

Важно: эта папка содержит только HW03-часть и не содержит физическую схему/загрузчик из вашего HW02 (в исходном архиве нет `compose.yaml`, `seed/`, SQL миграций HW02). Поэтому автоматическую fixture-команду `scripts/hw03_fixture`, интеграцию readiness непосредственно в загрузчик, и реальные стендовые прогоны нельзя достоверно закончить без исходников HW02. `ready.sql` оставлен только как ручной локальный помощник, не как замена штатному loader. Не включайте `scenario.disposable: true` и не заявляйте результаты сценария до интеграции и теста на отдельной копии.


## Интеграция части 2 с HW02

Загрузчик `hw02_role2/load_dds.py` после успешной DDS-порции обновляет `datamart.dds_readiness` для закупок, доставок и продаж. Счётчики рассчитываются по физическим фактам, даты — в Europe/Moscow; даты, которые стали пустыми после удаления, сохраняются с `row_count=0`. `hw02-dds-init` зависит от завершения `air-init`, поэтому таблицы готовности создаются до первой загрузки.

Fixture находится в `hw03/scripts/hw03_fixture`. Она изменяет только записи с префиксом переданного `case_id` в физических таблицах DDS, создаёт успешную запись порции в `dwh_detailed.load_batches` и обновляет readiness. Для локального запуска установи `HW03_DWH_DSN` и передай JSON через stdin, например:

    export HW03_DWH_DSN='postgresql://gpadmin:gp_local_password@localhost:5544/demo'
    echo '{"case_id":"C123456789abc","business_date":"2026-12-20"}' | ./hw03/scripts/hw03_fixture seed

Команды `correct`, `move`, `delete` принимают тот же JSON. Для `hold`, `release`, `dq_bad`, `dq_fix` дополнительно укажи `mart` со значением `purchases`, `deliveries` или `sales`. Fixture не пишет напрямую в витрины. Перед преподавательским сценарием используй отдельную одноразовую копию проекта и проверь состояние DDS.
