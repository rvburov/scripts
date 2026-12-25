#!/usr/bin/env python3
"""
Проверка и осторожная синхронизация проектов одного выбранного GitHub-владельца.

ДВЕ КОМАНДЫ (из папки Projects):
    python3 github_sync.py check
    python3 github_sync.py sync

Владелец определяется по Git remote найденных проектов, независимо от имени
скрипта и названий папок. Если владельцев несколько или remote пока нет,
добавьте --owner ИМЯ. Явный выбор всегда имеет приоритет, например:
    python3 github_sync.py check --owner romanburov05
    python3 github_sync.py sync --owner rvburov
Один запуск работает только с одним владельцем. Аккаунт gh не переключается
автоматически. SSH-псевдонимы проверяются через ssh -G без подключения к серверу.

В терминале цвет включается автоматически. Значки рядом с ветками:
    ✓ зелёный   — коммиты совпадают
    ↓ жёлтый    — GitHub впереди
    ↑ голубой   — локальная ветка впереди
    ↕           — коммиты есть с обеих сторон
    ! красный   — конфликт или ошибка проверки
    •           — примечание или ограничение синхронизации
Цвет отключается флагом --no-color или переменной NO_COLOR. При перенаправлении
вывода в файл и в JSON управляющие коды оформления не добавляются.

Требования: Python 3.10+, Git 2.38+, GitHub CLI (gh); войдите через
`gh auth login --hostname github.com` как выбранный владелец. Для Git по SSH должен
работать ваш SSH-ключ; для HTTPS можно настроить `gh auth setup-git`.
Скрипт не устанавливает программы и не меняет настройки авторизации.

CHECK:
  - При каждом запуске ищет проекты заново. Подходят любые имена и уровни
    вложенности папок, в том числе скрытые каталоги. Обход останавливается
    на корне каждого Git-проекта. Символические ссылки не используются.
  - В archive (без учета регистра) читает только список имен папок первого
    уровня. В архивные проекты не заходит и Git там не запускает. Если активной
    копии нет, одноименный проект на GitHub пропускается, включая clone.
    Переименованные архивные копии и проекты внутри групп в archive по этому
    списку распознать нельзя. Если в архиве есть копия с другим именем,
    пропустите предложение clone. Статус Archived на GitHub учитывается отдельно.
  - Получает ВСЕ доступные gh репозитории выбранного владельца, включая private и archived,
    с пагинацией. Недоступный private репозиторий нельзя отличить от удаленного.
  - Сопоставляет по владелец/имя из remote URL, а не по названию папки.
    Другие владельцы, другие Git-серверы и неоднозначные remotes исключаются.
    Для локальных проектов без remote показывает ветки и незакоммиченные файлы.
    Для проектов только на GitHub получает список веток без клонирования.
    Если GitHub недоступен, выводит локальный отчет и отключает синхронизацию.
  - Для частичных копий и копий с короткой историей сверяет ветки и теги через
    GitHub API. Если GitHub подтвердил новое имя по ID у выбранного владельца,
    показывает его вместо повторного предложения clone. Адрес в Git не меняет.
    Для таких проектов доступна только проверка. Если обе стороны изменились,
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
    В sync состояние рабочих файлов перечитывается при открытии отчёта и
    возвращении в главное меню, без обращения к GitHub. После внешнего коммита
    или переключения ветки сравнение помечается устаревшим до пункта 8.
  - Теги сравнивает, но автоматически не синхронизирует.

SYNC
  Сначала выполняется проверка. Откроется меню, без автоматических обновлений.
  Выберите номер. Enter или 0 в меню — назад, в главном меню — выход.
  В списках длиннее 9 пунктов используйте > и < для страниц, /текст для
  поиска, / для сброса. Для подтверждения введите «да», для отмены — Enter.

  1. Обновление с GitHub. Сначала просмотрите план. Выберите все проекты
     из плана или укажите номера и диапазоны, например 1-5 или 4-7,9.
     Пробелы и запятые разделяют номера, повторы учитываются один раз.
     Затем подтвердите выбранный план один раз. Обновляются только чистые
     текущие ветки, которые можно продвинуть вперёд (fast-forward). Изменения
     файлов из входящих коммитов, включая удаления, применяются локально.
     Никаких отправок, клонирования, удаления веток или выбора версии конфликта.
     Если состояние изменится, конкретная операция может быть пропущена.
  2. Выбор проекта. Просмотр истории, различий и отчёта, открытие папки
     или страницы GitHub, работа с текущей веткой, тегами и режимом проверки.
     Можно скачать отсутствующий тег. Перезапись и отправка тегов запрещены.
  3. Ветки. Выберите проект и ветку. Доступные действия зависят от состояния.
     Получение ветки, отправка коммитов и слияние — отдельные операции.
     Удаление локальной ветки или ветки GitHub требует точной фразы и возможно
     лишь после проверки, что все её коммиты уже в основной ветке на той же
     стороне. Основная, текущая и занятые в других worktree ветки защищены.
     Удаление на GitHub защищено проверкой ожидаемого SHA (--force-with-lease).
  4. Проекты без пары. Для репозитория GitHub можно указать существующую
     папку с подходящим remote (сначала только проверка) или подтвердить clone
     в свободную папку. Для проекта без remote можно добавить origin или создать
     пустой приватный репозиторий выбранного владельца. В обычной папке можно включить Git.
     Ни одно из этих действий не публикует файлы и не делает первый коммит.
     Пропуск действует один раз. Исключить проект можно до отмены в пункте 7.
     В конце списка есть действие для скачивания нескольких репозиториев.
  5. Подробный отчёт по уже выполненной проверке.
  6. Расхождения и конфликты. Слияния готовятся в отдельной рабочей копии
     в Git-каталоге проекта (github-sync-worktrees). Для каждого конфликтного
     файла можно выбрать версию, исправить его вручную там или отложить.
     Чтобы продолжить, повторно выберите слияние с теми же коммитами.
     Создание коммита и перенос в локальную ветку требуют подтверждений.
     Рабочие копии слияния сохраняются, их пути печатаются в терминале.
     Незавершённые операции в основной рабочей папке нужно завершить вручную.
  7. Отмена сохранённых настроек. Файл ~/.config/github_sync/<владелец>.json
     создаётся при первом сохранении выбора. Действует и для check, и для sync,
     в том числе при указании --root. Скрытые ветки остаются в отчёте.
  8. Полная повторная проверка. После изменения веток обновляется информация
     по этому проекту, после изменения состава проектов или настроек — по всем.
  9. Скачать несколько проектов с GitHub. В отдельном плане выберите номера
     и диапазоны, например 1-5 или 4-7,9, затем подтвердите выбранные папки
     один раз. Занятые пути, исключённые проекты и режим «только проверка»
     пропускаются. Ошибка одного скачивания не отменяет остальные. Частично
     созданные папки автоматически не удаляются. После пакета идёт проверка.

  Перед изменением существующей ветки сохраняется локальный резервный ref.
  Список копий     git for-each-ref refs/github-sync-backups/
  Восстановление   git branch recovery/имя <полный-backup-ref>
  Отправка на GitHub требует отдельного подтверждения после просмотра коммитов.
  Отправляется только выбранная ветка без принудительной перезаписи. Может
  запуститься CI/CD. Удаление ветки — отдельное действие в пункте 3.
  Правки вне коммитов, незавершённые операции, detached HEAD, submodules,
  LFS, shallow/sparse/partial clone и неоднозначная привязка блокируют
  обновления веток. Скрипт не делает reset, rebase или stash, не меняет
  существующий remote и не удаляет проекты. При clone автозагрузка LFS
  отключена. Вместо больших файлов могут остаться указатели.


Опции обеих команд:
    --owner ИМЯ              владелец GitHub; без параметра — из Git remote
    --root /путь/к/проектам    по умолчанию каталог этого .py
    --depth N                ограничить глубину поиска (по умолчанию без лимита)
    --timeout 120            таймаут отдельной команды, секунд
    --json /путь/report.json  исходный снимок проверки и результаты действий sync

Коды выхода    0 — проверка завершена, 1 — неполные данные или ошибка,
2 — ошибка запуска, 130 — прерывание. Пропуск по выбору и различия допустимы.
Успешное завершение sync не означает, что все проекты совпадают.
Не запускайте параллельно с редактированием/другим Git-процессом: проверки SHA
снижают риск гонки, но блокировки редакторов и сторонних процессов нет.
"""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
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
from urllib.parse import urlsplit
import uuid
import webbrowser

