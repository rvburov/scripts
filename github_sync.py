#!/usr/bin/env python3
"""
Проверка и осторожная синхронизация проектов одного выбранного GitHub-владельца.

ЗАПУСК ИЗ ПАПКИ СО СКРИПТОМ
    python3 github_sync.py

Скрипт находит владельцев по адресам активных локальных проектов и показывает
сохранённые логины. Выбирайте аккаунт по имени. Enter или 0 — выход.
Если логина нет, выберите «Добавить аккаунт вручную», введите логин,
затем выберите «Настроить SSH, сохранить и проверить». Для уже найденного
логина откройте «Настроить SSH для аккаунта». Можно также выбрать логин сразу,
чтобы проверить его с текущей конфигурацией OpenSSH.

Затем скрипт покажет полный отчёт по выбранному владельцу и меню действий.
Пункт 12 повторяет проверку для того же владельца. Время в отчёте местное.
Чтобы пропустить выбор, укажите владельца явно, например
    python3 github_sync.py --owner romanburov05

При перенаправлении ввода или вывода запуск без команды даёт отчёт без меню.
Если не задан --owner, в этом случае нужен один однозначный владелец по Git remote.

Сохранены и короткие варианты запуска
    python3 github_sync.py check     проверка без меню
    python3 github_sync.py sync      проверка и меню с краткой сводкой

Для check и sync без --owner владелец также определяется по Git remote.
При нескольких владельцах задайте --owner. За запуск проверяется один владелец.
Приоритет имеет GitHub origin. В остальных случаях проверяются другие remote.
SSH-псевдонимы проверяются через ssh -G без подключения к серверу.

В терминале цвет включается автоматически. Значки рядом с ветками:
    ✓ зелёный   — коммиты совпадают
    ↓ жёлтый    — GitHub впереди
    ↑ голубой   — локальная ветка впереди
    ↕           — коммиты есть с обеих сторон
    ! красный   — конфликт или ошибка проверки
    •           — примечание или ограничение синхронизации
В терминале подсветка включена даже при установленной переменной NO_COLOR.
Палитра Herdr Graphite встроена в скрипт. Заголовки групп без жирного шрифта.
Для запуска без подсветки укажите --no-color. Файлы, каналы, JSON и терминалы
без поддержки цвета (TERM=dumb) получают вывод без управляющих кодов.

ПОДКЛЮЧЕНИЕ НА MAC И WINDOWS
  - Нужны Python 3.10+, Git 2.38+ и OpenSSH. GitHub CLI и токены не нужны.
    На Windows вместо python3 можно использовать py -3.
  - Выберите логин. Скрипт использует сохранённые настройки. Если их ещё нет,
    он попробует подобрать ключ. При ошибке входа в интерактивном режиме
    выберите «Найти и проверить ключ автоматически» или файл из списка.
    Поиск ограничен верхним уровнем ~/.ssh и путями из настроек OpenSSH
    для github-<логин> и github.com. Проверяются до трёх вариантов подключения.
    Для остальных ключей можно указать Host или путь к файлу без .pub.
    Например, ~/.ssh/id_ed25519. Вводите только путь, не содержимое файла.
    При явном выборе файла используется только этот ключ для github.com.
    На Mac системный OpenSSH может взять его парольную фразу из Связки ключей.
    Для нестандартного порта и других настроек подключения выберите Host.
  - Настройки каждого компьютера хранятся в ~/.config/github_sync/_accounts.json.
    В файле только имена и пути или псевдонимы SSH. Удаление записи из меню
    не меняет ключи, файл ~/.ssh/config и проекты. Найденные локально логины
    снова появятся при поиске.
  - Скрипт проверяет через ssh -T, что GitHub подтвердил выбранный личный логин.
    При несовпадении или ошибке подключения доступны только локальные данные.
    При первом подключении сверьте отпечаток сервера GitHub. Если ключ защищён
    парольной фразой, заранее разблокируйте его в ssh-agent.
  - Получение и отправка через Git выполняются по SSH даже для origin с HTTPS.
    При проверке адреса в проектах не меняются. Настройки других программ
    и обычных команд Git остаются прежними.

ОХВАТ ПРОВЕРКИ
  - По умолчанию скрипт также читает открытые данные GitHub по HTTPS без входа,
    чтобы обнаружить публичные проекты без локальной копии и сверить их ID.
    Для работы только через SSH, без запросов к API, используйте
        python3 github_sync.py --ssh-only
  - SSH не возвращает перечень всех закрытых репозиториев. Копии на диске
    находятся автоматически. В пункте 6 можно запомнить недостающий адрес
    в виде владелец/проект или git@github.com:владелец/проект.git без скачивания.
    Адрес проверяется при следующих запусках. Забыть его можно в пункте 13.
  - Если каталог недоступен, сверяются только известные адреса. Без сведений
    об ID и видимости проекта перед отправкой нужны одинаковые адреса получения
    и отправки и подтверждение вводом владелец/проект. Удаление веток GitHub
    и обслуживание в пунктах 8 и 9 требуют открытых метаданных GitHub.
    Новый репозиторий сначала создайте на GitHub, затем добавьте его в пункте 6.

ПРОВЕРКА
  - При каждом запуске ищет проекты заново. Подходят любые имена и уровни
    вложенности папок, в том числе скрытые каталоги. Обход останавливается
    на корне каждого Git-проекта. Символические ссылки не используются.
  - Исключается только archive в корне папки проектов (без учёта регистра).
    Вложенные папки archive внутри проектов входят в резервную копию и её проверку.
    В корневом архиве скрипт читает только имена папок первого уровня. В проекты
    там не заходит и Git не запускает. Если активной копии нет, одноимённый
    проект на GitHub пропускается, включая clone.
    Переименованные архивные копии и проекты внутри групп в archive по этому
    списку распознать нельзя. Если в архиве есть копия с другим именем,
    пропустите предложение clone. Статус Archived на GitHub учитывается отдельно.
  - При доступном каталоге обрабатывает все страницы репозиториев владельца.
    Недоступный закрытый репозиторий нельзя отличить от удалённого.
  - Сопоставляет по владелец/имя из remote URL, а не по названию папки.
    Другие владельцы, другие Git-серверы и неоднозначные remotes исключаются.
    Для локальных проектов без remote показывает ветки и незакоммиченные файлы.
    При наличии каталога также получает список веток проектов без локальной копии.
  - Для частичных копий и копий с короткой историей сверяет ветки и теги
    через git ls-remote по SSH. Если истории не хватает, число коммитов
    и наличие конфликтов могут быть неизвестны.
    Если GitHub подтвердил новое имя по ID у выбранного владельца,
    показывает его вместо повторного предложения clone. Проверка адрес не меняет.
    Для rvburov доступны обновление адреса origin после переименования
    и преобразование частичной копии в полную. До этого изменение веток
    таких копий отключено.
    Если обе стороны изменились,
    а данных для пробного слияния нет, сообщает об этом отдельно.
  - Для обычных копий загружает ветки и теги во временные Git refs. Рабочие файлы,
    локальные ветки и обычные remote-tracking refs не меняет. После проверки
    удаляет временные refs. Объекты Git могут остаться в базе до обычного GC.
  - Звездочка отмечает текущую ветку. Совпадение означает, что последние
    коммиты веток одинаковы. Изменения в файлах и отложенные изменения (stash)
    показаны отдельно. Ветка, существующая только с одной стороны, сама по
    себе не означает конфликт или необходимость что-либо отправлять.
    При расхождении историй git merge-tree проверяет текстовые конфликты
    без изменения рабочего дерева. Чистый merge не доказывает корректность кода.
  - Незакоммиченные правки видны в итоговой сводке даже при совпадении коммитов.
    В меню состояние рабочих файлов перечитывается при открытии отчёта и
    возвращении в главное меню, без обращения к GitHub. После внешнего коммита
    или переключения ветки сравнение помечается устаревшим до пункта 12.
  - Теги сравнивает, но автоматически не синхронизирует.

ОБУЧАЮЩИЙ РЕЖИМ
  Настройки и исключения → 1. Обучающий режим (главное меню → 13 → 1).
  1. Выключено. Обычный интерфейс без подсказок и вывода команд.
  2. Краткие подсказки в скобках рядом с действиями меню.
  3. Подсказки и последовательность основных команд с пояснениями (по умолчанию).
     При проверке многих проектов повторы сгруппированы по первому вызову.
  4. Подсказки и полные команды Git, SSH и других программ, запущенных скриптом.
     Перед запуском видны аргументы, после — результат. Ненулевой код иногда
     ожидаем, например ssh -T при успешном входе на GitHub возвращает 1.
  В подробном выводе скрываются текст коммита, путь к закрытому SSH-ключу
  и распознанные секреты. Окружение и данные stdin не печатаются. Локальные
  пути и имена проектов видны. Не копируйте служебные вызовы вслепую.
  Настройка сохраняется на компьютере в ~/.config/github_sync/_display.json
  для всех аккаунтов и обеих копий. На подтверждения и действия она не влияет.

МЕНЮ
  Открывается после проверки, без автоматических обновлений.
  Введите номер или выберите пункт стрелками ↑ ↓ и нажмите Enter.
  В тексте ← → перемещают курсор. Enter без выбора или 0 — назад или выход.
  В списках со страницами используйте > и < для перехода, /текст для
  поиска, / для сброса. Для подтверждения введите «да», для отмены — Enter.

  Число в скобках показывает количество проектов в разделе. Проект учитывается
  один раз внутри пункта, даже если у него несколько копий, веток или тегов
  с отличиями. Один проект может одновременно требовать нескольких действий.
  Зелёный ноль означает, что нет отличий, требующих нового решения.
  Сохранённые решения видны в пункте 11 и отменяются в 13 → 2. Смена версии
  или содержимого возвращает соответствующий вопрос после проверки.
  Пункт 1 → 4 оставляет текущую версию до новых коммитов. В пункте 2
  «Оставить правки локально и запомнить» сохраняет выбор для текущих правок.
  Жёлтый счётчик показывает изменения
  и расхождения веток, красный в пункте 5 — обнаруженные конфликты. Прочерк
  означает недоступность проверки.

  1. Получить обновления с GitHub. Учитываются отстающие ветки без решения.
     Показаны причины пропуска и план доступных обновлений. Выберите все проекты
     из плана или укажите номера и диапазоны, например 1-5 или 4-7,9.
     Пробелы и запятые разделяют номера, повторы учитываются один раз.
     Обновляются только текущие ветки, которые можно продвинуть вперёд
     (fast-forward). В чистом проекте с подмодулями проверяется, что их пути,
     версии и .gitmodules не меняются. Подмодули не обновляются.
     Если изменены только обычные текстовые файлы вне индекса, скрипт пробует
     наложить правки на версию GitHub в отдельной временной базе Git. Можно
     сравнить изменения, перенести правки, принять GitHub или пропустить проект.
     При конфликте выберите пункт 5. До подтверждения проекта файлы не меняются.
     Для проекта с правками сначала сохраняется и проверяется копия всей папки
     в ~/GitHubSync-Backups/<логин>/, включая .git и игнорируемые файлы.
     Резерв может содержать секреты. Затем скрипт повторяет пробу и проверяет
     ветки и содержимое файлов. Не редактируйте проект во время обновления.
     Входящие изменения, включая удаления, применяются локально без отправки.
  2. Локальные изменения. Откройте проект и выберите действие.
     1–2. Статистика и построчные различия. Новые файлы открываются по выбору.
     3. Создать локальный коммит. 4. Создать коммит и отправить его по SSH.
     Укажите номера файлов (1,3-5) или «все», введите комментарий и проверьте
     состав коммита. Если файл уже подготовлен через git add, берётся версия
     из индекса. Правки после git add и невыбранные файлы останутся локально.
     Для остальных файлов коммит включает всю текущую версию или удаление.
     Перед отправкой проверьте ветку и список коммитов. Git передаёт также
     более ранние неопубликованные коммиты. Подтвердите отправку отдельно.
     После отмены отправки коммит остаётся в пункте 2 даже без правок файлов.
     Если есть входящие коммиты, вместо отправки в действии 4 доступно сравнение.
     При отставании начните с пункта 1, при конфликте — с пункта 5.
     5. Вернуть выбранные отслеживаемые файлы и их индекс к последнему
     локальному коммиту после проверенной копии всей папки с .git в
     ~/GitHubSync-Backups/<логин>/. Новые файлы не удаляются.
     6. Оставить изменения локально. Другие действия открывают карточку
     проекта. Enter возвращает назад без подтверждения нового действия.
  3. Управление ветками. Выберите получение, отправку или объединение.
     3 → 4 переносит в резерв свободные ветки, уже слитые с основной локально
     и на GitHub. 3 → 5 оставляет ветки локальными. 3 → 6 возвращает ветку
     из резерва. 3 → 7 показывает все ветки.
     Если git status показывает старые данные, выберите 3 → 8 — «Обновить сведения
     Git о текущих ветках». Обновляются только существующие указатели
     refs/remotes для проверенных веток без перемотки назад.
     Получение ветки, отправка коммитов и слияние — отдельные операции.
     Удаление локальной ветки или ветки GitHub требует точной фразы и возможно
     лишь после проверки, что все её коммиты уже в основной ветке на той же
     стороне. Основная, текущая и занятые в других worktree ветки защищены.
     Удаление на GitHub защищено проверкой ожидаемого SHA (--force-with-lease).
     Пункт 3 → 9 открывает отдельный список удаления локальных веток или веток
     GitHub. Основная ветка подтверждается повторно перед удалением.
  4. Управление тегами. Можно получить сразу несколько отсутствующих тегов,
     как в пункте 3. Выберите конкретный проект, чтобы сверить версии.
     Создание недостающих ссылок не переключает ветку и не меняет файлы.
     В 4 → 7 можно удалить выбранные теги локально или на GitHub. Стороны
     выбираются отдельно. Точные версии и аннотации остаются в резерве 4 → 5.
     4 → 3 принимает версию GitHub после сохранения местного тега в резерве.
     4 → 4 запоминает локальную версию. 4 → 5 восстанавливает тег из резерва.
     Отправки тегов нет. Берегите резерв базы Git, он может содержать секреты.
  5. Расхождения и конфликты. При конфликте переноса локальных правок сравните
     изменения и выберите целиком свою версию или версию GitHub для каждого
     спорного файла. При нескольких конфликтах действие 4 показывает сразу
     все изменения в ваших файлах. Для двух чистых вставок в одну точку можно
     сохранить обе после сравнения. Перед решением первого конфликта можно
     выбрать промежуточный опубликованный тег из истории текущей ветки.
     Основная папка зарегистрированных worktree допускает обновление текущей
     ветки с резервом правок и действия пункта 2. В остальных копиях одного
     проекта можно только сравнить правки. Enter откладывает весь проект.
     До подтверждения и создания резерва рабочая папка остаётся без изменений.
     Если на GitHub файл
     удалён, сменил тип или был переименован, доступно только сравнение.
     При переносе правок рядом с резервом сохраняется edits-*.patch с
     результатом пробы. Этот файл тоже может содержать секреты.
     Слияния разошедшихся веток готовятся в отдельной рабочей копии
     в Git-каталоге проекта (github-sync-worktrees). Для каждого конфликтного
     файла можно выбрать версию, исправить его вручную там или отложить.
     Чтобы продолжить, повторно выберите слияние с теми же коммитами.
     Создание коммита и перенос в локальную ветку требуют подтверждений.
     Рабочие копии слияния сохраняются, их пути печатаются в терминале.
     Незавершённые операции в основной рабочей папке нужно завершить вручную.
  6. Проекты без пары. Можно запомнить SSH-адрес, указать существующую
     копию в другой папке для проверки либо подтвердить скачивание в свободную
     папку. Для проекта без remote можно добавить origin существующего
     репозитория. В обычной папке можно включить Git. Ни одно из этих действий
     не публикует файлы и не делает первый коммит.
     Пропуск действует один раз. Исключить проект можно до отмены в пункте 13.
     В конце списка есть действие для скачивания нескольких репозиториев.
  7. Скачать несколько проектов с GitHub. В отдельном плане выберите номера
     и диапазоны, например 1-5 или 4-7,9, затем подтвердите выбранные папки
     один раз. Занятые пути, исключённые проекты и режим «только проверка»
     пропускаются. Ошибка одного скачивания не отменяет остальные. Частично
     созданные папки автоматически не удаляются. После пакета идёт проверка.
  8. Обновить устаревшие адреса origin после переименования на GitHub.
  9. Преобразовать частичные копии в полные с резервным копированием.

      Оба пункта обслуживания доступны для rvburov. Из карточки проекта
      можно также выполнить оба действия вместе.
      Выберите номер (2), несколько номеров (1,3), диапазон (1-4), сочетание
      (1-3,5) или «все». Повторы не учитываются. Enter или 0 — назад.
      В пункте 2 главного меню обслуживание доступно для открытого проекта.
      Сверьте проекты, адреса и пути к резервам. Одно «да» подтверждает весь
      показанный план. Enter отменяет его. Ошибка в одном проекте не отменяет
      остальные. Если запрошены оба изменения для проекта, они записываются
      вместе после проверки резерва и получения недостающих объектов.

      Имя на GitHub сверяется по ID у того же владельца. Сохраняются протокол
      и псевдоним хоста. Отдельный адрес отправки допустим только для того же
      проекта и показывается в плане. Имя папки и пути worktree не меняются.
      При обновлении только origin резерв всей папки не создаётся.

      Перед преобразованием каждой частичной копии создаётся проверенный
      резерв всей папки, включая .git, неотслеживаемые и игнорируемые файлы,
      в ~/GitHubSync-Backups/rvburov/. Резерв может содержать секреты.
      Не публикуйте его и не запускайте Git из копии. Для восстановления
      сначала сравните нужные файлы с оригиналом. Закройте приложения, которые
      меняют файлы проекта. Потребуется место для копии и истории. Символические
      ссылки сохраняются как ссылки. Скрипт догружает объекты локальной истории,
      проверяет полноту и целостность Git. Полученные объекты могут остаться
      в базе при ошибке. Рабочие файлы, ветки и теги не обновляются.

  10. Рабочие папки Git. Счётчик показывает число проблемных рабочих копий.
      10 → 1 исправляет устаревшие пути, 10 → 2 ищет перемещённые папки,
      10 → 3 переносит отсутствующую регистрацию в резерв, 10 → 4 архивирует
      завершённую рабочую папку, 10 → 5 показывает все рабочие копии.
  11. Показать полный отчёт по последней проверке без нового запроса к GitHub.
  12. Повторить проверку. Заново прочитать настройки, проверить подключение
      и проекты, показать полный отчёт и вернуться в меню.
  13. Настройки и исключения. Файл ~/.config/github_sync/<владелец>.json
      создаётся при первом сохранении выбора. Действует во всех режимах,
      в том числе при указании --root. Скрытые ветки остаются в отчёте.

  Перед изменением существующей ветки сохраняется локальный резервный ref.
  Список копий     git for-each-ref refs/github-sync-backups/
  Восстановление   git branch recovery/имя <полный-backup-ref>
  Отправка на GitHub требует отдельного подтверждения после просмотра коммитов.
  Отправляется только выбранная ветка без принудительной перезаписи. Может
  запуститься CI/CD. Удаление ветки — отдельное действие в пункте 3.
  Незакоммиченные правки и подмодули ограничивают действия с ветками.
  Исключения описаны в пунктах 1, 2 и 5. Незавершённые операции Git,
  detached HEAD, LFS, shallow/sparse/partial clone и неоднозначная привязка
  блокируют изменение веток. Скрипт не делает reset, rebase или stash
  и не удаляет проекты. Замена адреса origin требует подтверждения плана. При clone автозагрузка LFS
  отключена. Вместо больших файлов могут остаться указатели.


ОПЦИИ
    --owner ИМЯ              владелец GitHub для этого запуска
    --ssh-only               только известные адреса по SSH, без API GitHub
    --git-only               прежнее имя флага --ssh-only
    --root /путь/к/проектам    по умолчанию каталог этого .py
    --depth N                ограничить глубину поиска (по умолчанию без лимита)
    --timeout 120            таймаут команды в секундах, для прямого API до 20 секунд
    --json /путь/report.json  исходный снимок проверки и результаты действий

Коды выхода    0 — проверка завершена, 1 — неполные данные или ошибка,
2 — ошибка запуска, 130 — прерывание. Пропуск по выбору и различия допустимы.
Успешное завершение работы не означает, что все проекты совпадают.
Не запускайте параллельно с редактированием/другим Git-процессом: проверки SHA
снижают риск гонки, но блокировки редакторов и сторонних процессов нет.
"""
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Iterable
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
import hashlib
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import textwrap
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
import uuid
import webbrowser

CONFIG_DIR = Path.home() / ".config" / "github_sync"
ACCOUNTS_PATH = CONFIG_DIR / "_accounts.json"  # Имя с _ не совпадёт с логином GitHub.
OWNER = ""  # Выбирается в main до загрузки настроек и обращения к GitHub.
DEFAULT_ROOT = Path(__file__).resolve().parent
PROJECTS_ROOT = DEFAULT_ROOT  # main устанавливает корень до выбора владельца.
ARCHIVE = "archive"
RUN_ID = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
FETCH_PREFIX = f"refs/github-sync/{RUN_ID}"
TIMEOUT = 120
NO_COLOR = False
API_MODE = "git"  # Дополнительно можно читать открытый каталог GitHub без авторизации.
SSH_ACTIVE: SSHConnection | None = None
# Herdr Graphite. Цвет текста в RGB, ближайший индекс xterm-256 и базовый ANSI.
# Без SGR 1: одни терминалы делают его жирным, другие меняют оттенок.
STYLES = {
    "title":    ("38;2;210;212;217", "38;5;252", "22"),
    "muted":    ("38;2;152;153;155", "38;5;246", "2"),
    "ok":       ("38;2;166;189;145", "38;5;144", "32"),
    "local":    ("38;2;140;189;195", "38;5;109", "36"),
    "warning":  ("38;2;216;190;135", "38;5;180", "33"),
    "error":    ("38;2;220;140;149", "38;5;174", "31"),
}
STYLES["question"] = STYLES["local"]
STYLES["incoming"] = STYLES["warning"]


class SyncError(Exception):
    pass


def clean_text(value: str) -> str:
    """Удаляем управляющие последовательности и секреты из сообщений об ошибках."""
    value = re.sub(r"https?://[^\s/@]+(?::[^\s/@]*)?@", "https://***@", value)
    value = re.sub(r"\b(?:gh[pousr]_[A-Za-z0-9_]+|github_pat_[A-Za-z0-9_]+)\b", "***", value)
    return "".join(c if c in "\n\t" or c.isprintable() else "?" for c in value)


def colors_enabled() -> bool:
    # Решение относится только к нашему выводу. Окружение Git и SSH не меняем.
    return sys.stdout.isatty() and not NO_COLOR and os.environ.get("TERM") != "dumb"


def terminal_style(style: str) -> str:
    rgb, indexed, basic = STYLES[style]
    term = os.environ.get("TERM", "").lower()
    if (os.environ.get("COLORTERM", "").lower() in {"truecolor", "24bit"}
            or term.endswith(("-direct", "-truecolor")) or os.environ.get("WT_SESSION")
            or os.environ.get("TERM_PROGRAM", "").lower() in {"herdr", "herdr-app"}):
        return rgb
    if "256color" in term or (os.name == "nt" and not term):
        return indexed
    return basic


def enable_windows_colors() -> bool:
    """Включаем обработку ANSI только для консоли текущего запуска."""
    import atexit
    import ctypes
    import msvcrt
    from ctypes import wintypes

    try:
        console = ctypes.windll.kernel32
        handle = wintypes.HANDLE(msvcrt.get_osfhandle(sys.stdout.fileno()))
        mode = wintypes.DWORD()
        if not console.GetConsoleMode(handle, ctypes.byref(mode)):
            # У псевдотерминалов Git Bash может не быть дескриптора консоли Win32.
            return bool(os.environ.get("TERM") or os.environ.get("WT_SESSION"))
        vt = 0x0001 | 0x0004  # ENABLE_PROCESSED_OUTPUT | ENABLE_VIRTUAL_TERMINAL_PROCESSING
        if mode.value & vt != vt:
            if not console.SetConsoleMode(handle, mode.value | vt):
                return False
            atexit.register(console.SetConsoleMode, handle, mode.value)
        return True
    except (OSError, ValueError):
        return False


def colored(value: str, style: str) -> str:
    # Сначала очищаем внешние данные, затем добавляем только наши управляющие коды.
    text = clean_text(value)
    return f"\033[{terminal_style(style)}m{text}\033[0m" if style and colors_enabled() else text


def say(value: str = "", style: str = "", *, prefix: str = "") -> None:
    print(clean_text(prefix) + colored(value, style), flush=True)


def show_scan_header(started: datetime) -> None:
    say(f"\nGitHub / {OWNER}    {started:%d.%m.%Y  %H:%M:%S}", "title")


def section(title: str) -> None:
    width = min(shutil.get_terminal_size().columns, 78)
    rule = "─" * max(0, width - len(title) - 2)
    say(f"\n{title}  {rule}".rstrip(), "title")


def wrapped(value: str, style: str) -> None:
    width = max(30, min(shutil.get_terminal_size().columns - 2, 98))
    say(textwrap.fill(value, width, initial_indent="  ",
                      subsequent_indent="    ", break_long_words=False, break_on_hyphens=False), style)


def show_names(label: str, names: list[str], style: str = "muted") -> None:
    wrapped(f"{label} — {', '.join(names)}", style)


# Режимы 2–4 используют подсказки в меню. Только 3 и 4 показывают запуск команд.
DISPLAY_MODES = {
    1: "Выключено",
    2: "Краткие подсказки в меню",
    3: "Подсказки и последовательность команд",
    4: "Полные фактические команды",
}
DEFAULT_DISPLAY_MODE = 3
DISPLAY_MODE = DEFAULT_DISPLAY_MODE
_lesson_counts: Counter | None = None


@contextmanager
def lesson_summary(title: str):
    """В массовой проверке показываем шаги в порядке первого вызова, с числом повторов."""
    global _lesson_counts
    if DISPLAY_MODE != 3 or _lesson_counts is not None:
        yield
        return
    _lesson_counts = Counter()
    try:
        yield
    finally:
        counts, _lesson_counts = _lesson_counts, None
        if title and counts:
            say(f"  {title} · основные команды", "muted")
            for (name, meaning), total in counts.items():
                repeat = f" ×{total}" if total > 1 else ""
                say(f"    {name}{repeat} — {meaning}", "local")


def short_command(argv: list[str], temporary_index: bool) -> tuple[str, str] | None:
    """Учебное обозначение фактического шага. Служебные проверки доступны в режиме 4."""
    program = Path(argv[0]).stem.lower()
    if program == "ssh":
        if "-T" in argv:
            return "ssh -T", "проверка входа на GitHub"
        return None
    if program != "git":
        return None
    pos = 1
    while pos < len(argv) and argv[pos] in {"-C", "-c", "--literal-pathspecs"}:
        pos += 1 if argv[pos] == "--literal-pathspecs" else 2
    if pos >= len(argv):
        return None
    op, args = argv[pos], argv[pos + 1:]
    flags = args[:args.index("--")] if "--" in args else args
    if op == "diff":
        if "--check" in flags:
            return ("git diff --cached --check" if "--cached" in flags else "git diff --check",
                    "проверка пробелов и маркеров конфликтов")
        if "--raw" in flags or "--numstat" in flags or any(a.startswith("--output=") for a in flags):
            return None
        if "--cached" in flags:
            return ("git diff --cached" + (" --stat" if "--stat" in flags else ""),
                    "статистика подготовленных правок" if "--stat" in flags else "подготовленные правки")
        if "--stat" in flags:
            return "git diff --stat", "статистика изменений"
        if "--name-only" in flags:
            return "git diff --name-only", "проверка списка файлов"
        if "--no-index" in flags:
            return "git diff --no-index", "сравнение файла вне индекса"
        return "git diff", "изменения по строкам"
    if op == "merge":
        if "--ff-only" in flags:
            return "git merge --ff-only", "обновление ветки без коммита слияния"
        return "git merge --no-commit", "подготовка слияния в отдельной копии"
    if op == "push" and any(a.startswith(":refs/heads/") for a in args):
        return "git push", "удаление выбранной ветки на GitHub"
    if op == "update-ref":
        if "--stdin" in flags and "--no-deref" in flags:
            return "git update-ref --stdin", "применение проверенного плана локальных ссылок"
        if any(a.startswith("refs/remotes/") for a in args):
            return "git update-ref", "обновление местных сведений о ветке GitHub"
        if any(a.startswith("refs/tags/") for a in args):
            return "git update-ref", "создание локального тега"
        if any(a.startswith("refs/heads/") for a in args):
            return ("git update-ref -d", "удаление локальной ветки") if "-d" in args else (
                "git update-ref", "обновление локальной ветки")
        return None
    if op == "restore":
        if "--worktree" in flags:
            return "git restore --staged --worktree", "восстановление выбранных файлов и индекса"
        return "git restore --staged", "подготовка выбранных версий" if temporary_index else "обновление индекса"
    if op == "apply":
        if "--cached" in flags:
            return ("git apply --cached --3way", "пробный перенос правок") if "--3way" in flags else None
        if "--check" in flags:
            return "git apply --check", "проверка возможности переноса"
        return ("git apply --reverse", "временное снятие сохранённых правок") if "--reverse" in flags else (
            "git apply", "перенос правок")
    if op == "checkout":
        side = next((arg for arg in flags if arg in {"--ours", "--theirs"}), "")
        return ("git checkout " + side).strip(), "выбор версии спорного файла"
    if op == "add" and temporary_index:
        return "git add", "подготовка файлов во временном индексе"
    if op == "config" and ("--unset-all" in flags or "--fixed-value" in flags):
        return "git config", "подготовка изменений настроек Git"
    if op == "remote":
        if args[:1] == ["add"]:
            return "git remote add", "подключение удалённого репозитория"
        return ("git remote", "список подключённых репозиториев") if not args else None
    if (op == "ls-remote" and "--get-url" in args) or (op == "init" and "--template=" in args):
        return None
    if op == "worktree" and args[:1] == ["move"]:
        return "git worktree move", "перемещение зарегистрированной рабочей папки"
    if op == "worktree" and args[:1] == ["add"]:
        return "git worktree add", "создание отдельной рабочей копии"
    if op == "rev-list" and "--left-right" in args:
        return "git rev-list --left-right --count", "число коммитов с каждой стороны"
    if op == "fetch" and "--no-filter" in args:
        return "git fetch --no-filter", "загрузка недостающих объектов Git"
    meanings = {
        "status": "проверка локальных правок", "log": "история коммитов",
        "fetch": "получение истории без изменения рабочих файлов", "clone": "скачивание проекта",
        "add": "подготовка выбранных файлов", "commit": "создание локального коммита",
        "push": "отправка коммитов на GitHub", "show": "просмотр объекта Git",
        "ls-remote": "проверка веток или тегов на GitHub", "init": "создание репозитория",
        "merge-tree": "пробное слияние веток", "fsck": "проверка целостности Git",
    }
    return ("git " + op, meanings[op]) if op in meanings else None


def displayed_command(argv: list[str]) -> str:
    """Копия аргументов для терминала. Не подставляем окружение и содержимое stdin."""
    visible = []
    for i, arg in enumerate(argv):
        previous = argv[i - 1] if i else ""
        if previous in {"-i", "--password", "--token", "-m", "--message", "--header", "-H"}:
            value = "***"
        elif re.search(r"(?i)(?:extraheader|authorization|password|passwd|token|secret|credential\.helper|identityfile)\s*[:=]", arg):
            value = "***"
        else:
            value = re.sub(r"(?i)(\w+://)[^/\s]*@", r"\1***@", arg)
            value = re.sub(r"(?i)(\w+://[^?\s]+)\?.*", r"\1?***", value)
        visible.append(clean_text(value).replace("\n", r"\n").replace("\t", r"\t"))
    return subprocess.list2cmdline(visible) if os.name == "nt" else shlex.join(visible)


def command_result(argv: list[str], code: int | None, ok: tuple[int, ...], temporary_index: bool) -> None:
    if DISPLAY_MODE < 3:
        return
    if code not in ok:
        status, style = "✗ Ошибка", "error"
    elif code:
        # Например, ssh -T на GitHub возвращает 1 и при успешной аутентификации.
        status, style = "•", "muted"
    else:
        status, style = "✓", "ok"
    if code and (DISPLAY_MODE == 4 or code not in ok):
        status += f" код {code}"
    if DISPLAY_MODE == 4:
        if code == 1 and code in ok and "-T" in argv and Path(argv[0]).stem.lower() == "ssh":
            status += " · GitHub не открывает оболочку. Скрипт проверит ответ о входе."
        say("    " + status + (" Выполнено" if code == 0 else ""), style)
        return
    step = short_command(argv, temporary_index)
    if not step:
        return
    if _lesson_counts is not None and code in ok:
        _lesson_counts[step] += 1
    else:
        name, meaning = step
        say(f"  {status} {name} — {meaning}", "local" if code == 0 else style)


def command(args: list[str], path: Path | None = None, ok: tuple[int, ...] = (0,),
            *, input_text: str | None = None, timeout: int | None = None,
            index_file: Path | None = None) -> subprocess.CompletedProcess:
    limit = min(TIMEOUT, timeout) if timeout is not None else TIMEOUT
    env = os.environ.copy()
    # Не передаём старые данные авторизации GitHub дочерним процессам.
    for key in ("GH_TOKEN", "GITHUB_TOKEN", "GITHUB_SYNC_TOKEN", "GIT_SSH", "GIT_SSH_COMMAND"):
        env.pop(key, None)
    env.update({"GCM_INTERACTIVE": "never", "GCM_GUI_PROMPT": "0"})
    env["GIT_ALLOW_PROTOCOL"] = ""
    if SSH_ACTIVE is not None and SSH_ACTIVE.owner == OWNER:
        env["GIT_SSH_COMMAND"] = shlex.join(SSH_ACTIVE.argv)
        env["GIT_SSH_VARIANT"] = "ssh"
        env["GIT_ALLOW_PROTOCOL"] = "ssh"
    # Внешние Git-переменные не должны перенаправить -C в другую базу/индекс.
    for key in list(env):
        if key.startswith(("GIT_CONFIG_", "GIT_TRACE")) or key in {
            "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
            "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE",
            "GIT_SHALLOW_FILE", "GIT_REPLACE_REF_BASE",
            "GIT_LITERAL_PATHSPECS", "GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS", "GIT_ICASE_PATHSPECS",
        }:
            env.pop(key, None)
    if index_file is not None:
        env["GIT_INDEX_FILE"] = str(index_file)
    env.update({"GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C",
                "GIT_ASKPASS": "", "SSH_ASKPASS": "",
                "GIT_OPTIONAL_LOCKS": "0",
                "GIT_NO_REPLACE_OBJECTS": "1", "GIT_NO_LAZY_FETCH": "1",
                "GIT_LFS_SKIP_SMUDGE": "1", "GIT_LFS_SKIP_PUSH": "1"})
    env["SSH_ASKPASS_REQUIRE"] = "never"  # Let Git choose SSH; disable OpenSSH askpass.
    # Для локального анализа запрещаем даже неявные загрузки из promisor remote.
    # Это работает и в Git без поддержки GIT_NO_LAZY_FETCH.
    if path is not None and args[0] in {
        "status", "stash", "ls-files", "for-each-ref", "rev-parse", "symbolic-ref",
        "rev-list", "merge-base", "merge-tree", "ls-tree", "grep", "cat-file",
        "log", "diff", "show", "tag", "fsck",
    }:
        env["GIT_ALLOW_PROTOCOL"] = ""
    argv = (["git", "-C", str(path), "-c", "submodule.recurse=false"] + args) if path is not None else args
    if DISPLAY_MODE == 4:
        notes = []
        if index_file is not None:
            notes.append("временный индекс")
        if input_text is not None:
            notes.append("данные через stdin")
        if notes:
            say("  " + " · ".join(notes), "muted")
        say("  $ " + displayed_command(argv), "local")
    # Байтовый stdin сохраняет LF и NUL: text=True на Windows заменяет LF на CRLF.
    stream_options = {"text": True, "encoding": "utf-8", "errors": "replace"} if input_text is None else {}
    try:
        result = subprocess.run(argv, capture_output=True, env=env, timeout=limit,
                                input=input_text.encode("utf-8", "replace") if input_text is not None else None,
                                stdin=subprocess.DEVNULL if input_text is None else None,
                                start_new_session=os.name != "nt", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                                **stream_options)
    except subprocess.TimeoutExpired as exc:
        command_result(argv, None, ok, index_file is not None)
        raise SyncError(f"Таймаут {limit} с — {args[0]}. Проверьте состояние перед повтором.") from exc
    except OSError as exc:
        command_result(argv, None, ok, index_file is not None)
        raise SyncError(f"Не удалось запустить {args[0]}: {exc}") from exc
    if isinstance(result.stdout, bytes):
        result.stdout = result.stdout.decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n")
    if isinstance(result.stderr, bytes):
        result.stderr = result.stderr.decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n")
    command_result(argv, result.returncode, ok, index_file is not None)
    if result.returncode not in ok:
        detail = (result.stderr or result.stdout).strip()
        raise SyncError(clean_text(f"{args[0]}: {detail or 'код ' + str(result.returncode)}")[:3000])
    return result


def git(path: Path, *args: str) -> str:
    return command(list(args), path).stdout.strip()


def config(path: Path, key: str) -> str:
    return command(["config", "--get", key], path, (0, 1)).stdout.strip()


class GitHubRedirect(HTTPRedirectHandler):
    """Разрешать перенаправления только внутри открытого API GitHub по HTTPS."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if target.scheme != "https" or target.netloc != "api.github.com" or req.get_method() != "GET":
            raise SyncError("GitHub API перенаправил запрос за пределы разрешённого адреса.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def direct_api(endpoint: str, pages: bool = False):
    """Только чтение через HTTPS. Ссылки пагинации не определяют хост или путь."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "github-sync-python",
               "X-GitHub-Api-Version": "2026-03-10"}
    opener = build_opener(GitHubRedirect())
    url = "https://api.github.com/" + endpoint.lstrip("/")
    result = []
    page = 1
    while True:
        suffix = (("&" if "?" in url else "?") + f"page={page}") if page > 1 else ""
        try:
            with opener.open(Request(url + suffix, headers=headers), timeout=min(TIMEOUT, 20)) as response:
                data = json.load(response)
                links = response.headers.get("Link", "")
        except HTTPError as exc:
            status = exc.code
            exc.close()
            reason = {401: "нужна авторизация", 403: "недостаточно прав или исчерпан лимит",
                      404: "нет доступа или адрес не найден", 429: "достигнут лимит запросов"}
            raise SyncError(f"GitHub API — {reason.get(status, 'ошибка запроса')} (HTTP {status}).") from None
        except (URLError, OSError, HTTPException, ValueError):
            raise SyncError("Не удалось получить ответ GitHub API. Проверьте сеть и доступ к api.github.com.") from None
        if not pages:
            if not isinstance(data, dict):
                raise SyncError("GitHub API вернул неожиданный ответ.")
            return data
        if not isinstance(data, list):
            raise SyncError("GitHub API вернул некорректную страницу списка.")
        result.extend(data)
        if 'rel="next"' not in links:
            return result
        if not data or page >= 10000:
            raise SyncError("Не удалось полностью прочитать список GitHub.")
        page += 1


def api(endpoint: str, pages: bool = False):
    if API_MODE != "public":
        raise SyncError("Открытый каталог отключён.")
    return direct_api(endpoint, pages)


def github_host_options(host: str) -> list[tuple[str, str]]:
    """Проверяем SSH-псевдоним локально и сохраняем повторяющиеся IdentityFile."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", host):
        return []
    try:
        output = command([ssh_executable() or "ssh", "-G", "-o", "CanonicalizeHostname=no",
                          "-l", "git", "--", host], timeout=3).stdout
    except SyncError:
        return []
    options = [(p[0].lower(), p[1].strip()) for line in output.splitlines()
               if len(p := line.split(None, 1)) == 2]
    values = dict(options)
    hostname, port = values.get("hostname", "").lower(), values.get("port", "22")
    if (hostname == "github.com" and port in {"22", "443"}
            or hostname == "ssh.github.com" and port == "443"):
        return options
    return []


def ssh_github_host(host: str) -> bool:
    return host.lower() == "github.com" or bool(github_host_options(host))


def github_id(url: str) -> str | None:
    """GitHub HTTPS/SSH URL; SSH-псевдоним должен вести на сервер GitHub."""
    scp = re.fullmatch(r"(?:git@)?([A-Za-z0-9][A-Za-z0-9_.-]*):(.+)", url) if "://" not in url else None
    if scp:
        if not ssh_github_host(scp[1]):
            return None
        path = scp[2]
    else:
        try:
            parsed = urlsplit(url)
            if parsed.query or parsed.fragment or parsed.password or (parsed.port and parsed.port not in {22, 443}):
                return None
            if parsed.scheme == "https":
                if parsed.hostname != "github.com":
                    return None
            elif parsed.scheme == "ssh":
                if parsed.username not in {None, "git"} or not ssh_github_host(parsed.hostname or ""):
                    return None
            else:
                return None
            path = parsed.path.lstrip("/")
        except ValueError:
            return None
    path = path.rstrip("/")
    if path.endswith(".git"):
        path = path[:-4]
    parts = path.split("/")
    if len(parts) != 2 or not all(re.fullmatch(r"[A-Za-z0-9_.-]+", part) and part not in {".", ".."} for part in parts):
        return None
    return path.lower()


def owner_name(value: str) -> str:
    name = value.strip().lower()
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,37}[a-z0-9])?", name) or "--" in name:
        raise SyncError("Укажите логин или название организации GitHub без @, пробелов и адреса сайта.")
    return name


def configure_owner(owner: str) -> None:
    global OWNER, SETTINGS_PATH, API_MODE, SSH_ACTIVE
    OWNER = owner_name(owner)
    API_MODE, SSH_ACTIVE = "git", None
    SETTINGS_PATH = CONFIG_DIR / f"{OWNER}.json"


def project_remotes(path: Path, remotes: list[str]) -> dict[str, str]:
    """Один и тот же выбор адресов для поиска владельцев и проверки их проектов."""
    result = {}
    # GitHub origin имеет приоритет. Если он ведёт на другой сервис, ищем GitHub среди остальных.
    for remote in sorted(remotes, key=lambda name: name != "origin"):
        if not remote or remote.startswith("-") or not remote.isprintable():
            continue
        urls = remote_urls(path, remote)
        if len(urls) != 1:
            if remote == "origin":
                raise SyncError("У origin нет единственного адреса. Проверьте настройки Git.")
            continue
        if identity := github_id(urls[0]):
            result[remote] = identity
            if remote == "origin":
                break
    return result


@lesson_summary("Поиск владельцев")
def local_owners(root: Path, max_depth: int | None) -> tuple[set[str], list[str]]:
    paths, notices, _ = discover(root, max_depth)
    owners: set[str] = set()
    for path in paths:
        try:
            addresses = project_remotes(path, git(path, "remote").splitlines())
            for identity in addresses.values():
                owners.add(owner_name(identity.split("/", 1)[0]))
        except (SyncError, OSError) as exc:
            notices.append(f"Не удалось определить владельца для {path}. {exc}")
    return owners, notices


def detect_owner(root: Path, max_depth: int | None = None) -> str:
    owners, notices = local_owners(root, max_depth)
    if notices:
        raise SyncError("Поиск проектов неполный. Укажите --owner ИМЯ. " + notices[0])
    if not owners:
        raise SyncError("Не удалось определить владельца по Git remote. Укажите --owner ИМЯ.")
    if len(owners) != 1:
        names = ", ".join(sorted(owners))
        options = " или ".join(f"--owner {owner}" for owner in sorted(owners))
        raise SyncError(f"Найдено несколько владельцев: {names}. Добавьте {options}.")
    return owners.pop()


def scoped_id(value: str | None) -> bool:
    if not value:
        return False
    owner, _, name = value.partition("/")
    return owner == OWNER and name not in {".", ".."} and bool(re.fullmatch(r"[a-z0-9_.-]+", name))


def inventory() -> dict[str, dict]:
    rows = api(f"users/{OWNER}/repos?type=owner&per_page=100", pages=True)
    repos = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("full_name"), str):
            raise SyncError("GitHub вернул неполные данные каталога.")
        full = row["full_name"].lower()
        if scoped_id(full):
            repos[full] = row
    return repos


@dataclass(frozen=True)
class SSHConnection:
    owner: str
    host: str
    argv: tuple[str, ...]


def ssh_executable() -> str | None:
    if sys.platform == "darwin" and Path("/usr/bin/ssh").is_file():
        return "/usr/bin/ssh"  # Системный клиент Apple умеет обращаться к Связке ключей.
    if os.name == "nt":
        # Системный OpenSSH использует ключи из службы ssh-agent Windows.
        native = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "OpenSSH" / "ssh.exe"
        if native.is_file():
            return str(native)
    exe = shutil.which("ssh")
    if exe or os.name != "nt":
        return exe
    # У Git for Windows ssh.exe бывает установлен вне PATH.
    git_exe = shutil.which("git")
    if git_exe:
        bundled = Path(git_exe).resolve().parent.parent / "usr" / "bin" / "ssh.exe"
        if bundled.is_file():
            return str(bundled)
    return None


class SSHKeyError(SyncError):
    """Эту ошибку можно исправить выбором другого ключа для того же аккаунта."""


def ssh_failure(code: int, reply: str, connection: SSHConnection) -> SyncError:
    """Не выводим весь stderr, произвольные баннеры и данные конфигурации SSH."""
    detail = reply.casefold()
    prefix = f"SSH, код {code}. "
    if "host identification has changed" in detail:
        return SyncError(prefix + "Изменился ключ сервера. Остановитесь и сверьте отпечаток с данными GitHub.")
    if "host key verification failed" in detail or "host key is known" in detail:
        return SyncError(prefix + "Ключ сервера GitHub не подтверждён. Сверьте отпечаток перед первым входом. "
                         "https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints")
    if "could not resolve hostname" in detail or "name resolution" in detail:
        return SyncError(prefix + "Не удалось определить адрес GitHub. Проверьте сеть и DNS.")
    if any(error in detail for error in ("timed out", "connection refused", "connection closed",
                                         "connection reset", "network is unreachable", "no route to host")):
        return SyncError(prefix + "Соединение с GitHub прервано или заблокировано. Проверьте сеть и порт SSH.")
    if "bad permissions" in detail or "unprotected private key" in detail:
        return SSHKeyError(prefix + "OpenSSH отклонил права доступа к файлу ключа. Доступ должен быть только у владельца.")
    if "invalid format" in detail or "error in libcrypto" in detail:
        return SSHKeyError(prefix + "OpenSSH не смог прочитать формат ключа. Проверьте выбранный файл.")
    if "agent refused" in detail or "signing failed" in detail:
        reason = "Агент SSH не смог подписать запрос. Разблокируйте ключ и повторите проверку."
    elif "permission denied (publickey" in detail or "passphrase" in detail:
        reason = "Отказ в доступе по ключу (publickey). Ключ может быть заблокирован или не добавлен в GitHub."
    elif "too many authentication failures" in detail:
        return SSHKeyError(prefix + "Сервер отклонил несколько ключей. Выберите один файл из найденных.")
    elif code in (0, 1):
        return SyncError(prefix + "Ответ получен, но GitHub не подтвердил личный логин. Проверьте тип ключа.")
    else:
        # Показываем только тип ошибки клиента, не его полный вывод.
        types = ("bad configuration option", "no matching host key type", "no matching key exchange",
                 "no such identity", "kex_exchange_identification", "broken pipe", "operation not permitted")
        kind = next((s for s in types if s in detail), "нет подтверждения входа")
        return SyncError(prefix + f"{kind}. Проверьте настройки OpenSSH для {connection.host}.")
    if "-i" in connection.argv:
        key = connection.argv[connection.argv.index("-i") + 1]
        if sys.platform == "darwin":
            reason += f" Если у ключа есть парольная фраза, в Терминале выполните ssh-add {shlex.quote(key)}"
        elif os.name == "nt":
            reason += f' Для разблокировки в PowerShell выполните ssh-add "{key}"'
        else:
            reason += f" Для разблокировки выполните ssh-add {shlex.quote(key)}"
    return SSHKeyError(prefix + reason)


def connect_ssh(owner: str, profile: dict) -> SSHConnection:
    """По тому же маршруту, что у Git, проверяем ответ GitHub до обращения к проектам."""
    owner = owner_name(owner)
    exe = ssh_executable()
    if not exe:
        raise SyncError("OpenSSH не найден. Проверьте наличие ssh в PATH.")
    if not isinstance(profile, dict) or set(profile) - {"host", "key"}:
        raise SyncError("Проверьте настройки SSH выбранного владельца.")
    key = profile.get("key", "")
    host = profile.get("host", "github.com")
    if not isinstance(key, str) or not isinstance(host, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", host):
        raise SyncError("Некорректный путь к ключу или псевдоним SSH.")
    args = [Path(exe).as_posix(), "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
            "-o", "UpdateHostKeys=no", "-o", "PreferredAuthentications=publickey",
            "-o", "ClearAllForwardings=yes", "-o", "ForwardAgent=no", "-o", "ControlPath=none",
            "-o", "PermitLocalCommand=no", "-o", "ConnectTimeout=15"]
    if key:
        if host != "github.com" or not key.isprintable() or "%" in key or "\x00" in key:
            raise SyncError("Для пути к ключу используйте github.com. Для других адресов выберите SSH-псевдоним.")
        path = Path(key).expanduser()
        if (not path.is_absolute() or path.suffix.lower() == ".pub" or in_archive(path)
                or in_archive(path.resolve()) or not path.is_file()):
            raise SSHKeyError("Нужен путь к существующему закрытому ключу вне archive, без .pub.")
        # Не добавляем к выбранному ключу остальные IdentityFile из конфигурации OpenSSH.
        args += ["-F", "none", "-i", path.as_posix(), "-o", "IdentitiesOnly=yes"]
        if sys.platform == "darwin":
            # -F none также отключает UseKeychain из ~/.ssh/config. Возвращаем его только для этого файла.
            args += ["-o", "UseKeychain=yes"]
    elif not profile:
        candidate = f"github-{owner}"
        if ssh_github_host(candidate):
            host = candidate
    connection = SSHConnection(owner, host, tuple(args))
    verify_ssh_login(connection)
    return connection


def verify_ssh_login(connection: SSHConnection) -> None:
    # Один и тот же набор аргументов применяется для проверки и при работе Git.
    args, owner = connection.argv, connection.owner
    destination = f"git@{connection.host}"
    options = command([*args, "-G", "--", destination], timeout=5).stdout
    values = {p[0].lower(): p[1].strip().lower() for line in options.splitlines()
              if len(p := line.split(None, 1)) == 2}
    if (values.get("user") != "git" or
            (values.get("hostname"), values.get("port")) not in
            {("github.com", "22"), ("github.com", "443"), ("ssh.github.com", "443")}):
        raise SyncError("Этот адрес SSH не подтверждён как GitHub. Проверьте HostName, User и Port.")
    result = command([*args, "-T", "--", destination], ok=(0, 1, 255), timeout=18)
    reply = result.stdout + "\n" + result.stderr
    hello = re.search(r"^Hi ([a-zA-Z0-9-]+)! You've successfully authenticated,", reply, re.MULTILINE)
    if result.returncode not in (0, 1) or not hello:
        raise ssh_failure(result.returncode, reply, connection)
    if hello[1].lower() != owner:
        raise SSHKeyError(f"Ключ принадлежит {hello[1]}, выбран {owner}. Проекты не запрашивались.")


def ssh_label(profile: dict) -> str:
    return profile.get("key") or profile.get("host") or "настройки OpenSSH"


def ssh_choices(owner: str, profiles: dict[str, dict]) -> tuple[list[dict], list[dict]]:
    """Сначала связанные с логином адреса, затем ключи GitHub. Содержимое ключей не читаем."""
    owner = owner_name(owner)
    home = Path.home()
    folder = home / ".ssh"
    preferred: list[dict] = []
    files: list[dict] = []
    used = set()

    def key_path(value: str) -> Path | None:
        if not value or not value.isprintable() or "%" in value:
            return None
        try:
            path = Path(value).expanduser()
            if (not path.is_absolute() or path.name.startswith(".") or path.suffix.lower() in
                    {".pub", ".bak", ".old", ".txt", ".json", ".conf", ".log", ".tmp", ".swp"}
                    or path.name.lower().startswith(("config", "known_hosts", "authorized_keys"))
                    or in_archive(path) or path.is_symlink() or in_archive(path.resolve()) or not path.is_file()):
                return None
            return path.resolve()
        except (OSError, ValueError, RuntimeError):
            return None

    for login, profile in profiles.items():
        if login != owner and (path := key_path(profile.get("key", ""))):
            used.add(path)
    current = profiles.get(owner, {})
    candidates: dict[Path, int] = {}

    def consider(path: Path, rank: int) -> None:
        if path not in used:
            candidates[path] = min(rank, candidates.get(path, rank))

    if path := key_path(current.get("key", "")):
        consider(path, 0)
    if current.get("host"):
        preferred.append(current)
    # -G выводит итоговые настройки, в том числе пути вне ~/.ssh. К серверу не подключаемся.
    for host in (f"github-{owner}", "github.com"):
        options = github_host_options(host)
        if not options:
            continue
        if host != "github.com" and {"host": host} not in preferred:
            preferred.append({"host": host})
        for field, value in options:
            if field == "identityfile" and (path := key_path(value)):
                consider(path, 1 if host != "github.com" else 3)
    try:
        if not folder.is_symlink() and not in_archive(folder.resolve()):
            with os.scandir(folder) as entries:
                for entry in entries:
                    name = entry.name.lower()
                    if name.endswith(".pub") or not entry.is_file(follow_symlinks=False):
                        continue
                    account = owner in re.split(r"[._]+", name) or name == f"github-{owner}"
                    github = name in {"github", "github_key", "id_github", "github_ed25519", "id_ed25519_github"}
                    standard = name in {"id_ed25519", "id_rsa", "id_ecdsa", "id_ed25519_sk", "id_ecdsa_sk"}
                    if not (github or standard or name.startswith("github") or Path(entry.path + ".pub").is_file()):
                        continue
                    if path := key_path(entry.path):
                        # Произвольные пары *.pub могут быть от других серверов. Их выбирают только вручную.
                        consider(path, 1 if account else 2 if github else 4 if standard else 5)
    except FileNotFoundError:
        pass
    except OSError:
        say("  Не удалось просмотреть ~/.ssh. Доступны пути из настроек OpenSSH.", "warning")

    for path, rank in sorted(candidates.items(), key=lambda item: (item[1], str(item[0]).casefold())):
        value = "~/" + path.relative_to(home).as_posix() if path.is_relative_to(home) else str(path)
        profile = {"key": value}
        files.append(profile)
        if rank < 5:
            if rank == 0:
                preferred.insert(0, profile)
            else:
                preferred.append(profile)
    if {"host": "github.com"} not in preferred:
        preferred.append({"host": "github.com"})
    return preferred, files


def auto_ssh(owner: str, profiles: dict[str, dict]) -> tuple[dict, SSHConnection]:
    """Проверка ограничена тремя вариантами. Ошибка сервера или сети останавливает поиск."""
    choices, _ = ssh_choices(owner, profiles)
    for profile in choices[:3]:
        say(f"  Проверяю SSH для {owner} — {ssh_label(profile)}…", "muted")
        try:
            return profile, connect_ssh(owner, profile)
        except SSHKeyError as exc:
            say(f"  • {exc}", "warning")
    raise SyncError("Подходящий ключ не подтверждён. Выберите файл из найденных или проверьте ssh-agent.")


def start_ssh(*, interactive: bool = False) -> str:
    global SSH_ACTIVE
    SSH_ACTIVE = None
    try:
        profiles = account_data()[1]
        # Сохранённый ключ не подменяем без явного выбора. Для нового логина ищем автоматически.
        if OWNER in profiles:
            profile = profiles[OWNER]
            say(f"  SSH для {OWNER} — {ssh_label(profile)}", "muted")
            SSH_ACTIVE = connect_ssh(OWNER, profile)
        else:
            _, SSH_ACTIVE = auto_ssh(OWNER, profiles)
    except (SyncError, OSError, RuntimeError) as exc:
        message = f"SSH для {OWNER} недоступен. {exc}"
        if interactive:
            say(f"  ! {message}", "error")
            try:
                SSH_ACTIVE = configure_ssh(OWNER, back="Продолжить только локально")
            except (SyncError, OSError) as error:
                return f"{message} {error}"
        if SSH_ACTIVE is None:
            return f"{message} Выберите «Настроить SSH для аккаунта» при запуске."
    say(f"  ✓ SSH — GitHub подтвердил логин {OWNER} через {SSH_ACTIVE.host}.", "ok")
    return ""


def github_url(identity: str) -> str:
    if SSH_ACTIVE is None or SSH_ACTIVE.owner != OWNER or not scoped_id(identity):
        raise SyncError("Нет подтверждённого SSH-подключения для этого владельца.")
    return f"git@{SSH_ACTIVE.host}:{identity}.git"


def ssh_url(identity: str, path: Path | None = None, *, push: bool = False) -> str:
    """Проверяем Git-подстановки и используем явный SSH-адрес без смены origin."""
    url = github_url(identity)
    if push:
        if path is None or SSH_ACTIVE is None:
            raise SyncError("Отправка требует проверки SSH в выбранном проекте.")
        verify_ssh_login(SSH_ACTIVE)
    if path is None:
        actual = command(["git", "ls-remote", "--get-url", url]).stdout.strip()
    else:
        actual = git(path, "ls-remote", "--get-url", url)
    if actual != url:
        raise SyncError("Git подменяет SSH-адрес. Проверьте правила insteadOf.")
    if push:
        # remote get-url требует локально записанный remote. remote -v учитывает
        # и адрес из -c, раскрывая правила Git без записи настроек и подключения.
        probe = "github-sync-" + RUN_ID
        listing = git(path, "-c", f"remote.{probe}.url={url}", "remote", "-v")
        matches = []
        for line in listing.splitlines():
            name, _, entry = line.partition("\t")
            if name == url:
                raise SyncError("Имя remote совпадает с SSH-адресом. Отправка отменена.")
            if name == probe:
                matches.append(entry)
        if matches != [f"{url} (fetch)", f"{url} (push)"]:
            raise SyncError("Git не подтвердил единственный SSH-адрес отправки. Проверьте pushInsteadOf.")
    return url


def open_catalog(force_git: bool) -> tuple[dict[str, dict], str]:
    global API_MODE
    API_MODE = "git" if force_git else "public"
    if force_git:
        return {}, "Включён режим только SSH."
    try:
        return inventory(), ""
    except SyncError as exc:
        API_MODE = "git"
        return {}, f"Открытый каталог недоступен. {exc}"


def in_archive(path: Path, root: Path | None = None) -> bool:
    """Исключаем только <корень проектов>/archive и всё под ним."""
    base = PROJECTS_ROOT if root is None else root.absolute()
    try:
        parts = Path(os.path.abspath(path)).relative_to(base).parts
    except ValueError:  # Внешний путь, в том числе на другом диске.
        return False
    return bool(parts) and parts[0].casefold() == ARCHIVE


def archived_git_dir(folder: Path, root: Path | None = None) -> bool:
    """У рабочей копии вне архива общая база Git может находиться в архиве."""
    marker = folder / ".git"
    gitdir = marker.resolve()
    if in_archive(gitdir, root):
        return True
    if marker.is_file():
        with marker.open("rb") as handle:
            line = os.fsdecode(handle.readline(8192)).rstrip("\r\n")
        if line.startswith("gitdir: "):
            gitdir = (folder / line[8:]).resolve()
            if in_archive(gitdir, root):
                return True
    common = gitdir / "commondir"
    if common.is_file():
        target = os.fsdecode(common.read_bytes()).rstrip("\r\n")
        return in_archive((gitdir / target).resolve(), root)
    return False


def discover(root: Path, max_depth: int | None = None,
             archived_names: set[str] | None = None) -> tuple[list[Path], list[str], list[str]]:
    resolved_root = root.resolve()
    if in_archive(root) or in_archive(resolved_root):
        raise SyncError("Папка archive и все ее подпапки исключены из поиска")
    found: list[Path] = []
    notices: list[str] = []
    plain: set[str] = set()
    pending = [(root, 0, "")]
    while pending:
        folder, depth, top = pending.pop()
        try:
            marker = folder / ".git"
            if marker.is_symlink() or marker.exists():
                plain.discard(top)
                if not archived_git_dir(folder, resolved_root):
                    found.append(folder)
                continue
            if (folder / "HEAD").is_file() and (folder / "objects").is_dir() and (folder / "config").is_file():
                notices.append(f"Bare-репозиторий пропущен: {folder}")
                plain.discard(top)
                continue
            with os.scandir(folder) as entries:
                for entry in entries:
                    if not entry.is_dir(follow_symlinks=False):
                        continue
                    child = Path(entry.path)
                    if depth == 0 and entry.name.casefold() == ARCHIVE:
                        if archived_names is not None:
                            # Только имена, без обхода проектов или чтения их .git.
                            try:
                                with os.scandir(child) as archived:
                                    archived_names.update(item.name.casefold() for item in archived
                                                          if item.is_dir(follow_symlinks=False))
                            except OSError as exc:
                                notices.append(f"Не удалось получить список имен в archive: {exc}")
                        continue
                    if max_depth is not None and depth >= max_depth:
                        notices.append(f"Достигнут --depth {max_depth}, содержимое не проверено: {child}")
                        plain.discard(top)
                        continue
                    if not depth:
                        plain.add(str(child))
                    pending.append((child, depth + 1, top or str(child)))
        except OSError as exc:
            notices.append(f"Нет доступа: {folder}: {exc}")
            plain.discard(top)
    return sorted(found), notices, sorted(plain)


def remote_urls(path: Path, remote: str, push: bool = False) -> list[str]:
    return git(path, "remote", "get-url", *( ["--push"] if push else [] ), "--all", remote).splitlines()


def select_remote(path: Path, remotes: list[str]) -> tuple[str, str, list[str]]:
    if not remotes:
        return "", "", ["Нет remote. Связь с GitHub не установлена."]
    addresses = project_remotes(path, remotes)
    candidates = {remote: identity for remote, identity in addresses.items() if scoped_id(identity)}
    if not candidates:
        return "", "", [f"Нет однозначного адреса GitHub для {OWNER}. Другие владельцы не опрашивались."]
    if "origin" in candidates:
        chosen = "origin"
    elif len(set(candidates.values())) == 1:
        chosen = sorted(candidates)[0]
    else:
        raise SyncError(f"Несколько разных репозиториев {OWNER} в remotes. Нужен однозначный origin.")
    notes = [f"Другие remotes не опрашивались: {', '.join(r for r in remotes if r != chosen)}"] if len(remotes) > 1 else []
    return chosen, candidates[chosen], notes


def check_destination(path: Path, remote: str, expected: str, push: bool = False) -> None:
    urls = remote_urls(path, remote, push)
    if len(urls) != 1 or github_id(urls[0]) != expected or not scoped_id(expected):
        raise SyncError(f"Адрес remote изменился/неоднозначен или ведет за пределы {OWNER}; действие запрещено")
    # Git применяет insteadOf/pushInsteadOf, а HTTP может следовать redirect.
    # get-url уже раскрывает rewrite; запрещаем HTTP redirects за пределы URL.
    if push and config(path, f"remote.{remote}.mirror").lower() == "true":
        raise SyncError("remote настроен как mirror; push запрещен")


@dataclass
class Branch:
    name: str
    local: str = ""
    remote_name: str = ""
    remote: str = ""
    ahead: int | None = None
    behind: int | None = None
    state: str = "unknown"
    conflict_files: list[str] = field(default_factory=list)
    note: str = ""


@dataclass
class UpdateTrial:
    modules: bool = False
    fingerprint: str = ""
    conflicts: list[str] = field(default_factory=list)
    error: str = ""
    combinable: list[str] = field(default_factory=list)


@dataclass
class Repo:
    path: str
    identity: str = ""
    remote: str = ""
    notes: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    branches: list[Branch] = field(default_factory=list)
    dirty: list[str] | None = None
    blockers: list[str] = field(default_factory=list)
    current: str | None = None
    stash_count: int | None = None
    tags: list[str] = field(default_factory=list)
    fetched: bool = False
    unlinked: bool = False
    remote_identity: str = ""
    comparison: str | None = None
    tags_checked: bool = False
    tag_pairs: dict[str, tuple[str, str]] = field(default_factory=dict)
    remembered: list[str] = field(default_factory=list)
    readonly: bool = False
    ignored: list[str] = field(default_factory=list)
    fetch_prefix: str = ""
    git_only: bool = False
    trial: UpdateTrial | None = None


@dataclass(frozen=True)
class FileEdit:
    code: str
    name: str
    source: str = ""

    @property
    def line(self) -> str:
        return self.code + " " + self.name + (" <- " + self.source if self.source else "")

    @property
    def paths(self) -> tuple[str, ...]:
        return (self.source, self.name) if "R" in self.code else (self.name,)

    @property
    def staged(self) -> bool:
        return self.code[0] not in {" ", "?"}


def file_edits(path: Path) -> list[FileEdit]:
    # У rename исходное имя идёт отдельной записью. Не разбираем строку для показа.
    tokens = iter(command(["status", "--porcelain=v1", "-z", "--untracked-files=all",
                           "--ignore-submodules=none"], path).stdout.split("\0"))
    edits = []
    for token in tokens:
        if not token:
            continue
        code = token[:2]
        source = next(tokens, "") if "R" in code or "C" in code else ""
        edits.append(FileEdit(code, token[3:], source))
    return edits


def status_files(path: Path) -> list[str]:
    return [edit.line for edit in file_edits(path)]


def worktrees(path: Path) -> dict[str, str]:
    result = {}
    location = ""
    for item in command(["worktree", "list", "--porcelain", "-z"], path).stdout.split("\0"):
        if item.startswith("worktree "):
            location = item[9:]
        elif item.startswith("branch "):
            result[item[7:]] = location
    return result


def worktree_registered_at(registered: dict[str, str], branch: str | None, folder: Path) -> bool:
    value = registered.get("refs/heads/" + branch) if branch else None
    # Git for Windows печатает '/', а Path использует '\\'. Сравниваем сами пути.
    return bool(value and Path(value).is_absolute() and Path(value).resolve() == folder.resolve())


SUBMODULES = "В проекте есть вложенные репозитории Git (submodules). Их нужно проверять отдельно."
PARTIAL = "Это частичная копия (partial clone). Git скачивает содержимое некоторых файлов по запросу."
SHALLOW = "Скачана только часть истории коммитов (shallow clone)."


def blockers(path: Path) -> list[str]:
    result = []
    for name in ("MERGE_HEAD", "rebase-merge", "rebase-apply", "CHERRY_PICK_HEAD", "REVERT_HEAD", "sequencer", "BISECT_START"):
        target = Path(git(path, "rev-parse", "--git-path", name))
        if not target.is_absolute():
            target = path / target
        if target.exists():
            result.append(f"незавершенная операция {name}")
    if git(path, "rev-parse", "--is-shallow-repository") == "true":
        result.append(SHALLOW)
    if config(path, "core.sparseCheckout").lower() == "true":
        result.append("В рабочую папку выгружена только часть файлов (sparse checkout).")
    tracked = command(["ls-files", "--stage"], path).stdout
    if any(line.startswith("160000 ") for line in tracked.splitlines()):
        result.append(SUBMODULES)
    elif (path / ".gitmodules").exists():
        result.append("Найден файл настроек подмодулей .gitmodules. Проверьте его перед обновлением.")
    return result


def partial_clone(path: Path) -> bool:
    settings = command(["config", "--bool", "--get-regexp", r"^remote\..*\.promisor$"],
                       path, (0, 1)).stdout
    return bool(config(path, "extensions.partialClone") or
                any(line.endswith(" true") for line in settings.splitlines()) or
                command(["config", "--get-regexp", r"^remote\..*\.partialclonefilter$"],
                        path, (0, 1)).stdout.strip())


def special_tree(path: Path, sha: str) -> list[str]:
    reasons = []
    settings = git(path, "ls-tree", "--name-only", sha, "--", ".gitmodules", ".lfsconfig").splitlines()
    if ".gitmodules" in settings or "160000" in git(path, "ls-tree", "-r", "--format=%(objectmode)", sha).splitlines():
        reasons.append(SUBMODULES)
    lfs = command(["grep", "-I", "-l", "-F", "-e", "filter=lfs", sha, "--", ":(glob)**/.gitattributes"], path, (0, 1)).stdout.strip()
    if lfs or ".lfsconfig" in settings:
        reasons.append("Обнаружены настройки Git LFS. Файлы LFS требуют отдельной проверки.")
    return reasons


def submodule_ff_safe(path: Path, old: str, new: str) -> bool:
    """Проверяем изменения указателей подмодулей и их настроек между снимками."""
    if not old or not new:
        return False
    # Без поиска переименований у каждой записи один путь, даже с пробелами и табуляцией.
    raw = command(["diff", "--raw", "-z", "--no-renames", "--no-ext-diff", "--no-textconv",
                   "--ignore-submodules=none", old, new, "--"], path).stdout.split("\0")
    if raw.pop() or len(raw) % 2:
        return False
    for i in range(0, len(raw), 2):
        fields = raw[i].split()
        if (len(fields) != 5 or fields[0] == ":160000" or fields[1] == "160000"
                or raw[i + 1].rsplit("/", 1)[-1].casefold() == ".gitmodules"):
            return False
    return True


def export_patch(path: Path, target: Path, *args: str) -> str:
    # Git пишет байты напрямую, без преобразования кодировки и переводов строк Python.
    git(path, "diff", "--binary", "--full-index", "--no-color", "--no-renames", "--no-ext-diff",
        "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/", "--no-relative",
        f"--output={target}", *args, "--")
    return hashlib.sha256(target.read_bytes()).hexdigest()


def combined_insertions(scratch: Path, versions: dict[str, tuple[str, str]]) -> str | None:
    """Обе стороны вставили по блоку в одну точку. Замена или удаление недопустимы."""
    if set(versions) != {"1", "2", "3"} or len({mode for mode, _ in versions.values()}) != 1:
        return None
    texts = []
    for stage in ("1", "2", "3"):
        oid = versions[stage][1]
        if int(git(scratch, "cat-file", "-s", oid)) > 1024 * 1024:
            return None
        data = command(["cat-file", "blob", oid], scratch).stdout
        if ("\0" in data or "\ufffd" in data or not data.endswith("\n")
                or command(["hash-object", "--stdin"], scratch, input_text=data).stdout.strip() != oid):
            return None
        texts.append(data.splitlines(keepends=True))
    base, github, local = texts
    offsets, additions = [], []
    for lines in (github, local):
        length = len(lines) - len(base)
        if length <= 0:
            return None
        pos = next((i for i, line in enumerate(base) if lines[i] != line), len(base))
        if lines[pos + length:] != base[pos:]:
            return None
        offsets.append(pos)
        additions.append(lines[pos:pos + length])
    if offsets[0] != offsets[1] or additions[0] == additions[1]:
        return None
    pos = offsets[0]
    return "".join(base[:pos] + additions[0] + additions[1] + base[pos:])


def trial_edits(row: Repo, b: Branch, scratch: Path, choices: dict[str, str] | None = None) -> UpdateTrial:
    """Применяем правки к входящему дереву в собственном индексе и базе объектов."""
    path = Path(row.path)
    edits = scratch / "local.patch"
    fingerprint = export_patch(path, edits)
    if not edits.stat().st_size:
        raise SyncError("Правки изменились. Повторите проверку.")
    objects = Path(git(path, "rev-parse", "--path-format=absolute", "--git-path", "objects")).resolve()
    if in_archive(objects) or not objects.is_dir() or "\n" in str(objects) or "\r" in str(objects):
        raise SyncError("Не удалось проверить путь к объектам Git.")
    fmt = git(path, "rev-parse", "--show-object-format")
    git(scratch, "init", "--quiet", "--template=", f"--object-format={fmt}", ".")
    # Исходные объекты доступны только для чтения. Новые объекты остаются в scratch.
    (scratch / ".git/objects/info/alternates").write_bytes(os.fsencode(objects.as_posix()) + b"\n")
    git(scratch, "read-tree", b.remote)
    # При удалении/переименовании git apply может отказать без записей о конфликте.
    incoming = command(["ls-files", "--stage", "-z"], scratch).stdout.split("\0")
    regular = {line.partition("\t")[2] for line in incoming if line.startswith(("100644 ", "100755 "))}
    missing = sorted(line[3:] for line in row.dirty if line[3:] not in regular)
    if missing:
        return UpdateTrial(fingerprint=fingerprint, conflicts=missing,
                           error="На GitHub файл удалён, переименован или сменил тип. Проверьте его вручную.")
    applied = command(["apply", "--cached", "--3way", "--whitespace=nowarn", str(edits)], scratch, (0, 1))
    unresolved = command(["ls-files", "-u", "-z"], scratch).stdout.split("\0")
    stages: dict[str, dict[str, tuple[str, str]]] = {}
    for entry in filter(None, unresolved):
        info, _, name = entry.partition("\t")
        mode, oid, stage = info.split()
        if "\ufffd" in name or not name or mode not in {"100644", "100755"}:
            raise SyncError("Неоднозначный путь или тип файла. Проверьте правки вручную.")
        stages.setdefault(name, {})[stage] = mode, oid
    if applied.returncode and not stages:
        raise SyncError("Не удалось применить правки в пробной копии. Проверьте файлы в пункте 2.")
    trial = UpdateTrial(fingerprint=fingerprint, conflicts=sorted(stages))
    combined = {}
    for name, versions in stages.items():
        result = combined_insertions(scratch, versions)
        if result is not None:
            combined[name] = result
    trial.combinable = sorted(combined)
    if stages and choices is None:
        return trial
    if set(choices or {}) != set(stages):
        raise SyncError("Список конфликтов изменился. Повторите проверку.")
    for name, versions in stages.items():
        # Временный индекс основан на GitHub (2), сверху накладываются локальные правки (3).
        if choices[name] == "both" and name in combined:
            oid = command(["hash-object", "-w", "--stdin"], scratch, input_text=combined[name]).stdout.strip()
            git(scratch, "update-index", "--cacheinfo", versions["2"][0], oid, name)
            continue
        stage = {"github": "2", "local": "3"}.get(choices[name])
        if stage not in versions:
            raise SyncError("Нужна ручная проверка удалённого или переименованного файла.")
        mode, oid = versions[stage]
        git(scratch, "update-index", "--cacheinfo", mode, oid, name)
    if git(scratch, "ls-files", "-u"):
        raise SyncError("Пробное объединение не закончено.")
    export_patch(scratch, scratch / "merged.patch", "--cached", b.remote)
    return trial


def check_incoming(row: Repo) -> None:
    """Исключения только для fast-forward текущей ветки. Остальные действия по-прежнему закрыты."""
    row.trial = None
    b = active_branch(row)
    if (not b or b.state != "behind" or not b.remote or not row.fetched or row.errors
            or row.readonly or row.unlinked or row.dirty is None
            or any(reason != SUBMODULES for reason in row.blockers)):
        return
    path = Path(row.path)
    try:
        if SUBMODULES in row.blockers:
            if row.dirty or not submodule_ff_safe(path, b.local, b.remote):
                raise SyncError("Есть локальные правки или обновление затрагивает подмодули. Проверьте их отдельно.")
            row.trial = UpdateTrial(modules=True)
        elif row.dirty:
            if (not (path / ".git").is_dir() or (path / ".git").is_symlink()
                    or any(not line.startswith(" M ") or "\ufffd" in line or "\n" in line
                           or (path / line[3:]).is_symlink() or not (path / line[3:]).is_file()
                           or Path(line[3:]).name.casefold() in {".gitmodules", ".gitattributes", ".lfsconfig"}
                           for line in row.dirty)):
                raise SyncError("Автоперенос доступен только для правок обычных файлов вне индекса. См. пункт 2.")
            stats = command(["diff", "--numstat", "-z", "--no-ext-diff", "--no-textconv"], path).stdout
            if any(line.startswith("-\t-\t") for line in stats.split("\0")):
                raise SyncError("Есть двоичные правки. Сначала разберите их в пункте 2.")
            with tempfile.TemporaryDirectory(prefix="github-sync-trial-") as tmp:
                row.trial = trial_edits(row, b, Path(tmp).resolve())
    except (OSError, SyncError) as exc:
        row.trial = UpdateTrial(error=str(exc))


def refs(path: Path, prefix: str) -> dict[str, str]:
    output = git(path, "for-each-ref", "--format=%(refname)%00%(objectname)", prefix + "/")
    return {line.split("\0")[0][len(prefix)+1:]: line.split("\0")[1] for line in output.splitlines()}


def probe_merge(path: Path, left: str, right: str) -> tuple[str, list[str]]:
    base = command(["merge-base", left, right], path, (0, 1)).stdout.strip()
    if not base:
        return "unrelated", []
    result = command(["merge-tree", "--write-tree", "--name-only", left, right], path, (0, 1))
    if result.returncode == 0:
        return "diverged-clean", []
    lines = result.stdout.splitlines()
    files = []
    for line in lines[1:]:
        if not line:
            break
        files.append(line)
    return "conflict", files


def current_branch(path: Path) -> str:
    # --short может вернуть heads/имя, если существует одноименный тег.
    full_name = command(["symbolic-ref", "--quiet", "HEAD"], path, (0, 1)).stdout.strip()
    return full_name.removeprefix("refs/heads/")


class CatalogLookupError(SyncError):
    """Нет метаданных API. Сохраняем возможность опросить исходный адрес через Git."""


def resolve_repository(row: Repo, catalog: dict[str, dict]) -> dict:
    """Старый адрес может перенаправлять на новое имя того же репозитория."""
    if row.identity in catalog:
        return catalog[row.identity]
    try:
        meta = api(f"repos/{row.identity}")
    except SyncError as exc:
        raise CatalogLookupError(f"GitHub не подтвердил доступ к {row.identity}. "
                        f"Существование репозитория не подтверждено. {exc}") from exc
    actual = str(meta.get("full_name", "")).lower()
    if not scoped_id(actual):
        raise SyncError(f"Адрес больше не указывает на подтвержденный репозиторий {OWNER}. Проверка остановлена.")
    if actual != row.identity:
        if not meta.get("id") or catalog.get(actual, {}).get("id") != meta["id"]:
            raise SyncError("GitHub вернул другое имя. Не удалось подтвердить совпадение ID репозитория.")
        row.notes.append(f"GitHub подтвердил переименование {row.identity} → {actual}.")
        hint = ("Обновить его можно в пункте 8 меню." if OWNER == "rvburov" and row.remote == "origin"
                else "Обновите его перед синхронизацией.")
        row.blockers.append(f"В Git у {row.remote} остался старый адрес. {hint}")
        row.identity = actual
    catalog[actual] = meta
    return meta


def advertised_refs(row: Repo) -> tuple[dict[str, str], dict[str, str]]:
    """Читаем только опубликованные ветки и теги без догрузки неполной истории."""
    path = Path(row.path)
    check_destination(path, row.remote, row.remote_identity)
    return fetch_ssh_refs(row.identity, path)


def fetch_ssh_refs(identity: str, path: Path | None = None) -> tuple[dict[str, str], dict[str, str]]:
    url = ssh_url(identity, path)
    args = ["ls-remote", "--refs", "--heads", "--tags", "--", url]
    data = git(path, *args) if path is not None else command(["git", *args]).stdout
    heads, tags = {}, {}
    for line in data.splitlines():
        match = re.fullmatch(r"([0-9a-f]{40}|[0-9a-f]{64})\trefs/(heads|tags)/(.+)", line)
        if not match:
            raise SyncError("Git вернул неожиданные данные веток или тегов.")
        oid, kind, name = match.groups()
        result = heads if kind == "heads" else tags
        if name in result:
            raise SyncError("Сервер вернул повторяющееся имя ветки или тега.")
        result[name] = oid
    return heads, tags


def missing_refs(row: Repo, kind: str) -> dict[str, str]:
    if not row.fetch_prefix or not row.fetched:
        return {}
    path = Path(row.path)
    if kind == "heads":
        return {b.name: b.remote for b in visible_branches(row)
                if b.state == "remote-only" and b.name == b.remote_name and b.remote and not b.local}
    if kind != "tags" or not row.tags_checked or not row.tags:
        return {}
    local = refs(path, "refs/tags")
    return {name: sha for name, sha in refs(path, row.fetch_prefix + "/tags").items() if name not in local}


def tracking_change(row: Repo) -> tuple[str, str, str] | None:
    """Стандартная отслеживаемая ветка, без произвольных refspec и перемотки назад."""
    b = active_branch(row)
    if (not b or not b.remote or not b.remote_name or not row.remote or not row.fetch_prefix
            or not row.fetched or not scoped_id(row.identity) or row.identity != row.remote_identity
            or row.errors or row.readonly or row.unlinked or b.state not in {"behind", "equal", "ahead"}):
        return None
    path = Path(row.path)
    if path.resolve() != path or in_archive(path) or archived_git_dir(path) or (path / ".git").is_symlink():
        return None
    ref = f"refs/remotes/{row.remote}/{b.remote_name}"
    if b.remote_name == "HEAD" or current_branch(path) != b.name:
        return None
    data = git(path, "for-each-ref",
               "--format=%(refname)%00%(objectname)%00%(upstream)%00%(upstream:remotename)%00%(upstream:remoteref)",
               "refs/heads/" + b.name)
    if data.split("\0") != ["refs/heads/" + b.name, b.local, ref, row.remote, "refs/heads/" + b.remote_name]:
        return None
    current = git(path, "for-each-ref", "--format=%(refname)%00%(objectname)%00%(symref)", ref).split("\0")
    if len(current) != 3 or current[0] != ref or current[2] or current[1] == b.remote:
        return None
    if not _merged_into(path, current[1], b.remote):
        raise SyncError("Старый указатель не является предком. Перезапись запрещена.")
    return ref, current[1], b.remote


def refresh_tracking(row: Repo, planned: tuple[str, str, str]) -> None:
    ref, old, target = planned
    path = Path(row.path)
    b = active_branch(row)
    if (not b or tracking_change(row) != planned or partial_clone(path)
            or any(reason != SUBMODULES for reason in blockers(path))
            or refs(path, row.fetch_prefix + "/heads").get(b.remote_name) != target
            or remote_sha(row, b.remote_name) != target or tracking_change(row) != planned):
        raise SyncError("Сведения изменились. Повторите проверку.")
    check_destination(path, row.remote, row.identity)
    git(path, "update-ref", "--no-deref", "-m", "github-sync: refresh upstream", ref, target, old)
    if git(path, "rev-parse", "--verify", ref) != target:
        raise SyncError("Указатель изменился во время обновления.")


def create_missing_refs(row: Repo, kind: str, selected: dict[str, str]) -> None:
    """Только create в одной транзакции. Не меняет HEAD, индекс, файлы и существующие ссылки."""
    path = Path(row.path)
    if (kind not in {"heads", "tags"} or not selected or not row.fetched or not row.fetch_prefix
            or not scoped_id(row.identity) or row.remote_identity != row.identity or row.readonly
            or row.unlinked or row.errors or row.dirty is None or not row.current
            or any(x != SUBMODULES for x in row.blockers) or in_archive(path.resolve())
            or archived_git_dir(path) or path != path.resolve() or (path / ".git").is_symlink()
            or Path(git(path, "rev-parse", "--show-toplevel")).resolve() != path):
        raise SyncError("Для получения нужна проверенная копия выбранного владельца.")
    check_destination(path, row.remote, row.identity)
    heads, tags = fetch_ssh_refs(row.identity, path)
    remote = heads if kind == "heads" else tags
    snapshot = refs(path, row.fetch_prefix + "/" + kind)
    candidates = missing_refs(row, kind)
    if (partial_clone(path) or any(x != SUBMODULES for x in blockers(path))
            or current_branch(path) != row.current or status_files(path) != row.dirty):
        raise SyncError("Состояние папки изменилось. Повторите проверку.")
    occupied = worktrees(path)
    prefix = "refs/" + kind + "/"
    names = {name.casefold() for name in refs(path, prefix[:-1])}
    commands = []
    for name, oid in selected.items():
        ref = prefix + name
        if (not name or not name.isprintable() or "\ufffd" in name or name.casefold() in names
                or ref in occupied or (kind == "heads" and name == row.current)
                or not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", oid)
                or not all(table.get(name) == oid for table in (remote, snapshot, candidates))):
            raise SyncError(f"Имя занято или данные изменились — {name}. Повторите проверку.")
        git(path, "check-ref-format", ref)
        if kind == "heads":
            git(path, "check-ref-format", "--branch", name)
            git(path, "cat-file", "-e", oid + "^{commit}")
        else:
            git(path, "cat-file", "-e", oid)
        names.add(name.casefold())
        commands.append(f"create {ref} {oid}")
    check_destination(path, row.remote, row.identity)
    command(["update-ref", "--no-deref", "--stdin"], path, input_text="\n".join(commands) + "\n")
    after = refs(path, prefix[:-1])
    if any(after.get(name) != oid for name, oid in selected.items()):
        raise SyncError("После операции набор ссылок изменился. Проверьте проект.")
    say(f"  ✓ {row.identity} — добавлено {len(selected)}. Рабочие файлы не менялись.", "ok")


def compare_tags(row: Repo, remote_tags: dict[str, str]) -> None:
    try:
        local_tags = refs(Path(row.path), "refs/tags")
        for name in sorted(set(local_tags) | set(remote_tags)):
            if local_tags.get(name) != remote_tags.get(name):
                label = "только GitHub" if name not in local_tags else "только локально" if name not in remote_tags else "разные SHA"
                row.tags.append(f"{name}: {label}")
                row.tag_pairs[name] = (local_tags.get(name, ""), remote_tags.get(name, ""))
        row.tags_checked = True
    except (SyncError, KeyError, TypeError) as exc:
        row.errors.append(f"Не удалось сравнить теги. {exc}")


def commit_counts(row: Repo, branch: Branch) -> tuple[int, int]:
    """Всегда возвращает сначала число местных коммитов, затем серверных."""
    if branch.local == branch.remote:
        return 0, 0
    pair = f"{branch.local}...{branch.remote}"
    if SHALLOW not in row.blockers:
        try:
            left, right = git(Path(row.path), "rev-list", "--left-right", "--count", pair).split()
            return int(left), int(right)
        except (SyncError, ValueError) as exc:
            if row.comparison != "git-refs" or row.git_only:
                raise SyncError("В локальной истории недостаточно данных для сравнения.") from exc
    if row.comparison != "git-refs" or row.git_only:
        raise SyncError("В неполной копии без GitHub API можно сравнить только доступные коммиты.")
    # GitHub считает от base (нашего коммита) к head (коммиту на сервере).
    result = api(f"repos/{row.identity}/compare/{pair}?per_page=1")
    local, remote = result.get("behind_by"), result.get("ahead_by")
    if any(type(n) is not int or n < 0 for n in (local, remote)) or not (local or remote):
        raise SyncError("В ответе GitHub нет достоверного числа различающихся коммитов")
    return local, remote


def compare_branch(row: Repo, branch: Branch) -> None:
    try:
        branch.ahead, branch.behind = commit_counts(row, branch)
    except SyncError as exc:
        branch.state = "different"
        row.errors.append(f"{branch.name} — не удалось сравнить историю. {exc}")
        return
    if branch.ahead and branch.behind:
        if row.comparison == "git-refs":
            branch.state = "diverged-unchecked"
            row.errors.append(f"{branch.name} — для проверки конфликтов нужна полная локальная история и файлы.")
            return
        try:
            branch.state, branch.conflict_files = probe_merge(Path(row.path), branch.local, branch.remote)
        except SyncError as exc:
            branch.state = "diverged-unchecked"
            row.errors.append(f"{branch.name} — пробное слияние не выполнено. {exc}")
    else:
        branch.state = "ahead" if branch.ahead else "behind" if branch.behind else "equal"


SETTINGS_PATH = CONFIG_DIR / f"{OWNER}.json"


DECISION_NAMES = {
    "branch": "Локальная ветка", "tag": "Локальный тег",
    "pin": "Оставить текущую версию", "edits": "Правки только на этом компьютере",
}


@dataclass(frozen=True)
class Decision:
    repo: str
    folder: str
    kind: str
    name: str
    stamp: str

    @property
    def key(self):
        return self.repo, self.folder, self.kind, self.name

    @property
    def label(self):
        return f"{self.repo}   {DECISION_NAMES[self.kind]} — {self.name}   •   {Path(self.folder).name}"


@dataclass
class Settings:
    external: dict[str, str] = field(default_factory=dict)
    excluded: set[str] = field(default_factory=set)
    readonly: set[str] = field(default_factory=set)
    ignored: dict[str, list[str]] = field(default_factory=dict)
    known: set[str] = field(default_factory=set)
    decisions: list[Decision] = field(default_factory=list)


def _settings_identity(value: str) -> str:
    if not isinstance(value, str) or not scoped_id(value.lower()):
        raise SyncError(f"В настройках допустимы только имена {OWNER}/репозиторий.")
    return value.lower()


def _settings_path(value: str) -> Path:
    if not isinstance(value, str) or not value or "\x00" in value:
        raise SyncError("В настройках требуется непустой абсолютный путь.")
    try:
        path = Path(value).expanduser()
        if not path.is_absolute():
            raise SyncError("Относительные пути в настройках не разрешены.")
        return path.resolve()
    except (OSError, RuntimeError) as exc:
        raise SyncError(f"Не удалось прочитать путь в настройках: {exc}") from exc


def _settings_decode(raw: dict) -> Settings:
    if not isinstance(raw, dict):
        raise SyncError("Настройки должны быть JSON-объектом.")
    if set(raw) - {"version", "owner", "external", "excluded", "readonly", "ignored", "known", "decisions"}:
        raise SyncError("В настройках есть неизвестные поля; файл не изменён.")
    if type(raw.get("version", 1)) is not int or raw.get("version", 1) != 1 or raw.get("owner", OWNER) != OWNER:
        raise SyncError("Не поддерживается версия или владелец файла настроек.")
    result = Settings()
    saved = raw.get("decisions", [])
    if not isinstance(saved, list):
        raise SyncError("Неверный список решений.")
    keys = set()
    for value in saved:
        if (not isinstance(value, dict) or set(value) != {"repo", "folder", "kind", "name", "stamp"}
                or any(not isinstance(v, str) or not v or not v.isprintable() for v in value.values())):
            raise SyncError("Повреждена запись решения. Настройки сохранены без изменений.")
        record = Decision(**value)
        if (not scoped_id(record.repo) or record.kind not in DECISION_NAMES
                or not Path(record.folder).is_absolute() or not re.fullmatch("[0-9a-f]{64}", record.stamp)
                or record.key in keys):
            raise SyncError("Неверное решение или другой владелец в файле настроек.")
        keys.add(record.key)
        result.decisions.append(record)
    for name in ("external", "ignored"):
        if not isinstance(raw.get(name, {}), dict):
            raise SyncError(f"Поле {name} в настройках должно быть объектом.")
    for key, value in raw.get("external", {}).items():
        identity = _settings_identity(key)
        path = str(_settings_path(value))
        if identity in result.external and result.external[identity] != path:
            raise SyncError("Один репозиторий указан с разными внешними путями.")
        result.external[identity] = path
    for name in ("excluded", "readonly", "known"):
        values = raw.get(name, [])
        if not isinstance(values, list) or not all(isinstance(item, str) for item in values):
            raise SyncError(f"Поле {name} в настройках должно быть списком строк.")
        target = getattr(result, name)
        for item in values:
            target.add(str(_settings_path(item)) if name == "excluded" and (item.startswith("~") or Path(item).is_absolute()) else _settings_identity(item))
    for key, values in raw.get("ignored", {}).items():
        identity = _settings_identity(key)
        if not isinstance(values, list) or not all(isinstance(item, str) and item and item.isprintable() for item in values):
            raise SyncError("Игнорируемые ветки должны быть списком непустых имён без управляющих символов.")
        result.ignored[identity] = sorted(set(result.ignored.get(identity, []) + values))
    return result


def _settings_data(settings: Settings) -> dict:
    if not isinstance(settings, Settings):
        raise SyncError("Ожидается объект Settings.")
    return {"version": 1, "owner": OWNER, "external": settings.external,
            "excluded": sorted(settings.excluded), "readonly": sorted(settings.readonly),
            "ignored": settings.ignored, "known": sorted(settings.known),
            "decisions": [asdict(item) for item in settings.decisions]}


def read_config(path: Path) -> dict:
    """Отсутствующий файл допустим. Повреждённый файл не перезаписываем."""
    try:
        if path.is_symlink():
            raise SyncError(f"Настройки не должны быть символической ссылкой — {path}.")
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except FileNotFoundError:
        return {}
    except OSError as exc:
        raise SyncError(f"Не удалось открыть настройки {path}: {exc}") from exc
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_size > 1024 * 1024:
            raise SyncError("Настройки должны быть обычным JSON-файлом размером до 1 МБ.")
        with os.fdopen(descriptor, encoding="utf-8") as handle:
            descriptor = -1
            raw = json.load(handle)
        if not isinstance(raw, dict):
            raise SyncError(f"Неверный формат настроек в {path}.")
        return raw
    except (OSError, UnicodeError, ValueError) as exc:
        raise SyncError(f"Не удалось прочитать JSON настроек {path}: {exc}") from exc
    finally:
        if descriptor >= 0:
            os.close(descriptor)


def write_config(path: Path, data: dict) -> None:
    """Атомарное сохранение после явного выбора в меню."""
    payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if len(payload.encode("utf-8")) > 1024 * 1024:
        raise SyncError("Размер настроек превышает 1 МБ.")
    temporary = None
    descriptor = None
    try:
        if path.is_symlink():
            raise SyncError("Файл настроек является ссылкой; запись отменена.")
        path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(prefix=".github-sync-", suffix=".tmp", dir=path.parent)
        if hasattr(os, "fchmod"):
            os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            descriptor = None
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        temporary = None
        if os.name != "nt":
            directory = os.open(path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
    except OSError as exc:
        raise SyncError(f"Не удалось сохранить настройки {path}: {exc}") from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)
        if temporary is not None:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass


def read_display_mode() -> int:
    data = read_config(CONFIG_DIR / "_display.json")
    mode = data.get("mode", DEFAULT_DISPLAY_MODE)
    if type(mode) is not int or mode not in DISPLAY_MODES or set(data) - {"mode"}:
        raise SyncError("Проверьте _display.json. Допустимы режимы от 1 до 4.")
    return mode


def choose_display_mode() -> None:
    global DISPLAY_MODE
    choices = [(str(i), label + ("   ✓" if i == DISPLAY_MODE else "")) for i, label in DISPLAY_MODES.items()]
    say("  Выбор общий для всех аккаунтов на этом компьютере.", "muted")
    say("  Режим 4 показывает также фоновые проверки и локальные пути.", "warning")
    value = menu("ОБУЧАЮЩИЙ РЕЖИМ", choices)
    if not value:
        return
    mode = int(value)
    write_config(CONFIG_DIR / "_display.json", {"mode": mode})
    DISPLAY_MODE = mode
    say(f"  ✓ Режим {mode} — {DISPLAY_MODES[mode]}", "ok")


def load_settings() -> Settings:
    return _settings_decode(read_config(SETTINGS_PATH))


def save_settings(settings: Settings) -> None:
    normalized = _settings_decode(_settings_data(settings))
    write_config(SETTINGS_PATH, _settings_data(normalized))


def account_data() -> tuple[set[str], dict[str, dict]]:
    raw = read_config(ACCOUNTS_PATH)
    items, profiles = raw.get("owners", []), raw.get("ssh", {})
    if (set(raw) - {"owners", "ssh"} or not isinstance(items, list)
            or not all(isinstance(n, str) for n in items) or not isinstance(profiles, dict)):
        raise SyncError(f"Проверьте список владельцев в {ACCOUNTS_PATH}.")
    for name, profile in profiles.items():
        if (owner_name(name) != name or not isinstance(profile, dict)
                or set(profile) - {"key", "host"} or not all(isinstance(v, str) for v in profile.values())):
            raise SyncError(f"Проверьте настройки SSH в {ACCOUNTS_PATH}.")
    return {owner_name(name) for name in items}, profiles


def saved_owners() -> set[str]:
    return account_data()[0]


def configure_ssh(name: str, *, back: str = "Назад") -> SSHConnection | None:
    """Сохраняем выбор только после подтверждения личного логина самим GitHub."""
    name = owner_name(name)
    saved, profiles = account_data()
    if name in profiles:
        say(f"  Сохранено для {name} — {ssh_label(profiles[name])}", "muted")
    while True:
        action = menu(f"SSH   /   {name}", [
            ("auto", "Найти и проверить ключ автоматически"),
            ("list", "Выбрать из найденных файлов ключей"),
            ("agent", "Проверить текущие настройки OpenSSH и ssh-agent"),
            ("key", "Ключ в другой папке — указать путь"),
            ("host", "Ввести имя Host из ~/.ssh/config"),
        ], back, hints={k: "ssh -T" for k in ("auto", "list", "agent", "key", "host")})
        if not action:
            return None
        profile = {}
        if action == "list":
            _, files = ssh_choices(name, profiles)
            selected = pick("Файлы ключей", [(p, ssh_label(p)) for p in files])
            if not selected:
                continue
            profile = selected
        elif action == "key":
            say("  Введите только путь к файлу без .pub. Содержимое ключа не вставляйте.", "warning")
            value = prompt("Путь, например ~/.ssh/id_ed25519, Enter — назад").strip("\"'")
            if not value:
                continue
            profile = {"key": value}
        elif action == "host":
            value = prompt("Имя Host, например github-personal, Enter — назад")
            if not value:
                continue
            profile = {"host": value}
        try:
            if action == "auto":
                profile, connection = auto_ssh(name, profiles)
            else:
                say(f"  Проверяю SSH для {name} — {ssh_label(profile)}…", "muted")
                connection = connect_ssh(name, profile)
        except (SyncError, OSError, RuntimeError) as exc:
            say(f"  ! {exc} Настройки не изменены.", "warning")
            continue
        if account_data() != (saved, profiles):
            raise SyncError("Настройки изменились во время проверки. Повторите выбор.")
        if profiles.get(name) != profile or name not in saved:
            profiles[name] = profile
            write_config(ACCOUNTS_PATH, {"owners": sorted(saved | {name}), "ssh": profiles})
        say(f"  ✓ GitHub подтвердил {connection.owner}. Сохранено — {ssh_label(profile)}.", "ok")
        return connection


def choose_owner(root: Path, depth: int | None) -> str:
    say("Ищу владельцев по локальным адресам GitHub…", "muted")
    detected, notices = local_owners(root, depth)
    for notice in notices:
        say(f"  ! {notice}", "warning")
    while True:
        try:
            saved, profiles = account_data()
            can_save = True
        except SyncError as exc:
            say(f"  ! {exc} Настройки не будут перезаписаны.", "warning")
            saved, profiles, can_save = set(), {}, False
        names = sorted(detected | saved)
        options = [(name, name) for name in names]
        options.append(("+", "Добавить аккаунт вручную" if can_save else "Ввести логин на этот запуск"))
        if names and can_save:
            options.append((":", "Настроить SSH для аккаунта"))
        if saved:
            options.append(("-", "Убрать аккаунт из сохранённых"))
        choice = menu("ВЫБОР АККАУНТА GITHUB", options, "Выход")
        if choice not in {"+", "-", ":"}:
            return choice
        try:
            if choice == ":":
                name = pick("Какой аккаунт настроить?", [(n, n) for n in names])
                if name and configure_ssh(name):
                    return name
                continue
            if choice == "+":
                value = prompt("Логин владельца на GitHub, Enter — назад")
                if not value:
                    continue
                name = owner_name(value)
                if not can_save:
                    return name
                action = menu(name, [
                    ("ssh", "Настроить SSH, сохранить и проверить"),
                    ("save", "Сохранить логин и проверить с текущими настройками"),
                    ("once", "Проверить один раз"),
                ], hints={"ssh": "ssh -T"})
                if not action:
                    continue
                if action == "ssh":
                    if configure_ssh(name):
                        return name
                    continue
                if action == "once" or name in saved:
                    return name
                updated = saved | {name}
            else:
                name = pick("Убрать из сохранённых", [(n, n) for n in sorted(saved)])
                if not name:
                    continue
                if name in detected:
                    say("  Владелец останется в меню, пока есть локальные проекты с его адресом.", "muted")
                if not confirm(f"Убрать {name} из списка и забыть настройку SSH скрипта? Файлы ключей и проекты сохранятся."):
                    continue
                updated = saved - {name}
            if account_data() != (saved, profiles):
                raise SyncError("Список изменился в другом процессе. Повторите выбор.")
            if choice == "-":
                profiles.pop(name, None)
            write_config(ACCOUNTS_PATH, {"owners": sorted(updated), "ssh": profiles})
            if choice == "+":
                return name
        except SyncError as exc:
            say(f"  ! {exc}", "warning")


def _settings_repo_identity(path: Path) -> str:
    if in_archive(path) or archived_git_dir(path):
        raise SyncError("Проекты из archive не используются в настройках.")
    remotes = git(path, "remote").splitlines()
    return select_remote(path, remotes)[1]


def external_path(value: str, identity: str) -> Path:
    """Validate one actual Git root and its selected owner's remote; never fetch/clone."""
    identity = _settings_identity(identity)
    path = _settings_path(value)
    if in_archive(Path(value).expanduser()) or in_archive(path):
        raise SyncError("Папка archive и все её подпапки исключены.")
    if not path.is_dir() or not (path / ".git").exists():
        raise SyncError("Выберите существующую папку проекта с .git, а не её родителя.")
    actual = _settings_repo_identity(path)
    if actual != identity:
        raise SyncError(f"В выбранной папке не подтверждён remote {identity}.")
    check_destination(path, select_remote(path, git(path, "remote").splitlines())[0], identity)
    if Path(git(path, "rev-parse", "--show-toplevel")).resolve() != path:
        raise SyncError("Путь должен указывать на корень конкретного Git-проекта.")
    return path


def apply_settings(settings: Settings, paths: list[Path], plain: list[str],
                   notices: list[str]) -> tuple[list[Path], list[str], set[str]]:
    """Apply before inspect/fetch. Caller passes suppressed IDs to github_only.

    Readonly projects stay in the report; caller prevents their sync actions.
    Caller also skips remote-only branch actions listed in settings.ignored.
    This function does not save settings or change repository state.
    """
    settings = _settings_decode(_settings_data(settings))
    excluded_paths = {item for item in settings.excluded if Path(item).is_absolute()}
    suppressed = settings.excluded - excluded_paths
    candidates = {path.resolve() for path in paths}
    known = {}
    for identity, value in settings.external.items():
        if identity in settings.excluded or value in excluded_paths:
            suppressed.add(identity)
            continue
        try:
            path = external_path(value, identity)
            candidates.add(path)
            known[path] = identity
        except (SyncError, OSError) as exc:
            notices.append(f"Внешний проект {identity} пропущен: {exc}")
            suppressed.add(identity)
    selected = []
    for path in sorted(candidates):
        if in_archive(path):
            continue
        identity = known.get(path, "")
        if str(path) in excluded_paths or suppressed:
            try:
                identity = identity or _settings_repo_identity(path)
            except (SyncError, OSError) as exc:
                notices.append(f"Не удалось определить привязку настроенного проекта {path}: {exc}")
                # Не запускаем fetch там, где применение исключений не проверено.
                continue
        if str(path) in excluded_paths or identity in settings.excluded:
            if identity:
                suppressed.add(identity)
            continue
        selected.append(path)
    plain = [value for value in plain if str(_settings_path(value)) not in excluded_paths and not in_archive(Path(value))]
    return selected, plain, suppressed


def inspect_repo(path: Path, catalog: dict[str, dict] | None, index: int,
                 cleanup_paths: list[Path] | None = None, settings: Settings | None = None,
                 *, git_only: bool = False) -> Repo:
    row = Repo(str(path), git_only=git_only)
    try:
        remotes = git(path, "remote").splitlines()
        row.unlinked = not remotes
        row.remote, row.identity, row.notes = select_remote(path, remotes)
        if not row.identity and not row.unlinked:
            return row
        row.remote_identity = row.identity
        if settings and row.identity in settings.excluded:
            return row
        partial = partial_clone(path)
        row.current = current_branch(path)
        row.blockers = blockers(path)
        if partial:
            row.blockers.append(PARTIAL)
        if not row.current:
            row.blockers.append("Открыт отдельный коммит вне ветки (detached HEAD).")
        try:
            row.dirty = status_files(path)
        except SyncError as exc:
            row.errors.append(f"Не удалось проверить рабочие файлы. {exc}")
        try:
            row.stash_count = len(git(path, "stash", "list", "--format=%H").splitlines())
        except SyncError as exc:
            row.errors.append(f"Не удалось проверить отложенные изменения. {exc}")
        # Сохраняем локальные ветки даже при последующем сбое API или fetch.
        data = git(path, "for-each-ref", "--format=%(refname:strip=2)%00%(objectname)%00%(upstream:remotename)%00%(upstream:remoteref)", "refs/heads/")
        upstreams = {}
        for line in data.splitlines():
            name, sha, upstream_remote, upstream_ref = line.split("\0")
            row.branches.append(Branch(name, local=sha, state="unlinked" if row.unlinked else "unknown"))
            upstreams[name] = (upstream_remote, upstream_ref)
        if row.unlinked or catalog is None:
            if not row.branches:
                row.notes.append("Локальных веток с коммитами пока нет")
            return row
        check_destination(path, row.remote, row.remote_identity)
        if not git_only:
            if not catalog or catalog.get(row.identity, {}).get("git_only"):
                git_only = row.git_only = True
            else:
                try:
                    meta = resolve_repository(row, catalog)
                except CatalogLookupError:
                    # Ошибка проверки ID или владельца по-прежнему останавливает проверку.
                    git_only = row.git_only = True
                else:
                    if settings and row.identity in settings.excluded:
                        return row
                    if meta.get("archived") or meta.get("disabled"):
                        row.blockers.append("Репозиторий архивирован на GitHub." if meta.get("archived") else "GitHub отключил репозиторий.")
            if git_only:
                row.notes.append("В доступном каталоге нет этого адреса. Сравнение через Git.")
        if partial or SHALLOW in row.blockers or row.identity != row.remote_identity:
            remote_heads, remote_tags = advertised_refs(row)
            row.comparison = "git-refs"
            compare_tags(row, remote_tags)
        else:
            prefix = f"{FETCH_PREFIX}/r{index}"
            if cleanup_paths is not None:
                cleanup_paths.append(path)
            try:
                git(path, "-c", "http.followRedirects=false", "fetch", "--atomic", "--no-tags", "--no-recurse-submodules", "--no-write-fetch-head",
                    "--refmap=", "--no-prune", "--no-prune-tags", "--no-auto-maintenance", ssh_url(row.identity, path),
                    f"+refs/heads/*:{prefix}/heads/*", f"+refs/tags/*:{prefix}/tags/*")
            except SyncError as exc:
                # Попробуем получить только ссылки, не меняя протокол и не разрешая запись.
                try:
                    remote_heads, remote_tags = advertised_refs(row)
                except SyncError as ref_error:
                    raise SyncError(f"Не удалось получить историю по SSH. {exc} Список веток недоступен. {ref_error}") from ref_error
                row.comparison = "git-refs"
                row.blockers.append("Через SSH получен только список веток и тегов. Обновление отключено.")
                row.notes.append(f"Не удалось получить объекты через Git. {clean_text(str(exc))}")
                compare_tags(row, remote_tags)
            else:
                row.fetched = True
                row.fetch_prefix = prefix
                remote_heads = refs(path, prefix + "/heads")
                row.comparison = "git"
                compare_tags(row, refs(path, prefix + "/tags"))
        if git_only:
            # Только успешно опрошенные адреса. Не приписываем им ID, видимость или основную ветку.
            catalog.setdefault(row.identity, {"full_name": row.identity, "git_only": True})
        mapped = set()
        for branch in row.branches:
            name = branch.name
            upstream_remote, upstream_ref = upstreams[name]
            if upstream_remote and upstream_remote != row.remote:
                branch.state = "other-upstream"
                branch.note = f"Ветка привязана к {upstream_remote}. Проверяется только {row.remote}."
                continue
            remote_name = upstream_ref.removeprefix("refs/heads/") if upstream_ref else name
            branch.remote_name = remote_name
            mapped.add(remote_name)
            branch.remote = remote_heads.get(remote_name, "")
            if not branch.remote:
                branch.state = "upstream-missing" if upstream_ref else "local-only"
                continue
            if not upstream_ref:
                branch.note = "Привязки к удалённой ветке нет. Сравнение выполнено по имени."
            compare_branch(row, branch)
        for name in sorted(set(remote_heads) - mapped):
            # Существующее локальное имя с иной привязкой нельзя предложить создать ещё раз.
            state = "unpaired" if name in upstreams else "remote-only"
            row.branches.append(Branch(name=name, remote_name=name, remote=remote_heads[name], state=state))
        if row.fetched:
            for sha in {b.local for b in row.branches if b.local} | set(remote_heads.values()):
                for reason in special_tree(path, sha):
                    if reason not in row.blockers:
                        row.blockers.append(reason)
        if not row.branches:
            row.notes.append("Ни локально, ни на GitHub нет веток с коммитами.")
    except SyncError as exc:
        row.errors.append(str(exc))
    return row


LABELS = {
    "unlinked": "локальная ветка без привязки к GitHub",
    "equal": "последний коммит совпадает", "ahead": "локально впереди", "behind": "GitHub впереди",
    "diverged-clean": "коммиты есть с обеих сторон, пробное слияние прошло без конфликтов",
    "diverged-unchecked": "коммиты есть с обеих сторон, конфликты не проверены",
    "different": "коммиты различаются, определить отставание не удалось",
    "conflict": "при пробном слиянии обнаружен конфликт", "unrelated": "нет общего предка",
    "local-only": "только локально", "remote-only": "только на GitHub",
    "unpaired": "ветка GitHub без сравнения, локальное имя занято веткой с другой привязкой",
    "upstream-missing": "привязанная ветка не найдена на GitHub",
    "other-upstream": "привязана к другому источнику, сравнение пропущено",
    "unknown": "сравнение с GitHub не выполнено",
    "stale": "сравнение коммитов устарело; нужна полная повторная проверка",
}

BRANCH_STYLES = {
    "equal": ("✓", "ok"), "ahead": ("↑", "local"), "behind": ("↓", "incoming"),
    "conflict": ("!", "error"), "unrelated": ("!", "warning"),
    "diverged-clean": ("↕", "warning"), "diverged-unchecked": ("↕", "warning"),
    "different": ("?", "warning"), "unknown": ("?", "warning"),
    "local-only": ("•", "local"), "remote-only": ("•", "muted"),
}


def show_status(state: str, message: str, prefix: str = "  ") -> None:
    symbol, style = BRANCH_STYLES.get(state, ("•", "warning"))
    say(f"{symbol} {message}", style, prefix=prefix)


def commit_number(n: int) -> str:
    ending = "ов" if 11 <= n % 100 <= 14 else {1: "", 2: "а", 3: "а", 4: "а"}.get(n % 10, "ов")
    return f"{n} коммит{ending}"


def branch_summary(branch: Branch) -> str:
    if branch.state == "behind" and branch.behind:
        return f"GitHub впереди на {commit_number(branch.behind)}"
    if branch.state == "ahead" and branch.ahead:
        return f"локальная ветка впереди на {commit_number(branch.ahead)}"
    message = LABELS[branch.state]
    if branch.ahead and branch.behind:
        message += f" (только локально {branch.ahead}, только на GitHub {branch.behind})"
    return message


def operation_copies(row: Repo, rows: list[Repo]) -> int:
    """Только для текущей ветки основной папки. Независимые клоны по-прежнему блокируют запись."""
    group = [r for r in rows if r.identity == row.identity]
    if len(group) < 2:
        return len(group)
    path = Path(row.path)
    try:
        common = path / ".git"
        if not common.is_dir() or common.is_symlink() or path.resolve() != path:
            return len(group)
        registered = worktrees(path)
        names = set()
        for item in group:
            folder = Path(item.path)
            if (not item.current or item.current in names or item.errors or not item.fetched
                    or item.remote_identity != row.identity or item.remote != row.remote
                    or item.readonly or folder != folder.resolve() or in_archive(folder)
                    or not worktree_registered_at(registered, item.current, folder)
                    or Path(git(folder, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve() != common
                    or current_branch(folder) != item.current):
                return len(group)
            names.add(item.current)
        return 1
    except (OSError, SyncError):
        return len(group)


def sync_reasons(row: Repo, copies: int, *, incoming: bool = False) -> list[str]:
    trial = row.trial if incoming else None
    reasons = [reason for reason in row.blockers if not (trial and (trial.modules or trial.error) and reason == SUBMODULES)]
    if trial and trial.error:
        reasons.append(trial.error)
    if row.readonly:
        reasons.append("Выбран режим только проверки.")
    if row.unlinked:
        reasons.append("У проекта нет адреса удалённого репозитория.")
    if row.dirty and not (trial and (trial.fingerprint or trial.error)):
        reasons.append("Сначала разберите изменения в рабочей папке.")
    if copies > 1:
        reasons.append("Найдено несколько локальных копий этого репозитория.")
    if row.errors:
        reasons.append("Проверка неполная.")
    return reasons


CONFLICT_CODES = {"DD", "AU", "UD", "UA", "DU", "AA", "UU"}


def file_status(entry: str) -> str:
    code, name = entry[:2], entry[3:]
    if code == "??":
        return f"Новый файл вне Git — {name}"
    if code in CONFLICT_CODES:
        return f"Нерешённый конфликт — {name}"
    actions = {"M": "изменён", "T": "изменён тип", "A": "добавлен", "D": "удалён",
               "R": "переименован", "C": "скопирован"}
    parts = [f"{group} {actions.get(c, c)}" for c, group in
             zip(code, ("в индексе", "в рабочей папке")) if c != " "]
    return f"{name} — {', '.join(parts)}"


def show_working_files(row: Repo, limit: int | None = None) -> None:
    entries = row.dirty or []
    for line in entries[:limit]:
        conflict = line[:2] in CONFLICT_CODES
        say(("    ! " if conflict else "      ") + file_status(line), "error" if conflict else "local")
    if limit is not None and len(entries) > limit:
        say(f"      Ещё файлов — {len(entries) - limit}. Полный список в «Локальных правках».", "muted")


def show_local(row: Repo) -> None:
    if row.current is None:
        say("  ! Текущую ветку не удалось определить.", "error")
    elif row.current == "" and row.unlinked:
        say("  • Открыт отдельный коммит вне ветки.", "warning")
    elif row.current and not any(b.name == row.current and b.local for b in row.branches):
        detail = "" if row.errors else ", первого коммита ещё нет"
        say(f"  • Выбрана ветка {row.current}{detail}.", "warning")
    extra = {"local-only": [], "remote-only": []}
    for branch in sorted(row.branches, key=lambda b: (not (b.local and b.name == row.current), b.name)):
        active = bool(branch.local and branch.name == row.current)
        if branch.state in extra and not active and not branch.note and not branch.conflict_files:
            extra[branch.state].append(branch.name)
            continue
        target = f" → {branch.remote_name}" if branch.remote_name and branch.remote_name != branch.name else ""
        show_status(branch.state, branch_summary(branch), f"  {'*' if active else ' '} {branch.name}{target}  ")
        if branch.note:
            say("      " + branch.note, "muted")
        for filename in branch.conflict_files:
            say("      ! Конфликт — " + filename, "error")
    ignored = [name for name in extra["remote-only"] if name in row.ignored]
    extra["remote-only"] = [name for name in extra["remote-only"] if name not in row.ignored]
    for state, names in extra.items():
        if names:
            show_names(f"  {LABELS[state]} ({len(names)})", names, BRANCH_STYLES[state][1])
    if ignored:
        show_names("  На GitHub, скрыты в меню", ignored)
    dirty = "не проверены" if row.dirty is None else str(len(row.dirty))
    stash = "не проверены" if row.stash_count is None else str(row.stash_count)
    if row.dirty is None or row.stash_count is None:
        say(f"    Изменённые файлы — {dirty}   |   Отложенные изменения (stash) — {stash}", "error")
    elif row.dirty or row.stash_count:
        say(f"    Изменённые файлы — {dirty}   |   Отложенные изменения (stash) — {stash}", "local")
    else:
        say("    Нет изменений в файлах и записей stash", "muted")
    show_working_files(row)
    for tag in row.tags:
        say("  • Отличается тег — " + tag, "warning")


def github_only(rows: list[Repo], catalog: dict[str, dict], archived_names: set[str],
                notices: list[str]) -> dict[str, dict[str, str] | None]:
    """Для проектов без активной копии читаем ветки по SSH без скачивания."""
    seen = {row.identity for row in rows if row.identity}
    heads = {}
    for identity in sorted(set(catalog) - seen):
        if not scoped_id(identity) or identity.split("/")[1].casefold() in archived_names:
            continue
        try:
            heads[identity], _ = fetch_ssh_refs(identity)
        except (SyncError, KeyError, TypeError) as exc:
            notices.append(f"{identity} — не удалось получить ветки GitHub: {exc}")
            heads[identity] = None
    return heads


def show_report(rows: list[Repo], catalog: dict[str, dict] | None, plain: list[str],
                notices: list[str], missing: dict[str, dict[str, str] | None],
                suppressed: set[str] | None = None, *, git_only: bool = False, public_only: bool = False) -> None:
    copies = Counter(row.identity for row in rows if row.identity)
    ordered = sorted(rows, key=lambda row: ((row.identity or Path(row.path).name).casefold(), row.path))
    active = [(row, b) for row in ordered for b in row.branches if b.local and b.name == row.current]
    section("ИТОГ ПО ТЕКУЩИМ ВЕТКАМ")
    say("  Незакоммиченные правки файлов показаны отдельно от совпадения коммитов.", "muted")
    if any(count > 1 for count in copies.values()):
        say(f"  Привязанных проектов — {len(copies)}. Рабочих папок этих проектов — {sum(copies.values())}. "
            "Счётчики меню учитывают каждый проект один раз.", "muted")
    if catalog is None:
        say(f"  Локальных копий вне archive — {len(rows)}")
        say("  ! Данных GitHub нет. Отставание и конфликты с сервером не проверены.", "error")
    else:
        if git_only:
            reached = sum(r.comparison in {"git", "git-refs"} for r in rows)
            say(f"  Локальных папок с Git — {len(rows)}   |   "
                f"Проверено через Git — {reached} из {sum(copies.values())} с привязкой")
            say("  Проверены только известные адреса. Добавить SSH-адрес можно в пункте 6.", "muted")
        else:
            listed = {key for key, meta in catalog.items() if not meta.get("git_only")}
            matched = listed & set(copies)
            hidden = (suppressed or set()) & listed - matched
            skipped = len(listed - matched - set(missing) - hidden)
            scope = "Открытых на GitHub" if public_only else "Доступно на GitHub"
            say(f"  Локальных папок {len(rows)}   |   {scope} {len(listed)}   |   Из них локально {len(matched)}")
            if public_only:
                say("  Закрытые проекты без местной копии можно добавить по SSH-адресу в пункте 6.", "muted")
            by_git = len({r.identity for r in rows if r.git_only and r.identity and r.comparison})
            if by_git:
                say(f"  Дополнительно проверено через Git вне каталога — {by_git}.", "muted")
            if skipped:
                say(f"  Пропущено по совпадению имени с папкой в archive — {skipped}", "muted")
            if hidden:
                say(f"  Пропущено по настройкам и внешним путям — {len(hidden)}", "muted")
        compared = [b for _, b in active if b.remote and b.state != "stale"]
        equal = sum(b.state == "equal" for b in compared)
        if compared:
            say(f"  Сравнено текущих веток с GitHub — {len(compared)}. Совпадений по последнему коммиту — {equal}.",
                "ok" if equal == len(compared) else "")
        else:
            say("  Нет сопоставленных пар текущих веток.", "warning")
        changes = [(Path(r.path).name + " / " + b.name, r, b) for r, b in active
                   if b.state != "equal" or r.dirty or r.dirty is None]
        indent = min(max((len(label) for label, _, _ in changes), default=0),
                     max(0, shutil.get_terminal_size().columns - 48))
        if changes:
            say()
        for label, row, branch in changes:
            message = branch_summary(branch)
            if row.dirty:
                message += f"   •   незакоммиченные изменения — {len(row.dirty)}"
            elif row.dirty is None:
                message += "   •   рабочие файлы не проверены"
            prefix = f"  {label:<{indent}}  "
            if row.dirty and branch.state == "equal":
                say("• " + message, "local", prefix=prefix)
            else:
                show_status(branch.state, message, prefix)
        if len(active) < len(rows):
            say(f"  • Вне итога по текущим веткам — {len(rows) - len(active)}. Подробности ниже.", "warning")
    dirty = [Path(row.path).name for row in ordered if row.dirty]
    if dirty:
        show_names("Изменения вне коммитов", dirty, "local")
    conflicts = [Path(r.path).name for r in ordered if (r.trial and r.trial.conflicts) or any(b.state == "conflict" for b in r.branches)
                 or any(line[:2] in CONFLICT_CODES for line in (r.dirty or []))]
    if conflicts:
        show_names("! Конфликты", conflicts, "error")
    errors = [Path(row.path).name for row in ordered if row.errors]
    if errors:
        show_names("! Неполная проверка", errors, "error")
    for message in notices:
        say("  ! Проверка неполная — " + message, "error")
    if missing:
        label = "Известные репозитории без привязанной копии"
        show_names(label, [name.split("/")[1] for name in missing])

    section("ПРОЕКТЫ")
    say("  * Текущая ветка. Статус ветки относится к коммитам.", "muted")
    for row in ordered:
        label = "БЕЗ ПРИВЯЗКИ" if row.unlinked else "ВНЕ СРАВНЕНИЯ"
        heading = row.identity or f"[{label}] {Path(row.path).name}"
        say(f"\n{heading}", "title")
        say("  " + row.path, "muted")
        for message in row.notes:
            say("  • " + message, "warning")
        if row.identity or row.unlinked:
            show_local(row)
        for error in row.errors:
            say("  ! Проверка неполная — " + error, "error")
        if row.identity:
            count = operation_copies(row, rows)
            if copies[row.identity] > 1 and count == 1:
                say("  • Связанные рабочие папки. Можно обновить текущую ветку основной папки.", "muted")
            reasons = sync_reasons(row, count, incoming=True)
            if row.trial and row.trial.conflicts:
                show_trial(row)
                if reasons and not row.trial.error:
                    wrapped("• Пункт 5 — только сравнение. " + " ".join(reasons), "warning")
            elif reasons:
                wrapped("• " + " ".join(reasons), "warning")
            elif row.trial:
                show_trial(row)
    if catalog is not None and (not git_only or missing):
        section(f"ИЗВЕСТНЫЕ РЕПОЗИТОРИИ БЕЗ ПРИВЯЗАННОЙ КОПИИ — {len(missing)}")
        for identity, heads in missing.items():
            say("  " + identity + (" [архивирован на GitHub]" if catalog[identity].get("archived") else ""), "title")
            if heads is None:
                say("    ! Список веток недоступен.", "error")
            elif not heads:
                say("    Нет веток с коммитами.", "muted")
            else:
                show_names("  Ветки", sorted(heads))
        if missing:
            say("  Переименованные копии и группы внутри archive по имени не определяются.", "muted")
    if plain:
        say("\nПапки без найденного репозитория Git (справочно)", "muted")
        for path in plain:
            say("  " + path, "muted")

    section("ВСЕ ВЕТКИ ЛОКАЛЬНЫХ КОПИЙ")
    counts = Counter(branch.state for row in rows for branch in row.branches)
    for state in LABELS:
        if counts[state]:
            show_status(state, f"{counts[state]:>3}   {LABELS[state]}")
    if not counts:
        say("  Нет данных о ветках.", "muted")
    say("\n  Ветка только с одной стороны сама по себе не означает конфликт.", "muted")
    say("  Для переноса правок с резервом выберите пункт 1, для коммита и отправки — пункт 2.", "muted")


_ARROWS = {"A": "UP", "B": "DOWN", "C": "RIGHT", "D": "LEFT", "H": "HOME", "F": "END"}


def terminal_key(read_char) -> str:
    first = read_char()
    if first != "\x1b":
        return first
    # В режиме приложения Terminal/iTerm отправляют ESC O A, в обычном — ESC [ A.
    if read_char(True) not in ("[", "O"):
        return "IGNORE"
    seq = ""
    for _ in range(16):
        char = read_char(True)
        if not char:
            return "IGNORE"
        if "@" <= char <= "~":
            if char == "~":
                return {"1": "HOME", "3": "DELETE", "4": "END", "7": "HOME",
                        "8": "END", "200": "PASTE", "201": "END_PASTE"}.get(seq, "IGNORE")
            return _ARROWS.get(char, "IGNORE")
        seq += char
    return "IGNORE"


def edit_line(label: str, options: list[str], get_key) -> str:
    """Меню и редактирование в одной строке. Подтверждения не берём из истории."""
    width = max(12, shutil.get_terminal_size().columns - 2)
    label = clean_text(label).replace("\n", " ").replace("\t", " ")
    if len(label) + 10 >= width:
        print(label.removesuffix(" › "))
        label = "› "
    line = ""
    cursor = 0
    selected = None
    pasted = False
    while True:
        # Оставляем курсор в пределах строки даже при вводе длинного пути.
        start = max(0, cursor - (width - len(label) - 1))
        shown = line[start:]
        if selected is not None:
            shown += "   " + clean_text(options[selected - 1]).replace("\n", " ").replace("\t", " ")
        display = (label + shown)[:width]
        print("\r" + display.ljust(width) + "\r" + label + line[start:cursor], end="", flush=True)
        key = get_key()
        if not key or key == "\x04" and not line:
            raise EOFError
        if key == "\x03":
            raise KeyboardInterrupt
        if key in ("PASTE", "END_PASTE"):
            pasted = key == "PASTE"
            continue
        if pasted and (len(key) != 1 or not key.isprintable()):
            continue
        if key in ("\r", "\n"):
            print("\r" + " " * width + "\r" + label + line, flush=True)
            return line.strip()
        if key in ("UP", "DOWN"):
            if not options or line and selected is None and not line.isdecimal():
                continue
            if selected is None:
                selected = int(line) if line and len(line) <= 3 and int(line) <= len(options) else 0
            selected = (selected + (1 if key == "DOWN" else -1)) % (len(options) + 1)
            line = str(selected) if selected else ""
            selected = selected or None
            cursor = len(line)
            continue
        if key == "IGNORE":
            continue
        selected = None
        if key in ("LEFT", "\x02"):
            cursor = max(0, cursor - 1)
        elif key in ("RIGHT", "\x06"):
            cursor = min(len(line), cursor + 1)
        elif key in ("HOME", "\x01"):
            cursor = 0
        elif key in ("END", "\x05"):
            cursor = len(line)
        elif key in ("\x7f", "\b") and cursor:
            line = line[:cursor - 1] + line[cursor:]
            cursor -= 1
        elif key in ("DELETE", "\x04"):
            line = line[:cursor] + line[cursor + 1:]
        elif key == "\x15":
            line, cursor = line[cursor:], 0
        elif key == "\x0b":
            line = line[:cursor]
        elif len(key) == 1 and key.isprintable():
            line = line[:cursor] + key + line[cursor:]
            cursor += 1


def prompt(message: str, options: list[str] | None = None) -> str:
    label = clean_text(message) + " › "
    if not sys.stdin.isatty() or not sys.stdout.isatty() or os.environ.get("TERM") == "dumb":
        return input(label).strip()
    if os.name == "nt":
        import msvcrt

        def windows_key():
            char = msvcrt.getwch()
            if char in ("\x00", "\xe0"):
                return {"H": "UP", "P": "DOWN", "M": "RIGHT", "K": "LEFT",
                        "G": "HOME", "O": "END", "S": "DELETE"}.get(msvcrt.getwch(), "IGNORE")
            return char

        return edit_line(label, options or [], windows_key)

    import codecs
    import select
    import termios
    import tty

    fd = sys.stdin.fileno()
    previous = termios.tcgetattr(fd)
    decoder = codecs.getincrementaldecoder(sys.stdin.encoding or "utf-8")(errors="replace")

    def read_char(continuation=False):
        if continuation and not select.select([fd], [], [], 0.12)[0]:
            return ""
        while True:
            data = os.read(fd, 1)
            if not data:
                return ""
            if char := decoder.decode(data):
                return char

    try:
        tty.setcbreak(fd, termios.TCSANOW)
        print("\x1b[?2004h", end="", flush=True)
        return edit_line(label, options or [], lambda: terminal_key(read_char))
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, previous)
        print("\x1b[?2004l", end="", flush=True)


def confirm(question: str) -> bool:
    say("\n" + question, "question")
    return prompt("Введите «да» для выполнения, Enter — отмена").casefold() in {"да", "yes"}


def parse_project_numbers(value: str, total: int) -> list[int]:
    """Номера из полного плана, включая диапазоны, без повторов и по порядку."""
    text = value.strip()
    if not text or text == "0":
        return []
    text = re.sub(r"\s*[-–—]\s*", "-", text)
    parts = text.replace(",", " ").split()
    if not parts:
        raise SyncError("Не указаны номера проектов. Ничего не выбрано.")
    selected: set[int] = set()
    for part in parts:
        match = re.fullmatch(r"([0-9]+)(?:-([0-9]+))?", part)
        if match is None:
            raise SyncError("Неверный формат выбора. Укажите, например, 1-5 или 4-7,9.")
        try:
            first = int(match.group(1))
            last = int(match.group(2) or match.group(1))
        except ValueError as exc:
            raise SyncError("Номер проекта слишком большой. Ничего не выбрано.") from exc
        if not 1 <= first <= last <= total:
            raise SyncError(f"Нужны номера от 1 до {total} и диапазоны по возрастанию. "
                            "Ничего не выбрано.")
        selected.update(range(first, last + 1))
    return sorted(selected)


FILE_HINTS = {
    "stat": "git diff --stat", "diff": "git diff", "commit": "git commit",
    "send": "git commit → git push", "undo": "git restore", "push": "git push",
    "log": "git log", "work": "git diff", "compare": "git diff", "history": "git log",
}
SYNC_HINTS = {
    "behind": "git merge --ff-only", "ahead": "git push", "local-only": "git push",
    "remote-only": "git update-ref", "diverged-clean": "git merge", "conflict": "git merge",
}
MAIN_HINTS = {
    "batch": "git merge --ff-only", "projects": "git status", "branches": "git for-each-ref",
    "tags": "git show", "conflicts": "git merge-tree", "missing": "git remote",
    "clone": "git clone", "origin": "git config", "full": "git fetch → git fsck",
    "worktrees": "git worktree list", "report": "git status", "refresh": "git fetch",
}


def menu_counter(count: int | None, unit: str = "", *, total: bool = False) -> tuple[str, str]:
    prefix = unit + ": " if unit else ""
    if count is None:
        return f"({prefix}—)", "muted"
    return f"({prefix}{count})", "muted" if total else "warning" if count else "ok"


def menu(title: str, choices: list[tuple[str, str]], back: str = "Назад", *, size: int = 9,
         headings: dict[str, str] | None = None, counters: dict[str, tuple[str, str]] | None = None,
         hints: dict[str, str] | None = None) -> str:
    """Нумерация и выбор стрелками относятся к текущей странице."""
    if not choices:
        say("  Сейчас здесь нет доступных действий.", "muted")
        return ""
    offset, query = 0, ""
    while True:
        items = [(key, label) for key, label in choices if query in label.casefold()]
        page = items[offset:offset + size]
        section(title)
        terminal = shutil.get_terminal_size()
        width = min(54, terminal.columns - 2)
        active_hints = hints if hints and DISPLAY_MODE >= 2 else {}
        if active_hints and counters:
            longest = max((len(active_hints.get(key, "")) for key, _ in page), default=0)
            width = min(width, terminal.columns - longest - 5)
        hint_column = width + 2 if counters else min(48, max((len(label) + 8 for _, label in page), default=0))
        # В окне на 24 строки оставляем промежутки между группами, без лишних полей.
        spare = terminal.lines - len(page) - len(headings or {}) - 3
        for i, (key, label) in enumerate(page, 1):
            if headings and key in headings:
                if spare >= len(headings) - 1 and (i > 1 or spare > len(headings)):
                    say()
                say("  " + headings[key], "question")
            prefix = f" {i:>2}.  {label}"
            line = clean_text(prefix)
            length = len(prefix)
            if counters and key in counters:
                number, style = counters[key]
                length = max(length + 1, width - len(number))
                line = line.ljust(length) + colored(number, style)
                length += len(number)
            hint = active_hints.get(key)
            if hint:
                padding = max(2, hint_column - length)
                if length + padding + len(hint) + 2 >= terminal.columns:
                    padding = 1
                gap = " " * padding if length + padding + len(hint) + 2 < terminal.columns else "\n      "
                line += gap + colored(f"({hint})", "muted")
            print(line, flush=True)
        if len(choices) > size:
            say(f"  {offset + 1 if items else 0}–{offset + len(page)} из {len(items)}    "
                "> далее   < назад   /текст поиск   / сброс", "muted")
        if headings and spare >= len(headings):
            say()
        say(f"  0.  {back}  (Enter)     ↑↓ выбрать пункт, Enter открыть", "muted")
        answer = prompt("Выбор", [label for _, label in page])
        if answer in {"", "0"}:
            return ""
        if answer in {str(i) for i in range(1, len(page) + 1)}:
            return page[int(answer) - 1][0]
        if answer in {">", "›", "n", "д"} and offset + size < len(items):
            offset += size
        elif answer in {"<", "‹", "p", "н"} and offset:
            offset -= size
        elif answer.startswith("/") and len(choices) > size:
            query, offset = answer[1:].strip().casefold(), 0
        else:
            say("  Выберите один из показанных номеров.", "warning")


def pick(title: str, pairs: list):
    if not pairs:
        say("  Список пуст.", "muted")
        return None
    key = menu(title, [(str(i), label) for i, (_, label) in enumerate(pairs)])
    return pairs[int(key)][0] if key else None


@lesson_summary("")  # Повторная проверка перед изменением видна в полном режиме.
def assert_ready(row: Repo, branch: Branch | None = None, *, incoming: bool = False,
                 local_files: bool = False) -> None:
    path = Path(row.path)
    trial = row.trial if incoming else None
    if incoming and (not row.fetched or not branch or branch.name != row.current or branch.state != "behind"
                     or not branch.remote or not branch.remote_name or row.dirty is None):
        raise SyncError("Нет проверенного обновления текущей ветки.")
    modules = trial and trial.modules
    edits = trial and trial.fingerprint
    if local_files and (incoming or not branch or branch.name != row.current or not branch.local
                        or not row.fetched or row.dirty is None or not scoped_id(row.identity)
                        or row.remote_identity != row.identity or row.unlinked
                        or any(line[:2] in CONFLICT_CODES for line in row.dirty)):
        raise SyncError("Нужна проверенная текущая ветка выбранного владельца без конфликтов.")
    if (row.readonly or row.errors or (trial and trial.error) or (row.dirty and not (edits or local_files))
            or any(reason != SUBMODULES or not modules for reason in row.blockers)):
        raise SyncError("Проект не допущен к изменениям. Повторите проверку.")
    if in_archive(path.resolve()) or archived_git_dir(path):
        raise SyncError("Путь ведёт в архив. Действие отменено.")
    check_destination(path, row.remote, row.identity)
    if (partial_clone(path) or status_files(path) != (row.dirty if edits or local_files else [])
            or any(reason != SUBMODULES or not modules for reason in blockers(path))):
        raise SyncError("Рабочая папка изменилась или заблокирована. Повторите проверку в пункте 12.")
    if modules and not submodule_ff_safe(path, branch.local, branch.remote):
        raise SyncError("Обновление затрагивает подмодули. Действие отменено.")
    if local_files and (path.resolve() != path or Path(git(path, "rev-parse", "--show-toplevel")).resolve() != path):
        raise SyncError("Для действий с файлами нужен корень проверенного Git-проекта.")
    if not row.current or current_branch(path) != row.current:
        raise SyncError("Текущая ветка изменилась после проверки.")
    if branch is not None:
        ensure_direct_ref(path, branch.name)
        actual = command(["rev-parse", "--verify", "--quiet", f"refs/heads/{branch.name}"], path, (0, 1)).stdout.strip()
        if actual != branch.local:
            raise SyncError(f"Локальная ветка {branch.name} изменилась после проверки")
        occupied = worktrees(path).get(f"refs/heads/{branch.name}")
        if occupied and Path(occupied).resolve() != path.resolve():
            raise SyncError(f"Ветка {branch.name} занята другой worktree: {occupied}")


def ensure_direct_ref(path: Path, name: str) -> None:
    # update-ref по умолчанию разыменовывает символическую ветку.
    ref = f"refs/heads/{name}"
    git(path, "check-ref-format", ref)
    if command(["symbolic-ref", "--quiet", ref], path, (0, 1)).stdout.strip():
        raise SyncError(f"{name} указывает на другую ветку. Изменение отменено.")


def remote_sha(row: Repo, name: str) -> str:
    path = Path(row.path)
    check_destination(path, row.remote, row.identity)
    ref = f"refs/heads/{name}"
    result = git(path, "-c", "http.followRedirects=false", "ls-remote", "--heads", ssh_url(row.identity, path), ref)
    for entry in result.splitlines():
        sha, _, full_name = entry.partition("\t")
        if full_name == ref:
            return sha
    return ""


def preview(path: Path, old: str, new: str) -> None:
    if old:
        say(git(path, "log", "--no-show-signature", "--oneline", "--max-count=12", f"{old}..{new}") or "(нет новых коммитов)")
        say(git(path, "diff", "--no-ext-diff", "--stat", old, new))
    else:
        say(git(path, "log", "--no-show-signature", "--oneline", "--max-count=12", new))


def backup_branch(row: Repo, branch: Branch) -> str:
    backup = f"refs/github-sync-backups/{RUN_ID}/branches/{branch.name}"
    path = Path(row.path)
    existing = command(["rev-parse", "--verify", "--quiet", backup], path, (0, 1)).stdout.strip()
    if existing and existing != branch.local:
        backup = f"refs/github-sync-backups/{RUN_ID}/extra/{uuid.uuid4().hex}"
        existing = ""
    if not existing:
        git(path, "update-ref", backup, branch.local, "")
    say(f"  Резервный ref: {backup} -> {branch.local}", "muted")
    return backup


def apply_local(row: Repo, branch: Branch, target: str, *, incoming: bool = False) -> None:
    path = Path(row.path)
    if incoming and (target != branch.remote or row.dirty):
        raise SyncError("Нужны проверенная цель и чистая рабочая папка.")
    assert_ready(row, branch, incoming=incoming)
    if branch.local:
        git(path, "merge-base", "--is-ancestor", branch.local, target)
        backup_branch(row, branch)
    current = current_branch(path)
    if current != row.current:
        raise SyncError("Текущая ветка изменилась перед обновлением.")
    if current == branch.name:
        if incoming:
            assert_ready(row, branch, incoming=True)
        git(path, "-c", "merge.autostash=false", "merge", "--ff-only", "--no-overwrite-ignore", "--no-edit", target)
    else:
        git(path, "update-ref", f"refs/heads/{branch.name}", target, branch.local)
    if git(path, "rev-parse", "--verify", f"refs/heads/{branch.name}") != target:
        raise SyncError("После обновления коммит отличается от ожидаемого. Проверьте ветку.")
    branch.local = target
    say(f"  ✓ Локальная ветка {branch.name} обновлена до {target[:12]}", "ok")


def show_trial(row: Repo) -> None:
    trial = row.trial
    if not trial:
        return
    if trial.conflicts:
        show_names("  ! Конфликт локальных правок — пункт 5", trial.conflicts, "error")
        if trial.error:
            wrapped("  • " + trial.error, "warning")
    elif trial.error:
        wrapped("  • " + trial.error, "warning")
    elif trial.modules:
        say("  ✓ Пункт 1 обновит только основной проект. Подмодули не меняются.", "ok")
    else:
        say(f"  ✓ Пункт 1 — резерв и перенос правок без конфликтов. Файлов — {len(row.dirty)}.", "ok")


def intermediate_releases(row: Repo, b: Branch) -> list[tuple[str, str, str]]:
    """Только опубликованные теги между текущим и проверенным коммитами ветки."""
    if not row.fetch_prefix or b.state != "behind" or not b.local or not b.remote:
        return []
    path = Path(row.path)
    prefix = row.fetch_prefix + "/tags/"
    out = git(path, "for-each-ref", "--merged=" + b.remote, "--no-merged=" + b.local,
              "--sort=-creatordate", "--format=%(refname)%00%(objectname)", prefix)
    versions = []
    for line in out.splitlines():
        ref, oid = line.split("\0")
        if not ref.startswith(prefix):
            raise SyncError("Неожиданный путь к тегу.")
        commit = git(path, "rev-parse", "--verify", oid + "^{commit}")
        if commit != b.remote and _merged_into(path, b.local, commit):
            versions.append((ref[len(prefix):], oid, commit))
    return versions


def verify_incoming(row: Repo, b: Branch, release: tuple[str, str, str] | None = None) -> None:
    assert_ready(row, b, incoming=True)
    if release:
        name, oid, commit = release
        path = Path(row.path)
        check_destination(path, row.remote, row.identity)
        heads, tags = fetch_ssh_refs(row.identity, path)
        tip = refs(path, row.fetch_prefix + "/heads").get(b.remote_name)
        if (not tip or heads.get(b.remote_name) != tip or tags.get(name) != oid
                or refs(path, row.fetch_prefix + "/tags").get(name) != oid
                or b.remote != commit or git(path, "rev-parse", "--verify", oid + "^{commit}") != commit
                or not _merged_into(path, b.local, commit) or not _merged_into(path, commit, tip)):
            raise SyncError("Ветка или тег изменились. Выберите выпуск заново после проверки.")
        return
    if remote_sha(row, b.remote_name) != b.remote:
        raise SyncError("Ветка на GitHub изменилась. Повторите проверку в пункте 12.")


def update_with_edits(row: Repo, b: Branch, root: Path, *, github: bool = False,
                      choices: dict[str, str] | None = None,
                      release: tuple[str, str, str] | None = None) -> bool:
    """Резерв, повторная проба, затем только проверенные патчи без stash и reset."""
    trial = row.trial
    if not trial or trial.error or not trial.fingerprint or (trial.conflicts and not choices):
        raise SyncError("Сначала проверьте локальные изменения и конфликты.")
    path = Path(row.path)
    if (path.resolve() != path or (path / ".git").is_symlink() or not (path / ".git").is_dir()
            or Path(git(path, "rev-parse", "--show-toplevel")).resolve() != path):
        raise SyncError("Нужна основная рабочая папка с собственной .git.")
    verify_incoming(row, b, release)
    base = Path.home() / "GitHubSync-Backups" / OWNER
    destination = base / f"{path.name}-{RUN_ID}-{uuid.uuid4().hex[:6]}" / path.name
    check_backup_path(destination, root, path)
    say("  Проверяю файлы перед резервным копированием…", "muted")
    snapshot = project_snapshot(path)
    check_backup_path(destination, root, path)
    backup_for_conversion(path, destination, snapshot)
    del snapshot

    with tempfile.TemporaryDirectory(prefix="github-sync-update-") as tmp:
        scratch = Path(tmp).resolve()
        if trial_edits(row, b, scratch, choices) != trial:
            raise SyncError("Содержимое правок изменилось. Повторите проверку в пункте 12.")
        original, merged = scratch / "local.patch", scratch / "merged.patch"
        carry = not github and merged.stat().st_size > 0
        if carry:
            expected = git(scratch, "write-tree")
            git(scratch, "read-tree", b.remote)
            git(scratch, "apply", "--cached", "--check", "--whitespace=nowarn", str(merged))
            # При прерывании после fast-forward останутся и исходная копия, и результат пробы.
            recovery = destination.parent / f"edits-{uuid.uuid4().hex[:8]}.patch"
            with recovery.open("xb") as dst, merged.open("rb") as src:
                shutil.copyfileobj(src, dst)
        verify_incoming(row, b, release)
        if export_patch(path, scratch / "latest.patch") != trial.fingerprint:
            raise SyncError("Файлы изменились после подтверждения. Обновление отменено.")
        # Применение без --3way не оставляет конфликтных маркеров и не затрагивает индекс.
        snapshot_head = b.local
        apply = ("apply", "--whitespace=nowarn")
        git(path, *apply, "--reverse", "--check", str(original))
        try:
            git(path, *apply, "--reverse", str(original))
            clean = replace(row, dirty=[], trial=None)
            apply_local(clean, b, b.remote, incoming=True)
            if status_files(path) or current_branch(path) != b.name or git(path, "rev-parse", "HEAD") != b.remote:
                raise SyncError("После обновления рабочая папка изменилась.")
            if carry:
                git(path, *apply, str(merged))
                # Сравниваем Git-деревья, чтобы учесть окончания строк и настройки diff.
                actual = scratch / "actual.patch"
                export_patch(path, actual)
                git(scratch, *apply, "--cached", str(actual))
                if git(scratch, "write-tree") != expected:
                    raise SyncError("Результат переноса правок отличается от пробного объединения.")
            say("  ✓ Принята версия GitHub. Исходные файлы сохранены в резерве." if github else
                "  ✓ Обновление завершено с выбранными правками.", "ok")
            return True
        except (SyncError, OSError, KeyboardInterrupt):
            say(f"  ! Обновление прервано. Проверенный резерв — {destination}", "error")
            # При отказе fast-forward возвращаем исходные правки только в ту же чистую ветку.
            head = git(path, "rev-parse", "HEAD")
            if head == b.remote and carry:
                say(f"  Ветка уже обновлена. Проверьте рабочие файлы. Патч с правками — {recovery}", "error")
            if current_branch(path) == b.name and head == snapshot_head and not status_files(path):
                git(path, *apply, str(original))
                if export_patch(path, scratch / "restored.patch") == trial.fingerprint:
                    say("  Локальные правки возвращены.", "ok")
                else:
                    say("  Сверьте рабочие файлы с резервом.", "error")
            raise


def select_edits(edits: list[FileEdit]) -> list[FileEdit]:
    labels = [file_status(edit.line) for edit in edits]
    for i, label in enumerate(labels, 1):
        say(f"  {i:>3}.  {label}")
    while True:
        answer = prompt("Файлы — номер, 1,3-5 или «все». Enter — отмена", labels).strip()
        if answer.casefold() in {"все", "всё", "all", "*"}:
            return edits
        try:
            return [edits[n - 1] for n in parse_project_numbers(answer, len(edits))]
        except SyncError as exc:
            say("  " + str(exc).replace("Номер проекта", "Номер файла"), "warning")


def literal_files(path: Path, args: list[str], names: list[str], *, index: Path | None = None) -> None:
    """NUL-разделители и буквальные имена, в том числе с пробелами, '-' и '*'."""
    if not names:
        raise SyncError("Файлы не выбраны.")
    command(["--literal-pathspecs", *args, "--pathspec-from-file=-", "--pathspec-file-nul"],
            path, input_text="".join(name + "\0" for name in names), index_file=index)


def selected_paths(path: Path, selected: list[FileEdit], edits: list[FileEdit]) -> list[str]:
    counts = Counter(name for edit in edits for name in edit.paths)
    names = [name for edit in selected for name in edit.paths]
    available = set(edits)
    if not names or any(edit not in available for edit in selected):
        raise SyncError("Список файлов изменился. Повторите проверку.")
    for name in names:
        item = path / name
        if (not name or counts[name] != 1 or name.endswith("/") or not name.isprintable()
                or "\ufffd" in name or Path(name).is_absolute() or not item.is_relative_to(path)
                or ".." in Path(name).parts or ".git" in Path(name).parts
                or item.parent.resolve() != item.parent or item.is_symlink()
                or (os.path.lexists(item) and not item.is_file())):
            raise SyncError(f"Неоднозначный путь, ссылка или вложенный репозиторий — {name}. Выберите другие файлы.")
    return names


def selection_tree(path: Path, b: Branch, selected: list[FileEdit], index: Path, staged: str) -> str:
    """Подготовленные файлы берём из индекса, остальные — из рабочей папки."""
    command(["read-tree", b.local], path, index_file=index)
    prepared = [name for edit in selected if edit.staged for name in edit.paths]
    working = [name for edit in selected if not edit.staged for name in edit.paths]
    if prepared:
        literal_files(path, ["restore", "--staged", f"--source={staged}"], prepared, index=index)
    if working:
        literal_files(path, ["add", "--all"], working, index=index)
    tree = command(["write-tree"], path, index_file=index).stdout.strip()
    paths = command(["diff", "--name-only", "-z", "--no-renames", b.local, tree, "--"], path).stdout
    if set(filter(None, paths.split("\0"))) != set(prepared + working):
        raise SyncError("Подготовленный набор файлов отличается от выбора. Коммит отменён.")
    if special_tree(path, tree):
        raise SyncError("Проверьте изменения подмодулей или Git LFS вручную.")
    return tree


def commit_files(row: Repo, b: Branch, selected: list[FileEdit], message: str) -> str:
    """Создаём коммит с отдельным индексом, не подмешивая остальную подготовку."""
    path = Path(row.path)
    if not message.strip() or not message.isprintable():
        raise SyncError("Нужен непустой комментарий в одну строку.")
    with lesson_summary(""):
        assert_ready(row, b, local_files=True)
        selected_paths(path, selected, file_edits(path))
    staged = git(path, "write-tree")
    with tempfile.TemporaryDirectory(prefix="github-sync-commit-") as tmp:
        base = Path(tmp).resolve()
        index = base / "index"
        tree = selection_tree(path, b, selected, index, staged)
        section(f"КОММИТ   /   {row.identity}   /   {b.name}")
        for edit in selected:
            source = "из индекса" if edit.staged else "из рабочей папки"
            say(f"  {file_status(edit.line)}   •   {source}")
        if any(edit.staged and edit.code[1] != " " for edit in selected):
            say("  Более поздние правки подготовленных файлов останутся локально.", "warning")
        if any(edit.code == "??" for edit in selected):
            say("  Есть новые файлы. Проверьте, что среди них нет паролей, ключей и личных данных.", "warning")
        say(git(path, "diff", "--no-ext-diff", "--no-textconv", "--stat", b.local, tree))
        say(f"  Комментарий — {message}", "title")
        if not confirm(f"Создать локальный коммит из выбранных файлов ({len(selected)})?"):
            say("  Коммит отменён. Правки остались на компьютере. Отправки не было.", "muted")
            return ""
        with lesson_summary(""):  # Второй индекс нужен только для проверки уже показанного плана.
            assert_ready(row, b, local_files=True)
            selected_paths(path, selected, file_edits(path))
            if (git(path, "write-tree") != staged
                    or selection_tree(path, b, selected, base / "verify", staged) != tree):
                raise SyncError("Файлы или индекс изменились после просмотра. Коммит отменён.")
        backup_branch(row, b)
        command(["commit", "-m", message], path, index_file=index)
        sha = git(path, "rev-parse", "HEAD")
        say(f"  ✓ Локальный коммит — {sha[:12]}.", "ok")
        if (current_branch(path) != b.name or git(path, "rev-parse", f"{sha}^{{tree}}") != tree
                or git(path, "rev-list", "--parents", "-1", sha).split() != [sha, b.local]
                or git(path, "write-tree") != staged):
            raise SyncError("После коммита изменились ветка, состав файлов или индекс. Проверьте проект перед отправкой.")
        # Только рабочие версии требуют обновления реального индекса. Остальные записи не трогаем.
        working = [name for edit in selected if not edit.staged for name in edit.paths]
        if working:
            literal_files(path, ["restore", "--staged", f"--source={sha}"], working)
        return sha


def undo_files(row: Repo, b: Branch, selected: list[FileEdit], root: Path) -> bool:
    path = Path(row.path)
    assert_ready(row, b, local_files=True)
    names = selected_paths(path, selected, file_edits(path))
    if any(edit.code not in {" M", " D", "M ", "D ", "MM", "MD"} for edit in selected):
        raise SyncError("Отменять можно изменения и удаления отслеживаемых файлов. Новые файлы останутся на месте.")
    if not (path / ".git").is_dir() or (path / ".git").is_symlink():
        raise SyncError("Для резерва нужна основная рабочая папка с собственной .git.")
    base = Path.home() / "GitHubSync-Backups" / OWNER
    destination = base / f"{path.name}-{RUN_ID}-{uuid.uuid4().hex[:6]}" / path.name
    check_backup_path(destination, root, path)
    show_names("  Вернуть к последнему локальному коммиту", names, "warning")
    say(f"  Резерв всей папки, включая .git и игнорируемые файлы — {destination}", "muted")
    say("  Копия может содержать секреты. Не редактируйте проект до завершения.", "warning")
    snapshot = project_snapshot(path)
    if not confirm("Создать резерв и отменить правки выбранных файлов в рабочей папке и индексе?"):
        return False
    check_backup_path(destination, root, path)
    backup_for_conversion(path, destination, snapshot)
    assert_ready(row, b, local_files=True)
    if project_snapshot(path) != snapshot:
        raise SyncError("Содержимое проекта изменилось во время резервирования. Отмена правок остановлена.")
    literal_files(path, ["restore", "--staged", "--worktree", f"--source={b.local}"], names)
    say("  ✓ Выбранные файлы восстановлены из последнего локального коммита.", "ok")
    return True


def verify_repository(identity: str, meta: dict, *, allow_archived: bool = False) -> dict:
    """Проверяем повторно после выбора, включая смену владельца или видимости."""
    if not scoped_id(identity):
        raise SyncError(f"Допустимы только репозитории {OWNER}.")
    fresh = api(f"repos/{identity}")
    if (not isinstance(fresh, dict) or str(fresh.get("full_name", "")).lower() != identity
            or any(fresh.get(key) != meta[key] for key in ("id", "private") if key in meta)
            or fresh.get("disabled") or (fresh.get("archived") and not allow_archived)):
        raise SyncError("Репозиторий изменился или недоступен. Действие отменено, повторите проверку.")
    return fresh


def push_branch(row: Repo, branch: Branch, target: str, meta: dict, *, local_files: bool = False) -> bool:
    path = Path(row.path)
    check_destination(path, row.remote, row.identity, push=True)
    if remote_sha(row, branch.remote_name) != branch.remote:
        raise SyncError("Ветка GitHub изменилась. Повторите проверку в пункте 12.")
    if row.git_only:
        if not row.fetched or row.identity != row.remote_identity or row.comparison != "git":
            raise SyncError("Для отправки нужна полная проверка адреса и веток через Git.")
        urls = remote_urls(path, row.remote)
        if len(urls) != 1 or remote_urls(path, row.remote, True) != urls:
            raise SyncError("Без API отправка возможна только при совпадении адресов получения и отправки.")
        visibility = "ВИДИМОСТЬ НЕИЗВЕСТНА"
    else:
        visibility = "PUBLIC" if not meta.get("private", True) else "PRIVATE"
    say(f"\n↑ К отправке на GitHub — {row.identity}:{branch.remote_name} [{visibility}], SHA {target}", "local")
    preview(path, branch.remote, target)
    if row.git_only:
        say("  Git не подтверждает ID, владельца после переименования и приватность. "
            "Коммиты могут стать общедоступными. Возможен запуск CI/CD.", "warning")
        if prompt(f"Для отправки введите {row.identity} целиком, Enter — отмена") != row.identity:
            return False
    else:
        if not confirm("Отправить эти коммиты на GitHub? Это может запустить CI/CD."):
            return False
        verify_repository(row.identity, meta)
    if local_files and (target != branch.local or branch.state not in {"ahead", "local-only"}):
        raise SyncError("Отправка возможна только для проверенного коммита текущей ветки.")
    assert_ready(row, branch, local_files=local_files)
    check_destination(path, row.remote, row.identity, push=True)
    if row.git_only and (remote_urls(path, row.remote) != urls or remote_urls(path, row.remote, True) != urls):
        raise SyncError("Адрес изменился во время подтверждения. Отправка отменена.")
    if remote_sha(row, branch.remote_name) != branch.remote:
        raise SyncError("Ветка GitHub изменилась во время подтверждения; push отменен")
    # Явный SHA, refspec и remote; настройки push.default/push refspec не влияют.
    git(path, "-c", "push.followTags=false", "push", "--no-follow-tags", "--recurse-submodules=no",
        ssh_url(row.identity, path, push=True), f"{target}:refs/heads/{branch.remote_name}")
    if remote_sha(row, branch.remote_name) != target:
        raise SyncError("Push завершился, но серверный SHA уже отличается; требуется повторная проверка")
    branch.remote = target
    branch.state = "equal"
    say("  ✓ Отправка подтверждена. Коммит на GitHub совпадает.", "ok")
    return True


def merge_candidate(row: Repo, branch: Branch, *, source_label: str = "") -> tuple[str, Path]:
    """Подготовка и разрешение конфликтов всегда в изолированной рабочей копии."""
    path = Path(row.path)
    common = Path(git(path, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    parent = common / "github-sync-worktrees"
    if parent.is_symlink() or in_archive(parent.resolve()):
        raise SyncError("Каталог для слияния недоступен.")
    parent.mkdir(exist_ok=True)
    backup_branch(row, branch)
    incoming = f"refs/github-sync-backups/{RUN_ID}/incoming/{uuid.uuid4().hex}"
    git(path, "update-ref", incoming, branch.remote, "")
    say(f"  Входящая версия сохранена — {incoming}", "muted")
    source = source_label or f"{row.remote}/{branch.remote_name}"
    # Выбираем только зарегистрированные worktree с той же парой исходных коммитов.
    workspace = None
    for entry in command(["worktree", "list", "--porcelain", "-z"], path).stdout.split("\0"):
        if not entry.startswith("worktree "):
            continue
        candidate = Path(entry[9:])
        if candidate.name != "merge" or candidate.parent.parent != parent or candidate.resolve() != candidate:
            continue
        if not (candidate / ".git").is_file():
            continue
        other = command(["rev-parse", "--verify", "--quiet", "MERGE_HEAD"], candidate, (0, 1)).stdout.strip()
        if other == branch.remote and git(candidate, "rev-parse", "HEAD") == branch.local and not current_branch(candidate):
            choice = menu(f"Есть отложенное слияние в {candidate}",
                          [("continue", "Продолжить с сохранёнными правками"), ("new", "Начать в новой копии")],
                          hints={"new": "git worktree add"})
            if not choice:
                return "", candidate
            if choice == "continue":
                workspace = candidate
            break
    if workspace is None:
        workspace = Path(tempfile.mkdtemp(prefix=RUN_ID + "-", dir=parent)) / "merge"
        git(path, "worktree", "add", "--detach", str(workspace), branch.local)
        say(f"  Рабочая копия для слияния — {workspace}")
        result = command(["-c", "merge.autostash=false", "-c", "rerere.enabled=false",
                          "merge", "--no-ff", "--no-commit", branch.remote], workspace, (0, 1))
        if result.returncode and not git(workspace, "ls-files", "-u"):
            raise SyncError(f"Git не смог подготовить слияние в {workspace}. {result.stderr}")
    say(f"  Принимающая ветка — {branch.name}. Входящая версия — {source}.")
    if git(workspace, "ls-files", "-u") and not resolve_files(workspace):
        say(f"  Решение отложено. Правки сохранены в {workspace}.", "warning")
        return "", workspace
    if git(workspace, "ls-files", "-u"):
        raise SyncError(f"Остались нерешённые конфликты в {workspace}")
    say(git(workspace, "diff", "--cached", "--no-ext-diff", "--stat") or "Содержимое файлов совпадает.")
    if not confirm(f"Создать коммит слияния в {workspace}? Исходная ветка пока не изменится."):
        say(f"  Слияние отложено в {workspace}. Повторный выбор слияния позволит продолжить.", "warning")
        return "", workspace
    if (current_branch(workspace) or git(workspace, "rev-parse", "HEAD") != branch.local
            or git(workspace, "rev-parse", "MERGE_HEAD") != branch.remote):
        raise SyncError(f"Состояние слияния изменилось. Проверьте {workspace}.")
    check = command(["diff", "--cached", "--check", "--no-ext-diff", "--no-textconv"], workspace, (0, 2))
    if check.returncode:
        say(check.stdout or check.stderr, "error")
        say(f"Git нашёл маркеры конфликта или ошибки пробелов. Исправьте файлы в {workspace}, "
            "добавьте исправления через git add и продолжите слияние.", "warning")
        return "", workspace
    if git(workspace, "diff", "--no-ext-diff", "--name-only"):
        raise SyncError(f"В {workspace} есть правки вне индекса. Проверьте их перед продолжением.")
    git(workspace, "commit", "-m", f"Merge {source} into {branch.name}")
    target = git(workspace, "rev-parse", "HEAD")
    if git(workspace, "show", "-s", "--format=%P", target).split() != [branch.local, branch.remote]:
        raise SyncError(f"Проверьте родителей коммита {target} в {workspace}. Исходная ветка сохранена.")
    return target, workspace


def _local_sha(path: Path, name: str) -> str:
    git(path, "check-ref-format", f"refs/heads/{name}")
    return command(["rev-parse", "--verify", "--quiet", f"refs/heads/{name}"], path, (0, 1)).stdout.strip()


def _merged_into(path: Path, source: str, target: str) -> bool:
    if not source or not target:
        return False
    return command(["merge-base", "--is-ancestor", source, target], path, (0, 1)).returncode == 0


def _delete_state(row: Repo, branch: Branch, meta: dict, remote: bool) -> tuple[str, str, str, str]:
    """Repeat immediately before deletion; no decision uses cached SHAs alone."""
    path = Path(row.path)
    assert_ready(row)
    if remote:
        check_destination(path, row.remote, row.identity, push=True)
    fresh_meta = verify_repository(row.identity, meta)
    if fresh_meta.get("default_branch") != meta.get("default_branch"):
        raise SyncError("Нельзя подтвердить репозиторий и его основную ветку. Удаление отменено.")
    default = meta.get("default_branch", "")
    if not isinstance(default, str) or not default:
        raise SyncError("Основная ветка неизвестна; удаление запрещено")
    git(path, "check-ref-format", f"refs/heads/{default}")
    name = branch.remote_name if remote else branch.name
    if not name:
        raise SyncError("Имя удаляемой ветки неизвестно")
    git(path, "check-ref-format", f"refs/heads/{name}")
    if name == default:
        raise SyncError("Основную ветку удалять нельзя")
    if not remote:
        ensure_direct_ref(path, name)
        ensure_direct_ref(path, default)
    occupied = worktrees(path)
    if name == current_branch(path) or f"refs/heads/{name}" in occupied:
        raise SyncError("Текущая или занятая в worktree ветка не удаляется")
    if remote:
        # A local branch may have a different name while tracking this server ref.
        data = git(path, "for-each-ref", "--format=%(refname)%00%(upstream:remotename)%00%(upstream:remoteref)", "refs/heads/")
        for entry in data.splitlines():
            local_ref, upstream_remote, upstream_ref = entry.split("\0")
            if local_ref in occupied and upstream_remote == row.remote and upstream_ref == f"refs/heads/{name}":
                raise SyncError("Удаленную ветку использует рабочая копия через upstream")
    expected = branch.remote if remote else branch.local
    actual = remote_sha(row, name) if remote else _local_sha(path, name)
    if not expected or actual != expected:
        raise SyncError("Удаляемая ветка отсутствует или изменилась; обновите проверку")
    default_sha = remote_sha(row, default) if remote else _local_sha(path, default)
    if not default_sha or not _merged_into(path, expected, default_sha):
        side = "на GitHub" if remote else "локально"
        raise SyncError(f"Не доказано, что все коммиты {name} входят в {default} {side}; удаление запрещено")
    return name, expected, default, default_sha


def delete_branch(row: Repo, branch: Branch, meta: dict, remote: bool) -> bool:
    """Delete a merged branch only, with backup and exact-SHA protection."""
    path = Path(row.path)
    name, expected, default, default_sha = _delete_state(row, branch, meta, remote)
    side = "НА GITHUB" if remote else "ЛОКАЛЬНО"
    say(f"Ветка {row.identity}:{name} {side}: {expected}\nВсе ее коммиты входят в {default}: {default_sha}", "warning")
    phrase = f"УДАЛИТЬ {row.identity}:{name}" if remote else f"УДАЛИТЬ ЛОКАЛЬНО {row.identity}:{name}"
    if prompt(f"Для удаления введите точно: {phrase}") != phrase:
        return False
    fresh = _delete_state(row, branch, meta, remote)
    if fresh != (name, expected, default, default_sha):
        raise SyncError("Ветки или основная ветка изменились во время подтверждения; удаление отменено")
    token = uuid.uuid4().hex
    prefix = f"refs/github-sync-backups/{RUN_ID}/deletions/{token}"
    backup = f"{RESERVE}/heads/{token}/{name}"
    git(path, "update-ref", "--no-deref", backup, expected, "")
    git(path, "update-ref", "--no-deref", prefix + "/default", default_sha, "")
    say(f"Резервные refs: {backup} и {prefix}/default. Восстановление ветки — пункт 3 → 6.", "muted")
    if remote:
        # This lease is used ONLY for a deletion, never for a replacing push.
        check_destination(path, row.remote, row.identity, push=True)
        git(path, "-c", "http.followRedirects=false", "-c", "push.followTags=false", "push",
            "--no-follow-tags", "--recurse-submodules=no",
            f"--force-with-lease=refs/heads/{name}:{expected}", ssh_url(row.identity, path, push=True), f":refs/heads/{name}")
        if remote_sha(row, name):
            raise SyncError("Удаление отправлено, но ветка снова существует; обновите проверку")
    else:
        # CAS protects against a concurrent local ref update; no checkout is done.
        git(path, "update-ref", "--no-deref", "-d", f"refs/heads/{name}", expected)
    say(f"Ветка {row.identity}:{name} удалена {side.lower()}. Резерв сохранен.", "ok")
    return True


def _delete_tags_state(row: Repo, selected: dict[str, str], meta: dict, remote: bool) -> dict:
    if not selected or any(not isinstance(name, str) or not name or not name.isprintable()
                           or not isinstance(oid, str) or not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", oid)
                           for name, oid in selected.items()):
        raise SyncError("Нужны проверенные имена и версии тегов.")
    path = writable_metadata(row)
    if remote:
        check_destination(path, row.remote, row.identity, push=True)
        if row.git_only:
            urls = remote_urls(path, row.remote)
            if len(urls) != 1 or remote_urls(path, row.remote, True) != urls:
                raise SyncError("Без API удаление возможно только при совпадении адресов получения и отправки.")
        else:
            verify_repository(row.identity, meta)
    local = refs(path, "refs/tags")
    _, github = fetch_ssh_refs(row.identity, path)
    result = {}
    for name, expected in selected.items():
        ref = "refs/tags/" + name
        git(path, "check-ref-format", ref)
        if command(["symbolic-ref", "-q", ref], path, (0, 1)).returncode == 0:
            raise SyncError(f"Тег {name} является символической ссылкой. Удаление отменено.")
        actual = (github if remote else local).get(name, "")
        if actual != expected:
            raise SyncError(f"Тег {name} отсутствует или изменился. Повторите проверку.")
        git(path, "cat-file", "-e", expected)
        result[name] = (local.get(name, ""), github.get(name, ""))
    return result


def delete_tags(row: Repo, selected: dict[str, str], meta: dict, remote: bool) -> bool:
    """Delete only the selected tag refs; preserve their exact objects in local reserves."""
    path = Path(row.path)
    state = _delete_tags_state(row, selected, meta, remote)
    side = "НА GITHUB" if remote else "ЛОКАЛЬНО"
    for name, oid in selected.items():
        say(f"  {row.identity} / {name}   {oid}   — удалить {side.lower()}", "warning")
    say("  До удаления сохраню точные версии тегов, включая аннотации. Восстановление — пункт 4 → 5.")
    if remote:
        say("  Локальные теги сохранятся. Для их удаления выберите локальную сторону отдельно.")
    elif any(github for _, github in state.values()):
        say("  Часть выбранных тегов есть на GitHub. Они сохранятся там и снова будут доступны для получения.")
    phrase = f"УДАЛИТЬ ТЕГИ {side} {row.identity}"
    if prompt(f"Для удаления введите точно: {phrase}") != phrase:
        return False
    if _delete_tags_state(row, selected, meta, remote) != state:
        raise SyncError("Теги изменились во время подтверждения. Удаление отменено.")
    token = uuid.uuid4().hex
    commands = []
    for name, oid in selected.items():
        commands.append(f"create {RESERVE}/tags/{token}/{name} {oid}")
        if not remote:
            commands.append(f"delete refs/tags/{name} {oid}")
    command(["update-ref", "--no-deref", "--stdin"], path, input_text="\n".join(commands) + "\n")
    if remote:
        if _delete_tags_state(row, selected, meta, remote) != state:
            raise SyncError("Теги изменились после резервирования. Отправка отменена, резерв сохранён.")
        check_destination(path, row.remote, row.identity, push=True)
        url = ssh_url(row.identity, path, push=True)
        leases = [f"--force-with-lease=refs/tags/{name}:{oid}" for name, oid in selected.items()]
        git(path, "-c", "http.followRedirects=false", "-c", "push.followTags=false", "push",
            "--atomic", "--no-follow-tags", "--recurse-submodules=no", *leases,
            url, *(f":refs/tags/{name}" for name in selected))
        _, remaining = fetch_ssh_refs(row.identity, path)
    else:
        remaining = refs(path, "refs/tags")
    if any(name in remaining for name in selected):
        raise SyncError("После удаления тег появился снова. Повторите проверку; резерв сохранён.")
    say(f"  ✓ Удалено тегов {side.lower()} — {len(selected)}. Резерв сохранён.", "ok")
    return True


def merge_into(row: Repo, source: Branch, target: Branch, use_remote: bool) -> bool:
    """Merge another branch into a LOCAL target; publishing remains separate."""
    path = Path(row.path)
    assert_ready(row, target)
    if not target.local:
        raise SyncError("Сначала создайте локальную целевую ветку")
    source_sha = source.remote if use_remote else source.local
    source_name = source.remote_name if use_remote else source.name
    if not source_sha or not source_name:
        raise SyncError("У выбранного источника нет коммитов")
    actual = remote_sha(row, source_name) if use_remote else _local_sha(path, source_name)
    if actual != source_sha:
        raise SyncError("Исходная ветка изменилась; обновите проверку")
    if not use_remote and source_name == target.name:
        raise SyncError("Источник и цель — одна локальная ветка")
    if special_tree(path, source_sha) or special_tree(path, target.local):
        raise SyncError("Слияние LFS/submodule требует отдельной проверки")
    if _merged_into(path, source_sha, target.local):
        say("Все коммиты источника уже входят в целевую ветку.", "ok")
        return True
    if not command(["merge-base", source_sha, target.local], path, (0, 1)).stdout.strip():
        raise SyncError("У веток нет общего предка; автоматическое слияние запрещено")
    label = (f"{row.remote}/{source_name}" if use_remote else source_name)
    say(f"Источник: {label} ({source_sha})\nЛокальная цель: {target.name} ({target.local})")
    preview(path, target.local, source_sha)
    if not confirm("Подготовить это слияние в отдельной рабочей копии?"):
        return False
    assert_ready(row, target)
    actual = remote_sha(row, source_name) if use_remote else _local_sha(path, source_name)
    if actual != source_sha:
        raise SyncError("Источник изменился во время подтверждения; слияние отменено")
    candidate = Branch(name=target.name, local=target.local, remote_name=source_name, remote=source_sha)
    merged, workspace = merge_candidate(row, candidate, source_label=label)
    if not merged:
        return False
    saved = f"refs/github-sync-backups/{RUN_ID}/candidates/{uuid.uuid4().hex}"
    git(path, "update-ref", saved, merged, "")
    say(f"Кандидат: {merged}\nРезервный ref: {saved}\nРабочая копия: {workspace}", "muted")
    preview(path, target.local, merged)
    if not confirm(f"Применить подготовленное слияние к локальной {target.name}? Отправка на GitHub выполняется отдельно."):
        return False
    assert_ready(row, target)
    if not _merged_into(path, target.local, merged) or not _merged_into(path, source_sha, merged):
        raise SyncError("Кандидат не содержит обе исходные истории; применение запрещено")
    actual = remote_sha(row, source_name) if use_remote else _local_sha(path, source_name)
    if actual != source_sha:
        raise SyncError("Источник изменился. Кандидат сохранён, исходная ветка не обновлена.")
    apply_local(row, target, merged)
    # Candidate worktree is intentionally retained: the user may have edited it.
    say(f"Слияние применено локально. Рабочая копия сохранена: {workspace}", "ok")
    return True


def _conflict_entries(workspace: Path) -> dict[str, dict[int, tuple[str, str]]]:
    output = command(["ls-files", "--unmerged", "-z"], workspace).stdout
    result: dict[str, dict[int, tuple[str, str]]] = {}
    for entry in output.split("\0"):
        if not entry:
            continue
        header, name = entry.split("\t", 1)
        mode, sha, stage = header.split()
        if "\ufffd" in name:
            raise SyncError("Некорректная UTF-8 в имени конфликтного файла; решите конфликт вручную")
        result.setdefault(name, {})[int(stage)] = (mode, sha)
    return result


def _conflict_location(workspace: Path, name: str) -> tuple[Path, bool]:
    relative = Path(name)
    if relative.is_absolute() or any(part in {".", ".."} for part in relative.parts):
        raise SyncError("Недопустимый путь конфликтного файла")
    location = workspace
    for part in relative.parts:
        location = location / part
        if location.is_symlink():
            return location, False
    return location, True


def _save_candidate(workspace: Path, name: str) -> Path | None:
    location, safe = _conflict_location(workspace, name)
    if not safe or not location.is_file():
        return None
    saved = workspace.parent / "file-backups" / uuid.uuid4().hex / Path(name).name
    saved.parent.mkdir(parents=True)
    shutil.copy2(location, saved)
    return saved


def resolve_files(workspace: Path) -> bool:
    """Choose versions only inside an isolated, detached merge worktree."""
    workspace = workspace.resolve()
    common = Path(git(workspace, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()
    if (in_archive(workspace) or in_archive(common)
            or not workspace.is_relative_to(common / "github-sync-worktrees")
            or current_branch(workspace)):
        raise SyncError("Разрешение конфликтов разрешено только в отдельной рабочей копии слияния")
    if not command(["rev-parse", "--verify", "--quiet", "MERGE_HEAD"], workspace, (0, 1)).stdout.strip():
        raise SyncError("В выбранной рабочей копии нет незавершенного слияния")
    while True:
        files = _conflict_entries(workspace)
        if not files:
            return True
        names = sorted(files)
        choice = menu("Файлы с конфликтами", [(str(i), name) for i, name in enumerate(names, 1)], back="Отложить слияние")
        if not choice:
            return False
        if choice not in {str(i) for i in range(1, len(names) + 1)}:
            continue
        name = names[int(choice) - 1]
        stages = files[name]
        location, safe = _conflict_location(workspace, name)
        ordinary = safe and not location.is_dir() and all(mode in {"100644", "100755"} for mode, _ in stages.values())
        choices = [("diff", "Показать различия"), ("manual", "Файл исправлен вручную — проверить и отметить решенным")]
        if ordinary:
            choices[0:0] = [
                ("target", "Взять версию целевой ветки (ours)" if 2 in stages else "Принять удаление в целевой ветке"),
                ("source", "Взять версию источника (theirs)" if 3 in stages else "Принять удаление во входящей ветке"),
            ]
        action = menu(name, choices, back="К списку конфликтов",
                      hints={"diff": "git diff", "manual": "git add",
                             "target": "git checkout --ours" if 2 in stages else "git add -A",
                             "source": "git checkout --theirs" if 3 in stages else "git add -A"})
        if not action:
            continue
        pathspec = ":(literal)" + name
        if action == "diff":
            say(git(workspace, "diff", "--no-ext-diff", "--no-textconv", "--", pathspec))
            continue
        if action not in {"target", "source", "manual"}:
            continue
        if not safe:
            say("Путь содержит символическую ссылку. Исправьте и добавьте файл вручную в этой worktree.", "warning")
            continue
        if action != "manual" and not ordinary:
            continue
        if not confirm(f"{dict(choices)[action]} — {name}? Текущий обычный файл будет сохранён отдельно."):
            continue
        # Re-read the index: another editor/Git process may have resolved it.
        current = _conflict_entries(workspace).get(name)
        if current != stages:
            say("Состояние файла изменилось; список будет обновлен.", "warning")
            continue
        saved = _save_candidate(workspace, name)
        if saved is not None:
            say(f"Копия файла до выбора: {saved}", "muted")
        if action == "manual":
            check = command(["diff", "--check", "--", pathspec], workspace, (0, 2))
            if check.returncode:
                say(check.stdout or check.stderr, "warning")
                say("Git обнаружил маркеры конфликта или ошибки пробелов. Исправьте файл перед продолжением.", "warning")
                continue
        else:
            stage = 2 if action == "target" else 3
            # An absent stage is an explicit choice to keep the deletion.
            if stage not in stages:
                location, safe = _conflict_location(workspace, name)
                if not safe or location.is_dir():
                    raise SyncError("Тип пути изменился; автоматическое удаление отменено")
                if location.exists():
                    location.unlink()
            else:
                git(workspace, "checkout", "--ours" if stage == 2 else "--theirs", "--", pathspec)
        location, safe = _conflict_location(workspace, name)
        if not safe:
            raise SyncError("Путь стал символической ссылкой; добавьте файл вручную")
        git(workspace, "add", "-A", "--", pathspec)


def sync_branch(row: Repo, branch: Branch, meta: dict) -> bool:
    path = Path(row.path)
    if branch.state == "equal":
        return True
    if branch.state not in {"ahead", "behind", "local-only", "remote-only", "diverged-clean", "conflict"}:
        say(f"  • Пропуск {branch.name} — {LABELS[branch.state]}. Требуется ручное решение.", "warning")
        return False
    assert_ready(row, branch)
    if remote_sha(row, branch.remote_name) != branch.remote:
        raise SyncError("GitHub изменился после проверки; запустите снова")
    if branch.state in {"ahead", "local-only"}:
        return push_branch(row, branch, branch.local, meta)
    if branch.state == "remote-only":
        if not confirm(f"Создать локальную ветку {branch.name} в {row.path} из {row.identity}:{branch.remote_name}?"):
            return False
        if remote_sha(row, branch.remote_name) != branch.remote:
            raise SyncError("GitHub изменился во время подтверждения")
        apply_local(row, branch, branch.remote)
        branch.state = "equal"
        return True
    if branch.state == "behind":
        say(f"\n↓ {row.identity} / {branch.name} — получить {commit_number(branch.behind)}", "incoming")
        preview(path, branch.local, branch.remote)
        if not confirm("Обновить локальную ветку fast-forward?"):
            return False
        if remote_sha(row, branch.remote_name) != branch.remote:
            raise SyncError("GitHub изменился во время подтверждения")
        apply_local(row, branch, branch.remote)
        branch.state = "equal"
        return True
    if not confirm(f"{row.identity} / {branch.name}: объединить разошедшиеся истории в отдельной worktree? При конфликте потребуется ваше решение."):
        return False
    assert_ready(row, branch)
    target, workspace = merge_candidate(row, branch)
    if not target:
        return False
    recovery = f"refs/github-sync-backups/{RUN_ID}/candidates/{uuid.uuid4().hex}"
    git(path, "update-ref", recovery, target, "")
    say(f"Merge-коммит сохранен: {recovery}\nWorktree: {workspace}")
    preview(path, branch.local, target)
    if not confirm("Применить этот merge-коммит к локальной ветке?"):
        say("  Исходная ветка не изменена. Кандидат и worktree сохранены для просмотра.")
        return False
    if remote_sha(row, branch.remote_name) != branch.remote:
        raise SyncError("GitHub изменился во время слияния. Вариант слияния сохранён. Повторите проверку в пункте 12.")
    apply_local(row, branch, target)
    branch.state = "ahead"
    say("  Слияние применено локально. Отправку на GitHub можно выбрать отдельно.", "ok")
    return True


def local_project_without_remote(path: Path) -> Path:
    path = path.expanduser().absolute()
    if path.is_symlink() or not path.is_dir() or in_archive(path) or in_archive(path.resolve()):
        raise SyncError("Нужна существующая папка проекта вне archive, без символической ссылки")
    marker = path / ".git"
    if marker.is_symlink() or not marker.exists() or archived_git_dir(path):
        raise SyncError("Нужен локальный Git-проект с собственной .git вне archive")
    if Path(git(path, "rev-parse", "--show-toplevel")).resolve() != path.resolve():
        raise SyncError("Выбранная папка не является корнем Git-проекта")
    if git(path, "remote"):
        raise SyncError("У проекта уже есть remote; существующие адреса не изменяются")
    return path


def proposed_origin(path: Path, identity: str, url: str | None = None) -> str:
    if not scoped_id(identity):
        raise SyncError(f"Разрешены только репозитории {OWNER}")
    if url is None:
        url = github_url(identity)
    # --get-url раскрывает fetch rewrite без сетевого запроса. Push URL проверяется
    # штатным check_destination после добавления origin; отправки здесь нет.
    resolved = git(path, "ls-remote", "--get-url", url)
    if github_id(resolved) != identity:
        raise SyncError("Git URL rewrite перенаправляет origin; привязка отменена")
    return url


def attach_project(path: Path, identity: str) -> bool:
    path = local_project_without_remote(path)
    identity = identity.lower()
    url = proposed_origin(path, identity)
    if not confirm(f"Добавить origin {url} в проект {path}? Отправка коммитов выполняется отдельным действием."):
        return False
    path = local_project_without_remote(path)
    fetch_ssh_refs(identity, path)
    proposed_origin(path, identity, url)
    git(path, "remote", "add", "origin", url)
    try:
        check_destination(path, "origin", identity)
        check_destination(path, "origin", identity, push=True)
    except SyncError as exc:
        raise SyncError(f"origin добавлен, но его адрес не подтвержден: {exc}. Проверьте git remote -v перед дальнейшими действиями") from exc
    say(f"Добавлен origin для {path} → {identity}. Коммиты не отправлялись.", "ok")
    return True


def init_project(path: Path) -> bool:
    def check_folder() -> Path:
        folder = path.expanduser().absolute()
        if folder.is_symlink() or not folder.is_dir() or in_archive(folder) or in_archive(folder.resolve()):
            raise SyncError("Нужна существующая папка вне archive, без символической ссылки")
        if any(part.startswith(".") for part in folder.parts) or any(part.startswith(".") for part in folder.resolve().parts):
            raise SyncError("Git не инициализируется в служебных скрытых папках")
        for parent in (folder, *folder.parents):
            if os.path.lexists(parent / ".git") or ((parent / "HEAD").is_file() and (parent / "objects").is_dir() and (parent / "config").is_file()):
                raise SyncError("Git-проект уже существует здесь или в родительской папке")
        # Вложенные папки archive проверяем на наличие самостоятельных Git-проектов.
        pending = [folder.resolve()]
        while pending:
            current = pending.pop()
            if os.path.lexists(current / ".git") or ((current / "HEAD").is_file() and (current / "objects").is_dir() and (current / "config").is_file()):
                raise SyncError("Папка содержит вложенный Git-проект; выберите отдельный проект")
            try:
                with os.scandir(current) as entries:
                    for entry in entries:
                        if entry.is_dir(follow_symlinks=False):
                            child = Path(entry.path)
                            if entry.name.casefold() == ARCHIVE and in_archive(child):
                                raise SyncError("В папке есть корневой архив проектов. Выберите отдельный проект.")
                            pending.append(child)
            except OSError as exc:
                raise SyncError(f"Не удалось проверить папку перед git init: {exc}") from exc
        return folder

    folder = check_folder()
    if not confirm(f"Инициализировать Git в {folder}? Будет создана только .git; добавление файлов и первый коммит выполняются отдельно."):
        return False
    folder = check_folder()
    git(folder, "init")
    say(f"Git инициализирован в {folder}. Файлы не добавлены в индекс.", "ok")
    return True


def clone_destination(identity: str, meta: dict, root: Path) -> Path:
    if not scoped_id(identity):
        raise SyncError(f"Клонирование разрешено только для {OWNER}")
    name = meta.get("name", identity.split("/")[1])
    if (not isinstance(name, str) or f"{OWNER}/{name}".lower() != identity
            or name.casefold() in {".", "..", ".git"} or "/" in name):
        raise SyncError("Некорректное имя каталога для clone")
    return root / name


def clone_missing(identity: str, meta: dict, root: Path, *, confirmed: bool = False) -> bool:
    destination = clone_destination(identity, meta, root)
    if in_archive(destination, root):
        say(f"  • Пропуск clone {identity} — каталог archive зарезервирован", "warning")
        return False
    if os.path.lexists(destination):
        say(f"  • Пропуск clone {identity} — путь уже занят — {destination}", "warning")
        return False
    # URL конструируем сами, не принимаем чужой clone_url из ответа API.
    url = github_url(identity)
    if not confirmed and not confirm(f"Клонировать {identity} в {destination}? Все серверные ветки будут доступны как remote-tracking."):
        return False
    if os.path.lexists(destination):
        say(f"  • Пропуск clone {identity} — путь уже занят — {destination}", "warning")
        return False
    if meta.get("git_only"):
        fetch_ssh_refs(identity)
    else:
        verify_repository(identity, meta, allow_archived=True)
    if ssh_url(identity) != url:
        raise SyncError("SSH-адрес изменился. Клонирование отменено.")
    if os.path.lexists(destination):
        say(f"  • Пропуск clone {identity} — путь уже занят — {destination}", "warning")
        return False
    command(["git", "-c", "http.followRedirects=false", "clone", "--no-recurse-submodules", "--", url, str(destination)])
    say(f"  ✓ Клонирован {identity} в {destination}", "ok")
    return True


def missing_objects(path: Path) -> list[str]:
    """Все локальные ссылки, история перемещений веток и индексы рабочих копий."""
    result = git(path, "rev-list", "--objects", "--no-object-names", "--all",
                 "--reflog", "--indexed-objects", "--missing=print")
    missing = {line[1:] for line in result.splitlines() if line.startswith("?")}
    if any(not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", oid) for oid in missing):
        raise SyncError("Git вернул некорректный список недостающих объектов.")
    return sorted(missing)


def verify_source_identity(row: Repo, meta: dict) -> None:
    """Старое имя принимаем только при совпадении постоянного ID на GitHub."""
    path = Path(row.path)
    old = row.remote_identity
    if OWNER != "rvburov" or not scoped_id(old) or not scoped_id(row.identity):
        raise SyncError("Операция доступна только для подтверждённых репозиториев rvburov.")
    if SSH_ACTIVE is None or SSH_ACTIVE.owner != OWNER:
        raise SyncError("Не подтверждён аккаунт SSH. Повторите проверку.")
    check_destination(path, row.remote, old)
    if not meta.get("id"):
        raise SyncError("GitHub не подтвердил ID репозитория.")
    verify_repository(row.identity, meta)
    if old == row.identity:
        return
    previous = api(f"repos/{old}")
    if (not isinstance(previous, dict) or previous.get("id") != meta["id"]
            or str(previous.get("full_name", "")).lower() != row.identity):
        raise SyncError("Не удалось подтвердить переименование проекта по ID.")


def conversion_source(row: Repo, meta: dict) -> str:
    verify_source_identity(row, meta)
    return ssh_url(row.identity, Path(row.path))


def check_linked_copies(path: Path) -> None:
    # Резерв покрывает вложенные worktree, в том числе после переноса общей папки.
    # Для внешних копий нельзя обещать сохранение локальных файлов этим резервом.
    storage = path / ".git/worktrees"
    if storage.is_symlink():
        raise SyncError("Каталог рабочих копий является ссылкой.")
    if not storage.is_dir():
        return
    for admin in storage.iterdir():
        link = admin / "gitdir"
        if admin.is_symlink() or link.is_symlink() or not link.is_file():
            raise SyncError(f"Не удалось проверить рабочую копию {admin.name}.")
        marker = admin / os.fsdecode(link.read_bytes().rstrip(b"\r\n"))
        if in_archive(marker):
            raise SyncError("Связанная рабочая копия находится в archive.")
        marker = marker.resolve()
        if marker.is_relative_to(path) and not in_archive(marker) and marker.is_file():
            continue
        # Обе стороны ссылки могли сохранить старый корень после переноса.
        if not marker.exists() and marker.name == ".git" and len(marker.parents) >= 4:
            old_root = marker.parents[3]
            candidate = path / marker.relative_to(old_root)
            if (marker.parents[1].name == "worktrees" and not in_archive(candidate)
                    and candidate.resolve() == candidate and candidate.is_file()):
                previous = old_root / ".git/worktrees" / admin.name
                if candidate.read_bytes().rstrip(b"\r\n") == b"gitdir: " + os.fsencode(previous):
                    continue
        raise SyncError(f"Рабочая копия {admin.name} не подтверждена внутри проекта. Проверьте git worktree list.")


def conversion_config(row: Repo) -> tuple[bytes, list[str]]:
    """Действие доступно и с правками в файлах. Менять индекс или ветки ему не нужно."""
    path = Path(row.path)
    dot = path / ".git"
    if (not path.is_absolute() or path.resolve() != path or in_archive(path)
            or not dot.is_dir() or dot.is_symlink() or archived_git_dir(path)):
        raise SyncError("Нужна основная папка проекта с собственной .git вне archive.")
    if (Path(git(path, "rev-parse", "--show-toplevel")).resolve() != path
            or Path(git(path, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve() != dot
            or os.path.lexists(dot / "objects/info/alternates") or os.path.lexists(dot / "objects/info/http-alternates")):
        raise SyncError("Обнаружена внешняя база Git. Автоматическое преобразование отключено.")
    for item in (dot / "config", dot / "objects", dot / "objects/pack", dot / "objects/info"):
        if item.is_symlink():
            raise SyncError(f"Служебный путь Git является ссылкой — {item}")
    if any(os.path.lexists(dot / name) for name in ("config.lock", "index.lock", "HEAD.lock", "packed-refs.lock")):
        raise SyncError("Работает другой процесс Git. Завершите его и повторите проверку.")
    check_linked_copies(path)
    problems = blockers(path)
    if problems:
        raise SyncError(" ".join(problems))
    if current_branch(path) != row.current or not row.current:
        raise SyncError("Текущая ветка изменилась или не выбрана. Повторите проверку.")
    active = active_branch(row)
    if not active or git(path, "rev-parse", "--verify", "HEAD") != active.local:
        raise SyncError("Текущий коммит не подтверждён. Повторите проверку.")
    if status_files(path) != row.dirty:
        raise SyncError("Список локальных изменений поменялся. Откройте меню заново.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", row.remote):
        raise SyncError("Недопустимое имя источника Git.")
    check_destination(path, row.remote, row.remote_identity)
    # Не отключаем чужие источники и параметры из глобальных или подключаемых файлов.
    pattern = r"^(extensions\.partialclone|remote\..*\.(promisor|partialclonefilter))$"
    def fields(*options: str) -> list[str]:
        return command(["config", *options, "--name-only", "--get-regexp", pattern],
                       path, (0, 1)).stdout.splitlines()

    keys = fields("--local", "--no-includes")
    prefix = f"remote.{row.remote}."
    allowed = {prefix + "promisor", prefix + "partialclonefilter", "extensions.partialclone"}
    if (not keys or set(keys) - allowed or sorted(keys) != sorted(fields())
            or len(keys) != len(set(keys)) or not partial_clone(path)
            or config(path, "extensions.partialclone") not in ("", row.remote)):
        raise SyncError("Нужен один источник частичной копии в локальной .git/config. Настройки не изменены.")
    return (dot / "config").read_bytes(), keys


def filesystem_path(path: Path) -> str:
    """Длинные пути Windows для файловых вызовов; проверки используют обычные Path."""
    value = os.fspath(path)
    if os.name != "nt":
        return value
    value = os.path.abspath(value)
    if value.startswith("\\\\?\\"):
        return value
    if value.startswith("\\\\"):
        return "\\\\?\\UNC\\" + value[2:]
    return "\\\\?\\" + value


def project_snapshot(path: Path, *, include_objects: bool = True) -> dict:
    """Фиксируем содержимое, тип и права файлов. Символические ссылки не раскрываем."""
    resolved = path.resolve()
    if in_archive(path) or in_archive(resolved):
        raise SyncError("Нельзя резервировать проекты из корневого архива.")
    path = resolved
    result = {}

    def visit(folder: Path) -> None:
        with os.scandir(filesystem_path(folder)) as entries:
            for entry in entries:
                item = folder / entry.name
                rel = item.relative_to(path)
                if not include_objects and rel == Path(".git/objects"):
                    continue
                info = entry.stat(follow_symlinks=False)
                mode = info.st_mode
                if stat.S_ISLNK(mode):
                    if rel.parts[0] == ".git":
                        raise SyncError(f"Ссылка внутри базы Git — {rel}. Нужна ручная проверка.")
                    value = os.readlink(filesystem_path(item))
                elif stat.S_ISDIR(mode):
                    if entry.name.casefold() == ARCHIVE and in_archive(item):
                        raise SyncError("Резервная копия захватила бы корневой архив. Выберите отдельный проект.")
                    value = None
                    visit(item)
                elif stat.S_ISREG(mode):
                    digest = hashlib.sha256()
                    with open(filesystem_path(item), "rb") as src:
                        for block in iter(lambda: src.read(1024 * 1024), b""):
                            digest.update(block)
                    value = digest.digest()
                else:
                    raise SyncError(f"Нельзя сохранить специальный файл {rel}. Закройте приложение и повторите.")
                result[rel] = (mode, info.st_size if stat.S_ISREG(mode) else 0, value)

    visit(path)
    return result


def backup_for_conversion(path: Path, destination: Path, snapshot: dict) -> None:
    """Копия находится вне дерева проектов. Не объединяем её с существующей папкой."""
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=False)
    needed = sum(size for _, size, _ in snapshot.values())
    if shutil.disk_usage(destination.parent).free < needed:
        raise SyncError("Недостаточно свободного места для полной резервной копии.")
    pending = destination.parent / ".incomplete"
    scope = "базу Git" if path.name == ".git" else "файлы и .git"
    say(f"  Сохраняю {scope} в {destination}…", "muted")
    shutil.copytree(filesystem_path(path), filesystem_path(pending), symlinks=True)
    if project_snapshot(pending) != snapshot:
        raise SyncError("Копия не совпадает с исходными файлами. Операция отменена.")
    pending.rename(destination)
    say(f"  ✓ Резервная копия проверена — {destination}", "ok")


def replace_local_config(path: Path, expected: bytes, replacement: bytes) -> None:
    """Обновляем весь файл одним переименованием и соблюдаем блокировку Git."""
    target = path / ".git/config"
    lock = target.with_name("config.lock")
    fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(replacement)
            stream.flush()
            os.fsync(stream.fileno())
        if target.is_symlink() or target.read_bytes() != expected:
            raise SyncError("Конфигурация изменилась в другом процессе. Перезапись отменена.")
        shutil.copymode(target, lock)
        os.replace(lock, target)
    except BaseException:
        lock.unlink(missing_ok=True)
        raise


def renamed_origin(row: Repo) -> bool:
    # Разные имена локальной папки и репозитория сами по себе ничего не означают.
    return (OWNER == "rvburov" and row.remote == "origin"
            and scoped_id(row.remote_identity) and scoped_id(row.identity)
            and row.remote_identity != row.identity)


def origin_config(row: Repo, expected: str) -> tuple[bytes, dict[str, str]]:
    """Проверяем и локальные значения, и реальные адреса после правил подстановки Git."""
    path = Path(row.path)
    dot = path / ".git"
    target = dot / "config"
    if (path.resolve() != path or in_archive(path) or not dot.is_dir() or dot.is_symlink()
            or archived_git_dir(path) or target.is_symlink() or not target.is_file()
            or Path(git(path, "rev-parse", "--show-toplevel")).resolve() != path
            or Path(git(path, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve() != dot):
        raise SyncError("Нужна основная папка проекта с собственной .git/config вне archive.")
    original = target.read_bytes()

    def values(key: str, *options: str) -> list[str]:
        raw = command(["config", *options, "--null", "--get-all", key], path, (0, 1)).stdout
        return raw.removesuffix("\0").split("\0") if raw else []

    urls = {}
    for key in ("remote.origin.url", "remote.origin.pushurl"):
        local = values(key, "--local", "--no-includes")
        if local != values(key) or len(local) > 1:
            raise SyncError(f"У {key} несколько значений или адрес задан вне .git/config.")
        if local:
            url = local[0]
            if (not url.isprintable() or github_id(url) != expected
                    or ("://" in url and "@" in urlsplit(url).netloc
                        and not url.startswith("ssh://git@"))):
                raise SyncError(f"У {key} другой репозиторий или нестандартный адрес. Изменение отменено.")
            urls[key] = url
    if "remote.origin.url" not in urls:
        raise SyncError("В .git/config не найден локальный адрес origin.")
    for push in (False, True):
        key = "remote.origin.pushurl" if push and "remote.origin.pushurl" in urls else "remote.origin.url"
        if remote_urls(path, "origin", push) != [urls[key]]:
            raise SyncError("Git подменяет адрес origin. Проверьте правила insteadOf и pushInsteadOf.")
    check_destination(path, "origin", expected, push=True)
    return original, urls


@dataclass
class MaintenancePlan:
    row: Repo
    original: bytes = field(repr=False)
    before: dict[str, str] = field(default_factory=dict)
    after: dict[str, str] = field(default_factory=dict)
    keys: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    destination: Path | None = None

    def check_state(self, settings: Settings) -> None:
        if load_settings() != settings:
            raise SyncError("Настройки скрипта изменились. Выберите пункт 12.")
        if self.before and origin_config(self.row, self.row.remote_identity) != (self.original, self.before):
            raise SyncError("Адреса или настройки Git изменились. Выберите пункт 12.")
        if self.keys and conversion_config(self.row) != (self.original, self.keys):
            raise SyncError("Настройки частичной копии изменились. Выберите пункт 12.")


def new_origin_urls(row: Repo, meta: dict, before: dict[str, str]) -> dict[str, str]:
    path = Path(row.path)
    canonical = str(meta.get("full_name", row.identity))
    if canonical.lower() != row.identity:
        raise SyncError("Имена в отчёте и в данных GitHub различаются. Выберите пункт 12.")
    after = {}
    for key, url in before.items():
        # Заменяем только owner/name. Протокол, SSH-псевдоним, порт и суффикс сохраняются.
        bare = url.rstrip("/").removesuffix(".git")
        if not bare.lower().endswith(row.remote_identity):
            raise SyncError("Не удалось однозначно выделить старое имя в адресе origin.")
        new = bare[:-len(row.remote_identity)] + canonical + url[len(bare):]
        if github_id(new) != row.identity or git(path, "ls-remote", "--get-url", new) != new:
            raise SyncError("Не удалось подтвердить новый адрес. Настройки origin не изменены.")
        after[key] = new
    return after


def check_backup_path(destination: Path, root: Path, path: Path) -> None:
    base = Path.home() / "GitHubSync-Backups" / OWNER
    if (destination.parent.parent != base or destination.resolve() != destination
            or in_archive(destination) or destination.is_relative_to(root) or destination.is_relative_to(path)):
        raise SyncError("Резерв должен находиться вне проектов и archive, без перенаправления пути.")


def maintenance_actions(row: Repo, mode: str) -> tuple[bool, bool]:
    """В общем списке проект появляется один раз, даже если нужны оба действия."""
    return (mode in {"origin", "both"} and renamed_origin(row),
            mode in {"full", "both"} and PARTIAL in row.blockers)


def prepare_maintenance(row: Repo, mode: str, meta: dict, root: Path, settings: Settings) -> MaintenancePlan:
    origin, full = maintenance_actions(row, mode)
    identities = {row.remote_identity, row.identity}
    if (not (origin or full) or row.readonly or row.errors or row.git_only or row.comparison != "git-refs"
            or row.dirty is None or identities & settings.readonly
            or (identities | {row.path}) & settings.excluded):
        raise SyncError("Проект исключён, доступен только для проверки или проверен не полностью.")
    if origin and row.remote_identity in settings.external:
        raise SyncError("К старому имени привязана внешняя папка. Сначала снимите привязку в пункте 13.")
    path = Path(row.path)
    if full:
        original, keys = conversion_config(row)
        conversion_source(row, meta)
        plan = MaintenancePlan(row, original, keys=keys, missing=missing_objects(path))
        base = Path.home() / "GitHubSync-Backups" / OWNER
        name = f"{row.identity.split('/')[1]}-{RUN_ID}-{uuid.uuid4().hex[:6]}"
        plan.destination = base / name / path.name
        check_backup_path(plan.destination, root, path)
        if not origin:
            return plan
        current, before = origin_config(row, row.remote_identity)
        if current != original:
            raise SyncError("Настройки Git изменились во время проверки. Выберите пункт 12.")
    else:
        verify_source_identity(row, meta)
        original, before = origin_config(row, row.remote_identity)
        plan = MaintenancePlan(row, original)
    plan.before = before
    plan.after = new_origin_urls(row, meta, before)
    return plan


def show_maintenance(plan: MaintenancePlan) -> None:
    row = plan.row
    say(f"\n  {row.identity}   •   {row.path}", "title")
    for key, url in plan.before.items():
        label = "origin" if len(plan.before) == 1 else (
            "origin для отправки" if key.endswith(".pushurl") else "origin для получения")
        say(f"    {label}   {url} → {plan.after[key]}", "incoming")
    if plan.destination:
        say(f"    Полная копия. Не хватает объектов Git — {len(plan.missing)}. "
            f"Файлов с локальными правками — {len(row.dirty)}.")
        show_working_files(row, limit=4)
        if not plan.missing:
            say("    Все объекты уже есть. Загружать историю не потребуется.", "muted")
        say(f"    Резерв всей папки, включая .git и игнорируемые файлы — {plan.destination}", "title")
        if not plan.after and row.identity != row.remote_identity:
            say(f"    Старый адрес {row.remote} останется прежним.", "warning")
    elif PARTIAL in row.blockers:
        say("    Копия останется частичной.", "muted")


def finish_maintenance(plan: MaintenancePlan, expected: dict | None) -> None:
    """Сохраняем оба изменения одной заменой .git/config после проверки резерва и загрузки."""
    row, original = plan.row, plan.original
    path = Path(row.path)
    with tempfile.TemporaryDirectory(prefix="github-sync-config-") as folder:
        draft = Path(folder) / "config"
        draft.write_bytes(original)
        for key, new in plan.after.items():
            git(path, "config", "--file", str(draft), "--no-includes", "--fixed-value",
                "--replace-all", key, new, plan.before[key])
        for key in plan.keys:
            git(path, "config", "--file", str(draft), "--no-includes", "--unset-all", key)
        updated = draft.read_bytes()
    if not updated or updated == original:
        raise SyncError("Не удалось подготовить новую конфигурацию Git.")
    replace_local_config(path, original, updated)
    try:
        if plan.after and origin_config(row, row.identity) != (updated, plan.after):
            raise SyncError("После записи адреса origin не совпали с подтверждёнными.")
        if expected is not None:
            if partial_clone(path) or missing_objects(path):
                raise SyncError("Git всё ещё показывает частичную копию или пропуски в истории.")
            git(path, "fsck", "--full", "--no-dangling", "--no-progress")
            after = project_snapshot(path, include_objects=False)
            if after.pop(Path(".git/config"), None) is None or after != expected:
                raise SyncError("Изменились файлы, индекс или ссылки Git. Проверьте проект и резервную копию.")
        if (path / ".git/config").read_bytes() != updated:
            raise SyncError("Во время проверки изменилась конфигурация Git.")
    except BaseException:
        try:
            replace_local_config(path, updated, original)
            say("  Возвращена прежняя конфигурация Git.", "warning")
        except (OSError, SyncError) as exc:
            say(f"  ! Не удалось вернуть настройки Git. Проверьте .git/config — {exc}", "error")
        raise


def apply_maintenance(plan: MaintenancePlan, meta: dict, root: Path, settings: Settings, record: dict) -> None:
    row = plan.row
    path = Path(row.path)
    plan.check_state(settings)
    if plan.destination is None:
        verify_source_identity(row, meta)
        plan.check_state(settings)
        finish_maintenance(plan, None)
        return

    destination, missing = plan.destination, plan.missing
    check_backup_path(destination, root, path)
    say("  Проверяю содержимое папки перед копированием…", "muted")
    snapshot = project_snapshot(path)
    check_backup_path(destination, root, path)
    backup_for_conversion(path, destination, snapshot)
    record["backup"] = str(destination)
    if (destination / ".git/config").read_bytes() != plan.original:
        raise SyncError("Настройки Git изменились при резервировании.")
    expected = {k: v for k, v in snapshot.items() if k.parts[:2] != (".git", "objects")}
    del snapshot
    plan.check_state(settings)
    source = conversion_source(row, meta)
    if missing_objects(path) != missing:
        raise SyncError("Набор объектов изменился после просмотра плана. Повторите проверку.")
    # Пустой stdin мог бы включить обычный fetch. Передаём только проверенные OID.
    for start in range(0, len(missing), 1000):
        batch = missing[start:start + 1000]
        say(f"  Загрузка объектов {start + 1}–{start + len(batch)} из {len(missing)}…", "incoming")
        check_destination(path, row.remote, row.remote_identity)
        command(["-c", "http.followRedirects=false", "-c", "fetch.negotiationAlgorithm=noop",
                 "fetch", "--no-filter", "--stdin", "--refmap=", "--no-tags", "--no-prune",
                 "--no-prune-tags", "--no-write-fetch-head", "--no-recurse-submodules",
                 "--no-auto-maintenance", "--no-write-commit-graph", source],
                path, input_text="\n".join(batch) + "\n")
    remaining = missing_objects(path)
    if remaining:
        raise SyncError(f"Не удалось получить все объекты. Осталось {len(remaining)}. Фильтр сохранён.")
    say("  Проверяю файлы, ветки и целостность базы Git…", "muted")
    if project_snapshot(path, include_objects=False) != expected:
        raise SyncError("Рабочие файлы или служебные данные изменились во время загрузки. Фильтр сохранён.")
    plan.check_state(settings)
    expected.pop(Path(".git/config"))
    finish_maintenance(plan, expected)


def cleanup_refs(paths: list[Path]) -> list[str]:
    errors = []
    for path in paths:
        try:
            names = git(path, "for-each-ref", "--format=%(refname)", FETCH_PREFIX + "/").splitlines()
            for name in names:
                git(path, "update-ref", "-d", name)
        except SyncError as exc:
            errors.append(f"Не удалось удалить временные refs {FETCH_PREFIX} в {path}: {exc}")
    return errors


SYNC_ACTIONS = {
    "behind": "Получить изменения с GitHub (fast-forward)",
    "ahead": "Отправить локальные коммиты на GitHub",
    "local-only": "Опубликовать эту ветку на GitHub",
    "remote-only": "Создать локальную ветку из версии GitHub",
    "diverged-clean": "Подготовить локальное слияние с GitHub",
    "conflict": "Разобрать конфликт в отдельной рабочей копии",
}


def active_branch(row: Repo) -> Branch | None:
    return next((b for b in row.branches if b.local and b.name == row.current), None)


def has_outgoing(row: Repo) -> bool:
    """Только активная ветка. Не добавляем в пункт 2 все старые локальные ветки."""
    b = active_branch(row)
    return bool(b and b.local and b.remote_name and b.state in {"ahead", "local-only"})


def project_count(rows: Iterable[Repo]) -> int:
    """Один репозиторий может иметь несколько локальных копий и отличий."""
    return len({row.identity or row.path for row in rows})


def visible_branches(row: Repo) -> list[Branch]:
    return [b for b in row.branches if not (b.state == "remote-only" and b.name in row.ignored)]


def branch_differs(branch: Branch) -> bool:
    return branch.state not in {"equal", "unknown", "stale", "unlinked", "other-upstream"}


def branch_label(row: Repo, b: Branch) -> str:
    target = f" → {b.remote_name}" if b.remote_name and b.remote_name != b.name else ""
    star = "* " if b.local and b.name == row.current else ""
    return f"{star}{b.name}{target}   {BRANCH_STYLES.get(b.state, ('•', 'warning'))[0]} {branch_summary(b)}"


RESERVE = "refs/github-sync-archive"


def metadata_backup(row: Repo, root: Path) -> Path:
    """Независимая проверенная копия базы, включая журналы старых веток."""
    path = Path(row.path)
    data = path / ".git"
    destination = Path.home() / "GitHubSync-Backups" / OWNER / f"{path.name}-git-{RUN_ID}-{uuid.uuid4().hex[:6]}" / "git-data"
    check_backup_path(destination, root, path)
    if (not data.is_dir() or data.is_symlink() or (data / "objects/info/alternates").exists()
            or Path(git(path, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve() != data):
        raise SyncError("Нужна основная рабочая папка с собственной базой Git.")
    backup_for_conversion(data, destination, project_snapshot(data))
    return destination


def writable_metadata(row: Repo) -> Path:
    path = Path(row.path)
    if (not row.fetched or not row.fetch_prefix or not row.current or row.errors or row.readonly
            or not scoped_id(row.identity) or row.identity != row.remote_identity or row.unlinked
            or path.resolve() != path or in_archive(path) or archived_git_dir(path)
            or (path / ".git").is_symlink() or not (path / ".git").is_dir()
            or any(r != SUBMODULES for r in row.blockers) or partial_clone(path)
            or any(r != SUBMODULES for r in blockers(path)) or current_branch(path) != row.current
            or Path(git(path, "rev-parse", "--show-toplevel")).resolve() != path
            or row.dirty is None or status_files(path) != row.dirty):
        raise SyncError("Папка изменилась или недоступна для обслуживания. Повторите проверку.")
    check_destination(path, row.remote, row.identity)
    return path


@dataclass(frozen=True)
class WorktreeLink:
    admin: Path
    marker: Path
    state: str
    branch: str = ""
    target: Path | None = None
    note: str = ""
    forward: bytes = b""
    reverse: bytes = b""

    @property
    def folder(self) -> Path:
        return (self.target or self.marker).parent

    @property
    def issue(self) -> bool:
        return self.state not in {"ok", "archived"}


def link_bytes(path: Path) -> bytes:
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_size > 16384 or path.resolve() != path
            or in_archive(path)):
        raise SyncError("Служебная ссылка недоступна или перенаправлена.")
    return path.read_bytes()


def link_path(data: bytes, parent: Path, prefix: bytes = b"") -> Path:
    if not data.startswith(prefix):
        raise SyncError("Неизвестный формат ссылки Git.")
    name = os.fsdecode(data[len(prefix):].rstrip(b"\r\n"))
    if not name or not name.isprintable():
        raise SyncError("Не удалось прочитать путь Git.")
    target = Path(os.path.abspath(parent / name))
    if in_archive(target) or target.resolve() != target:
        raise SyncError("Путь проходит через архив или символическую ссылку.")
    return target


def absent(path: Path) -> bool:
    # Ошибку доступа нельзя принимать за отсутствие каталога.
    try:
        path.lstat()
    except FileNotFoundError:
        return True
    return False


def inspect_worktree(path: Path, admin: Path) -> WorktreeLink:
    marker = admin / "gitdir"
    branch = ""
    try:
        if (admin.resolve() != admin or not admin.is_dir()
                or link_path(link_bytes(admin / "commondir"), admin) != path / ".git"):
            raise SyncError("Общая база Git не подтверждена.")
        raw_head = os.fsdecode(link_bytes(admin / "HEAD").strip())
        if raw_head.startswith("ref: refs/heads/"):
            branch = raw_head[len("ref: refs/heads/"):]
        forward = link_bytes(admin / "gitdir")
        marker = link_path(forward, admin)
        if marker.name != ".git":
            raise SyncError("Путь не указывает на .git.")
        if not absent(marker):
            raw = link_bytes(marker)
            back = link_path(raw, marker.parent, b"gitdir: ")
            if back == admin:
                state = "archived" if marker.is_relative_to(Path.home() / "GitHubSync-Backups") else "ok"
                return WorktreeLink(admin, marker, state, branch, marker, forward=forward, reverse=raw)
            if (len(back.parts) < 5 or back.parts[-4:] != admin.parts[-4:] or not absent(back.parents[1])
                    or not Path(os.fsdecode(raw[8:].strip())).is_absolute()):
                raise SyncError("Обратная ссылка ведёт в другую базу или не подтверждена.")
            return WorktreeLink(admin, marker, "repair", branch, marker, "старый адрес базы Git", forward, raw)
        if not absent(marker.parent):
            raise SyncError("Папка существует, но в ней нет ссылки .git.")
        # Перенесён весь проект вместе с вложенными рабочими папками.
        for old in marker.parents[1:]:
            if old.name != path.name or not absent(old / ".git"):
                continue
            rel = marker.relative_to(old)
            new = path / rel
            if rel.parts[0] == ".git" or in_archive(new) or new.resolve() != new or absent(new):
                continue
            raw = link_bytes(new)
            if link_path(raw, new.parent, b"gitdir: ") == old / ".git/worktrees" / admin.name:
                return WorktreeLink(admin, marker, "repair", branch, new, "перемещён проект", forward, raw)
            raise SyncError("Новая папка связана с другой базой.")
        return WorktreeLink(admin, marker, "missing", branch, note="папка не найдена", forward=forward)
    except (SyncError, OSError, RuntimeError, ValueError) as exc:
        return WorktreeLink(admin, marker, "blocked", branch, note=str(exc))


def worktree_links(path: Path) -> list[WorktreeLink]:
    storage = path / ".git/worktrees"
    try:
        if in_archive(path) or not (path / ".git").is_dir() or absent(storage):
            return []
        if storage.resolve() != storage:
            raise SyncError("Неожиданный путь к данным рабочих папок.")
        return [inspect_worktree(path, admin) for admin in sorted(storage.iterdir())]
    except (SyncError, OSError, RuntimeError) as exc:
        return [WorktreeLink(storage, storage, "blocked", note=str(exc))]


def find_markers(item: WorktreeLink, root: Path, extra: Path | None = None) -> tuple[list[Path], int]:
    """Ищем именно указатель в известную базу, не открываем содержимое проектов."""
    home = Path.home()
    if extra:
        roots = [extra]
    else:
        roots = [root, item.marker.parent.parent, home / ".codex/worktrees"]
        roots.extend(p for p in home.iterdir() if not p.name.startswith(".")
                     and p.name not in {"Library", "AppData", "Applications", "Pictures", "Movies", "Music", "Videos"})
    bases = set(roots)
    seen, matches = set(), set()
    skipped = 0
    deadline = time.monotonic() + 25
    while roots:
        folder = roots.pop()
        if folder in seen or in_archive(folder, root) or folder.is_relative_to(home / "GitHubSync-Backups"):
            continue
        if time.monotonic() > deadline or len(seen) > 150000:
            raise SyncError("Достигнут предел поиска. Укажите папку для отдельной проверки.")
        try:
            if not folder.is_dir() or folder.is_symlink() or (folder in (home, Path(folder.anchor)) and not extra):
                continue
            if folder in bases and folder.resolve() != folder:
                continue
            seen.add(folder)
            with os.scandir(folder) as files:
                for entry in files:
                    if entry.name == ".git" and entry.is_file(follow_symlinks=False):
                        p = Path(entry.path)
                        try:
                            back = link_path(link_bytes(p), folder, b"gitdir: ")
                        except (OSError, SyncError, ValueError, RuntimeError):
                            skipped += 1
                            continue
                        if back == item.admin:
                            matches.add(p)
                        elif back.parts[-4:] == item.admin.parts[-4:] and absent(back):
                            # Потенциальная копия с двумя устаревшими ссылками. Не удаляем регистрацию.
                            skipped += 1
                    elif (entry.name not in {".git", "node_modules", ".venv", "__pycache__", ".cache",
                                            ".Trash", "vendor", ".npm", ".gradle", ".cargo"}
                          and entry.is_dir(follow_symlinks=False)):
                        roots.append(Path(entry.path))
        except (OSError, SyncError, ValueError, RuntimeError):
            skipped += 1
    return sorted(matches), skipped


def checked_worktree(row: Repo, item: WorktreeLink) -> Path:
    path = writable_metadata(row)
    admin = item.admin
    if (admin.parent != path / ".git/worktrees" or item not in worktree_links(path)
            or item.state not in {"repair", "ok", "missing"}
            or any(not absent(admin / n) for n in ("locked", "index.lock", "HEAD.lock", "gitdir.lock",
                   "MERGE_HEAD", "REVERT_HEAD", "CHERRY_PICK_HEAD", "rebase-merge", "rebase-apply",
                   "sequencer", "BISECT_START", "modules"))):
        raise SyncError("Регистрация изменилась, заблокирована или занята операцией Git.")
    if (not item.branch or item.branch == row.current or not item.branch.isprintable()
            or not worktree_registered_at(worktrees(path), item.branch, item.marker.parent)
            or sum(other.branch == item.branch for other in worktree_links(path)) != 1
            or not (item.admin / "index").is_file() or (item.admin / "index").is_symlink()):
        raise SyncError("Не подтверждена отдельная зарегистрированная ветка.")
    return path


def replace_link(file: Path, old: bytes, new: bytes) -> None:
    if old == new:
        return
    lock = file.with_name(file.name + ".lock")
    with lock.open("xb") as stream:
        try:
            stream.write(new)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            lock.unlink(missing_ok=True)
            raise
    try:
        if link_bytes(file) != old:
            raise SyncError("Ссылка изменилась во время операции.")
        shutil.copymode(file, lock)
        os.replace(lock, file)
    finally:
        lock.unlink(missing_ok=True)


def check_folder(folder: Path, path: Path, root: Path) -> None:
    if (folder.resolve() != folder or in_archive(folder, root) or path.is_relative_to(folder)
            or folder.is_relative_to(path / ".git") or folder.is_relative_to(Path.home() / "GitHubSync-Backups")
            or not (folder.is_relative_to(Path.home()) or folder.is_relative_to(root))
            or folder in {root, Path.home()} or folder.parent == Path.home() and folder.name.startswith(".")):
        raise SyncError("Нельзя изменять эту рабочую папку.")


def repair_link(row: Repo, root: Path, item: WorktreeLink, found: Path | None = None) -> None:
    path = checked_worktree(row, item)
    marker = found or item.target
    if not marker or marker.name != ".git" or item.state not in {"repair", "missing"}:
        raise SyncError("Нет проверенной новой ссылки.")
    folder = marker.parent
    check_folder(folder, path, root)
    reverse = link_bytes(marker)
    if found:
        if item.state != "missing" or link_path(reverse, folder, b"gitdir: ") != item.admin:
            raise SyncError("Не подтверждена связь с исходным проектом.")
    elif reverse != item.reverse:
        raise SyncError("Рабочая папка уже изменилась.")
    if item.state == "repair" and item.marker == marker:
        # При одностороннем переносе дополнительно связываем папку с индексом по содержимому.
        probe = [f"--git-dir={item.admin}", f"--work-tree={folder}", "diff-files", "--quiet", "--"]
        if command(probe, path, (0, 1)).returncode:
            raise SyncError("Содержимое отличается от индекса. Требуется ручная сверка.")
    dest = metadata_backup(row, root).parent
    snapshot = project_snapshot(folder)
    backup_for_conversion(folder, dest / "working-copy" / folder.name, snapshot)
    checked_worktree(row, item)
    if (snapshot != project_snapshot(folder) or reverse != link_bytes(marker)
            or project_snapshot(item.admin) != project_snapshot(dest / "git-data/worktrees" / item.admin.name)):
        raise SyncError("Рабочая папка изменилась во время резервирования.")
    forward = os.fsencode(marker.as_posix()) + b"\n"
    backward = b"gitdir: " + os.fsencode(item.admin.as_posix()) + b"\n"
    link = item.admin / "gitdir"
    # git worktree repair может исправить и другие регистрации. Меняем только выбранную пару.
    replace_link(marker, reverse, backward)
    try:
        replace_link(link, item.forward, forward)
        try:
            if (inspect_worktree(path, item.admin).state != "ok" or current_branch(folder) != item.branch
                    or Path(git(folder, "rev-parse", "--absolute-git-dir")) != item.admin
                    or Path(git(folder, "rev-parse", "--show-toplevel")) != folder
                    or not worktree_registered_at(worktrees(path), item.branch, folder)):
                raise SyncError("Не удалось подтвердить исправленный путь.")
            after = project_snapshot(folder)
            for files in (after, snapshot):
                files.pop(Path(".git"), None)
            if after != snapshot:
                raise SyncError("Содержимое рабочих файлов изменилось во время проверки.")
        except BaseException:
            replace_link(link, forward, item.forward)
            raise
    except BaseException:
        replace_link(marker, backward, reverse)
        raise
    say(f"  ✓ {row.identity} / {item.branch} — связь исправлена. Правок — {len(status_files(folder))}.", "ok")


def completed_worktree(row: Repo, item: WorktreeLink) -> tuple[str, str]:
    path = checked_worktree(row, item)
    if item.state not in {"missing", "ok"}:
        raise SyncError("Сначала восстановите связи рабочей папки.")
    branch = item.branch
    oid = refs(path, "refs/heads").get(branch)
    primary, remote = verified_default(row)
    local = refs(path, "refs/heads").get(primary)
    if (not oid or not local or primary == branch or row.current == branch or not branch.isprintable()
            or not _merged_into(path, oid, local) or not _merged_into(path, oid, remote)):
        raise SyncError("Ветка основная, текущая или ещё не слита с основной на обеих сторонах.")
    if absent(item.admin / "index") or command(
            [f"--git-dir={item.admin}", "diff-index", "--cached", "--quiet", oid, "--"], path, (0, 1)).returncode:
        raise SyncError("Индекс рабочей папки отсутствует или содержит изменения.")
    if item.state == "missing":
        parent = item.folder.parent
        if (not parent.is_dir() or parent.resolve() != parent or not os.access(parent, os.R_OK | os.X_OK)
                or not item.folder.is_relative_to(Path.home()) or not absent(item.folder)
                or item.folder.is_relative_to(Path.home() / "GitHubSync-Backups")):
            raise SyncError("Проверьте доступ к исходной папке и подключение диска.")
    else:
        if (blockers(item.folder) or current_branch(item.folder) != branch
                or git(item.folder, "status", "--porcelain", "--untracked-files=all", "--ignored")):
            raise SyncError("Есть изменения, игнорируемые файлы или ограничение Git. Папка остаётся на месте.")
    return oid, remote


def archive_worktree(row: Repo, root: Path, item: WorktreeLink, expected: tuple[str, str]) -> None:
    path = Path(row.path)
    if completed_worktree(row, item) != expected:
        raise SyncError("После выбора изменилась ветка.")
    dest = metadata_backup(row, root).parent
    if item.state == "ok":
        check_folder(item.folder, path, root)
        snapshot = project_snapshot(item.folder)
        backup_for_conversion(item.folder, dest / "working-copy" / item.folder.name, snapshot)
        if snapshot != project_snapshot(item.folder):
            raise SyncError("Рабочая папка изменилась во время копирования.")
    if (project_snapshot(item.admin) != project_snapshot(dest / "git-data/worktrees" / item.admin.name)
            or completed_worktree(row, item) != expected):
        raise SyncError("Регистрация или ветка изменились во время копирования.")
    oid, _ = expected
    backup = f"{RESERVE}/heads/{uuid.uuid4().hex}/{item.branch}"
    git(path, "check-ref-format", backup)
    command(["update-ref", "--no-deref", "--stdin"], path,
            input_text=f"verify refs/heads/{item.branch} {oid}\ncreate {backup} {oid}\n")
    if git(path, "rev-parse", "--verify", backup) != oid:
        raise SyncError("Не удалось подтвердить резервную ссылку.")
    checked_worktree(row, item)
    if (refs(path, "refs/heads").get(item.branch) != oid
            or project_snapshot(item.admin) != project_snapshot(dest / "git-data/worktrees" / item.admin.name)):
        raise SyncError("Перед переносом изменилась ветка или регистрация.")
    if item.state == "missing":
        if item.marker.is_relative_to(Path.home() / "GitHubSync-Backups"):
            raise SyncError("Ссылка указывает на резерв.")
        matches, skipped = find_markers(item, root)
        if matches or skipped:
            raise SyncError("Повторный поиск не подтвердил отсутствие рабочей папки. Регистрация сохранена.")
        checked_worktree(row, item)
        # Не вызываем prune, который затронул бы все недоступные папки.
        stored = dest / "registration"
        if not absent(stored) or not absent(item.folder):
            raise SyncError("Рабочая папка появилась снова или место резерва занято.")
        item.admin.rename(stored)
        try:
            if ("refs/heads/" + item.branch in worktrees(path) or not absent(item.folder)
                    or refs(path, "refs/heads").get(item.branch) != oid
                    or project_snapshot(stored) != project_snapshot(dest / "git-data/worktrees" / item.admin.name)):
                raise SyncError("Изменились данные рабочей папки. Проверьте резерв.")
        except BaseException:
            if absent(item.admin):
                stored.rename(item.admin)
            raise
        say(f"  ✓ В резерв перенесена только регистрация — {stored}. Ветка сохранена.", "ok")
    else:
        archived = dest / "archived-worktree"
        if not absent(archived) or project_snapshot(item.folder) != snapshot:
            raise SyncError("Файлы изменились перед переносом или место архива уже занято.")
        git(path, "worktree", "move", "--", str(item.folder), str(archived))
        if current_branch(archived) != item.branch or git(archived, "rev-parse", "HEAD") != oid:
            raise SyncError("Проверьте перемещённую папку и резерв.")
        say(f"  ✓ Ветка сохранена. Рабочая папка перемещена в {archived}.", "ok")


def verified_default(row: Repo) -> tuple[str, str]:
    path = Path(row.path)
    check_destination(path, row.remote, row.identity)
    lines = git(path, "ls-remote", "--symref", "--", ssh_url(row.identity, path), "HEAD").splitlines()
    for line in lines:
        if line.startswith("ref: refs/heads/") and line.endswith("\tHEAD"):
            name = line[16:-5]
            tip = refs(path, row.fetch_prefix + "/heads").get(name)
            if tip and f"{tip}\tHEAD" in lines:
                return name, tip
    raise SyncError("Не подтверждена основная ветка на GitHub. Повторите проверку.")


def archive_candidates(row: Repo) -> dict[str, str]:
    path = Path(row.path)
    occupied = worktrees(path)
    candidates = {b.name: b.local for b in row.branches if b.state == "local-only" and b.local
                  and not b.remote and b.name != row.current and "refs/heads/" + b.name not in occupied}
    if not candidates:
        return {}
    default, tip = verified_default(row)
    primary = refs(path, "refs/heads").get(default)
    return {name: oid for name, oid in candidates.items() if name != default and primary
            and _merged_into(path, oid, primary) and _merged_into(path, oid, tip)}


def reserves(path: Path, kind: str) -> dict[str, str]:
    prefix = f"{RESERVE}/{kind}"
    return {key: oid for key, oid in refs(path, prefix).items() if re.fullmatch("[0-9a-f]{32}/.+", key)}


def change_refs(row: Repo, root: Path, kind: str, plan: dict[str, tuple[str, str, str]]) -> None:
    """(Текущая версия, целевая версия, источник резерва). Одна транзакция на проект."""
    if kind not in {"heads", "tags"} or not plan:
        raise SyncError("Пустой или неизвестный план.")
    path = writable_metadata(row)
    metadata_backup(row, root)
    writable_metadata(row)
    heads, tags = fetch_ssh_refs(row.identity, path)
    occupied = worktrees(path)
    local = refs(path, "refs/" + kind)
    stored = reserves(path, kind)
    allowed = archive_candidates(row) if kind == "heads" and any(not x[1] for x in plan.values()) else {}
    commands, saved = [], {}
    transaction = uuid.uuid4().hex
    for name, (old, new, source) in plan.items():
        ref = f"refs/{kind}/{name}"
        git(path, "check-ref-format", ref)
        if (not name.isprintable() or "\ufffd" in name or old == new or local.get(name, "") != old
                or command(["symbolic-ref", "-q", ref], path, (0, 1)).returncode == 0):
            raise SyncError("Имя, тип или версия ссылки изменились.")
        if source:
            if (not new or stored.get(source) != new or source.partition("/")[2] != name
                    or (kind == "heads" and old)):
                raise SyncError("Нельзя восстановить поверх существующей ветки или из чужого резерва.")
            commands.append(f"verify {RESERVE}/{kind}/{source} {new}")
        if kind == "heads":
            if (ref in occupied or name == row.current or not source and
                    (name in heads or allowed.get(name) != old or new)):
                raise SyncError("Ветка занята, появилась на GitHub или не подтверждено слияние.")
        elif not source and (not old or not new or row.tag_pairs.get(name) != (old, new)
                             or tags.get(name) != new or refs(path, row.fetch_prefix + "/tags").get(name) != new):
            raise SyncError("Тег изменился после проверки.")
        if old:
            backup = f"{RESERVE}/{kind}/{transaction}/{name}"
            commands.append(f"create {backup} {old}")
            saved[backup] = old
        if not new:
            commands.append(f"delete {ref} {old}")
        elif old:
            commands.append(f"update {ref} {new} {old}")
        else:
            commands.append(f"create {ref} {new}")
    writable_metadata(row)
    if kind == "heads" and set(worktrees(path)).intersection(f"refs/heads/{name}" for name in plan):
        raise SyncError("Ветка занята другой рабочей папкой.")
    command(["update-ref", "--no-deref", "--stdin"], path, input_text="\n".join(commands) + "\n")
    actual = refs(path, "refs/" + kind)
    if (any(actual.get(name, "") != target for name, (_, target, _) in plan.items())
            or any(git(path, "rev-parse", "--verify", ref) != oid for ref, oid in saved.items())):
        raise SyncError("Проверьте состояние ссылок и резервные копии.")
    say(f"  ✓ {row.identity} — проверено ссылок {len(plan)}. Рабочие файлы сохранены.", "ok")


def edits_digest(row: Repo) -> str:
    """Отпечаток индекса и содержимого. Никогда не сохраняем текст правок в настройках."""
    root = Path(row.path)
    digest = hashlib.sha256()
    if status_files(root) != row.dirty:
        raise SyncError("Список правок уже изменился.")
    for entry in row.dirty:
        code, name = entry[:2], entry[3:]
        target = root / name
        if (code not in {" M", "M ", "MM", "A ", "AM", "??"} or not name.isprintable()
                or "\ufffd" in name or not target.is_relative_to(root) or target.resolve() != target
                or in_archive(target) or not target.is_file()):
            raise SyncError("Запоминание доступно только для обычных файлов без конфликтов.")
        staged = command(["--literal-pathspecs", "ls-files", "--stage", "-z", "--", name], root).stdout
        digest.update(json.dumps([entry, staged, target.stat().st_mode]).encode())
        part = hashlib.sha256()
        with target.open("rb") as src:
            for block in iter(lambda: src.read(1024 * 1024), b""):
                part.update(block)
        digest.update(part.digest())
    return digest.hexdigest()


def decisions_for(row: Repo, kinds: set[str]) -> list[Decision]:
    if (not kinds or not row.fetched or not row.fetch_prefix or row.errors or row.unlinked
            or not scoped_id(row.identity) or row.identity != row.remote_identity or row.dirty is None
            or row.comparison == "stale" or any(reason != SUBMODULES for reason in row.blockers)
            or any(entry[:2] in CONFLICT_CODES for entry in row.dirty)
            or (row.trial and (row.trial.error or row.trial.conflicts))):
        return []
    path = Path(row.path)
    if path != path.resolve() or in_archive(path) or archived_git_dir(path):
        return []
    common = Path(git(path, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()
    shared = str(common.parent if common.name == ".git" else common)
    result = []

    def add(kind, name, *data):
        folder = row.path if kind in {"pin", "edits"} else shared
        value = json.dumps([row.remote, str(common), *data], ensure_ascii=True).encode()
        result.append(Decision(row.identity, folder, kind, name, hashlib.sha256(value).hexdigest()))

    if kinds & {"branch", "pin", "edits"}:
        local = refs(path, "refs/heads")
        for b in row.branches:
            if not b.local or local.get(b.name) != b.local:
                continue
            info = (b.state, b.local, b.remote_name, b.remote)
            if "branch" in kinds and b.state in {"local-only", "upstream-missing"} and not b.remote:
                add("branch", b.name, *info)
            if b.name != row.current:
                continue
            if "pin" in kinds and b.state == "behind" and b.remote and not row.dirty:
                add("pin", b.name, *info)
            if "edits" in kinds and row.dirty and b.state in {"equal", "local-only", "upstream-missing"}:
                add("edits", b.name, *info, edits_digest(row))
    if "tag" in kinds:
        tags = refs(path, "refs/tags")
        for name, (old, new) in row.tag_pairs.items():
            if old and old != new and tags.get(name) == old:
                add("tag", name, old, new)
    return result


def branch_pending(row: Repo, b: Branch) -> bool:
    return branch_differs(b) and not (
        b.state == "behind" and b.name == row.current and "pin/" + b.name in row.remembered
        or b.state in {"local-only", "upstream-missing"} and "branch/" + b.name in row.remembered)


def pending_files(row: Repo) -> bool:
    b = active_branch(row)
    return bool(row.dirty and "edits/" + (row.current or "") not in row.remembered
                or has_outgoing(row) and b and branch_pending(row, b))


def choose_many(title: str, pairs: list) -> list:
    if not pairs:
        say("  Подходящих вариантов нет.", "muted")
        return []
    section(title)
    labels = [label for _, label in pairs]
    for i, label in enumerate(labels, 1):
        say(f"  {i:>3}.  {label}")
    answer = prompt("Номера, диапазоны или «все». Enter — отмена", labels).strip()
    if answer.casefold() in {"все", "всё", "all", "*"}:
        return [item for item, _ in pairs]
    return [pairs[i - 1][0] for i in parse_project_numbers(answer, len(pairs))]


@dataclass
class Session:
    root: Path
    depth: int | None
    settings: Settings
    cleanup: list[Path]
    results: list[dict]
    rows: list[Repo] = field(default_factory=list)
    catalog: dict[str, dict] | None = None
    missing: dict[str, dict[str, str] | None] = field(default_factory=dict)
    notices: list[str] = field(default_factory=list)
    plain: list[str] = field(default_factory=list)
    suppressed: set[str] = field(default_factory=set)
    force_git: bool = False
    interactive: bool = False
    mode: str = "git"
    mode_reason: str = ""

    matched: set[Decision] = field(default_factory=set)

    def match_decisions(self) -> None:
        self.matched.clear()
        saved = set(self.settings.decisions)
        for r in self.rows:
            r.remembered = []
            kinds = {d.kind for d in saved if d.repo == r.identity}
            if not kinds or not self.authenticated:
                continue
            try:
                matches = saved.intersection(decisions_for(r, kinds))
            except (SyncError, OSError) as exc:
                say(f"  ! {r.identity} — решение не применено. {exc}", "warning")
                continue
            self.matched.update(matches)
            r.remembered = sorted(d.kind + "/" + d.name for d in matches)

    def decision_report(self) -> None:
        problems = [(row, item) for row, item in self.registered_worktrees() if item.issue]
        if problems:
            section("РАБОЧИЕ ПАПКИ С ОШИБКАМИ   /   пункт 10")
            for row, item in problems:
                say(f"  {row.identity} / {item.branch or item.admin.name} — {item.note}", "warning")
        if self.settings.decisions:
            section("СОХРАНЁННЫЕ РЕШЕНИЯ   /   отмена в пункте 13")
            for d in self.settings.decisions:
                status = "учтено" if d in self.matched else "не применяется, проверьте заново"
                say(f"  {d.label}   •   {status}", "muted" if d in self.matched else "warning")

    def persist_settings(self, settings: Settings) -> None:
        SETTINGS_PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        lock = SETTINGS_PATH.with_suffix(".decisions.lock")
        lock.open("x").close()
        try:
            if load_settings() != self.settings:
                raise SyncError("Настройки изменились в другом окне. Повторите проверку.")
            save_settings(settings)
        finally:
            lock.unlink(missing_ok=True)
        self.settings = _settings_decode(_settings_data(settings))

    def store_decisions(self, records: list[Decision]) -> None:
        self.persist_settings(replace(self.settings, decisions=records))
        self.match_decisions()

    def review_decisions(self) -> None:
        options = [(d, d.label + ("   ✓" if d in self.matched else "   [не применяется]"))
                   for d in self.settings.decisions]
        remove = choose_many("ОТМЕНИТЬ СОХРАНЁННЫЕ РЕШЕНИЯ", options)
        if remove and confirm("Вернуть выбранные различия в счётчики без изменения проектов?"):
            self.store_decisions([d for d in self.settings.decisions if d not in remove])
            say("  ✓ Решения отменены. Файлы и история сохранены.", "ok")

    def decision_choices(self, kind: str, *, strict: bool = False) -> dict[Decision, Repo]:
        choices = {}
        if not self.authenticated:
            return choices
        for row in self.rows:
            if row.identity not in (self.catalog or {}):
                continue
            if kind == "tag" and not any(old and old != new for old, new in row.tag_pairs.values()):
                continue
            if kind == "branch" and not any(b.local and not b.remote and b.state in
                                             {"local-only", "upstream-missing"} for b in row.branches):
                continue
            if kind == "pin" and (row.dirty or not any(b.name == row.current and b.state == "behind"
                                                      for b in row.branches)):
                continue
            try:
                for record in decisions_for(row, {kind}):
                    if record not in self.matched:
                        choices.setdefault(record, row)
            except (SyncError, OSError) as exc:
                if strict:
                    raise
                say(f"  ! {row.identity} — {exc}", "warning")
        return choices

    def remember(self, kind: str) -> None:
        if not self.authenticated:
            raise SyncError("Нужна проверка через SSH.")
        choices = self.decision_choices(kind)
        items = [(d, d.label) for d in choices]
        chosen = choose_many("ЗАПОМНИТЬ РЕШЕНИЕ   /   " + DECISION_NAMES[kind], items)
        if not chosen:
            return
        for d in chosen:
            r = choices[d]
            if kind == "edits":
                show_working_files(r)
            if kind == "tag":
                old, new = r.tag_pairs[d.name]
            else:
                b = next(x for x in r.branches if x.name == d.name and x.local)
                old, new = b.local, b.remote
            say(f"  {d.repo} / {d.name}   •   локально {old[:10]}   •   GitHub {new[:10] or 'нет'}")
        say("  На этом компьютере. Новые изменения снова попадут в счётчики. Отмена в пункте 13.")
        if not confirm(f"Запомнить решения ({len(chosen)}) без изменения файлов, веток и тегов?"):
            return
        # Сверяем ещё раз и записываем весь выбор только после успешной проверки.
        checked = {}
        for d in chosen:
            r = choices[d]
            if r.path not in checked:
                checked[r.path] = self.inspect(Path(r.path))
            if d not in decisions_for(checked[r.path], {kind}):
                raise SyncError(f"{d.repo} изменился. Решения не сохранены. Повторите проверку.")
        keys = {d.key for d in chosen}
        self.store_decisions([d for d in self.settings.decisions if d.key not in keys] + chosen)
        say(f"  ✓ Сохранено решений — {len(chosen)}.", "ok")

    @property
    def git_only(self) -> bool:
        return self.mode == "git"

    @property
    def authenticated(self) -> bool:
        return SSH_ACTIVE is not None and SSH_ACTIVE.owner == OWNER

    @lesson_summary("Проверка проекта")
    def inspect(self, path: Path) -> Repo:
        row = inspect_repo(path, self.catalog if self.authenticated else None, len(self.cleanup), self.cleanup, self.settings,
                           git_only=self.git_only)
        row.readonly = row.identity in self.settings.readonly
        row.ignored = list(self.settings.ignored.get(row.identity, []))
        check_incoming(row)
        if row.identity in self.settings.excluded:
            self.suppressed.add(row.identity)
        return row

    @lesson_summary("Проверка проектов")
    def scan(self) -> None:
        archived: set[str] = set()
        paths, self.notices, plain = discover(self.root, self.depth, archived)
        paths, self.plain, self.suppressed = apply_settings(self.settings, paths, plain, self.notices)
        # Каталог API и список проверенных через Git адресов — разные источники.
        # При каждом обновлении начинаем с пустого списка, включая смену режима.
        self.catalog = {}
        self.missing = {}
        ssh_error = start_ssh(interactive=self.interactive)
        if ssh_error:
            self.notices.append(ssh_error)
            if not self.interactive:
                say(f"  ! {ssh_error}", "error")
        self.catalog, self.mode_reason = open_catalog(self.force_git or bool(ssh_error))
        self.mode = API_MODE
        if ssh_error:
            self.mode_reason = ssh_error
        elif self.mode_reason:
            say(f"  {self.mode_reason}", "muted")
        if self.mode == "public":
            say("  Git по SSH. Открытый каталог GitHub читается без авторизации.", "muted")
        self.rows = []
        interactive = DISPLAY_MODE != 4 and sys.stdout.isatty() and os.environ.get("TERM") != "dumb"
        width = max(1, min(shutil.get_terminal_size().columns - 1, 80))
        try:
            for i, path in enumerate(paths, 1):
                if interactive:
                    name = " ".join(clean_text(path.name).split())
                    progress = f"  Проверка {i}/{len(paths)}   {name}"
                    print("\r" + progress[:width].ljust(width), end="", flush=True)
                row = self.inspect(path)
                if (row.identity not in self.settings.excluded
                        and (row.identity or row.unlinked or row.errors)):
                    self.rows.append(row)
        finally:
            if interactive and paths:
                print("\r" + " " * width + "\r", end="", flush=True)
        if not self.git_only:
            visible = {k: v for k, v in self.catalog.items() if k not in self.suppressed and not v.get("git_only")}
            self.missing = github_only(self.rows, visible, archived, self.notices)
        if self.authenticated:
            seen = {r.identity for r in self.rows} | {r.remote_identity for r in self.rows}
            for identity in sorted(self.settings.known - seen - self.suppressed - self.settings.excluded):
                if identity in self.catalog or identity.split("/")[1].casefold() in archived:
                    continue
                try:
                    heads, _ = fetch_ssh_refs(identity)
                except SyncError as exc:
                    self.notices.append(f"Не подтверждён SSH-адрес {identity}. {exc}")
                    continue
                self.catalog[identity] = {"full_name": identity, "git_only": True}
                self.missing[identity] = heads

    @lesson_summary("Рабочие файлы")
    def refresh_working_files(self) -> None:
        """Обновляем локальные файлы; сетевой снимок коммитов не пересчитывается."""
        file_errors = ("Не удалось проверить рабочие файлы.", "Не удалось обновить рабочие файлы.")
        head_error = "Не удалось обновить состояние локальной ветки."
        stale = ("Локальная ветка или её коммиты изменились после проверки. "
                 "Выберите пункт 12 для полной повторной проверки.")
        for row in self.rows:
            if not (row.identity or row.unlinked):
                continue
            path = Path(row.path)
            row.trial = None
            try:
                dirty = status_files(path)
            except (SyncError, OSError) as exc:
                row.dirty = None
                row.errors = [error for error in row.errors if not error.startswith(file_errors)]
                row.errors.append(f"Не удалось обновить рабочие файлы. {exc}")
                continue
            row.dirty = dirty
            row.errors = [error for error in row.errors if not error.startswith(file_errors)]
            if row.current is None:
                continue
            try:
                current = current_branch(path)
                head = command(["rev-parse", "--verify", "HEAD"], path, (0, 128)).stdout.strip()
            except (SyncError, OSError) as exc:
                row.errors = [error for error in row.errors if not error.startswith(head_error)]
                row.errors.append(f"{head_error} {exc}")
                continue
            row.errors = [error for error in row.errors if not error.startswith(head_error)]
            previous = active_branch(row)
            expected_head = previous.local if previous else ""
            if current != row.current or (row.current and head != expected_head):
                row.fetched = False
                row.comparison = "stale"
                if stale not in row.blockers:
                    row.blockers.append(stale)
                for branch in row.branches:
                    branch.state = "stale"
                    branch.ahead = branch.behind = None
                    branch.conflict_files = []
                row.current = current
                if current:
                    active = next((branch for branch in row.branches if branch.name == current), None)
                    if active is None:
                        row.branches.append(Branch(current, local=head, state="stale"))
                    else:
                        active.local = head
            check_incoming(row)
        self.match_decisions()

    def show(self) -> None:
        self.refresh_working_files()
        show_report(self.rows, self.catalog if self.authenticated else None, self.plain, self.notices, self.missing, self.suppressed,
                    git_only=self.git_only, public_only=self.mode == "public")
        self.decision_report()

    def reasons(self, row: Repo, *, incoming: bool = False) -> list[str]:
        count = operation_copies(row, self.rows) if incoming else sum(r.identity == row.identity for r in self.rows)
        reasons = sync_reasons(row, count, incoming=incoming)
        if row.identity not in (self.catalog or {}) or not row.fetched or row.dirty is None:
            reasons.append("Нет полной проверки Git для этой копии.")
        return reasons

    def change(self, action: str, key: str, operation, row: Repo | None = None, *,
               incoming: bool = False, local_files: bool = False) -> None:
        """Перепроверяем затронутую копию даже после частично выполненной операции."""
        record = {"action": action, "repo": key, "result": "interrupted"}
        if row:
            record["path"] = row.path
        self.results.append(record)
        try:
            if (self.catalog is None or key in self.settings.readonly or key in self.settings.excluded
                    or (row and (self.file_reasons(row) if local_files else self.reasons(row, incoming=incoming)))):
                raise SyncError("Действие недоступно. Повторите проверку.")
            record["result"] = "done" if operation() else "skipped"
            if record["result"] == "skipped" and (row is None or local_files):
                # При отмене до записи достаточно обычной локальной перепроверки меню.
                # Если коммит уже создан, commit_or_send вернёт True даже при отмене push.
                return
        except (SyncError, OSError) as exc:
            record.update(result="error", error=clean_text(str(exc)))
            say(f"  ! {key} — {exc}", "error")
        if row:
            related = [r for r in self.rows if r.identity == row.identity] if (incoming or local_files) else [row]
            for other in related:
                self.rows[self.rows.index(other)] = self.inspect(Path(other.path))
            for error in (e for r in self.rows if r.identity == row.identity for e in r.errors):
                say(f"  ! Повторная проверка {key} — {error}", "error")
            self.match_decisions()
        else:
            self.scan()

    def save(self, settings: Settings) -> None:
        self.persist_settings(settings)
        say(f"  ✓ Настройки сохранены в {SETTINGS_PATH}", "ok")
        self.scan()

    def eligible(self) -> list[tuple[Repo, Branch]]:
        return [(r, b) for r, b in self.incoming() if b.remote and not self.reasons(r, incoming=True)
                and not (r.trial and r.trial.conflicts)]

    def incoming(self) -> list[tuple[Repo, Branch]]:
        return [(row, b) for row in self.rows if (b := active_branch(row)) and b.state == "behind" and branch_pending(row, b)]

    def overview(self) -> None:
        incoming = self.incoming()
        ready = {r.path for r, _ in self.eligible()}
        dirty = [r for r in self.rows if r.dirty]
        ahead = sum(b.state == "ahead" for r in self.rows if (b := active_branch(r)))
        say(f"\n  С привязкой — {sum(bool(r.identity) for r in self.rows)}   ↓ GitHub впереди — {len(incoming)}   ↑ Локально впереди — {ahead}", "title")
        for row, b in incoming[:6]:
            why = []
            if row.path not in ready:
                if PARTIAL in row.blockers:
                    why.append("частичная копия")
                if SUBMODULES in row.blockers or any(".gitmodules" in x for x in row.blockers):
                    why.append("подмодули")
                if row.remote_identity and row.remote_identity != row.identity:
                    why.append("старый адрес")
                if row.dirty:
                    why.append("правки в файлах")
                if row.readonly:
                    why.append("только проверка")
                if not why:
                    why.append("причина в пункте 1")
            conflict = row.trial and row.trial.conflicts
            action = "в плане" if row.path in ready else "пропуск — " + ", ".join(why)
            if conflict:
                action = "конфликт локальных правок — пункт 5"
            count = commit_number(b.behind) if b.behind else "GitHub впереди"
            say(f"    {Path(row.path).name} / {b.name}   ↓ {count}   {action}",
                "error" if conflict else "warning" if why else "ok")
        if len(incoming) > 6:
            say(f"    Ещё проектов — {len(incoming) - 6}. Список в пункте 1.", "muted")
        say(f"  Правки вне коммитов   •   проектов — {len(dirty)}   •   файлов — {sum(len(r.dirty) for r in dirty)}", "title")
        for row in dirty[:6]:
            names = ", ".join(line[3:] for line in row.dirty[:3])
            more = f"   (+{len(row.dirty) - 3})" if len(row.dirty) > 3 else ""
            say(f"    {Path(row.path).name}   →   {names}{more}", "local")
        if len(dirty) > 6:
            say(f"    Ещё проектов — {len(dirty) - 6}. Список в пункте 2.", "muted")
        self.warn_if_stale()

    def warn_if_stale(self) -> None:
        if any(r.comparison == "stale" for r in self.rows):
            say("  ! После проверки сменились ветки или коммиты. Повторите проверку в пункте 12.", "warning")

    @staticmethod
    def compare_edits(row: Repo, b: Branch, name: str | None = None) -> None:
        paths = [":(literal)" + name] if name else [":(literal)" + line[3:] for line in row.dirty]
        for title, commits in [("На компьютере", [b.local]), ("На GitHub", [b.local, b.remote])]:
            say(f"  {title} относительно исходного коммита", "title")
            say(git(Path(row.path), "diff", "--no-ext-diff", "--no-textconv", "--no-color",
                    *commits, "--", *paths) or "  Нет изменений.")

    def edit_choice(self, row: Repo, b: Branch) -> str:
        show_working_files(row)
        while True:
            action = menu(row.identity + " — обновление с резервом", [
                ("keep", "Обновить и перенести мои правки"),
                ("diff", "Сравнить локальные и входящие правки"),
                ("github", "Принять GitHub вместо всех локальных правок"),
                ("skip", "Пропустить проект")], "Пропустить проект",
                hints={"keep": "git merge --ff-only", "diff": "git diff", "github": "git merge --ff-only"})
            if action != "diff":
                return action
            self.compare_edits(row, b)

    def resolve_incoming(self, row: Repo, b: Branch) -> None:
        say(f"  {row.identity} / {b.name}   •   {row.path}", "title")
        show_trial(row)
        reasons = self.reasons(row, incoming=True)
        if row.trial.error:
            self.compare_edits(row, b)
            return
        if reasons:
            # Ограничения на запись не мешают сравнить две уже полученные версии.
            wrapped("  Только сравнение. " + " ".join(reasons), "warning")
            while True:
                action = menu("Просмотр без изменений", [
                    ("compare", "Сравнить мои правки с изменениями на GitHub"),
                    ("history", "Посмотреть коммиты и различия")], hints=FILE_HINTS)
                if not action:
                    return
                if action == "compare":
                    self.compare_edits(row, b)
                else:
                    self.view(row, b)
        self.choose_conflicts(row, b)

    def choose_conflicts(self, row: Repo, b: Branch, release=None) -> None:
        choices = {}
        names = row.trial.conflicts
        versions = intermediate_releases(row, b) if not release else []
        say("  Пункты 2 и 3 заменяют спорный файл целиком. Остальные правки переносятся автоматически.", "warning")
        if not names:
            self.compare_edits(row, b)
        actions = [("diff", "Сравнить изменения"), ("local", "Взять мой файл целиком"),
                   ("github", "Взять файл с GitHub целиком")]
        if len(names) > 1:
            actions.append(("all-diff", "Сравнить все локальные и входящие правки в моих файлах"))
        for i, name in enumerate(names, 1):
            available = list(actions)
            if name in row.trial.combinable:
                available.append(("both", "Сохранить обе вставки — сначала GitHub, затем мою"))
            if i == 1 and versions:
                available.append(("release", "Обновить до конкретного тега из истории ветки"))
            while True:
                action = menu(f"[{i}/{len(names)}] {name}", available, "Отложить весь проект",
                              hints={"diff": "git diff", "all-diff": "git diff"})
                if not action:
                    say("  Проект отложен. Выбранные версии не применены.", "muted")
                    return
                if action in {"diff", "all-diff"}:
                    self.compare_edits(row, b, name if action == "diff" else None)
                    continue
                if action == "release":
                    selected = pick("До какого выпуска обновить?", [
                        (item, f"{item[0]}  •  {item[2][:12]}") for item in versions])
                    if not selected:
                        continue
                    branch = replace(b, remote=selected[2], behind=None)
                    target = replace(row, branches=[branch if x is b else x for x in row.branches], trial=None)
                    if special_tree(Path(row.path), branch.remote):
                        raise SyncError("В выбранном выпуске есть подмодули или Git LFS.")
                    check_incoming(target)
                    if not target.trial or target.trial.error or target.trial.fingerprint != row.trial.fingerprint:
                        raise SyncError("Не удалось подтвердить перенос на выбранную версию. Повторите проверку.")
                    say(f"  До {selected[0]} ({branch.remote[:12]}). Более новые коммиты останутся в пункте 1.", "warning")
                    preview(Path(row.path), b.local, branch.remote)
                    self.choose_conflicts(target, branch, selected)
                    return
                if action == "both":
                    self.compare_edits(row, b, name)
                    if not confirm("Сохранить оба добавленных блока в этом порядке — GitHub, затем локальный?"):
                        continue
                choices[name] = action
                break
        for name, source in choices.items():
            labels = {"local": "мой файл", "github": "GitHub", "both": "обе вставки"}
            say(f"  {name} — " + labels[source], "warning")
        if release:
            say(f"  Выбран выпуск {release[0]} — {b.remote[:12]}. Ветка остаётся {b.name}.", "title")
        say("  Резерв всей папки, включая .git и игнорируемые файлы, может содержать секреты.", "warning")
        if confirm(f"Создать резерв, обновить {row.identity} и применить выбранные версии?"):
            original = next(item for item in self.rows if item.path == row.path)
            self.change("resolve-update " + b.name + (" " + release[0] if release else ""), row.identity,
                        lambda: update_with_edits(row, b, self.root, choices=choices, release=release),
                        original, incoming=True)
        else:
            say("  Обновление отменено. Выбранные версии не применены.", "muted")

    def batch(self) -> None:
        items = self.eligible()
        ready = {r.path for r, _ in items}
        skipped = [(r, b) for r, b in self.incoming() if r.path not in ready]
        if skipped:
            section(f"ПОЧЕМУ ОБНОВЛЕНИЕ ПРОПУЩЕНО — {len(skipped)}")
            for row, b in skipped:
                say(f"  {Path(row.path).name} / {b.name}   ↓ {branch_summary(b)}", "warning")
                if row.trial and row.trial.conflicts:
                    show_trial(row)
                    reasons = self.reasons(row, incoming=True)
                    if reasons and not row.trial.error:
                        wrapped("  Пункт 5 — только сравнение. " + " ".join(reasons), "warning")
                else:
                    wrapped(" ".join(self.reasons(row, incoming=True)) or "Не удалось проверить коммит на GitHub.", "muted")
            say("  Локальные файлы — пункт 2. Сравнение конфликтующих версий — пункт 5.", "local")
        if not items:
            if skipped:
                say("  Все отстающие ветки пропущены. Файлы не изменялись.", "warning")
            elif any(d.kind == "pin" for d in self.matched):
                say("  Версия оставлена по вашему решению. Для обновления отмените выбор в пункте 13 → 2.", "muted")
            else:
                say("  Среди проверенных текущих веток нет отстающих для обновления.", "muted")
            return
        section("ПЛАН ОБНОВЛЕНИЯ ТЕКУЩИХ ВЕТОК")
        for i, (row, branch) in enumerate(items, 1):
            say(f"  {i}. {row.identity} / {branch_label(row, branch)}", "incoming")
            say(f"     {row.path}    {branch.local[:10]} → {branch.remote[:10]}", "muted")
            show_trial(row)
        say("  Только получение коммитов. Без публикации, слияний разошедшихся веток и удаления веток.")
        total = project_count(row for row, _ in items)
        try:
            pins = project_count(self.decision_choices("pin", strict=True).values())
        except (SyncError, OSError):
            pins = None
        while True:
            action = menu("Обновление", [("all", "Выбрать все из плана"), ("some", "Указать номера или диапазоны проектов"),
                                          ("view", "Посмотреть изменения одного проекта"),
                                          ("pin", "Оставить текущую версию до новых коммитов")],
                          counters={**{key: menu_counter(total, "проектов", total=key == "view")
                                       for key in ("all", "some", "view")},
                                    "pin": menu_counter(pins, "проектов")},
                          hints={"all": "git merge --ff-only", "some": "git merge --ff-only", "view": "git log → git diff"})
            if not action:
                return
            if action == "pin":
                self.remember("pin")
                return
            if action == "view":
                item = pick("Изменения", [(pair, pair[0].identity) for pair in items])
                if item:
                    row, b = item
                    preview(Path(row.path), b.local, b.remote)
                continue
            if action == "some":
                answer = prompt("Номера из плана, например 1-5 или 4-7,9. Enter — назад")
                try:
                    numbers = parse_project_numbers(answer, len(items))
                except SyncError as exc:
                    say("  " + str(exc), "warning")
                    continue
                if not numbers:
                    continue
                chosen = set(numbers)
                items = [pair for i, pair in enumerate(items, 1) if i in chosen]
            break
        decisions = {}
        for row, b in items:
            if row.dirty:
                decisions[row.path] = self.edit_choice(row, b)
        items = [(r, b) for r, b in items if not r.dirty or decisions[r.path] in {"keep", "github"}]
        if not items:
            return
        show_names("  Обновить локально", [f"{r.identity}/{b.name}" for r, b in items], "incoming")
        for row, b in items:
            if row.dirty:
                label = "заменить все мои правки версией GitHub" if decisions[row.path] == "github" else "перенести мои правки"
                say(f"  {row.identity} — создать резерв и {label}", "warning")
        if any(r.dirty for r, _ in items):
            say("  Резерв всей папки, включая .git и игнорируемые файлы, может содержать секреты.", "warning")
        if not confirm(f"Применить fast-forward к выбранным веткам ({len(items)})?"):
            say("  Обновление отменено. Файлы не изменены.", "muted")
            return
        for row, b in items:
            def fast_forward() -> bool:
                if row.dirty:
                    return update_with_edits(row, b, self.root, github=decisions[row.path] == "github")
                verify_incoming(row, b)
                apply_local(row, b, b.remote, incoming=True)
                return True

            say(f"  {row.identity} / {b.name}", "title")
            self.change("fast-forward " + b.name, row.identity, fast_forward, row, incoming=True)
        done = sum(x["result"] == "done" for x in self.results[-len(items):])
        say(f"  Обновлено {done} из {len(items)}.", "ok" if done == len(items) else "warning")

    def clone_candidates(self) -> list[tuple[str, dict, Path]]:
        """Только доступные репозитории без пары и со свободным назначением."""
        catalog = self.catalog or {}
        known = {row.identity for row in self.rows if row.identity}
        result = []
        for identity in sorted(self.missing):
            meta = catalog.get(identity)
            if (not scoped_id(identity) or not meta or self.missing[identity] is None
                    or identity in known or identity in self.settings.excluded
                    or identity in self.settings.readonly or identity in self.suppressed
                    or meta.get("disabled")):
                continue
            try:
                destination = clone_destination(identity, meta, self.root)
            except SyncError:
                continue
            if not in_archive(destination, self.root) and not os.path.lexists(destination):
                result.append((identity, meta, destination))
        return result

    def clone_many(self) -> None:
        plan = self.clone_candidates()
        if not plan:
            say("  Нет репозиториев GitHub, которые можно скачать в свободные папки.", "muted")
            return
        section("ПЛАН КЛОНИРОВАНИЯ")
        say("  Существующие файлы и папки пропускаются.", "muted")
        for number, (identity, _, destination) in enumerate(plan, 1):
            say(f"  {number}. {identity} → {destination}")
        while True:
            action = menu("Скачивание", [("all", "Скачать все из плана"),
                                         ("some", "Указать номера или диапазоны проектов")],
                          counters={key: menu_counter(len(plan), "проектов") for key in ("all", "some")},
                          hints={"all": "git clone", "some": "git clone"})
            if not action:
                return
            if action == "all":
                selected = plan
                break
            try:
                numbers = parse_project_numbers(
                    prompt("Номера из плана клонирования, например 1-5 или 4-7,9. Enter — назад"),
                    len(plan))
            except SyncError as exc:
                say("  " + str(exc), "warning")
                continue
            if numbers:
                selected = [plan[number - 1] for number in numbers]
                break
        section("ВЫБРАННЫЕ ПРОЕКТЫ ДЛЯ СКАЧИВАНИЯ")
        for identity, _, destination in selected:
            say(f"  {identity} → {destination}")
        if not confirm(f"Скачать выбранные репозитории ({len(selected)}) в {self.root}?"):
            return
        records = []
        for identity, meta, destination in selected:
            record = {"action": "clone", "repo": identity, "path": str(destination),
                      "result": "interrupted"}
            records.append(record)
            self.results.append(record)
            try:
                if (self.catalog is None or identity in self.settings.excluded
                        or identity in self.settings.readonly or identity in self.suppressed):
                    raise SyncError("Настройки запрещают скачивание этого проекта.")
                done = clone_missing(identity, meta, self.root, confirmed=True)
                record["result"] = "done" if done else "skipped"
            except (SyncError, OSError) as exc:
                record.update(result="error", error=clean_text(str(exc)))
                say(f"  ! {identity} — {exc}", "error")
        counts = Counter(record["result"] for record in records)
        say(f"  Скачано — {counts['done']}, пропущено — {counts['skipped']}, "
            f"ошибок — {counts['error']}.", "warning" if counts['error'] else "ok")
        self.scan()

    def exclude(self, key: str) -> None:
        if confirm(f"Исключить {key} из будущих проверок и синхронизации? Вернуть можно в настройках."):
            settings = deepcopy(self.settings)
            settings.excluded.add(key)
            self.save(settings)

    def preferences(self) -> bool | None:
        settings = deepcopy(self.settings)
        entries = [(("external", k, ""), f"Внешняя копия   {k} → {p}") for k, p in settings.external.items()]
        entries += [(("readonly", k, ""), f"Только проверка   {k}") for k in sorted(settings.readonly)]
        entries += [(("excluded", k, ""), f"Исключён из проверки   {k}") for k in sorted(settings.excluded)]
        entries += [(("ignored", k, b), f"Скрыта ветка GitHub   {k} / {b}") for k in settings.ignored for b in settings.ignored[k]]
        entries += [(("known", k, ""), f"Запомненный адрес SSH   {k}") for k in sorted(settings.known)]
        say(f"  {SETTINGS_PATH}", "muted")
        entries.insert(0, (("display", "", ""), f"Обучающий режим — {DISPLAY_MODE}. {DISPLAY_MODES[DISPLAY_MODE]}"))
        entries.insert(1, (("decisions", "", ""), f"Сохранённые решения ({len(settings.decisions)}) — посмотреть или отменить"))
        item = pick("Настройки и исключения", entries)
        if not item:
            return
        group, key, branch = item
        if group == "decisions":
            self.review_decisions()
            return
        if group == "display":
            choose_display_mode()
            return True  # Перерисовываем меню без повторного обхода всех проектов.
        if not confirm(f"Убрать настройку «{dict(entries)[item]}»? Файлы и ветки останутся на месте."):
            return
        if group == "ignored":
            settings.ignored[key].remove(branch)
            if not settings.ignored[key]:
                del settings.ignored[key]
        elif group == "external":
            del settings.external[key]
        else:
            getattr(settings, group).remove(key)
        self.save(settings)

    def add_ssh_project(self) -> None:
        value = prompt(f"Введите {OWNER}/проект или SSH-адрес GitHub, Enter — назад")
        if not value:
            return
        identity = value.lower() if scoped_id(value.lower()) else github_id(value)
        if not identity or not scoped_id(identity):
            raise SyncError(f"Укажите репозиторий владельца {OWNER}.")
        archived: set[str] = set()
        discover(self.root, self.depth, archived)
        if identity.split("/")[1].casefold() in archived or identity in self.settings.excluded or identity in self.suppressed:
            raise SyncError("Проект исключён из проверки или совпадает по имени с папкой в archive.")
        if identity in self.settings.known:
            say("  Адрес уже сохранён. Пункт 12 повторит проверку.", "muted")
            return
        heads, _ = fetch_ssh_refs(identity)
        if confirm(f"Найдено веток — {len(heads)}. Запомнить {identity} для проверки без скачивания?"):
            settings = deepcopy(self.settings)
            settings.known.add(identity)
            self.save(settings)

    def unpaired_projects(self) -> list:
        pairs = [(("github", k), f"На GitHub   {k}") for k in self.missing]
        pairs += [(("local", r.path), f"Без remote   {r.path}") for r in self.rows if r.unlinked]
        pairs += [(("plain", p), f"Без Git   {p}") for p in self.plain if not Path(p).name.startswith(".")]
        return pairs

    def missing_menu(self) -> None:
        choices = []
        if self.authenticated:
            choices.append((("known", ""), "Добавить проект по SSH-адресу без скачивания"))
        choices += self.unpaired_projects()
        plan = self.clone_candidates()
        if plan:
            choices.append((("clone-many", ""), f"Скачать несколько репозиториев GitHub (проектов: {len(plan)})"))
        item = pick("Проекты без пары", choices)
        if not item:
            return
        kind, key = item
        if kind == "known":
            self.add_ssh_project()
            return
        if kind == "clone-many":
            self.clone_many()
            return
        attachable = sorted(set(self.missing) - self.settings.readonly)
        if kind == "github":
            heads = self.missing[key]
            meta = self.catalog[key]
            choices = [("external", "Указать существующую копию в другой папке (только проверка)")]
            if key in self.settings.readonly:
                say("  Только проверка. Ограничение можно снять в пункте 13.", "muted")
            elif heads is not None and not meta.get("disabled"):
                choices.append(("clone", f"Скачать в {self.root / meta.get('name', key.split('/')[1])}"))
            if heads:
                choices.append(("heads", f"Показать ветки GitHub ({len(heads)})"))
        elif kind == "local":
            choices = []
            if not attachable:
                say("  Для привязки нужен доступный проект на GitHub без локальной копии.", "muted")
            if attachable:
                choices.append(("attach", f"Добавить origin существующего репозитория {OWNER}"))
        else:
            choices = [("init", "Начать локальный Git-проект в этой папке")]
        choices.append(("exclude", "Исключить из проверок до отмены в настройках"))
        action = menu(key, choices, "Пропустить сейчас",
                      hints={"clone": "git clone", "attach": "git remote add", "init": "git init"})
        if action == "exclude":
            self.exclude(key)
        elif action == "external":
            value = prompt("Абсолютный путь к папке проекта, Enter — назад")
            if not value or value == "0":
                return
            if value.startswith(("'", '"')) or "\\ " in value:
                try:
                    parts = shlex.split(value)
                except ValueError as exc:
                    raise SyncError("Проверьте кавычки в пути.") from exc
                if len(parts) == 1:
                    value = parts[0]
            path = external_path(value, key)
            if str(path) in self.settings.excluded:
                raise SyncError("Сначала отмените исключение этого пути в настройках.")
            if confirm(f"Запомнить {path} для проверки {key} без клонирования и обновлений?"):
                settings = deepcopy(self.settings)
                settings.external[key] = str(path)
                settings.readonly.add(key)
                self.save(settings)
        elif action == "heads":
            show_names("  Ветки", sorted(heads))
        elif action == "clone":
            self.change(action, key, lambda: clone_missing(key, meta, self.root))
        elif action == "init":
            self.change(action, key, lambda: init_project(Path(key)))
        elif action == "attach":
            target = pick("Какой репозиторий связать?", [(k, k) for k in attachable])
            if target:
                self.change(action, target, lambda: attach_project(Path(key), target))

    def maintenance_candidates(self, only: Repo | None = None, *, mode: str = "both") -> list[Repo]:
        if not self.authenticated or OWNER != "rvburov" or not self.catalog:
            return []
        return sorted((row for row in self.rows
                       if (only is None or row is only) and row.identity in self.catalog and not row.git_only
                       and scoped_id(row.identity) and scoped_id(row.remote_identity)
                       and not row.readonly and row.remote_identity not in self.settings.readonly
                       and any(maintenance_actions(row, mode))),
                      key=lambda row: (row.identity, row.path))

    def maintenance(self, only: Repo | None = None, *, mode: str | None = None) -> None:
        if mode is None:
            # В карточке одного проекта можно по-прежнему выполнить оба действия сразу.
            choices = []
            if self.maintenance_candidates(only, mode="origin"):
                choices.append(("origin", "Обновить устаревший адрес origin"))
            if self.maintenance_candidates(only, mode="full"):
                choices.append(("full", "Преобразовать частичную копию в полную с резервом"))
            if len(choices) == 2:
                choices.append(("both", "Выполнить оба действия с резервом"))
            mode = menu(f"ОБСЛУЖИВАНИЕ   /   {only.identity if only else OWNER}", choices,
                        counters={key: menu_counter(project_count(self.maintenance_candidates(only, mode=key)),
                                                    "проектов") for key, _ in choices},
                        hints={"origin": "git config", "full": "git fetch → git fsck", "both": "git config → git fsck"})
            if not mode:
                return
        items = self.maintenance_candidates(only, mode=mode)
        if not items:
            say("  Нет доступных проектов. Обслуживание требует подтверждённого ID в открытом каталоге rvburov.", "muted")
            return
        if only is not None:
            selected = items
        else:
            section("ОБНОВИТЬ АДРЕСА ORIGIN" if mode == "origin" else "ПОЛНЫЕ КОПИИ С РЕЗЕРВОМ")
            for number, row in enumerate(items, 1):
                origin, full = maintenance_actions(row, mode)
                labels = []
                if origin:
                    labels.append(f"origin {row.remote_identity} → {row.identity}")
                if full:
                    labels.append("полная копия с резервом")
                say(f"  {number}.  {row.identity}   •   {'   +   '.join(labels)}")
                say(f"      {row.path}", "muted")
            while True:
                try:
                    answer = prompt("Номер, список (1,3), диапазон (1-4), 1-3,5 или «все». Enter или 0 — назад",
                                    [row.identity for row in items])
                    if answer.casefold() in {"все", "всё", "all", "*"}:
                        selected = items
                    else:
                        numbers = parse_project_numbers(answer, len(items))
                        selected = [items[n - 1] for n in numbers]
                    break
                except SyncError as exc:
                    say("  " + str(exc), "warning")
            if not selected:
                return

        section("ПРОВЕРКА ВЫБРАННЫХ ПРОЕКТОВ")
        plans = []
        for index, row in enumerate(selected, 1):
            say(f"  [{index}/{len(selected)}] {row.identity}", "muted")
            try:
                if sum(r.identity == row.identity for r in self.rows) != 1:
                    raise SyncError("Найдено несколько локальных копий. Проверьте привязки в пункте 11.")
                plan = prepare_maintenance(row, mode, self.catalog[row.identity], self.root, self.settings)
            except (OSError, SyncError) as exc:
                say(f"  ! Пропуск {row.identity} — {exc}", "warning")
                self.results.append({"action": "maintenance", "repo": row.identity, "path": row.path,
                                     "result": "error", "error": clean_text(str(exc))})
                continue
            plans.append(plan)
        if not plans:
            say("  Нет проектов для выполнения. Ничего не изменено.", "warning")
            return
        section(f"ПЛАН ОБСЛУЖИВАНИЯ   /   {len(plans)} из {len(selected)}")
        for plan in plans:
            show_maintenance(plan)
        if any(plan.destination for plan in plans):
            say("\n  Резерв создаётся до изменений для каждой преобразуемой копии. "
                "Он может содержать секреты. Не публикуйте его.", "warning")
        say("  Рабочие файлы, ветки, теги и имена папок сохраняются. Отправки на GitHub нет.")
        say("  До завершения не меняйте файлы и не запускайте Git. Ошибка одного проекта не отменяет остальные.")
        if not confirm(f"Выполнить показанный план? Проектов — {len(plans)}."):
            say("  План отменён. Ничего не изменено.", "muted")
            return

        done = 0
        for index, plan in enumerate(plans, 1):
            row = plan.row
            say(f"\n  [{index}/{len(plans)}] {row.identity}", "title")
            actions = []
            if plan.after:
                actions.append("update-origin")
            if plan.destination:
                actions.append("complete-history")
            record = {"action": "+".join(actions), "repo": row.identity,
                      "path": row.path, "result": "interrupted"}
            if plan.after:
                record["previous_repo"] = row.remote_identity
            self.results.append(record)
            try:
                apply_maintenance(plan, self.catalog[row.identity], self.root, self.settings, record)
            except (OSError, SyncError) as exc:
                record.update(result="error", error=clean_text(str(exc)))
                say(f"  ! {row.identity} — {exc}", "error")
                if record.get("backup"):
                    say(f"  Резервная копия — {record['backup']}", "warning")
                row.comparison = "stale"
                row.errors.append("После ошибки обслуживания повторите проверку в пункте 12.")
                continue
            record["result"] = "done"
            done += 1
            if plan.after:
                say("  ✓ Адрес origin обновлён.", "ok")
            if plan.destination:
                say("  ✓ Копия полная. Локальные файлы, индекс, ветки и теги сохранены.", "ok")
            try:
                updated = self.inspect(Path(row.path))
                self.rows[self.rows.index(row)] = updated
                for error in updated.errors:
                    say(f"  ! Повторная проверка — {error}", "error")
            except (OSError, SyncError) as exc:
                row.comparison = "stale"
                row.errors.append(f"Повторная проверка не завершена. Выберите пункт 12. {exc}")
                say(f"  ! {row.errors[-1]}", "error")
        say(f"\n  Обслуживание завершено. Успешно — {done} из {len(selected)}. "
            f"Пропущено при проверке — {len(selected) - len(plans)}. Ошибок выполнения — {len(plans) - done}.",
            "ok" if done == len(selected) else "warning")

    def project_rows(self, view: str) -> list[Repo]:
        rows = [r for r in self.rows if r.identity or r.unlinked]
        if view == "projects":
            return [r for r in rows if pending_files(r)]
        if view == "branches":
            return [r for r in rows if any(branch_pending(r, b) for b in visible_branches(r))]
        if view == "tags":
            return [r for r in rows if len(r.tags) > sum("tag/" + name in r.remembered for name in r.tag_pairs)]
        return rows

    def can_receive_refs(self, row: Repo, *, tracking: bool = False) -> bool:
        return bool(self.authenticated and row.identity and row.identity in (self.catalog or {})
                    and row.identity not in (self.settings.readonly | self.settings.excluded)
                    and row.remote_identity == row.identity and row.fetched and row.fetch_prefix
                    and not row.readonly and not row.errors and row.dirty is not None and row.current
                    and not any(reason != SUBMODULES for reason in row.blockers)
                    and (operation_copies(row, self.rows) if tracking else
                         sum(r.identity == row.identity for r in self.rows)) == 1)

    def refresh_upstreams(self, plans: list) -> None:
        section("СВЕДЕНИЯ GIT О ТЕКУЩИХ ВЕТКАХ")
        labels = []
        for i, (row, (ref, old, new)) in enumerate(plans, 1):
            label = f"{row.identity}   {ref.removeprefix('refs/remotes/')}   {old[:10]} → {new[:10]}"
            labels.append(label)
            say(f"  {i:>3}.  {label}")
        say("  Меняются только данные для git status. Ваши ветки, теги и файлы сохраняются. Отправки нет.")
        answer = prompt("Номера, диапазоны или «все». Enter — отмена", labels).strip()
        numbers = (range(1, len(plans) + 1) if answer.casefold() in {"все", "всё", "all", "*"}
                   else parse_project_numbers(answer, len(plans)))
        if not numbers or not confirm(f"Обновить сведения Git о текущих ветках? Проектов — {len(numbers)}."):
            return
        for i in numbers:
            row, plan = plans[i - 1]
            record = {"action": "refresh-upstream", "repo": row.identity, "path": row.path}
            try:
                if not self.can_receive_refs(row, tracking=True) or self.settings != load_settings():
                    raise SyncError("Изменились настройки проекта.")
                refresh_tracking(row, plan)
                record["result"] = "done"
                say(f"  ✓ {row.identity} — сведения Git обновлены.", "ok")
            except (SyncError, OSError) as exc:
                record.update(result="error", error=clean_text(str(exc)))
                say(f"  ! {row.identity} — {exc}", "error")
            self.results.append(record)

    def receive_refs(self, candidates: list, kind: str) -> None:
        section("ПОЛУЧИТЬ ОТСУТСТВУЮЩИЕ " + ("ВЕТКИ" if kind == "heads" else "ТЕГИ"))
        labels = [f"{row.identity}   {name}" for row, name, _ in candidates]
        for i, label in enumerate(labels, 1):
            say(f"  {i:>3}.  {label}")
        answer = prompt("Номера, диапазоны или «все». Enter — отмена", labels).strip()
        numbers = (range(1, len(labels) + 1) if answer.casefold() in {"все", "всё", "all", "*"}
                   else parse_project_numbers(answer, len(labels)))
        plans = {}
        for number in numbers:
            row, name, oid = candidates[number - 1]
            plans.setdefault(row.path, (row, {}))[1][name] = oid
        if not plans:
            return
        for row, selected in plans.values():
            wrapped(f"  {row.identity} ({len(selected)}) — " + ", ".join(selected), "incoming")
        say("  Текущая ветка, рабочие файлы, подмодули и существующие версии сохраняются. Отправки нет.")
        if not confirm("Создать выбранные локальные ссылки без перезаписи?"):
            return
        for row, selected in plans.values():
            record = {"action": "receive-" + kind, "repo": row.identity, "path": row.path,
                      "names": list(selected), "result": "interrupted"}
            self.results.append(record)
            try:
                if not self.can_receive_refs(row) or load_settings() != self.settings:
                    raise SyncError("Доступ или настройки изменились. Повторите проверку.")
                create_missing_refs(row, kind, selected)
                record["result"] = "done"
            except (SyncError, OSError) as exc:
                record.update(result="error", error=clean_text(str(exc)))
                say(f"  ! {row.identity} — {exc}", "error")
            try:
                updated = self.inspect(Path(row.path))
                self.rows[self.rows.index(row)] = updated
                for error in updated.errors:
                    say(f"  ! {row.identity} — {error}", "error")
            except (SyncError, OSError) as exc:
                row.errors.append("Нужна повторная проверка после получения.")
                say(f"  ! {row.identity} — {exc}", "error")

    def metadata_rows(self) -> list[Repo]:
        return [r for r in self.rows if self.can_receive_refs(r)
                and (Path(r.path) / ".git").is_dir() and not in_archive(Path(r.path))]

    def metadata_change(self, row: Repo, action: str, operation, *, linked: bool = False) -> None:
        if not self.can_receive_refs(row, tracking=linked) or load_settings() != self.settings:
            raise SyncError("Репозиторий или настройки изменились.")
        try:
            completed = operation()
            self.results.append({"action": action, "repo": row.identity,
                                 "result": "skipped" if completed is False else "done"})
        finally:
            row.errors.append("Повторите проверку после обслуживания.")
            self.rows[self.rows.index(row)] = self.inspect(Path(row.path))
            self.match_decisions()

    def registered_worktrees(self) -> list[tuple[Repo, WorktreeLink]]:
        return [(row, item) for row in self.rows if scoped_id(row.identity)
                for item in worktree_links(Path(row.path))]

    def check_worktrees(self) -> None:
        pairs = self.registered_worktrees()

        def available(pair):
            row, item = pair
            return (item.state != "blocked" and self.can_receive_refs(row, tracking=True)
                    and not (item.admin / "locked").exists()
                    and item.branch and not any(Path(r.path) == item.folder for r in self.rows))

        def label(row, item):
            state = {"ok": "связь исправна", "archived": "в архиве"}.get(item.state, item.note)
            if item.state != "blocked" and (item.admin / "locked").exists():
                state += ", заблокирована"
            return f"{row.identity} / {item.branch or item.admin.name}   •   {state}"

        choices = [
            ("repair", "Исправить устаревшие пути"),
            ("search", "Найти перемещённые папки"),
            ("clean", "Очистить отсутствующие регистрации"),
            ("archive", "Архивировать завершённые папки"),
            ("show", "Показать все рабочие папки"),
        ]
        counts = Counter(item.state for _, item in pairs)
        for pair in pairs:
            if pair[1].issue:
                say("  • " + label(*pair) + ("" if available(pair) else "   [только проверка]"), "warning")
        action = menu("РАБОЧИЕ ПАПКИ GIT", choices,
                      counters={**{k: menu_counter(counts[state])
                                   for k, state in (("repair", "repair"), ("search", "missing"), ("clean", "missing"))},
                                "archive": menu_counter(sum(1 for row, item in pairs
                                    if item.state == "ok" and available((row, item)))
                                    if self.authenticated else None),
                                "show": menu_counter(len(pairs) + sum(scoped_id(r.identity) and
                                    (Path(r.path) / ".git").is_dir() for r in self.rows), total=True)},
                      hints={"show": "git worktree list", "archive": "git worktree move"})
        if not action:
            return
        if action == "show":
            for r in self.rows:
                if scoped_id(r.identity) and (Path(r.path) / ".git").is_dir():
                    say(f"  {r.identity} / {r.current or 'HEAD'}   •   основная папка — {r.path}")
            for row, item in pairs:
                say("  " + label(row, item) + f" — {item.folder}", "warning" if item.issue else "muted")
            return
        state = {"search": "missing", "clean": "missing", "archive": "ok", "repair": "repair"}[action]
        options = [(pair, label(*pair)) for pair in pairs if pair[1].state == state and available(pair)]
        if not options:
            say("  Нет подходящих рабочих папок для этого действия.", "muted")
            return
        selected = pick("Выберите рабочую папку", options)
        if not selected:
            return
        row, item = selected
        say(f"  {row.identity} / {item.branch}   •   {item.folder}", "title")
        found = None
        if action in {"search", "clean"}:
            extra = None
            if action == "search":
                value = prompt("Папка для поиска, Enter — автоматический поиск").strip()
                if value:
                    extra = Path(value).expanduser()
                    if not extra.is_absolute() or extra.resolve() != extra or not extra.is_dir() or in_archive(extra):
                        raise SyncError("Укажите существующую папку без перенаправления пути.")
            say("  Ищу совпадения ссылок .git. Архив и резервные копии пропускаются…", "muted")
            if not extra:
                say("  Проверяю доступные рабочие каталоги пользователя без системных папок и медиатек.", "muted")
            matches, skipped = find_markers(item, self.root, extra)
            for candidate in matches:
                say(f"  Совпадение — {candidate.parent}", "local")
            if skipped or len(matches) > 1:
                raise SyncError(f"Поиск неполный или неоднозначный. Пропусков — {skipped}. Совпадений — {len(matches)}.")
            if matches:
                if action == "clean":
                    say("  Найдена рабочая папка. Очистка остановлена. Используйте поиск в пункте 2.", "warning")
                    return
                found = matches[0]
            elif action == "search":
                say("  В проверенных папках нет совпадений. Для переноса регистрации в резерв выберите 10 → 3.")
                return
            else:
                say("  Совпадений нет в проверенных папках. Проверьте, не отключён ли внешний диск.", "warning")
        if action in {"repair", "search"}:
            say(f"  Сохраню базу Git и всю папку — {(found or item.target).parent}.")
            say("  Изменятся только служебные ссылки выбранной папки. Не редактируйте файлы до завершения.")
            if confirm(f"Исправить связь {row.identity} / {item.branch} с резервом?"):
                self.metadata_change(row, "repair-worktree", lambda: repair_link(row, self.root, item, found),
                                     linked=True)
        else:
            expected = completed_worktree(row, item)
            if action == "clean":
                say("  Сохраню базу Git и версию ветки. Перенесу в резерв только выбранную регистрацию.")
                say("  Файлы отсутствующей папки проверить и скопировать нельзя. Ветка останется на месте.", "warning")
                question = "Перенести регистрацию в резерв"
            else:
                say("  Сохраню базу Git и копию всей папки, затем перемещу папку в локальный архив.")
                say("  Исходный путь освободится. Ветка и её регистрация сохранятся.", "warning")
                question = "Архивировать рабочую папку"
            if confirm(f"{question} {row.identity} / {item.branch} ({expected[0][:10]})?"):
                self.metadata_change(row, "worktree-" + action,
                                     lambda: archive_worktree(row, self.root, item, expected), linked=True)

    def reserve_options(self, kind: str, restore: bool) -> list:
        options = []
        for row in self.metadata_rows():
            path = Path(row.path)
            if restore:
                stored = reserves(path, kind)
                if not stored:
                    continue
                current = refs(path, "refs/" + kind)
                for source, oid in sorted(stored.items()):
                    _, _, name = source.partition("/")
                    old = current.get(name, "")
                    if old == oid or (old and kind == "heads"):
                        continue
                    options.append(((row, name, (old, oid, source)),
                                    f"{row.identity} / {name}   {old[:10] or 'нет'} → {oid[:10]}"))
            elif kind == "heads":
                if row.dirty:
                    continue
                for name, oid in archive_candidates(row).items():
                    options.append(((row, name, (oid, "", "")), f"{row.identity} / {name}   {oid[:10]}"))
            else:
                for name, (old, new) in row.tag_pairs.items():
                    if old and new and old != new:
                        options.append(((row, name, (old, new, "")),
                                        f"{row.identity} / {name}   {old[:10]} → {new[:10]}"))
        return options

    def reserve_menu(self, kind: str, restore: bool) -> None:
        options = self.reserve_options(kind, restore)
        title = "Восстановить из резерва" if restore else (
            "Перенести свободные слитые ветки в резерв" if kind == "heads" else "Принять теги GitHub с резервом")
        chosen = choose_many(title, options)
        if not chosen:
            return
        plans = {}
        for row, name, change in chosen:
            plan = plans.setdefault(row.path, (row, {}))[1]
            if name in plan:
                raise SyncError("Выберите одну версию каждого имени.")
            plan[name] = change
            say(f"  {row.identity} / {name}   {change[0][:10] or 'нет'} → {change[1][:10] or 'резерв'}")
        say("  Сначала проверяется копия базы Git. Старые версии доступны для восстановления.")
        say("  Файлы проекта и GitHub не меняются. Резерв храните отдельно от публикаций.", "warning")
        if not confirm(f"{title}? Выбрано — {len(chosen)}."):
            return
        for row, changes in plans.values():
            self.metadata_change(row, title, lambda: change_refs(row, self.root, kind, changes))

    def deletion_options(self, kind: str) -> dict[bool, list]:
        options = {False: [], True: []}
        for row in self.metadata_rows():
            path = Path(row.path)
            if kind == "tags":
                local = refs(path, "refs/tags")
                github = refs(path, row.fetch_prefix + "/tags")
                for name in sorted(local, key=lambda name: (name in github, name)):
                    status = "есть и на GitHub" if name in github else "только локально"
                    options[False].append(((row, name, local[name]),
                                           f"{row.identity} / {name}   •   {status}   {local[name][:10]}"))
                for name, oid in sorted(github.items()):
                    options[True].append(((row, name, oid), f"{row.identity} / {name}   •   GitHub   {oid[:10]}"))
                continue
            if kind != "heads":
                raise SyncError("Неизвестный тип ссылок.")
            meta = (self.catalog or {}).get(row.identity, {})
            default = meta.get("default_branch")
            if row.git_only or not isinstance(default, str) or not default or self.reasons(row):
                continue
            occupied = worktrees(path)
            protected = {default, row.current}
            used_remote = {default, row.current}
            for branch in row.branches:
                if branch.name == row.current or f"refs/heads/{branch.name}" in occupied:
                    used_remote.add(branch.remote_name)
            seen = set()
            for branch in row.branches:
                if branch.local and branch.name not in protected and f"refs/heads/{branch.name}" not in occupied:
                    options[False].append(((row, branch.name, branch.local),
                                           f"{row.identity} / {branch.name}   •   локально   {branch.local[:10]}"))
                if branch.remote and branch.remote_name and branch.remote_name not in used_remote | seen:
                    options[True].append(((row, branch.remote_name, branch.remote),
                                          f"{row.identity} / {branch.remote_name}   •   GitHub   {branch.remote[:10]}"))
                    seen.add(branch.remote_name)
        return options

    def delete_refs_menu(self, kind: str) -> None:
        if not self.authenticated:
            raise SyncError("Для удаления нужна подтверждённая проверка через SSH.")
        heads = kind == "heads"
        unit = "проверить веток" if heads else "тегов"
        say("  Проверяю варианты удаления. Локальная сторона и GitHub выбираются отдельно.", "muted")
        with lesson_summary("Варианты удаления"):
            options = self.deletion_options(kind)
        if heads:
            say("  Основная, текущая и занятые рабочими папками ветки защищены.")
            say("  Удаление возможно только после проверки, что все коммиты уже входят в основную ветку выбранной стороны.")
            say("  Если основная ветка GitHub не подтверждена, удаление недоступно.", "muted")
        action = menu("УДАЛЕНИЕ ВЕТОК" if heads else "УДАЛЕНИЕ ТЕГОВ", [
            ("local", "Удалить только на этом компьютере"),
            ("remote", "Удалить только на GitHub")],
            counters={side: menu_counter(len(options[remote]), unit, total=not heads)
                      for side, remote in (("local", False), ("remote", True))},
            hints={"local": "git update-ref -d", "remote": "git push"})
        if not action:
            return
        remote = action == "remote"
        selected = choose_many("ВЫБЕРИТЕ ВЕТКИ ДЛЯ ПРОВЕРКИ И УДАЛЕНИЯ" if heads else "ВЫБЕРИТЕ ТЕГИ ДЛЯ УДАЛЕНИЯ",
                               options[remote])
        if not selected:
            return
        if heads:
            for previous, name, oid in selected:
                row = next(r for r in self.rows if r.path == previous.path)
                branch = Branch(name, local="" if remote else oid, remote_name=name, remote=oid if remote else "")
                meta = (self.catalog or {}).get(row.identity, {})
                self.change("delete-branch-" + ("github " if remote else "local ") + name, row.identity,
                            lambda: delete_branch(row, branch, meta, remote), row)
        else:
            plans = {}
            for row, name, oid in selected:
                plans.setdefault(row.path, (row, {}))[1][name] = oid
            for previous, tags in plans.values():
                row = next(r for r in self.rows if r.path == previous.path)
                meta = (self.catalog or {}).get(row.identity, {})
                self.metadata_change(row, "delete-tags-" + ("github" if remote else "local"),
                                     lambda: delete_tags(row, tags, meta, remote))

    def receivable_refs(self, kind: str) -> list:
        return [(row, name, oid) for row in self.rows if self.can_receive_refs(row)
                for name, oid in sorted(missing_refs(row, kind).items())]

    def branch_pairs(self, action: str) -> list:
        return [(row, branch) for row in self.rows if row.identity for branch in visible_branches(row)
                if action == "merge" or branch.state in {"local-only", "ahead"}]

    def ref_menu_counters(self, view: str) -> dict[str, tuple[str, str]]:
        heads = view == "branches"
        kind, unit = ("heads", "веток") if heads else ("tags", "тегов")
        counters = {"delete": menu_counter(None, unit, total=True)}

        def add(key, label, read, *, protected=False, total=False):
            count = None
            if not protected or self.authenticated:
                try:
                    count = read()
                except (SyncError, OSError):
                    pass  # Прочерк сохраняет различие между нулём и недоступной проверкой.
            counters[key] = menu_counter(count, label, total=total)

        add("receive", unit, lambda: len(self.receivable_refs(kind)), protected=True)
        add("keep", unit, lambda: len(self.decision_choices("branch" if heads else "tag", strict=True)),
            protected=True)
        add("restore", "версий", lambda: len(self.reserve_options(kind, True)), protected=True, total=True)
        if heads:
            add("send", unit, lambda: len(self.branch_pairs("send")), protected=True)
            add("merge", unit, lambda: len(self.branch_pairs("merge")), protected=True, total=True)
            add("all", "проектов", lambda: project_count(r for r in self.rows if r.identity and r.branches), total=True)
            # Слияние с основной веткой и свежесть upstream проверяются в самих действиях.
            add("archive", unit, lambda: None if any(
                b.state == "local-only" and b.local and not b.remote and b.name != r.current
                for r in self.metadata_rows() if not r.dirty for b in r.branches) else 0, protected=True)
            add("tracking", unit, lambda: None if any(self.can_receive_refs(r, tracking=True)
                                                     for r in self.rows) else 0, protected=True)
        else:
            add("compare", "различий", lambda: len({(r.identity, tag) for r in self.rows if r.identity
                                                       for tag in r.tags}), total=True)
            add("archive", unit, lambda: len(self.reserve_options(kind, False)), protected=True)
            add("all", "проектов", lambda: project_count(r for r in self.rows
                if r.identity and (r.tags_checked or r.tags)), total=True)
        return counters

    def ref_menu(self, view: str) -> None:
        heads = view == "branches"
        kind = "heads" if heads else "tags"
        choices = [
            ("receive", "Получить недостающие ветки"),
            ("send", "Отправить локальные ветки"),
            ("merge", "Объединить ветки"),
            ("archive", "Архивировать завершённые ветки"),
            ("keep", "Оставить ветки только локально"),
            ("restore", "Восстановить ветки из архива"),
            ("all", "Показать все ветки"),
            ("tracking", "Обновить сведения Git о текущих ветках"),
        ] if heads else [
            ("receive", "Получить недостающие теги"),
            ("compare", "Сравнить различающиеся теги"),
            ("archive", "Принять версию GitHub с резервом"),
            ("keep", "Оставить теги только локально"),
            ("restore", "Восстановить теги из архива"),
            ("all", "Показать все теги"),
        ]
        choices.append(("delete", "Удалить ветки с резервом" if heads else "Удалить теги с резервом"))
        action = menu("Управление ветками" if heads else "Управление тегами", choices,
                      size=len(choices),
                      counters=self.ref_menu_counters(view),
                      hints={"receive": "git update-ref", "send": "git push", "merge": "git merge",
                             "archive": "git update-ref", "restore": "git update-ref",
                             "compare": "git show", "repair": "git worktree list",
                             "all": "git for-each-ref", "tracking": "git update-ref", "delete": "git update-ref -d / git push"})
        if action == "keep":
            self.remember("branch" if heads else "tag")
        elif action == "delete":
            self.delete_refs_menu(kind)
        elif action in {"archive", "restore"}:
            self.reserve_menu(kind, action == "restore")
        elif action == "receive":
            candidates = self.receivable_refs(kind)
            if candidates:
                self.receive_refs(candidates, kind)
            else:
                say("  Нет доступных для получения веток или тегов.")
        elif action == "tracking":
            upstreams = []
            with lesson_summary("Проверка сведений Git"):
                for item in self.rows:
                    try:
                        if self.can_receive_refs(item, tracking=True) and (plan := tracking_change(item)):
                            upstreams.append((item, plan))
                    except (SyncError, OSError) as exc:
                        say(f"  ! {item.identity} — {exc}", "warning")
            if upstreams:
                self.refresh_upstreams(upstreams)
            else:
                say("  Нет устаревших указателей, доступных для обновления.")
        elif action in {"send", "merge"}:
            pairs = self.branch_pairs(action)
            selection = pick("Выберите ветку", [(pair, f"{pair[0].identity} / {branch_label(*pair)}") for pair in pairs])
            if selection:
                self.branch_menu(*selection, requested=action)
        elif action in {"compare", "all"}:
            rows = [r for r in self.rows if r.identity and (r.branches if heads else r.tags_checked or r.tags)
                    and (action == "all" or r.tags)]
            pending = {r.path for r in self.project_rows(view)}
            rows.sort(key=lambda r: (r.path not in pending, r.identity))
            row = pick("Выберите проект", [(r, f"{r.identity}   •   {Path(r.path).name}   •   " +
                       (f"веток: {len(visible_branches(r))}" if heads else f"различий: {len(r.tags)}"))
                       for r in rows])
            if row:
                self.branches(row) if heads else self.tags(row)

    def projects(self, view: str) -> None:
        def label(row: Repo) -> str:
            b = active_branch(row)
            summary = branch_label(row, b) if b else "нет текущей ветки с коммитами"
            if view == "branches":
                summary = f"веток с отличиями — {sum(map(branch_differs, visible_branches(row)))}"
            elif view == "tags":
                summary = f"тегов с отличиями — {len(row.tags)}"
            if row.dirty:
                summary += f"   • изменённых файлов {len(row.dirty)}"
            if view == "projects":
                if self.file_reasons(row):
                    summary += "   [только просмотр]"
                elif row.trial and row.trial.conflicts:
                    summary += "   [конфликт — пункт 5]"
                elif b and b.state == "behind":
                    summary += "   [сначала пункт 1]"
            elif self.reasons(row):
                if self.can_receive_refs(row) and missing_refs(row, "heads" if view == "branches" else "tags"):
                    summary += "   [доступно получение через первый пункт]"
                else:
                    summary += "   [только просмотр тегов]" if view == "tags" else "   [изменение веток отключено]"
            name = row.identity or Path(row.path).name
            if sum(r.identity == row.identity for r in self.rows) > 1:
                name += f" ({row.path})"
            return f"{name}   {summary}"

        titles = {"projects": "Локальные изменения", "branches": "Управление ветками", "tags": "Управление тегами"}
        rows = self.project_rows(view)
        count = project_count(rows)
        if count < len(rows):
            say(f"  Проектов — {count}. Рабочих папок — {len(rows)}. Папки одного проекта показаны отдельно.", "muted")
        options = sorted(((r, label(r)) for r in rows), key=lambda item: item[1].casefold())
        if view == "projects" and any(r.dirty for r in rows):
            options.append(("edits", "Оставить правки локально и запомнить"))
        if view != "tags" and len(rows) < len(self.project_rows("all")):
            options.append(("all", "Показать все проекты"))
        row = pick(titles[view], options)
        if row == "edits":
            self.remember("edits")
            return
        if row == "all":
            all_rows = sorted(self.project_rows("all"), key=lambda r: r.identity or r.path)
            row = pick("Все проекты", [(r, label(r)) for r in all_rows])
        if not row:
            return
        if view == "branches":
            self.branches(row)
            return
        if view == "tags":
            self.tags(row)
            return
        if (row.dirty or has_outgoing(row)) and not self.local_changes(row):
            return
        while True:
            say(f"\n  {row.path}", "muted")
            for error in row.errors:
                say("  ! " + error, "error")
            reasons = self.reasons(row)
            if reasons:
                if row.trial and not self.reasons(row, incoming=True):
                    show_trial(row)
                else:
                    wrapped("  Изменение веток отключено. " + " ".join(reasons), "warning")
            b = active_branch(row)
            choices = []
            if self.maintenance_candidates(row):
                choices.append(("maintenance", "Обслуживание проекта — origin и полная копия"))
            if row.dirty:
                show_working_files(row, limit=4)
                choices.append(("files", f"Локальные изменения — файлы и коммиты ({len(row.dirty)})"))
            if b:
                show_status(b.state, branch_summary(b), f"  * {b.name}  ")
                if not reasons and b.state in SYNC_ACTIONS:
                    choices.append(("sync", f"{b.name} — {SYNC_ACTIONS[b.state]}"))
                choices.append(("view", "Посмотреть коммиты и различия текущей ветки"))
            if row.branches:
                choices.append(("branches", "Другие действия с ветками"))
            if row.tags_checked:
                choices.append(("tags", f"Теги — различий {len(row.tags)}"))
            choices += [("detail", "Подробный отчёт по проекту"), ("folder", "Открыть папку проекта")]
            if row.identity:
                mode = "Снять ограничение «только проверка»" if row.readonly else "Оставить только проверку"
                if (b and b.state == "behind" and b.remote and b.local and scoped_id(row.identity)
                        and row.identity in self.catalog):
                    choices.append(("compare", "Открыть сравнение коммитов на GitHub"))
                else:
                    choices.append(("github", "Открыть на GitHub"))
                choices.append(("mode", mode))
            if row.unlinked:
                say("  Добавить связь с GitHub можно в главном меню, пункт 6.", "muted")
            choices.append(("exclude", "Исключить из проверок"))
            action = menu(row.identity or Path(row.path).name, choices, size=11,
                          hints={"files": "git diff", "sync": SYNC_HINTS.get(b.state, "") if b else "",
                                 "view": "git log", "branches": "git for-each-ref", "tags": "git show"})
            if action == "files":
                if not self.local_changes(row):
                    return
            elif action == "compare":
                webbrowser.open(f"https://github.com/{row.identity}/compare/{b.local}...{b.remote}")
            elif action == "detail":
                for note in row.notes:
                    say(note, "muted")
                show_local(row)
            elif action == "folder":
                command(["open", row.path])
            elif action == "github":
                webbrowser.open(f"https://github.com/{row.identity}")
            elif action == "view":
                self.view(row, b)
            else:
                if action == "maintenance":
                    self.maintenance(row)
                elif action == "branches":
                    self.branches(row)
                elif action == "tags":
                    self.tags(row)
                elif action == "sync":
                    self.single(row, b)
                elif action == "exclude":
                    self.exclude(row.identity or row.path)
                elif action == "mode" and confirm(f"{mode} для {row.identity}?"):
                    settings = deepcopy(self.settings)
                    settings.readonly.symmetric_difference_update({row.identity})
                    self.save(settings)
                return

    def single(self, row: Repo, b: Branch) -> None:
        self.change(f"{b.state} {b.name}", row.identity,
                    lambda: sync_branch(row, b, self.catalog[row.identity]), row)

    def branches(self, row: Repo) -> None:
        available = visible_branches(row)
        available.sort(key=lambda b: (not branch_differs(b), not (b.local and b.name == row.current), b.name))
        b = pick(row.identity or row.path, [(b, branch_label(row, b)) for b in available])
        if b:
            self.branch_menu(row, b)

    def branch_menu(self, row: Repo, b: Branch, *, requested: str = "") -> None:
        meta = self.catalog.get(row.identity, {})
        default = meta.get("default_branch") if self.authenticated and not row.git_only else None
        reasons = self.reasons(row)
        if default and (b.name == default or b.remote_name == default):
            say(f"  Основная ветка GitHub ({default}) защищена от удаления.", "muted")
        if reasons:
            wrapped("  Изменения отключены. " + " ".join(reasons), "warning")
        if b.note:
            say("  " + b.note, "muted")
        for name in b.conflict_files:
            say(f"  ! {name}", "error")
        choices = []
        if not reasons and b.state in SYNC_ACTIONS:
            choices.append(("sync", SYNC_ACTIONS[b.state]))
        choices.append(("view", "Посмотреть коммиты и различия"))
        if b.state == "remote-only":
            choices.append(("hide", "Скрыть предложение по этой ветке GitHub"))
        if not reasons and b.state not in {"other-upstream", "unpaired"}:
            if any(t.local and t.name != b.name for t in row.branches):
                choices.append(("merge", "Влить эту ветку в другую локальную ветку"))
            if default and b.local and b.name not in {default, row.current}:
                choices.append(("local", "Проверить возможность удаления локальной ветки"))
            if default and b.remote and b.remote_name not in {default, row.current} and b.name != row.current:
                choices.append(("remote", "Проверить возможность удаления ветки на GitHub"))
        if requested:
            target_key = "sync" if requested == "send" else "merge"
            choices = [(k, label) for k, label in choices if k in {target_key, "view"}]
            choices.sort(key=lambda entry: entry[0] != target_key)
        while True:
            action = menu(branch_label(row, b), choices, "Оставить как есть",
                          hints={"sync": SYNC_HINTS.get(b.state, ""), "view": "git log", "merge": "git merge",
                                 "local": "git update-ref -d", "remote": "git push"})
            if action != "view":
                break
            self.view(row, b)
        if action == "sync":
            self.single(row, b)
        elif action == "hide" and confirm(f"Скрыть {row.identity}/{b.name} в меню, сохранив в отчёте?"):
            settings = deepcopy(self.settings)
            settings.ignored.setdefault(row.identity, []).append(b.name)
            self.save(settings)
        elif action in {"local", "remote"}:
            self.change(f"delete-{action} {b.remote_name if action == 'remote' else b.name}", row.identity,
                        lambda: delete_branch(row, b, meta, action == "remote"), row)
        elif action == "merge":
            remote = not b.local
            if b.remote and b.local and b.remote != b.local:
                version = menu("Какую версию влить?", [("local", f"Локальная {b.name}   {b.local[:10]}"),
                                                        ("remote", f"GitHub {b.remote_name}   {b.remote[:10]}")])
                if not version:
                    return
                remote = version == "remote"
            target = pick("В какую локальную ветку влить?",
                          [(t, branch_label(row, t)) for t in row.branches
                           if t.local and t.name != b.name and t.state != "other-upstream"])
            if target:
                self.change(f"merge {b.name} → {target.name}", row.identity,
                            lambda: merge_into(row, b, target, remote), row)

    def file_reasons(self, row: Repo) -> list[str]:
        # Здесь изменения — предмет операции. Все остальные ограничения остаются.
        reasons = sync_reasons(replace(row, dirty=[]), operation_copies(row, self.rows))
        if row.identity not in (self.catalog or {}) or not row.fetched or row.dirty is None:
            reasons.append("Нет полной проверки Git для этой копии.")
        if not scoped_id(row.identity) or row.identity != row.remote_identity:
            reasons.append("Не подтверждён адрес репозитория выбранного аккаунта.")
        if not active_branch(row) or any(line[:2] in CONFLICT_CODES for line in row.dirty or []):
            reasons.append("Нужна текущая ветка с коммитом без нерешённых конфликтов.")
        if row.identity in self.settings.readonly or row.identity in self.settings.excluded:
            reasons.append("Настройки исключают изменение проекта.")
        return reasons

    def send_blocker(self, row: Repo, b: Branch) -> str:
        if not self.authenticated:
            return "Повторите проверку SSH в пункте 12."
        if b.state == "behind":
            if row.trial and row.trial.conflicts:
                return "Сначала разберите конфликт локальных правок в пункте 5."
            return "Сначала проверьте входящие изменения в пункте 1."
        if b.state in {"conflict", "diverged-clean", "diverged-unchecked", "unrelated"}:
            return "Сначала разберите расхождение веток в пункте 5."
        if not b.remote_name or b.state not in {"equal", "ahead", "local-only"}:
            return "Проверьте привязку текущей ветки в пункте 3."
        return ""

    def commit_or_send(self, row: Repo, b: Branch, selected: list[FileEdit], message: str, send: bool) -> bool:
        path = Path(row.path)
        if send:
            if reason := self.send_blocker(row, b):
                raise SyncError("Отправка недоступна. " + reason)
            assert_ready(row, b, local_files=True)
            check_destination(path, row.remote, row.identity, push=True)
            if remote_sha(row, b.remote_name) != b.remote:
                raise SyncError("Ветка GitHub изменилась. Повторите проверку в пункте 12.")
            if b.remote:
                git(path, "merge-base", "--is-ancestor", b.remote, b.local)
            else:
                say("  На GitHub будет опубликована новая ветка со всей её историей.", "warning")
            if b.state == "ahead":
                count = git(path, "rev-list", "--count", f"{b.remote}..{b.local}")
                say(f"  В отправку войдут и предыдущие локальные коммиты этой ветки — {count}.", "warning")
            say(f"  Отправка по SSH в {row.identity} / {b.remote_name} потребует отдельного подтверждения.", "muted")
        target = b.local
        if selected:
            target = commit_files(row, b, selected, message)
            if not target:
                return False
        if not send:
            if selected:
                if reason := self.send_blocker(row, b):
                    say("  Коммит сохранён локально. " +
                        ("Проверьте расхождение веток в пункте 5." if b.state == "behind" else reason), "warning")
                else:
                    say("  Коммит сохранён локально. Для отправки откройте проект в пункте 2.", "local")
            return bool(selected)
        if not selected and b.state not in {"ahead", "local-only"}:
            raise SyncError("Нет готовых коммитов для отправки.")
        branch = replace(b, local=target, state="ahead" if b.remote else "local-only")
        try:
            current = replace(row, dirty=status_files(path))
            if not push_branch(current, branch, target, self.catalog[row.identity], local_files=True):
                say("  Отправка отменена. Коммиты сохранены локально. Повторная отправка — пункт 2.", "warning")
                return bool(selected)
        except (SyncError, OSError):
            say(f"  Коммит {target[:12]} есть локально. Отправка не подтверждена. Выберите пункт 12.", "warning")
            raise
        return True

    def local_changes(self, row: Repo) -> bool:
        """True открывает карточку проекта. После операции возвращаемся к обновлённому списку."""
        path = Path(row.path)
        section(f"ЛОКАЛЬНЫЕ ИЗМЕНЕНИЯ   /   {row.identity or path.name}")
        show_working_files(row, limit=8)
        reasons = self.file_reasons(row)
        b = active_branch(row)
        choices = []
        if b:
            show_status(b.state, branch_summary(b), f"  * {b.name}  ")
        if row.dirty:
            choices += [("stat", "Статистика изменений"), ("diff", "Показать изменения по строкам")]
        elif b:
            choices.append(("history", "Посмотреть коммиты и различия"))
        if reasons:
            wrapped("  Только просмотр. " + " ".join(reasons), "warning")
        elif b:
            blocked = self.send_blocker(row, b)
            if blocked:
                wrapped("  Отправка недоступна. " + blocked, "warning")
            if row.dirty:
                if b.state == "behind":
                    wrapped("  Если создать коммит сейчас, истории веток разойдутся.", "warning")
                choices.append(("commit", "Создать коммит"))
                # Сохраняем номер 5 у отмены правок, даже когда отправлять пока нельзя.
                if not blocked:
                    choices.append(("send", "Создать коммит и отправить на GitHub"))
                elif b.state == "behind" and b.remote and row.fetched and row.trial and row.trial.fingerprint:
                    choices.append(("compare", "Сравнить мои правки с изменениями на GitHub"))
                else:
                    choices.append(("history", "Посмотреть коммиты и различия"))
                choices += [("undo", "Отменить изменения с резервной копией"), ("keep", "Оставить изменения локально")]
            if has_outgoing(row) and not blocked:
                choices.append(("push", "Отправить уже готовые коммиты без новых правок"))
        choices.append(("details", "Другие действия с проектом"))
        undo_codes = {" M", " D", "M ", "D ", "MM", "MD"}
        file_count = len(row.dirty or [])
        counters = {key: menu_counter(file_count, "файлов", total=key in {"stat", "diff", "keep"})
                    for key, _ in choices if key in {"stat", "diff", "commit", "send", "keep", "compare"}}
        if any(key == "undo" for key, _ in choices):
            counters["undo"] = menu_counter(sum(line[:2] in undo_codes for line in row.dirty or []), "файлов")
        if any(key == "push" for key, _ in choices):
            counters["push"] = menu_counter(b.ahead if b else None, "коммитов")
        while True:
            action = menu(row.identity or path.name, choices, counters=counters, hints=FILE_HINTS)
            if action in {"stat", "diff"}:
                self.file_diff(row, action)
                continue
            if action == "history" and b:
                self.view(row, b)
                continue
            if action == "compare" and b:
                self.compare_edits(row, b)
                continue
            if not action or action == "keep":
                return False
            if action == "details":
                return True
            if reasons or not b:
                return False
            if action == "push":
                self.change("push " + b.name, row.identity,
                            lambda: self.commit_or_send(row, b, [], "", True), row, local_files=True)
                return False
            edits = file_edits(path)
            if [e.line for e in edits] != row.dirty:
                raise SyncError("Список файлов изменился. Выберите проект заново.")
            if action == "undo":
                say("  Отмена правок доступна для изменённых и удалённых отслеживаемых файлов.", "warning")
                edits = [e for e in edits if e.code in undo_codes]
                if not edits:
                    say("  Подходящих файлов нет. Новые файлы не удаляются.", "muted")
                    continue
            section("ВЫБЕРИТЕ ФАЙЛЫ")
            selected = select_edits(edits)
            if not selected:
                continue
            if action == "undo":
                self.change("restore files", row.identity, lambda: undo_files(row, b, selected, self.root),
                            row, local_files=True)
            else:
                message = prompt("Комментарий к коммиту. Enter — отмена").strip()
                if not message:
                    say("  Коммит отменён. Файлы не изменены.", "muted")
                    continue
                self.change("commit and push" if action == "send" else "commit", row.identity,
                            lambda: self.commit_or_send(row, b, selected, message, action == "send"),
                            row, local_files=True)
            return False

    @staticmethod
    def file_diff(row: Repo, action: str) -> None:
        flags = ["--stat"] if action == "stat" else []
        for column, args, title in [(0, ["--cached"], "В индексе · подготовлено к коммиту"),
                                    (1, [], "В рабочей папке · вне индекса")]:
            if any(line[column] != " " and not line.startswith("?? ") for line in row.dirty or []):
                say(title, "title")
                result = git(Path(row.path), "diff", "--no-ext-diff", "--no-textconv", *args, *flags, "--")
                say(result or "Для этого состояния Git не вернул разницу. Обновите проверку в пункте 12.")
        new = [line[3:] for line in row.dirty or [] if line.startswith("?? ")]
        if new:
            show_names(f"  Новые файлы ({len(new)}) без предыдущей версии в Git", new, "local")
            if action == "diff":
                name = pick("Просмотреть новый файл", [(n, n) for n in new])
                if name:
                    path = Path(row.path)
                    edit = FileEdit("??", name)
                    selected_paths(path, [edit], file_edits(path))
                    result = command(["diff", "--no-index", "--no-ext-diff", "--no-textconv",
                                      "--", "/dev/null", "./" + name], path, (0, 1))
                    say(result.stdout or "  Пустой файл.")
            if any(Path(name).name == ".DS_Store" for name in new):
                say("  .DS_Store хранит настройки Finder. Добавьте .DS_Store в .git/info/exclude для локального исключения.", "muted")
    @staticmethod
    def view(row: Repo, b: Branch) -> None:
        path = Path(row.path)
        left, right = b.local, b.remote if row.fetched else ""
        if not left or not right:
            current = active_branch(row)
            left, right = (current.local if current else ""), left or right
            if not right:
                say("Нет локальных объектов Git для просмотра этой версии.", "warning")
                return
            if left != right and left:
                say(f"  Сравнение от текущей {row.current} к {b.name}.")
        else:
            say(f"  {b.name} локально {left[:10]} → GitHub {b.remote_name} {right[:10]}")
        diff = ["diff", "--no-ext-diff", "--no-textconv"]
        choices = [("log", "Последние коммиты")]
        if left and left != right:
            choices += [("stat", "Какие файлы отличаются"), ("diff", "Показать различия по строкам")]
        if row.dirty and b.local and b.name == row.current:
            choices.append(("work", "Локальные правки — файлы и различия"))
        while True:
            action = menu("Просмотр без изменений", choices, hints=FILE_HINTS)
            if not action:
                return
            if action == "log":
                for label, sha in [(b.name + " (локально)", b.local), (b.remote_name + " (GitHub)", b.remote if row.fetched else "")]:
                    if sha:
                        say(label, "title")
                        say(git(path, "log", "--no-show-signature", "--oneline", "-12", sha, "--"))
                    if b.local == b.remote:
                        break
            elif action == "work":
                show_working_files(row)
                Session.file_diff(row, "diff")
            else:
                args = [left, right]
                if action == "stat":
                    args.insert(0, "--stat")
                say(git(path, *diff, *args, "--") or "Содержимое отслеживаемых файлов совпадает.")

    def tags(self, row: Repo) -> None:
        path = Path(row.path)
        if not row.fetch_prefix:
            for entry in row.tags:
                say(entry)
            if not row.tags:
                say("Различий по тегам нет.", "ok")
            return
        local = refs(path, "refs/tags")
        remote = refs(path, row.fetch_prefix + "/tags")
        options = []
        names = set(local) | set(remote)
        counts = Counter()
        for name in sorted(names, key=lambda tag: (local.get(tag) == remote.get(tag), tag)):
            label = "совпадает" if local.get(name) == remote.get(name) else (
                "только GitHub" if name not in local else "только локально" if name not in remote else "разные версии")
            counts[label] += 1
            options.append((name, f"{name} — {label}"))
        wrapped(f"  Тегов: {len(names)}. Совпадают: {counts['совпадает']}; "
                f"только локально: {counts['только локально']}; только GitHub: {counts['только GitHub']}; "
                f"разные версии: {counts['разные версии']}.", "muted")
        name = pick("Теги", options)
        if not name:
            return
        for side, sha in (("Локально", local.get(name)), ("GitHub", remote.get(name))):
            if sha:
                say(f"  {side} — {sha}")
                say(git(path, "show", "--no-show-signature", "--no-ext-diff", "--no-textconv", "-s", "--oneline", sha, "--")[:1500])
        if name in local:
            if name in remote and local[name] != remote[name]:
                say("  У тегов разные SHA. Принять версию с резервом можно в пункте 4 → 3.", "warning")
            return
        if reasons := self.reasons(row):
            wrapped("  Только просмотр. " + " ".join(reasons), "warning")
            return

        def add_tag() -> bool:
            if not confirm(f"Добавить локальный тег {name} из {row.identity} без перезаписи?"):
                return False
            assert_ready(row)
            ref = "refs/tags/" + name
            actual = git(path, "-c", "http.followRedirects=false", "ls-remote", "--refs", "--tags", ssh_url(row.identity, path), ref)
            if actual.split() != [remote[name], ref]:
                raise SyncError("Тег на GitHub изменился.")
            git(path, "update-ref", ref, remote[name], "")
            say(f"  ✓ Тег {name} добавлен локально.", "ok")
            return True

        self.change("tag " + name, row.identity, add_tag, row)

    def conflicts(self) -> list:
        items = []
        for row in self.rows:
            label = row.identity or row.path
            if row.identity and sum(other.identity == row.identity for other in self.rows) > 1:
                label += f" ({row.path})"
            if any(line[:2] in CONFLICT_CODES for line in (row.dirty or [])):
                items.append(((row, None), f"{label} — нерешённые конфликты в рабочей папке"))
            if row.trial and row.trial.conflicts and (active := active_branch(row)):
                items.append(((row, active), f"{label} — конфликт при переносе правок ({len(row.trial.conflicts)})"))
            for b in row.branches:
                if b.state in {"conflict", "diverged-clean", "diverged-unchecked", "unrelated"}:
                    items.append(((row, b), f"{label} / {branch_label(row, b)}"))
        return items

    def menu_counts(self, conflicts: list) -> dict[str, int | None]:
        # Считаем только неразобранные отличия. Конфликты никогда не исключаются.
        counts: dict[str, int | None] = {
            "batch": project_count(r for r, _ in self.incoming()),
            "projects": project_count(self.project_rows("projects")),
            "branches": project_count(self.project_rows("branches")),
            "tags": project_count(self.project_rows("tags")),
            "conflicts": project_count(r for (r, _), _label in conflicts),
            "missing": len(self.unpaired_projects()),
            "clone": len(self.clone_candidates()) if self.authenticated else None,
            "origin": None,
            "full": None,
            "worktrees": sum(item.issue for _, item in self.registered_worktrees()),
        }
        if self.authenticated and OWNER == "rvburov" and not self.git_only:
            for mode in ("origin", "full"):
                counts[mode] = project_count(self.maintenance_candidates(mode=mode))
        if not self.authenticated:
            for key in ("batch", "branches", "tags", "conflicts", "missing"):
                if not counts[key]:
                    counts[key] = None
        return counts

    def main_menu(self, conflicts: list) -> str:
        choices = [
            ("batch", "Получить обновления с GitHub"),
            ("projects", "Локальные изменения"),
            ("branches", "Управление ветками"),
            ("tags", "Управление тегами"),
            ("conflicts", "Расхождения и конфликты"),
            ("missing", "Проекты без пары"),
            ("clone", "Скачать отсутствующие проекты"),
            ("origin", "Обновить устаревшие адреса origin"),
            ("full", "Преобразовать частичные копии в полные"),
            ("worktrees", "Рабочие папки Git"),
            ("report", "Показать полный отчёт"),
            ("refresh", "Повторить проверку"),
            ("settings", "Настройки и исключения"),
        ]
        headings = {
            "batch": "ОБНОВЛЕНИЯ И ИЗМЕНЕНИЯ",
            "branches": "ВЕТКИ И ТЕГИ",
            "missing": "РЕПОЗИТОРИИ",
            "origin": "ОБСЛУЖИВАНИЕ",
            "report": "ПРОВЕРКА И НАСТРОЙКИ",
        }
        incomplete = bool(self.notices or any(r.errors or r.comparison == "stale" for r in self.rows))
        counters = {}
        actual_conflict = any(b is None or b.state in {"behind", "conflict"} for (_, b), _ in conflicts)
        for key, count in self.menu_counts(conflicts).items():
            if count is None:
                counters[key] = ("(—)", "muted")
            elif count == 0:
                counters[key] = ("(0)", "muted" if incomplete else "ok")
            else:
                counters[key] = (f"({count})", "error" if key == "conflicts" and actual_conflict else "warning")
        say("  В скобках — проекты; у рабочих папок — число проблемных копий.", "muted")
        return menu(f"СИНХРОНИЗАЦИЯ   /   {OWNER}", choices, "Выйти", size=len(choices),
                    headings=headings, counters=counters, hints=MAIN_HINTS)

    def run(self, *, report_shown: bool = False) -> None:
        self.match_decisions()
        if not report_shown and self.catalog is not None:
            self.refresh_working_files()
            self.overview()
            self.decision_report()
            report_shown = True
        while self.catalog is not None:
            if not report_shown:
                self.refresh_working_files()
                self.warn_if_stale()
            report_shown = False
            conflicts = self.conflicts()
            if self.notices or any(r.errors for r in self.rows):
                say("  ! Проверка неполная. Подробности в пункте 11.", "error")
            choice = self.main_menu(conflicts)
            if not choice:
                return
            try:
                if choice == "batch":
                    self.batch()
                elif choice in {"branches", "tags"}:
                    self.ref_menu(choice)
                elif choice == "projects":
                    self.projects(choice)
                elif choice == "missing":
                    self.missing_menu()
                elif choice == "worktrees":
                    self.check_worktrees()
                elif choice == "report":
                    self.show()
                    report_shown = True
                elif choice == "conflicts":
                    item = pick("Расхождения и конфликты", conflicts)
                    if item:
                        row, b = item
                        if b and b.state == "behind" and row.trial and row.trial.conflicts:
                            self.resolve_incoming(row, b)
                        elif b:
                            self.branch_menu(row, b)
                        else:
                            say(f"Сначала завершите текущую операцию Git в {row.path}.", "warning")
                            for entry in row.dirty:
                                if entry[:2] in CONFLICT_CODES:
                                    say(file_status(entry), "error")
                elif choice == "settings":
                    report_shown = bool(self.preferences())
                elif choice == "refresh":
                    self.settings = load_settings()
                    show_scan_header(datetime.now().astimezone())
                    self.scan()
                    self.show()
                    report_shown = True
                elif choice == "clone":
                    if self.authenticated:
                        self.clone_many()
                    else:
                        say("  Для скачивания подтвердите подключение по SSH.", "warning")
                elif choice in {"origin", "full"}:
                    if OWNER != "rvburov" or not self.authenticated or self.git_only:
                        say("  Обслуживание доступно для rvburov с подтверждённым SSH и открытым каталогом GitHub.", "warning")
                    else:
                        self.maintenance(mode=choice)
            except (SyncError, OSError) as exc:
                say(f"  ! {exc}", "error")
                self.results.append({"action": choice, "result": "error", "error": clean_text(str(exc))})


def main() -> int:
    global TIMEOUT, NO_COLOR, PROJECTS_ROOT, DISPLAY_MODE
    parser = argparse.ArgumentParser(
        description="В терминале без команды — выбор аккаунта GitHub, полный отчёт и меню.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Инструкция и правила сохранности данных — в начале файла.")
    parser.add_argument("command", nargs="?", choices=("check", "sync"),
                        help="check — только отчёт, sync — проверка и меню с краткой сводкой")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--owner", help="указать владельца GitHub и пропустить выбор аккаунта")
    parser.add_argument("--no-gh", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--git-only", "--ssh-only", action="store_true",
                        help="только SSH, без запроса открытого каталога GitHub")
    parser.add_argument("--depth", type=int, help="ограничить глубину поиска, по умолчанию без лимита")
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--json", type=Path, dest="json_path")
    parser.add_argument("--no-color", action="store_true", help="отключить цвет и выделение текста")
    args = parser.parse_args()
    NO_COLOR = args.no_color
    if os.name == "nt" and colors_enabled():
        NO_COLOR = not enable_windows_colors()
    if args.no_gh:
        say("GitHub CLI для работы скрипта не требуется.", "muted")
    if (args.depth is not None and args.depth < 1) or args.timeout < 1:
        parser.error("--depth и --timeout должны быть положительными")
    TIMEOUT = args.timeout
    requested = args.root.expanduser().absolute()
    root = requested.resolve()
    if in_archive(requested, DEFAULT_ROOT) or in_archive(root, DEFAULT_ROOT):
        parser.error("--root не может указывать в корневую папку archive")
    if not root.is_dir():
        parser.error("--root должен быть существующей папкой")
    PROJECTS_ROOT = root
    if args.json_path is not None:
        requested = args.json_path.expanduser().absolute()
        if in_archive(requested) or in_archive(requested.resolve()):
            parser.error("--json не может указывать в корневую папку archive")
    if args.command == "sync" and not sys.stdin.isatty():
        parser.error("sync требует интерактивный терминал для выбора и подтверждения действий")
    interactive = args.command == "sync" or (
        args.command is None and sys.stdin.isatty() and sys.stdout.isatty())
    try:
        DISPLAY_MODE = read_display_mode()
    except SyncError as exc:
        DISPLAY_MODE = DEFAULT_DISPLAY_MODE
        say(f"  ! {exc} Используется режим {DISPLAY_MODE} до следующего выбора.", "warning")
    if not shutil.which("git"):
        parser.error("Нужен Git 2.38+")
    version = re.search(r"(\d+)\.(\d+)", command(["git", "--version"]).stdout)
    if not version or tuple(map(int, version.groups())) < (2, 38):
        parser.error("Требуется Git 2.38+ для безопасной проверки слияний")
    try:
        owner = args.owner
        if owner is None and args.command is None and interactive:
            owner = choose_owner(root, args.depth)
            if not owner:
                return 0
        configure_owner(owner if owner is not None else detect_owner(root, args.depth))
    except EOFError:
        return 0
    except KeyboardInterrupt:
        say("\nПроверка отменена.")
        return 130
    except SyncError as exc:
        parser.error(str(exc))
    cleanup_paths: list[Path] = []
    results = []
    report = {"owner": OWNER, "root": str(root), "run": RUN_ID,
              "command": "sync" if interactive else "check",
              "snapshot": "before_sync" if interactive else "check", "results": results}
    exit_code = 0
    try:
        started = datetime.now().astimezone()
        report["started_at"] = started.isoformat(timespec="seconds")
        show_scan_header(started)
        say(f"Папка — {root}. Исключена только папка archive в корне.", "muted")
        if args.owner is not None:
            say("Владелец задан через --owner.", "muted")
        elif args.command is None and interactive:
            say(f"Выбран владелец {OWNER}.", "muted")
        else:
            say("Владелец определён по Git remote.", "muted")
        session = Session(root, args.depth, load_settings(), cleanup_paths, results,
                          force_git=args.git_only, interactive=interactive)
        session.scan()
        session.match_decisions()
        report.update({"repos": [asdict(row) for row in session.rows],
                       "mode": "ssh" if session.authenticated else "local",
                       "ssh_verified": session.authenticated,
                       "catalog_scope": "unavailable" if session.git_only else "public",
                       "mode_reason": session.mode_reason,
                       "github_available": bool(session.missing) or not session.git_only or any(r.comparison for r in session.rows),
                       "catalog_available": not session.git_only,
                       "known_without_copy": session.missing,
                       "github_only": None if session.git_only else list(session.missing),
                       "github_only_branches": None if session.git_only else session.missing,
                       "folders_without_git": session.plain, "incomplete": session.notices})
        exit_code = int(bool(session.notices or any(row.errors for row in session.rows)))
        if args.command != "sync":
            session.show()
        if interactive:
            session.run(report_shown=args.command is None)
            done = sum(result["result"] == "done" for result in results)
            errors = sum(result["result"] == "error" for result in results)
            say(f"\n  Завершённых операций — {done}. Ошибок действий — {errors}.", "warning" if errors else "muted")
            exit_code = int(bool(errors or session.notices or any(row.errors for row in session.rows)))
    except EOFError:
        say("\nВвод завершён. Выполненные действия сохраняются. Снова запустите скрипт для проверки.")
    except (SyncError, OSError) as exc:
        report["error"] = clean_text(str(exc))
        say(f"! Ошибка — {exc}\nОтсутствие репозиториев по неполным данным не устанавливается.", "error")
        exit_code = 1
    except KeyboardInterrupt:
        say("\nОстановлено пользователем. Выполненные действия сохраняются. Снова запустите скрипт для проверки.")
        exit_code = 130
    finally:
        cleanup_errors = cleanup_refs(list(dict.fromkeys(cleanup_paths)))
        for error in cleanup_errors:
            say(error, "error")
        if cleanup_errors:
            exit_code = max(exit_code, 1)
        if args.json_path:
            try:
                target = args.json_path.expanduser()
                if target.exists():
                    raise SyncError("JSON-путь уже существует; укажите новый, чтобы не перезаписать файл")
                report.update({"exit_code": exit_code, "cleanup_errors": cleanup_errors})
                with target.open("x", encoding="utf-8") as handle:
                    json.dump(report, handle, ensure_ascii=False, indent=2)
                    handle.write("\n")
                say(f"✓ JSON-отчёт сохранён в {target}", "ok")
            except (OSError, SyncError) as exc:
                say(f"! Не удалось записать JSON — {exc}", "error")
                exit_code = max(exit_code, 1)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())

