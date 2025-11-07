#!/usr/bin/env python3
import os
import sys
import datetime
import stat
import shutil
import zipfile
import tarfile
import re


try:
    import tests
except ImportError:
    tests = None
    print("Модуль tests.py не найден")

LOG_FILE = "shell.log"
HISTORY_FILE = ".history"
TRASH_DIR = ".trash"
MAX_HISTORY = 100

current_dir = os.getcwd() # текущая директория


def init_dirs():
    # директории
    os.makedirs(TRASH_DIR, exist_ok=True)
    if os.path.dirname(HISTORY_FILE):
        os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)


def timestamp():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") # обращение к классу // создание объекта // форматирование


def log(msg, level="CMD"):
    # Универсальная функция логирования
    try:
        with open(LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp()}] {level}: {msg}\n")
    except Exception:
        pass


def setup_logging():
    # Инициализация лога
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(f"\n=== Сессия начата: {timestamp()} ===\n")


def format_perms(mode):
    # Форматирование прав доступа
    perms = ['d' if stat.S_ISDIR(mode) else '-']
    for mask in (stat.S_IRUSR, stat.S_IWUSR, stat.S_IXUSR,
                 stat.S_IRGRP, stat.S_IWGRP, stat.S_IXGRP,
                 stat.S_IROTH, stat.S_IWOTH, stat.S_IXOTH):
        perms.append('r' if mode & mask else '-')
    return ''.join(perms)


def format_size(size):
    # нормальный размер файла
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} TB"


def resolve_path(path):
    # Абсолют путь из относит
    if not path:
        return current_dir
    return path if os.path.isabs(path) else os.path.join(current_dir, path)


def ls(path=None, detailed=False): # Содержимое директории
    target = resolve_path(path or '.')

    if not os.path.exists(target):
        print(f"Ошибка: путь не существует: {target}")
        return

    if os.path.isfile(target):
        if detailed:
            st = os.stat(target)
            print(f"{format_perms(st.st_mode)} {format_size(st.st_size):8} "
                  f"{datetime.datetime.fromtimestamp(st.st_mtime):%Y-%m-%d %H:%M} {os.path.basename(target)}")
        else:
            print(os.path.basename(target))
        return

    items = os.listdir(target)

    if detailed: # полный вывод
        print(f"Содержимое: {target}")
        print("-" * 60)
        print(f"{'Права':10} {'Размер':8} {'Изменен':16} {'Имя'}")
        print("-" * 60)

        for item in sorted(items):
            item_path = os.path.join(target, item)
            try:
                st = os.stat(item_path)
                size = "<DIR>" if os.path.isdir(item_path) else format_size(st.st_size)
                date = datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M")
                print(f"{format_perms(st.st_mode)} {size:8} {date:16} {item}")
            except OSError:
                print(f"{'??????????'} {'??????':8} {'??????':16} {item} [ошибка]")
    else: # простой вывод
        for item in sorted(items):
            print(item)


def cat(file_path):
    # Вывод содержимого файла / файлов
    path = resolve_path(file_path.strip('"\''))

    if not os.path.exists(path):
        print(f"Ошибка: файл не существует: {path}")
        return

    if os.path.isdir(path):
        print(f"Ошибка: {path} является директорией")
        return

    try:
        with open(path, 'r', encoding='utf-8') as f:
            print(f.read())
    except UnicodeDecodeError:
        with open(path, 'rb') as f:
            data = f.read(100)
            print(f"Бинарный файл, размер: {len(data)} байт")
            print("Начало файла в hex:", data.hex()[:50] + "...")


def cd(path):
    # Смена директории
    global current_dir

    # Обрабатываем путь: убираем кавычки и проверяем на специальные случаи
    cl_path = path.strip('"\'') if path else ""

    if not cl_path or cl_path == "~":
        target = os.path.expanduser("~")
    else:
        target = resolve_path(cl_path)

    if not os.path.exists(target):
        print(f"Ошибка: путь не существует: {target}")
        return current_dir

    if not os.path.isdir(target):
        print(f"Ошибка: {target} не директория")
        return current_dir

    try:
        os.chdir(target)
        current_dir = os.path.abspath(target)
        return current_dir
    except PermissionError:
        print(f"Ошибка: нет доступа к {target}")
        return current_dir


def cp(src, dst, recursive=False):
    # Копирование файлов/директорий
    src_path = resolve_path(src.strip('"\''))
    dst_path = resolve_path(dst.strip('"\''))

    if not os.path.exists(src_path):
        print(f"Ошибка: источник не существует: {src_path}")
        return

    if os.path.isdir(src_path) and not recursive:
        print("Ошибка: для копирования директорий используйте -r")
        return

    final_dst = os.path.join(dst_path, os.path.basename(src_path)) if os.path.isdir(dst_path) else dst_path

    try:
        if os.path.isfile(src_path):
            shutil.copy2(src_path, final_dst)
            print(f"Скопирован: {src_path} -> {final_dst}")
        elif recursive:
            shutil.copytree(src_path, final_dst)
            print(f"Скопирована директория: {src_path} -> {final_dst}")
    except Exception as e:
        print(f"Ошибка копирования: {e}")