OWNER = ""  # Выбирается в main до загрузки настроек и обращения к GitHub.
ARCHIVE = "archive"
RUN_ID = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
FETCH_PREFIX = f"refs/github-sync/{RUN_ID}"
TIMEOUT = 120
NO_COLOR = False
STYLES = {
    "title": "1", "muted": "2", "ok": "32", "local": "36",
    "incoming": "33", "warning": "33", "error": "1;31", "question": "1;36",
}


class SyncError(Exception):
    pass


def clean_text(value: str) -> str:
    """Не выводим терминальные escape-коды и credentials из ошибок Git/gh."""
    value = re.sub(r"https?://[^\s/@]+(?::[^\s/@]*)?@", "https://***@", value)
    value = re.sub(r"\b(?:gh[pousr]_[A-Za-z0-9_]+|github_pat_[A-Za-z0-9_]+)\b", "***", value)
    return "".join(c if c in "\n\t" or c.isprintable() else "?" for c in value)


def colors_enabled() -> bool:
    return (sys.stdout.isatty() and not NO_COLOR and "NO_COLOR" not in os.environ
            and os.environ.get("TERM") != "dumb")


def say(value: str = "", style: str = "", *, prefix: str = "") -> None:
    # Сначала очищаем внешние данные, затем добавляем только наши управляющие коды.
    text = clean_text(value)
    if style and colors_enabled():
        text = f"\033[{STYLES[style]}m{text}\033[0m"
    print(clean_text(prefix) + text, flush=True)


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


def command(args: list[str], path: Path | None = None, ok: tuple[int, ...] = (0,)) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    # Внешние Git-переменные не должны перенаправить -C в другую базу/индекс.
    for key in list(env):
        if key.startswith(("GIT_CONFIG_", "GIT_TRACE")) or key in {
            "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
            "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE",
            "GIT_SHALLOW_FILE", "GIT_REPLACE_REF_BASE",
        }:
            env.pop(key, None)
    env.update({"GIT_TERMINAL_PROMPT": "0", "GH_PROMPT_DISABLED": "1", "LC_ALL": "C",
                "GIT_OPTIONAL_LOCKS": "0",
                "GIT_NO_REPLACE_OBJECTS": "1", "GIT_NO_LAZY_FETCH": "1",
                "GIT_LFS_SKIP_SMUDGE": "1", "GIT_LFS_SKIP_PUSH": "1"})
    env["SSH_ASKPASS_REQUIRE"] = "never"  # Let Git choose SSH; disable OpenSSH askpass.
    # Для локального анализа запрещаем даже неявные загрузки из promisor remote.
    # Это работает и в Git без поддержки GIT_NO_LAZY_FETCH.
    if path is not None and args[0] in {
        "status", "stash", "ls-files", "for-each-ref", "rev-parse", "symbolic-ref",
        "rev-list", "merge-base", "merge-tree", "ls-tree", "grep", "cat-file",
        "log", "diff", "show", "tag",
    }:
        env["GIT_ALLOW_PROTOCOL"] = ""
    argv = (["git", "-C", str(path), "-c", "submodule.recurse=false"] + args) if path is not None else args
    try:
        result = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=TIMEOUT, stdin=subprocess.DEVNULL, start_new_session=os.name != "nt", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired as exc:
        raise SyncError(f"Таймаут {TIMEOUT} с: {args[0]}; проверьте состояние перед повтором") from exc
    except OSError as exc:
        raise SyncError(f"Не удалось запустить {args[0]}: {exc}") from exc
    if result.returncode not in ok:
        detail = (result.stderr or result.stdout).strip()
        raise SyncError(clean_text(f"{args[0]}: {detail or 'код ' + str(result.returncode)}")[:3000])
    return result


def git(path: Path, *args: str) -> str:
    return command(list(args), path).stdout.strip()


def config(path: Path, key: str) -> str:
    return command(["config", "--get", key], path, (0, 1)).stdout.strip()


def api(endpoint: str, pages: bool = False):
    args = ["gh", "api", "--hostname", "github.com", endpoint]
    if pages:
        args += ["--paginate", "--slurp"]
    try:
        value = json.loads(command(args).stdout)
    except ValueError as exc:
        raise SyncError("GitHub вернул некорректный JSON") from exc
    if pages:
        if not isinstance(value, list) or not all(isinstance(page, list) for page in value):
            raise SyncError("Не удалось прочитать все страницы ответа GitHub")
        return [item for page in value for item in page]
    return value


def ssh_github_host(host: str) -> bool:
    """Проверить SSH-псевдоним по эффективному HostName без сетевого подключения."""
    if host.lower() == "github.com":
        return True
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", host):
        return False
    try:
        output = command(["ssh", "-G", "-o", "CanonicalizeHostname=no", "--", host]).stdout
    except SyncError:
        return False
    values = {}
    for line in output.splitlines():
        pair = line.split(None, 1)
        if len(pair) == 2:
            values[pair[0].lower()] = pair[1].strip().lower()
    hostname, port = values.get("hostname"), values.get("port", "22")
    return (hostname == "github.com" and port in {"22", "443"}
            or hostname == "ssh.github.com" and port == "443")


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


def configure_owner(owner: str) -> None:
    global OWNER, SETTINGS_PATH
    owner = owner.strip().lower()
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,37}[a-z0-9])?", owner):
        raise SyncError("Некорректный --owner: укажите имя владельца GitHub, например romanburov05.")
    OWNER = owner
    SETTINGS_PATH = Path.home() / ".config" / "github_sync" / f"{OWNER}.json"


def detect_owner(root: Path, max_depth: int | None = None) -> str:
    """Определить единственного владельца из remote, не используя названия папок."""
    paths, notices, _ = discover(root, max_depth)
    if notices:
        raise SyncError("Поиск проектов неполный. Укажите --owner ИМЯ. " + notices[0])
    owners: set[str] = set()
    for path in paths:
        try:
            remotes = git(path, "remote").splitlines()
            identities: dict[str, set[str]] = {}
            # Однозначный origin имеет приоритет над сторонними upstream.
            if "origin" in remotes:
                identities["origin"] = {identity for url in remote_urls(path, "origin")
                                        if (identity := github_id(url))}
            if identities.get("origin"):
                selected = identities["origin"]
            else:
                selected = {identity for remote in remotes if remote != "origin"
                            for url in remote_urls(path, remote) if (identity := github_id(url))}
            owners.update(identity.split("/", 1)[0] for identity in selected)
        except SyncError as exc:
            raise SyncError(f"Не удалось определить владельца для {path}. Укажите --owner ИМЯ. {exc}") from exc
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
    login = api("user")["login"]
    if login.lower() != OWNER:
        raise SyncError(f"gh авторизован как {login}, требуется {OWNER}. Переключите аккаунт: gh auth switch --hostname github.com --user {OWNER}")
    rows = api("user/repos?affiliation=owner&per_page=100", pages=True)
    repos = {}
    for row in rows:
        full = row["full_name"].lower()
        if scoped_id(full):
            repos[full] = row
    return repos


