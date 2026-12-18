# Защита ЛР №7 и №8 • Аукционы

## Перед показом
Выключи Debian командой sudo poweroff и сохрани LR8_READY в VirtualBox до любого отката. На Windows держи папки LR7 и LR8 вне ВМ. При восстановлении CLEAN_DEBIAN каталоги проекта на ВМ исчезнут. На чистом снимке нужны интернет и время на загрузку пакетов. Первый запуск проверь заранее. Выбирай только devops-lr78.

В Windows из родительской папки проекта, если на ВМ ещё нет LR7

    scp -P 2222 -r .\LR7 user@127.0.0.1:/home/user/

В PowerShell при каждом новом запуске ВМ

    ssh -p 2222 -L 18000:127.0.0.1:8000 -L 18001:127.0.0.1:8001 -L 3000:127.0.0.1:3000 -L 9090:127.0.0.1:9090 user@127.0.0.1

В браузере открой http://localhost:18000/health, http://localhost:3000/d/auction8 и http://localhost:9090/alerts. Последние два адреса нужны в ЛР8. Пока смотришь панели, оставь SSH открытым.

## ЛР7 • пять демонстраций
1. CLEAN_DEBIAN. Покажи отсутствие Docker и Ansible, затем запусти установку. Bootstrap ставит Ansible, роли base и app приводят машину к описанному состоянию.

    cd ~/LR7
    command -v docker
    command -v ansible
    sudo bash infra/apply.sh staging

2. Повтори последнюю команду. Идемпотентность подтверждают changed=0 и failed=0.
3. Проверь изменение и восстановление одного файла.

    cat /etc/auctions-banner
    echo DRIFT | sudo tee /etc/auctions-banner
    sudo bash infra/apply.sh staging
    cat /etc/auctions-banner

4. Покажи задачи Check PostgreSQL and API и Check serving revision. У окружений разные тома, секреты и порты на одной машине.

    sudo bash infra/apply.sh development
    curl -fsS localhost:8000/health
    curl -fsS localhost:8001/health
    sudo docker ps

5. Покажи только заголовок Vault, права и сканирование каталога. Ключ доступен root, рабочий .env хранится вне проекта. Не выводи сами значения.

    sudo head -1 /etc/auction-vault/staging.yml
    sudo stat -c '%a %U %n' /etc/auction-vault/key /opt/auctions/staging/.env
    sudo docker run --rm -v "$PWD:/src:ro" zricethezav/gitleaks:v8.24.3 dir /src --config /src/ci/gitleaks.toml --redact --no-banner

## ЛР8 • порядок показа
Восстанови LR8_READY и снова подключись. Из ~/LR8 выполни команды по одной. На снимке ЛР8 запуск старого apply.sh staging из ~/LR7 возвращает старую версию, поэтому проверку ЛР7 проводи отдельно.

    cd ~/LR8
    sudo python3 monitoring/check.py
    sudo bash monitoring/demo.sh traffic
    sudo docker logs --tail 8 auctions7-staging-api-1
    sudo sh -c 'cat /opt/auction-monitor/history/*.txt'

На графиках покажи рост accepted, запросы и p95. p95 оценивает границу времени, в которую укладываются 95% запросов выбранного интервала. В графике нагрузки исключены /health, а в p95 они учитываются. Новая функция доступна в /docs → GET /api/lots → max_price.

| Команда после sudo bash monitoring/demo.sh | Что доказано |
|---|---|
| db | База остановлена на 35 с. API отвечает 503, JSON содержит database_unavailable и request_id. При up=1 метрика auction_ready падает до 0. Примерно через 15–25 с правило переходит в firing. Затем скрипт запускает БД. |
| config | Изолированный запуск с неверным URL отклонён валидатором. В исправленной версии нет input_value. |
| disk | Временная файловая система 8 МиБ заполнена. Ошибка ENOSPC локальна. Оповещение корневого диска здесь не ожидается. |
| restart | Перезапуск staging API, затем healthy. PostgreSQL остаётся запущенным. |
| memory | Лимит 48 МиБ, выделение 96 МиБ. Для доказательства нужен OOMKilled=true либо событие oom. Код 137 сам по себе говорит только о возможном SIGKILL. |
| version | Подменена ожидаемая версия. Revision mismatch блокирует приёмку. Реального выпуска сломанного образа здесь нет. |
| rights | UID 10001 не может изменить /app. Результат Permission denied. |
| port | В изолированной сети отсутствует слушатель, connect_ex возвращает 111. |
| probe | Проверка временного контейнера возвращает 1, состояние unhealthy. |
| secret | Синтетический маркер не попадает в журнал запроса, HTTP 422 ожидаем. |

После db проверь восстановление повторным запросом и дождись исчезновения тревоги. Если скрипт прерван и БД остановлена, выполни sudo docker start auctions7-staging-db-1.

    curl -fsS localhost:8000/health
    curl -fsS localhost:9090/api/v1/alerts
    sudo docker logs --since 5m auctions7-staging-api-1 2>&1 | grep database_unavailable

## Что улучшено после инцидента
Сценарий db теперь завершится ошибкой, если БД недоступна, а Prometheus не выставил AuctionDatabaseUnavailable в firing. БД запускается обратно через trap EXIT. Проверка promtool test rules моделирует отказ и восстановление. Цель улучшения — заметить поломку самого мониторинга.

## Что показывать отдельно
Файлы workflow и CODEOWNERS показывают настройки. Для подтверждения командного процесса нужны задача, ветка, проверки, PR с независимым ревью, CI, опубликованный SHA и релиз именно этого SHA. Условие protected main, обязательный DinD verification и сброс устаревших одобрений снижают риск принятия непроверенного изменения. Тег local-… подтверждает только локальный запуск.