def mv(src, dst):
    # Перемещение/переименование
    src_path = resolve_path(src.strip('"\''))
    dst_path = resolve_path(dst.strip('"\''))

    if not os.path.exists(src_path):
        print(f"Ошибка: источник не существует: {src_path}")
        return

    final_dst = os.path.join(dst_path, os.path.basename(src_path)) if os.path.isdir(dst_path) else dst_path

    if os.path.exists(final_dst):
        if input(f"Перезаписать {final_dst}? (y/n): ").lower() not in ['y', 'yes']:
            print("Отменено")
            return

    try:
        shutil.move(src_path, final_dst)
        print(f"Перемещен: {src_path} -> {final_dst}")
    except Exception as e:
        print(f"Ошибка перемещения: {e}")


def rm(path, recursive=False):
    # Удаление
    target = resolve_path(path.strip('"\''))

    if not os.path.exists(target):
        print(f"Ошибка: путь не существует: {target}")
        return

    if os.path.isdir(target) and not recursive:
        print("Ошибка: для удаления директорий используйте -r")
        return

    abs_path = os.path.abspath(target)
    if abs_path in (os.path.abspath(os.sep), os.path.abspath(os.path.join(current_dir, ".."))):
        print("Ошибка: запрещено удалять системные директории")
        return

    if os.path.isdir(target):
        if input(f"Удалить директорию '{target}' и всё содержимое? (y/n): ").lower() not in ['y', 'yes']:
            print("Отменено")
            return

    try:
        # Пытаемся переместить в корзину
        trash_name = f"{os.path.basename(target)}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
        trash_path = os.path.join(TRASH_DIR, trash_name)
        shutil.move(target, trash_path)
        print(f"Перемещено в корзину: {target}")
    except Exception:
        # Если не получиться - переместим напрямую
        if os.path.isfile(target):
            os.remove(target)
            print(f"Удален файл: {target}")
        elif recursive:
            shutil.rmtree(target)
            print(f"Удалена директория: {target}")


def create_zip(folder, archive):
    # Создание ZIP архива
    folder_path = resolve_path(folder)
    archive_path = resolve_path(archive)

    if not os.path.isdir(folder_path):
        print(f"Ошибка: {folder_path} не директория")
        return

    try:
        with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            for root, dirs, files in os.walk(folder_path):
                for file in files:
                    path = os.path.join(root, file)
                    zf.write(path, os.path.relpath(path, os.path.dirname(folder_path)))
        print(f"Создан ZIP: {archive_path}")
    except Exception as e:
        print(f"Ошибка создания ZIP: {e}")


def extract_zip(archive):
    # Распаковка ZIP
    archive_path = resolve_path(archive)

    try:
        with zipfile.ZipFile(archive_path, 'r') as zf:
            zf.extractall(current_dir)
        print(f"Распакован ZIP: {archive_path}")
    except Exception as e:
        print(f"Ошибка распаковки ZIP: {e}")


def create_tar(folder, archive):
    # Создание TAR.GZ архива
    folder_path = resolve_path(folder)
    archive_path = resolve_path(archive)

    if not os.path.isdir(folder_path):
        print(f"Ошибка: {folder_path} не директория")
        return

    try:
        with tarfile.open(archive_path, 'w:gz') as tf:
            tf.add(folder_path, arcname=os.path.basename(folder_path))
        print(f"Создан TAR.GZ: {archive_path}")
    except Exception as e:
        print(f"Ошибка создания TAR.GZ: {e}")


def extract_tar(archive):
    # Распаковка TAR.GZ
    archive_path = resolve_path(archive)

    try:
        with tarfile.open(archive_path, 'r:gz') as tf:
            tf.extractall(current_dir)
        print(f"Распакован TAR.GZ: {archive_path}")
    except Exception as e:
        print(f"Ошибка распаковки TAR.GZ: {e}")


def grep(pattern, path=None, recursive=False, ignore_case=False):
    # Поиск по содержимому файлов
    search_path = resolve_path(path or '.')

    if not os.path.exists(search_path):
        print(f"Ошибка: путь не существует: {search_path}")
        return

    try:
        flags = re.IGNORECASE if ignore_case else 0
        regex = re.compile(pattern, flags)
    except re.error as e:
        print(f"Ошибка в шаблоне: {e}")
        return

    found = 0

    def search_file(file_path):
        nonlocal found
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                for num, line in enumerate(f, 1):
                    if regex.search(line):
                        rel_path = os.path.relpath(file_path, current_dir)
                        print(f"{rel_path}:{num}: {line.strip()}")
                        found += 1
        except Exception:
            pass

    def search_dir(dir_path):
        for item in os.listdir(dir_path):
            item_path = os.path.join(dir_path, item)
            if os.path.isfile(item_path):
                search_file(item_path)
            elif recursive:
                search_dir(item_path)

    if os.path.isfile(search_path):
        search_file(search_path)
    else:
        search_dir(search_path)

    print(f"Найдено совпадений: {found}" if found else "Совпадений не найдено")