def in_archive(path: Path) -> bool:
    return any(part.casefold() == ARCHIVE for part in path.parts)


def archived_git_dir(folder: Path) -> bool:
    """У рабочей копии вне архива общая база Git может находиться в архиве."""
    marker = folder / ".git"
    gitdir = marker.resolve()
    if in_archive(gitdir):
        return True
    if marker.is_file():
        with marker.open("rb") as handle:
            line = os.fsdecode(handle.readline(8192)).rstrip("\r\n")
        if line.startswith("gitdir: "):
            gitdir = (folder / line[8:]).resolve()
            if in_archive(gitdir):
                return True
    common = gitdir / "commondir"
    if common.is_file():
        target = os.fsdecode(common.read_bytes()).rstrip("\r\n")
        return in_archive((gitdir / target).resolve())
    return False


def discover(root: Path, max_depth: int | None = None,
             archived_names: set[str] | None = None) -> tuple[list[Path], list[str], list[str]]:
    if in_archive(root) or in_archive(root.resolve()):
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
                if not archived_git_dir(folder):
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
                    if entry.name.casefold() == ARCHIVE:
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
    candidates: dict[str, str] = {}
    if not remotes:
        return "", "", ["Нет remote. Связь с GitHub не установлена."]
    for remote in remotes:
        urls = remote_urls(path, remote)
        ids = {github_id(url) for url in urls}
        if len(ids) == 1:
            identity = ids.pop()
            if identity and scoped_id(identity):
                candidates[remote] = identity
    if not candidates:
        reason = f"нет remote {OWNER} (чужие и не-GitHub remote исключены)"
        return "", "", [reason]
    if "origin" in candidates:
        chosen = "origin"
    elif len(set(candidates.values())) == 1:
        chosen = sorted(candidates)[0]
    else:
        return "", "", [f"несколько разных репозиториев {OWNER} в remotes; требуется однозначный origin"]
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
    readonly: bool = False
    ignored: list[str] = field(default_factory=list)
    fetch_prefix: str = ""


def status_files(path: Path) -> list[str]:
    # -z сохраняет пробелы/переносы строк и rename-пары без парсинга quoted paths.
    tokens = command(["status", "--porcelain=v1", "-z", "--untracked-files=all", "--ignore-submodules=none"], path).stdout.split("\0")
    rows = []
    idx = 0
    while idx < len(tokens):
        token = tokens[idx]
        idx += 1
        if not token:
            continue
        rows.append(token)
        if len(token) > 2 and ("R" in token[:2] or "C" in token[:2]) and idx < len(tokens):
            rows[-1] += " <- " + tokens[idx]
            idx += 1
    return rows


def worktrees(path: Path) -> dict[str, str]:
    result = {}
    location = ""
    for item in command(["worktree", "list", "--porcelain", "-z"], path).stdout.split("\0"):
        if item.startswith("worktree "):
            location = item[9:]
        elif item.startswith("branch "):
            result[item[7:]] = location
    return result


SUBMODULES = "В проекте есть вложенные репозитории Git (submodules). Их нужно проверять отдельно."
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
    if "160000" in git(path, "ls-tree", "-r", "--format=%(objectmode)", sha).splitlines():
        reasons.append(SUBMODULES)
    lfs = command(["grep", "-I", "-l", "-F", "-e", "filter=lfs", sha, "--", ":(glob)**/.gitattributes"], path, (0, 1)).stdout.strip()
    if lfs or git(path, "ls-tree", "--name-only", sha, "--", ".lfsconfig"):
        reasons.append("Обнаружены настройки Git LFS. Файлы LFS требуют отдельной проверки.")
    return reasons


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


def resolve_repository(row: Repo, catalog: dict[str, dict]) -> dict:
    """Старый адрес может перенаправлять на новое имя того же репозитория."""
    if row.identity in catalog:
        return catalog[row.identity]
    try:
        meta = api(f"repos/{row.identity}")
    except SyncError as exc:
        raise SyncError(f"GitHub не подтвердил доступ к {row.identity}. "
                        f"Существование репозитория не подтверждено. {exc}") from exc
    actual = str(meta.get("full_name", "")).lower()
    if not scoped_id(actual):
        raise SyncError(f"Адрес больше не указывает на подтвержденный репозиторий {OWNER}. Проверка остановлена.")
    if actual != row.identity:
        if not meta.get("id") or catalog.get(actual, {}).get("id") != meta["id"]:
            raise SyncError("GitHub вернул другое имя. Не удалось подтвердить совпадение ID репозитория.")
        row.notes.append(f"GitHub подтвердил переименование {row.identity} → {actual}.")
        row.blockers.append(f"В Git у {row.remote} остался старый адрес. Обновите его перед синхронизацией.")
        row.identity = actual
    catalog[actual] = meta
    return meta


def api_heads(identity: str) -> dict[str, str]:
    if not scoped_id(identity):
        raise SyncError(f"Проверка веток доступна только для {OWNER}")
    branches = api(f"repos/{identity}/branches?per_page=100", pages=True)
    try:
        return {b["name"]: b["commit"]["sha"] for b in branches}
    except (KeyError, TypeError) as exc:
        raise SyncError("GitHub вернул неполные данные веток") from exc


def compare_tags(row: Repo, remote_tags: dict[str, str] | None) -> None:
    try:
        if remote_tags is None:
            # Сравниваем сами теги, включая аннотированные, а не только коммиты.
            tags = api(f"repos/{row.identity}/git/matching-refs/tags/", pages=True)
            remote_tags = {tag["ref"].removeprefix("refs/tags/"): tag["object"]["sha"] for tag in tags}
        local_tags = refs(Path(row.path), "refs/tags")
        for name in sorted(set(local_tags) | set(remote_tags)):
            if local_tags.get(name) != remote_tags.get(name):
                label = "только GitHub" if name not in local_tags else "только локально" if name not in remote_tags else "разные SHA"
                row.tags.append(f"{name}: {label}")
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
        except SyncError:
            if row.comparison != "api":
                raise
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
        if row.comparison == "api":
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


SETTINGS_PATH = Path.home() / ".config" / "github_sync" / f"{OWNER}.json"


@dataclass
class Settings:
    external: dict[str, str] = field(default_factory=dict)
    excluded: set[str] = field(default_factory=set)
    readonly: set[str] = field(default_factory=set)
    ignored: dict[str, list[str]] = field(default_factory=dict)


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
    if set(raw) - {"version", "owner", "external", "excluded", "readonly", "ignored"}:
        raise SyncError("В настройках есть неизвестные поля; файл не изменён.")
    if type(raw.get("version", 1)) is not int or raw.get("version", 1) != 1 or raw.get("owner", OWNER) != OWNER:
        raise SyncError("Не поддерживается версия или владелец файла настроек.")
    result = Settings()
    for name in ("external", "ignored"):
        if not isinstance(raw.get(name, {}), dict):
            raise SyncError(f"Поле {name} в настройках должно быть объектом.")
    for key, value in raw.get("external", {}).items():
        identity = _settings_identity(key)
        path = str(_settings_path(value))
        if identity in result.external and result.external[identity] != path:
            raise SyncError("Один репозиторий указан с разными внешними путями.")
        result.external[identity] = path
    for name in ("excluded", "readonly"):
        values = raw.get(name, [])
        if not isinstance(values, list) or not all(isinstance(item, str) for item in values):
            raise SyncError(f"Поле {name} в настройках должно быть списком строк.")
        target = getattr(result, name)
        for item in values:
            target.add(str(_settings_path(item)) if name == "excluded" and item.startswith(("/", "~")) else _settings_identity(item))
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
            "ignored": settings.ignored}


