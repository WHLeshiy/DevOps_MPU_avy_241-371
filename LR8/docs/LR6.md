# ЛР6 · Debian за NAT

1. В GitHub оставьте main защищённой. В Settings → Actions → Variables задайте ENABLE_GHCR=true и ENABLE_CD=true. Environment staging ограничьте веткой main.
2. Перенесите LR6-SelfHosted.zip в свою ветку, проверьте изменения и проведите PR в main. Actions → Auctions CI должен пройти verify → publish → deploy. Успех выпуска обозначает ACCEPTED с SHA версии.
3. В Debian под root выполните `docker ps` для проверки контейнеров, `curl -fsS localhost:8000/health` для состояния БД и `curl -fsS localhost:8000/version` для сравнения с SHA.
4. Runner получает одно задание. Для повторного запуска используйте чистую одноразовую ВМ с обновлённым release.py, выполните `/usr/local/bin/lr6` и введите свежий токен из Settings → Actions → Runners. Не передавайте токен в чат.
5. Actions → Debian staging → main. Оставьте tag пустым для опубликованной main. Для проверки A → B → A укажите baseline `f2d6a4844b42d26740232c34442f1bd3d1aaa692` и rollback. При выборе bid ставка отклоняется, возврат на A проверяется, job остаётся красным. У A ещё нет /version, версия проверяется через APP_VERSION контейнера.