# История команд
def load_history():
    # Загрузка истории
    try:
        if os.path.exists(HISTORY_FILE):
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                return [line.strip() for line in f if line.strip()][-MAX_HISTORY:]
    except Exception:
        pass
    return []


def save_history(history):
    # Сохранение истории
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            f.write('\n'.join(history[-MAX_HISTORY:]))
    except Exception:
        pass


def show_history(history):
    # Показать историю
    for i, cmd in enumerate(history[-10:], 1):
        print(f"{i}: {cmd}")


def undo_last(history):
    # Отмена последней команды
    if not history:
        print("История пуста")
        return history

    # Ищем последнюю команду cp/mv/rm
    for cmd in reversed(history):
        if cmd.split()[0] in ('cp', 'mv', 'rm'):
            print(f"Отмена: {cmd}")
            # Здесь можно добавить логику отмены
            history.remove(cmd)
            save_history(history)
            return history

    print("Нет команд для отмены")
    return history


def parse_command(cmd):
    # Парсинг команды с арг
    parts = cmd.strip().split()
    if not parts:
        return None, []

    command = parts[0]
    args = []
    flags = []

    for part in parts[1:]:
        if part.startswith('-'):
            flags.append(part)
        else:
            args.append(part)

    return command, args, flags


def main():
    init_dirs()
    setup_logging()
    history = load_history()

    print("=== Файловый менеджер ===")
    print("Доступные команды:")
    print("  ls [path] [-l]    - список файлов и каталогов [просмотр]")
    print("  cat <file>        - вывод содержимого файла [чтение]")
    print("  cd [path]         - смена текущей директории [навигация]")
    print("  cp <src> <dest> [-r] - копирование файлов/каталогов [копирование]")
    print("  mv <src> <dest>   - перемещение или переименование [перемещение]")
    print("  rm <path> [-r]    - удаление файлов/каталогов [удаление]")
    print("  zip <folder> <archive.zip> - создание ZIP архива [архивация]")
    print("  unzip <archive.zip> - распаковка ZIP архива [распаковка]")
    print("  tar <folder> <archive.tar.gz> - создание TAR.GZ архива [архивация]")
    print("  untar <archive.tar.gz> - распаковка TAR.GZ архива [распаковка]")
    print("  grep <pattern> <path> [-r] [-i] - поиск по содержимому [поиск]")
    print("  history - вывод истории команд [история]")
    print("  undo - отмена последней команды (cp, mv, rm) [отмена]")
    print("  exit - выход из программы [выход]")
    print()

    while True:
        try:
            cmd = input(f"{current_dir}> ").strip()
            if not cmd:
                continue

            if cmd == 'exit':
                break

            log(cmd)
            history.append(cmd)
            save_history(history)

            command, args, flags = parse_command(cmd)

            if command == 'ls':
                path = args[0] if args else None
                ls(path, '-l' in flags)

            elif command == 'cat' and args:
                cat(args[0])

            elif command == 'cd':
                cd(args[0] if args else None)

            elif command == 'cp' and len(args) >= 2:
                cp(args[0], args[1], '-r' in flags or '-R' in flags)

            elif command == 'mv' and len(args) >= 2:
                mv(args[0], args[1])

            elif command == 'rm' and args:
                rm(args[0], '-r' in flags or '-R' in flags)

            elif command == 'zip' and len(args) >= 2:
                create_zip(args[0], args[1])

            elif command == 'unzip' and args:
                extract_zip(args[0])

            elif command == 'tar' and len(args) >= 2:
                create_tar(args[0], args[1])

            elif command == 'untar' and args:
                extract_tar(args[0])

            elif command == 'grep' and args:
                path = args[1] if len(args) > 1 else None
                grep(args[0], path, '-r' in flags, '-i' in flags)

            elif command == 'history':
                show_history(history)

            elif command == 'undo':
                history = undo_last(history)

            elif command == 'тест':
                if tests is None:
                    print("Модуль tests.py не найден")
                elif not args:
                    tests.run_simple_tests(sys.modules[__name__])
                elif args[0] == 'быстрый':
                    tests.run_quick_test(sys.modules[__name__])
                else:
                    print("Использование: тест [быстрый]")

            else:
                print("Неизвестная команда или неверные аргументы")

        except (KeyboardInterrupt, EOFError):
            print("\nВыход")
            break
        except Exception as e:
            print(f"Ошибка: {e}")


if __name__ == "__main__":
    main()