def load_settings() -> Settings:
    """Read only. Missing file means empty settings; malformed files stay intact."""
    try:
        descriptor = os.open(SETTINGS_PATH, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except FileNotFoundError:
        return Settings()
    except OSError as exc:
        raise SyncError(f"Не удалось открыть настройки {SETTINGS_PATH}: {exc}") from exc
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_size > 1024 * 1024:
            raise SyncError("Настройки должны быть обычным JSON-файлом размером до 1 МБ.")
        with os.fdopen(descriptor, encoding="utf-8") as handle:
            descriptor = -1
            raw = json.load(handle)
        return _settings_decode(raw)
    except (OSError, UnicodeError, ValueError) as exc:
        raise SyncError(f"Не удалось прочитать JSON настроек {SETTINGS_PATH}: {exc}") from exc
    finally:
        if descriptor >= 0:
            os.close(descriptor)


def save_settings(settings: Settings) -> None:
    """Call only for an explicit menu choice. Atomic replace, 0600, no Git calls."""
    normalized = _settings_decode(_settings_data(settings))
    payload = json.dumps(_settings_data(normalized), ensure_ascii=False, indent=2) + "\n"
    temporary = None
    descriptor = None
    try:
        if SETTINGS_PATH.is_symlink():
            raise SyncError("Файл настроек является ссылкой; запись отменена.")
        SETTINGS_PATH.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(prefix=".github-sync-", suffix=".tmp", dir=SETTINGS_PATH.parent)
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            descriptor = None
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, SETTINGS_PATH)
        temporary = None
        directory = os.open(SETTINGS_PATH.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    except OSError as exc:
        raise SyncError(f"Не удалось сохранить настройки {SETTINGS_PATH}: {exc}") from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)
        if temporary is not None:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass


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
    excluded_paths = {item for item in settings.excluded if item.startswith("/")}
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
                 cleanup_paths: list[Path] | None = None, settings: Settings | None = None) -> Repo:
    row = Repo(str(path))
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
            row.blockers.append("Это частичная копия (partial clone). Git скачивает содержимое некоторых файлов по запросу.")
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
        meta = resolve_repository(row, catalog)
        if settings and row.identity in settings.excluded:
            return row
        if meta.get("archived") or meta.get("disabled"):
            row.blockers.append("Репозиторий архивирован на GitHub." if meta.get("archived") else "GitHub отключил репозиторий.")
        if partial or SHALLOW in row.blockers or row.identity != row.remote_identity:
            remote_heads = api_heads(row.identity)
            row.comparison = "api"
            compare_tags(row, None)
        else:
            prefix = f"{FETCH_PREFIX}/r{index}"
            if cleanup_paths is not None:
                cleanup_paths.append(path)
            git(path, "-c", "http.followRedirects=false", "fetch", "--atomic", "--no-tags", "--no-recurse-submodules", "--no-write-fetch-head",
                "--refmap=", "--no-prune", "--no-prune-tags", "--no-auto-maintenance", row.remote,
                f"+refs/heads/*:{prefix}/heads/*", f"+refs/tags/*:{prefix}/tags/*")
            row.fetched = True
            row.fetch_prefix = prefix
            remote_heads = refs(path, prefix + "/heads")
            row.comparison = "git"
            compare_tags(row, refs(path, prefix + "/tags"))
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
    "conflict": ("!", "error"), "unrelated": ("!", "error"),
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


def sync_reasons(row: Repo, copies: int) -> list[str]:
    reasons = list(row.blockers)
    if row.readonly:
        reasons.append("Выбран режим только проверки.")
    if row.unlinked:
        reasons.append("У проекта нет адреса удалённого репозитория.")
    if row.dirty:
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
    for line in row.dirty or []:
        conflict = line[:2] in CONFLICT_CODES
        say(("    ! " if conflict else "      ") + file_status(line), "error" if conflict else "local")
    for tag in row.tags:
        say("  • Отличается тег — " + tag, "warning")


def github_only(rows: list[Repo], catalog: dict[str, dict], archived_names: set[str],
                notices: list[str]) -> dict[str, dict[str, str] | None]:
    """Для проектов без активной копии читаем ветки через API без clone."""
    seen = {row.identity for row in rows if row.identity}
    heads = {}
    for identity in sorted(set(catalog) - seen):
        if not scoped_id(identity) or identity.split("/")[1].casefold() in archived_names:
            continue
        try:
            heads[identity] = api_heads(identity)
        except (SyncError, KeyError, TypeError) as exc:
            notices.append(f"{identity} — не удалось получить ветки GitHub: {exc}")
            heads[identity] = None
    return heads


def show_report(rows: list[Repo], catalog: dict[str, dict] | None, plain: list[str],
                notices: list[str], missing: dict[str, dict[str, str] | None],
                suppressed: set[str] | None = None) -> None:
    copies = Counter(row.identity for row in rows if row.identity)
    ordered = sorted(rows, key=lambda row: ((row.identity or Path(row.path).name).casefold(), row.path))
    active = [(row, b) for row in ordered for b in row.branches if b.local and b.name == row.current]
    section("ИТОГ ПО ТЕКУЩИМ ВЕТКАМ")
    say("  Незакоммиченные правки файлов показаны отдельно от совпадения коммитов.", "muted")
    if catalog is None:
        say(f"  Локальных копий вне archive — {len(rows)}")
        say("  ! Данных GitHub нет. Отставание и конфликты с сервером не проверены.", "error")
    else:
        matched = set(catalog) & set(copies)
        hidden = (suppressed or set()) & set(catalog) - matched
        skipped = len(set(catalog) - matched - set(missing) - hidden)
        say(f"  Локально {len(rows)}   |   На GitHub {len(catalog)}   |   С обеих сторон {len(matched)}")
        if skipped:
            say(f"  Пропущено по совпадению имени с папкой в archive — {skipped}", "muted")
        if hidden:
            say(f"  Пропущено по настройкам и внешним путям — {len(hidden)}", "muted")
        compared = [b for _, b in active if b.remote and b.state != "stale"]
        equal = sum(b.state == "equal" for b in compared)
        if compared:
            say(f"  Сравнено с GitHub — {len(compared)}. Совпадений по последнему коммиту — {equal}.",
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
    conflicts = [Path(r.path).name for r in ordered if any(b.state == "conflict" for b in r.branches)
                 or any(line[:2] in CONFLICT_CODES for line in (r.dirty or []))]
    if conflicts:
        show_names("! Конфликты", conflicts, "error")
    errors = [Path(row.path).name for row in ordered if row.errors]
    if errors:
        show_names("! Неполная проверка", errors, "error")
    for message in notices:
        say("  ! Проверка неполная — " + message, "error")
    if missing:
        show_names("На GitHub без привязанной копии", [name.split("/")[1] for name in missing])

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
            reasons = sync_reasons(row, copies[row.identity])
            if reasons:
                wrapped("• Изменение веток через sync недоступно. " + " ".join(reasons), "warning")
    if catalog is not None:
        section(f"НА GITHUB БЕЗ ПРИВЯЗАННОЙ КОПИИ — {len(missing)}")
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
    say("  Общее обновление не затрагивает правки вне коммитов, теги, stash, LFS и подмодули.", "muted")


def prompt(message: str) -> str:
    return input(clean_text(message) + " › ").strip()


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


def menu(title: str, choices: list[tuple[str, str]], back: str = "Назад") -> str:
    """Номера относятся к видимым пунктам. Пустой ввод никогда не выбирает действие."""
    if not choices:
        say("  Сейчас здесь нет доступных действий.", "muted")
        return ""
    offset, query, size = 0, "", 9
    while True:
        items = [(key, label) for key, label in choices if query in label.casefold()]
        page = items[offset:offset + size]
        section(title)
        for i, (_, label) in enumerate(page, 1):
            say(f"  {i}.  {label}")
        if len(choices) > size:
            say(f"  {offset + 1 if items else 0}–{offset + len(page)} из {len(items)}    "
                "> далее   < назад   /текст поиск   / сброс", "muted")
        say(f"  0.  {back}  (Enter)", "muted")
        answer = prompt("Выбор")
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


def assert_ready(row: Repo, branch: Branch | None = None) -> None:
    path = Path(row.path)
    if row.readonly or row.errors or row.blockers or row.dirty:
        raise SyncError("Проект не допущен к изменениям. Повторите проверку.")
    if in_archive(path.resolve()) or archived_git_dir(path):
        raise SyncError("Путь ведёт в архив. Действие отменено.")
    check_destination(path, row.remote, row.identity)
    if partial_clone(path) or status_files(path) or blockers(path):
        raise SyncError("Рабочая папка изменилась или заблокирована; повторите check")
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
    result = git(path, "-c", "http.followRedirects=false", "ls-remote", "--heads", row.remote, ref)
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


def apply_local(row: Repo, branch: Branch, target: str) -> None:
    path = Path(row.path)
    assert_ready(row, branch)
    if branch.local:
        git(path, "merge-base", "--is-ancestor", branch.local, target)
        backup_branch(row, branch)
    current = current_branch(path)
    if current != row.current:
        raise SyncError("Текущая ветка изменилась перед обновлением.")
    if current == branch.name:
        git(path, "-c", "merge.autostash=false", "merge", "--ff-only", "--no-overwrite-ignore", "--no-edit", target)
    else:
        git(path, "update-ref", f"refs/heads/{branch.name}", target, branch.local)
    if git(path, "rev-parse", "--verify", f"refs/heads/{branch.name}") != target:
        raise SyncError("После обновления коммит отличается от ожидаемого. Проверьте ветку.")
    branch.local = target
    say(f"  ✓ Локальная ветка {branch.name} обновлена до {target[:12]}", "ok")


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


def push_branch(row: Repo, branch: Branch, target: str, meta: dict) -> bool:
    path = Path(row.path)
    check_destination(path, row.remote, row.identity, push=True)
    if remote_sha(row, branch.remote_name) != branch.remote:
        raise SyncError("Ветка GitHub изменилась после check; повторите проверку")
    visibility = "PUBLIC" if not meta.get("private", True) else "PRIVATE"
    say(f"\n↑ К отправке на GitHub — {row.identity}:{branch.remote_name} [{visibility}], SHA {target}", "local")
    preview(path, branch.remote, target)
    if not confirm("Отправить эти коммиты на GitHub? Это может запустить CI/CD."):
        return False
    verify_repository(row.identity, meta)
    assert_ready(row, branch)
    check_destination(path, row.remote, row.identity, push=True)
    if remote_sha(row, branch.remote_name) != branch.remote:
        raise SyncError("Ветка GitHub изменилась во время подтверждения; push отменен")
    # Явный SHA, refspec и remote; настройки push.default/push refspec не влияют.
    git(path, "-c", "http.followRedirects=false", "-c", "push.followTags=false", "push", "--no-follow-tags", "--recurse-submodules=no", row.remote, f"{target}:refs/heads/{branch.remote_name}")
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
                          [("continue", "Продолжить с сохранёнными правками"), ("new", "Начать в новой копии")])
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
    prefix = f"refs/github-sync-backups/{RUN_ID}/deletions/{uuid.uuid4().hex}"
    git(path, "update-ref", prefix + "/branch", expected, "")
    git(path, "update-ref", prefix + "/default", default_sha, "")
    say(f"Резервные refs: {prefix}/branch и {prefix}/default", "muted")
    if remote:
        # This lease is used ONLY for a deletion, never for a replacing push.
        check_destination(path, row.remote, row.identity, push=True)
        git(path, "-c", "http.followRedirects=false", "-c", "push.followTags=false", "push",
            "--no-follow-tags", "--recurse-submodules=no",
            f"--force-with-lease=refs/heads/{name}:{expected}", row.remote, f":refs/heads/{name}")
        if remote_sha(row, name):
            raise SyncError("Удаление отправлено, но ветка снова существует; обновите проверку")
    else:
        # CAS protects against a concurrent local ref update; no checkout is done.
        git(path, "update-ref", "-d", f"refs/heads/{name}", expected)
    say(f"Ветка {row.identity}:{name} удалена {side.lower()}. Резерв сохранен.", "ok")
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
        action = menu(name, choices, back="К списку конфликтов")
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
        raise SyncError("GitHub изменился во время слияния; кандидат сохранен, повторите check")
    apply_local(row, branch, target)
    branch.state = "ahead"
    say("  Слияние применено локально. Отправку на GitHub можно выбрать отдельно.", "ok")
    return True


def github_url(identity: str) -> str:
    if not scoped_id(identity):
        raise SyncError(f"Разрешены только репозитории {OWNER}")
    protocol = command(["gh", "config", "get", "git_protocol", "--host", "github.com"], ok=(0, 1)).stdout.strip()
    return f"git@github.com:{identity}.git" if protocol == "ssh" else f"https://github.com/{identity}.git"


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
    meta = api(f"repos/{identity}")
    if not isinstance(meta, dict) or str(meta.get("full_name", "")).lower() != identity:
        raise SyncError("GitHub не подтвердил выбранный репозиторий; origin не добавлен")
    proposed_origin(path, identity, url)
    git(path, "remote", "add", "origin", url)
    try:
        check_destination(path, "origin", identity)
        check_destination(path, "origin", identity, push=True)
    except SyncError as exc:
        raise SyncError(f"origin добавлен, но его адрес не подтвержден: {exc}. Проверьте git remote -v перед дальнейшими действиями") from exc
    say(f"Добавлен origin для {path} → {identity}. Коммиты не отправлялись.", "ok")
    return True


def create_private(path: Path, name: str) -> bool:
    path = local_project_without_remote(path)
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", name) or name.casefold() in {".", "..", ".git"}:
        raise SyncError("Имя GitHub-проекта: 1–100 букв, цифр, точек, дефисов или подчёркиваний")
    identity = f"{OWNER}/{name}".lower()
    url = proposed_origin(path, identity)
    if not confirm(f"Создать пустой ПРИВАТНЫЙ репозиторий {identity} и добавить origin {url} в {path}? Файлы и коммиты останутся локально."):
        return False
    path = local_project_without_remote(path)
    proposed_origin(path, identity, url)
    account = api("user")
    if not isinstance(account, dict) or str(account.get("login", "")).lower() != OWNER:
        raise SyncError(f"Перед созданием требуется активный аккаунт GitHub {OWNER}; репозиторий не создан")
    # POST атомарно отклонит занятое имя; auto_init=false сохраняет пустую историю.
    try:
        response = command(["gh", "api", "--hostname", "github.com", "--method", "POST", "user/repos",
                            "-f", f"name={name}", "-F", "private=true", "-F", "auto_init=false"])
    except SyncError as exc:
        raise SyncError(f"Создание {identity} не подтверждено: {exc}. Проверьте наличие проекта на GitHub перед повтором; существующий проект можно привязать отдельно") from exc
    try:
        meta = json.loads(response.stdout)
    except (ValueError, TypeError) as exc:
        raise SyncError(f"Ответ GitHub не разобран; {identity} мог быть создан. Проверьте GitHub и при необходимости используйте привязку существующего проекта") from exc
    if not isinstance(meta, dict) or str(meta.get("full_name", "")).lower() != identity or meta.get("private") is not True:
        raise SyncError(f"GitHub не подтвердил PRIVATE {identity}; origin не добавлен. Проверьте владельца и видимость созданного проекта на GitHub")
    try:
        path = local_project_without_remote(path)
        proposed_origin(path, identity, url)
        git(path, "remote", "add", "origin", url)
        check_destination(path, "origin", identity)
        check_destination(path, "origin", identity, push=True)
    except SyncError as exc:
        raise SyncError(f"PRIVATE {identity} уже создан, но привязка origin не завершена: {exc}. Проверьте git remote -v и выберите привязку существующего проекта; повторно создавать его не нужно") from exc
    say(f"Создан приватный {identity}. В {path} добавлен origin. Отправка коммитов — отдельное действие.", "ok")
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
        # Проверяем только структуру: в archive и вложенные проекты не заходим.
        pending = [folder]
        while pending:
            current = pending.pop()
            if os.path.lexists(current / ".git") or ((current / "HEAD").is_file() and (current / "objects").is_dir() and (current / "config").is_file()):
                raise SyncError("Папка содержит вложенный Git-проект; выберите отдельный проект")
            try:
                with os.scandir(current) as entries:
                    for entry in entries:
                        if entry.name.casefold() == ARCHIVE:
                            raise SyncError("Папка содержит archive; её нельзя превращать в общий Git-проект")
                        if entry.is_dir(follow_symlinks=False):
                            pending.append(Path(entry.path))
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
    if in_archive(destination):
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
    verify_repository(identity, meta, allow_archived=True)
    # insteadOf из global config может перенаправить даже известный URL.
    resolved = command(["git", "ls-remote", "--get-url", url]).stdout.strip()
    if github_id(resolved) != identity:
        raise SyncError("Git URL rewrite перенаправляет clone; действие запрещено")
    if os.path.lexists(destination):
        say(f"  • Пропуск clone {identity} — путь уже занят — {destination}", "warning")
        return False
    command(["git", "-c", "http.followRedirects=false", "clone", "--no-recurse-submodules", "--", url, str(destination)])
    say(f"  ✓ Клонирован {identity} в {destination}", "ok")
    return True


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


def branch_label(row: Repo, b: Branch) -> str:
    target = f" → {b.remote_name}" if b.remote_name and b.remote_name != b.name else ""
    star = "* " if b.local and b.name == row.current else ""
    return f"{star}{b.name}{target}   {BRANCH_STYLES.get(b.state, ('•', 'warning'))[0]} {branch_summary(b)}"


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

    def inspect(self, path: Path) -> Repo:
        row = inspect_repo(path, self.catalog, len(self.cleanup), self.cleanup, self.settings)
        row.readonly = row.identity in self.settings.readonly
        row.ignored = list(self.settings.ignored.get(row.identity, []))
        if row.identity in self.settings.excluded:
            self.suppressed.add(row.identity)
        return row

    def scan(self) -> None:
        archived: set[str] = set()
        paths, self.notices, plain = discover(self.root, self.depth, archived)
        paths, self.plain, self.suppressed = apply_settings(self.settings, paths, plain, self.notices)
        try:
            self.catalog = inventory()
        except SyncError as exc:
            self.catalog = None
            reason = str(exc)
            if "gh auth login" in reason or "GH_TOKEN" in reason:
                reason = f"Войдите в GitHub CLI как {OWNER} командой gh auth login --hostname github.com"
            elif not shutil.which("gh"):
                reason = "Не найден GitHub CLI (gh)."
            self.notices.append(f"Сравнение с GitHub не выполнено. {reason}")
        self.rows = []
        interactive = sys.stdout.isatty() and os.environ.get("TERM") != "dumb"
        width = max(1, min(shutil.get_terminal_size().columns - 1, 80))
        try:
            for i, path in enumerate(paths, 1):
                if interactive:
                    name = " ".join(clean_text(path.name).split())
                    progress = f"  Проверка {i}/{len(paths)}   {name}"
                    print("\r" + progress[:width].ljust(width), end="", flush=True)
                row = self.inspect(path)
                if row.identity not in self.settings.excluded:
                    self.rows.append(row)
        finally:
            if interactive and paths:
                print("\r" + " " * width + "\r", end="", flush=True)
        visible = {k: v for k, v in (self.catalog or {}).items() if k not in self.suppressed}
        self.missing = github_only(self.rows, visible, archived, self.notices)

    def refresh_working_files(self) -> None:
        """Обновляем локальные файлы; сетевой снимок коммитов не пересчитывается."""
        file_errors = ("Не удалось проверить рабочие файлы.", "Не удалось обновить рабочие файлы.")
        head_error = "Не удалось обновить состояние локальной ветки."
        stale = ("Локальная ветка или её коммиты изменились после проверки. "
                 "Выберите пункт 8 для полной повторной проверки.")
        for row in self.rows:
            if not (row.identity or row.unlinked):
                continue
            path = Path(row.path)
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

    def show(self) -> None:
        self.refresh_working_files()
        show_report(self.rows, self.catalog, self.plain, self.notices, self.missing, self.suppressed)

    def reasons(self, row: Repo) -> list[str]:
        reasons = sync_reasons(row, sum(r.identity == row.identity for r in self.rows))
        if row.identity not in (self.catalog or {}) or not row.fetched or row.dirty is None:
            reasons.append("Нет полной проверки Git для этой копии.")
        return reasons

    def change(self, action: str, key: str, operation, row: Repo | None = None) -> None:
        """Перепроверяем затронутую копию даже после частично выполненной операции."""
        record = {"action": action, "repo": key, "result": "interrupted"}
        if row:
            record["path"] = row.path
        self.results.append(record)
        try:
            if (self.catalog is None or key in self.settings.readonly or key in self.settings.excluded
                    or (row and self.reasons(row))):
                raise SyncError("Действие недоступно. Повторите проверку.")
            record["result"] = "done" if operation() else "skipped"
            if record["result"] == "skipped" and row is None:
                return
        except (SyncError, OSError) as exc:
            record.update(result="error", error=clean_text(str(exc)))
            say(f"  ! {key} — {exc}", "error")
        if row:
            updated = self.inspect(Path(row.path))
            self.rows[self.rows.index(row)] = updated
            for error in updated.errors:
                say(f"  ! Повторная проверка {key} — {error}", "error")
        else:
            self.scan()

    def save(self, settings: Settings) -> None:
        if load_settings() != self.settings:
            raise SyncError("Настройки изменены в другом окне. Перезапустите скрипт.")
        save_settings(settings)
        self.settings = _settings_decode(_settings_data(settings))
        say(f"  ✓ Настройки сохранены в {SETTINGS_PATH}", "ok")
        self.scan()

    def eligible(self) -> list[tuple[Repo, Branch]]:
        return [(r, b) for r in self.rows if (b := active_branch(r)) and b.state == "behind"
                and b.remote and not self.reasons(r)]

    def batch(self) -> None:
        items = self.eligible()
        if not items:
            say("  Нет чистых текущих веток, которые можно просто обновить с GitHub.", "ok")
            return
        section("ПЛАН ОБНОВЛЕНИЯ ТЕКУЩИХ ВЕТОК")
        for i, (row, branch) in enumerate(items, 1):
            say(f"  {i}. {row.identity} / {branch_label(row, branch)}", "incoming")
            say(f"     {row.path}    {branch.local[:10]} → {branch.remote[:10]}", "muted")
        say("  Только получение коммитов. Без публикации, слияний разошедшихся веток и удаления веток.")
        while True:
            action = menu("Обновление", [("all", "Выбрать все из плана"), ("some", "Указать номера или диапазоны проектов"),
                                          ("view", "Посмотреть изменения одного проекта")])
            if not action:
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
        show_names("  Обновить локально", [f"{r.identity}/{b.name}" for r, b in items], "incoming")
        if not confirm(f"Применить fast-forward к выбранным веткам ({len(items)})?"):
            return
        for row, b in items:
            def fast_forward() -> bool:
                assert_ready(row, b)
                if b.name != row.current or remote_sha(row, b.remote_name) != b.remote:
                    raise SyncError("Ветка изменилась после составления плана. Обновление пропущено.")
                apply_local(row, b, b.remote)
                return True

            say(f"  {row.identity} / {b.name}", "title")
            self.change("fast-forward " + b.name, row.identity, fast_forward, row)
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
            if not in_archive(destination) and not os.path.lexists(destination):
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
                                         ("some", "Указать номера или диапазоны проектов")])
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

    def preferences(self) -> None:
        settings = deepcopy(self.settings)
        entries = [(("external", k, ""), f"Внешняя копия   {k} → {p}") for k, p in settings.external.items()]
        entries += [(("readonly", k, ""), f"Только проверка   {k}") for k in sorted(settings.readonly)]
        entries += [(("excluded", k, ""), f"Исключён из проверки   {k}") for k in sorted(settings.excluded)]
        entries += [(("ignored", k, b), f"Скрыта ветка GitHub   {k} / {b}") for k in settings.ignored for b in settings.ignored[k]]
        say(f"  {SETTINGS_PATH}", "muted")
        item = pick("Какую настройку отменить?", entries)
        if not item:
            return
        group, key, branch = item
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

    def missing_menu(self) -> None:
        choices = [(("github", k), f"На GitHub   {k}") for k in self.missing]
        choices += [(("local", r.path), f"Без remote   {r.path}") for r in self.rows if r.unlinked]
        choices += [(("plain", p), f"Без Git   {p}") for p in self.plain if not Path(p).name.startswith(".")]
        if self.clone_candidates():
            choices.append((("clone-many", ""), "Скачать несколько репозиториев GitHub"))
        item = pick("Проекты без пары", choices)
        if not item:
            return
        kind, key = item
        if kind == "clone-many":
            self.clone_many()
            return
        attachable = sorted(set(self.missing) - self.settings.readonly)
        if kind == "github":
            heads = self.missing[key]
            meta = self.catalog[key]
            choices = [("external", "Указать существующую копию в другой папке (только проверка)")]
            if key in self.settings.readonly:
                say("  Только проверка. Ограничение можно снять в пункте 7.", "muted")
            elif heads is not None and not meta.get("disabled"):
                choices.append(("clone", f"Скачать в {self.root / meta.get('name', key.split('/')[1])}"))
            if heads:
                choices.append(("heads", f"Показать ветки GitHub ({len(heads)})"))
        elif kind == "local":
            choices = [("private", "Создать пустой приватный репозиторий и добавить origin")]
            if attachable:
                choices.append(("attach", f"Добавить origin существующего репозитория {OWNER}"))
        else:
            choices = [("init", "Начать локальный Git-проект в этой папке")]
        choices.append(("exclude", "Исключить из проверок до отмены в настройках"))
        action = menu(key, choices, "Пропустить сейчас")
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
        elif action == "private":
            name = prompt(f"Имя нового репозитория {OWNER}/… , Enter — назад")
            if name and name != "0":
                identity = f"{OWNER}/{name}".lower()
                if identity in self.catalog or identity in self.settings.excluded:
                    raise SyncError("Такой проект уже есть на GitHub или исключён из проверки.")
                self.change(action, identity, lambda: create_private(Path(key), name))

    def projects(self, branches: bool) -> None:
        def label(row: Repo) -> str:
            b = active_branch(row)
            summary = branch_label(row, b) if b else "нет текущей ветки с коммитами"
            if row.dirty:
                summary += f"   • изменённых файлов {len(row.dirty)}"
            if self.reasons(row):
                summary += "   [только просмотр]"
            name = row.identity or Path(row.path).name
            if sum(r.identity == row.identity for r in self.rows) > 1:
                name += f" ({row.path})"
            return f"{name}   {summary}"

        options = [(r, label(r)) for r in self.rows if r.identity or r.unlinked]
        row = pick("Ветки по проектам" if branches else "Выберите проект",
                   sorted(options, key=lambda pair: pair[1].casefold()))
        if not row:
            return
        if branches:
            self.branches(row)
            return
        while True:
            say(f"\n  {row.path}", "muted")
            for error in row.errors:
                say("  ! " + error, "error")
            reasons = self.reasons(row)
            if reasons:
                wrapped("  Изменения отключены. " + " ".join(reasons), "warning")
            b = active_branch(row)
            choices = []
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
                choices += [("github", "Открыть на GitHub"), ("mode", mode)]
            if row.unlinked:
                say("  Добавить связь с GitHub можно в главном меню, пункт 4.", "muted")
            choices.append(("exclude", "Исключить из проверок"))
            action = menu(row.identity or Path(row.path).name, choices)
            if action == "detail":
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
                if action == "branches":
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
        available = [b for b in row.branches if not (b.state == "remote-only" and b.name in row.ignored)]
        available.sort(key=lambda b: (not (b.local and b.name == row.current), b.name))
        b = pick(row.identity or row.path, [(b, branch_label(row, b)) for b in available])
        if b:
            self.branch_menu(row, b)

    def branch_menu(self, row: Repo, b: Branch) -> None:
        meta = self.catalog.get(row.identity, {})
        default = meta.get("default_branch")
        reasons = self.reasons(row)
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
        while True:
            action = menu(branch_label(row, b), choices, "Оставить как есть")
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
            choices.append(("work", "Правки отслеживаемых файлов относительно HEAD"))
        while True:
            action = menu("Просмотр без изменений", choices)
            if not action:
                return
            if action == "log":
                for label, sha in [(b.name + " (локально)", b.local), (b.remote_name + " (GitHub)", b.remote if row.fetched else "")]:
                    if sha:
                        say(label, "title")
                        say(git(path, "log", "--no-show-signature", "--oneline", "-12", sha, "--"))
                    if b.local == b.remote:
                        break
            else:
                args = ["HEAD"] if action == "work" else [left, right]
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
        for name in sorted(set(local) | set(remote)):
            label = "совпадает" if local.get(name) == remote.get(name) else (
                "только GitHub" if name not in local else "только локально" if name not in remote else "разные версии")
            options.append((name, f"{name} — {label}"))
        name = pick("Теги", options)
        if not name:
            return
        for side, sha in (("Локально", local.get(name)), ("GitHub", remote.get(name))):
            if sha:
                say(f"  {side} — {sha}")
                say(git(path, "show", "--no-show-signature", "--no-ext-diff", "--no-textconv", "-s", "--oneline", sha, "--")[:1500])
        if name in local or self.reasons(row):
            return

        def add_tag() -> bool:
            if not confirm(f"Добавить локальный тег {name} из {row.identity} без перезаписи?"):
                return False
            assert_ready(row)
            ref = "refs/tags/" + name
            actual = git(path, "-c", "http.followRedirects=false", "ls-remote", "--refs", "--tags", row.remote, ref)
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
            if any(line[:2] in CONFLICT_CODES for line in (row.dirty or [])):
                items.append(((row, None), f"{label} — нерешённые конфликты в рабочей папке"))
            for b in row.branches:
                if b.state in {"conflict", "diverged-clean", "diverged-unchecked", "unrelated"}:
                    items.append(((row, b), f"{label} / {branch_label(row, b)}"))
        return items

    def run(self) -> None:
        while self.catalog is not None:
            self.refresh_working_files()
            conflicts = self.conflicts()
            orphan_count = len(self.missing) + sum(r.unlinked for r in self.rows)
            orphan_count += sum(not Path(p).name.startswith(".") for p in self.plain)
            linked = [r for r in self.rows if r.identity]
            ahead = sum(b.state == "ahead" for r in linked if (b := active_branch(r)))
            say(f"\n  С привязкой — {len(linked)}   •   Локально впереди — {ahead}   •   "
                f"С правками вне коммитов — {sum(bool(r.dirty) for r in self.rows)}", "title")
            if self.notices or any(r.errors for r in self.rows):
                say("  ! Проверка неполная. Подробности в пункте 5.", "error")
            choice = menu(f"СИНХРОНИЗАЦИЯ   /   {OWNER}", [
                ("batch", f"Безопасное обновление с GitHub — посмотреть план ({len(self.eligible())})"),
                ("projects", "Выбрать проект вручную"),
                ("branches", "Управлять ветками"),
                ("missing", f"Проекты без пары и папки без Git ({orphan_count})"),
                ("report", "Подробный отчёт"),
                ("conflicts", f"Расхождения и конфликты ({len(conflicts)})"),
                ("settings", "Настройки и исключения"),
                ("refresh", "Повторить проверку"),
                ("clone", "Скачать несколько проектов с GitHub"),
            ], "Выйти")
            if not choice:
                return
            try:
                if choice == "batch":
                    self.batch()
                elif choice in {"projects", "branches"}:
                    self.projects(choice == "branches")
                elif choice == "missing":
                    self.missing_menu()
                elif choice == "report":
                    self.show()
                elif choice == "conflicts":
                    item = pick("Расхождения и конфликты", conflicts)
                    if item:
                        row, b = item
                        if b:
                            self.branch_menu(row, b)
                        else:
                            say(f"Сначала завершите текущую операцию Git в {row.path}.", "warning")
                            for entry in row.dirty:
                                if entry[:2] in CONFLICT_CODES:
                                    say(file_status(entry), "error")
                elif choice == "settings":
                    self.preferences()
                elif choice == "refresh":
                    self.scan()
                elif choice == "clone":
                    self.clone_many()
            except (SyncError, OSError) as exc:
                say(f"  ! {exc}", "error")
                self.results.append({"action": choice, "result": "error", "error": clean_text(str(exc))})


def main() -> int:
    global TIMEOUT, NO_COLOR
    parser = argparse.ArgumentParser(description="Проверка и интерактивная синхронизация проектов выбранного владельца GitHub", formatter_class=argparse.RawDescriptionHelpFormatter, epilog="Инструкция и правила сохранности данных — в начале этого .py. Два режима: check и sync.")
    parser.add_argument("command", choices=("check", "sync"))
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--owner", help="владелец GitHub; по умолчанию определяется по Git remote найденных проектов")
    parser.add_argument("--depth", type=int, help="ограничить глубину поиска, по умолчанию без лимита")
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--json", type=Path, dest="json_path")
    parser.add_argument("--no-color", action="store_true", help="отключить цвет и выделение текста")
    args = parser.parse_args()
    NO_COLOR = args.no_color
    if (args.depth is not None and args.depth < 1) or args.timeout < 1:
        parser.error("--depth и --timeout должны быть положительными")
    TIMEOUT = args.timeout
    for location in (args.root, args.json_path):
        if location is not None:
            requested = location.expanduser().absolute()
            if in_archive(requested) or in_archive(requested.resolve()):
                parser.error("--root и --json не могут указывать в archive")
    root = args.root.expanduser().resolve()
    if not root.is_dir():
        parser.error("--root должен быть существующей папкой")
    if args.command == "sync" and not sys.stdin.isatty():
        parser.error("sync требует интерактивный терминал для выбора и подтверждения действий")
    if not shutil.which("git"):
        parser.error("Нужен Git 2.38+")
    version = re.search(r"(\d+)\.(\d+)", command(["git", "--version"]).stdout)
    if not version or tuple(map(int, version.groups())) < (2, 38):
        parser.error("Требуется Git 2.38+ для безопасной проверки слияний")
    try:
        configure_owner(args.owner if args.owner is not None else detect_owner(root, args.depth))
    except SyncError as exc:
        parser.error(str(exc))
    cleanup_paths: list[Path] = []
    results = []
    report = {"owner": OWNER, "root": str(root), "run": RUN_ID, "command": args.command,
              "snapshot": "before_sync" if args.command == "sync" else "check", "results": results}
    exit_code = 0
    try:
        started = datetime.now().astimezone().isoformat(timespec="seconds")
        report["started_at"] = started
        say(f"GitHub / {OWNER}    {started}", "title")
        say(f"Папка — {root}. Проекты в archive исключены.", "muted")
        say("Владелец задан через --owner." if args.owner is not None
            else "Владелец определён по Git remote. Для явного выбора: --owner ИМЯ.", "muted")
        session = Session(root, args.depth, load_settings(), cleanup_paths, results)
        session.scan()
        report.update({"repos": [asdict(row) for row in session.rows],
                       "github_available": session.catalog is not None,
                       "github_only": list(session.missing), "github_only_branches": session.missing,
                       "folders_without_git": session.plain, "incomplete": session.notices})
        exit_code = int(bool(session.notices or any(row.errors for row in session.rows)))
        if args.command == "check" or session.catalog is None:
            session.show()
        if args.command == "sync":
            if session.catalog is not None:
                session.run()
                done = sum(result["result"] == "done" for result in results)
                errors = sum(result["result"] == "error" for result in results)
                say(f"\n  Завершённых операций — {done}. Ошибок действий — {errors}.", "warning" if errors else "muted")
                exit_code = int(bool(errors or session.notices or any(row.errors for row in session.rows)))
            if session.catalog is None:
                for notice in session.notices:
                    say("  ! " + notice, "error")
                say(f"! Синхронизация отключена. Проверьте доступ к GitHub и вход в gh под именем {OWNER}.", "error")
                exit_code = 1
    except EOFError:
        say("\nВвод завершён. Уже выполненные действия сохраняются. Состояние можно проверить через check.")
    except (SyncError, OSError) as exc:
        report["error"] = clean_text(str(exc))
        say(f"! Ошибка — {exc}\nОтсутствие репозиториев по неполным данным не устанавливается.", "error")
        exit_code = 1
    except KeyboardInterrupt:
        say("\nОстановлено пользователем. Выполненные действия сохраняются; проверьте состояние через check.")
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

