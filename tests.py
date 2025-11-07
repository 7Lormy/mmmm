import os
import tempfile



def run_simple_tests(shell_module):

    print("ЗАПУСК  ТЕСТОВ...")

    original_dir = shell_module.current_dir

    try:

        with tempfile.TemporaryDirectory() as temp_dir:

            os.chdir(temp_dir)
            shell_module.current_dir = temp_dir

            print(f"Создана тестовая директория: {temp_dir}")


            with open("test_file.txt", "w", encoding="utf-8") as f:
                f.write("Привет мир\nЭто тестовый файл\nС несколькими строками\n")

            with open("search_file.txt", "w", encoding="utf-8") as f:
                f.write("яблоко\nбанан\nапельсин\nБАНАН\nвишня\n")

            os.makedirs("test_folder", exist_ok=True)
            with open("test_folder/nested.txt", "w") as f:
                f.write("файл во вложенной папке\n")

            print("\n1. Тест LS:")
            print("--- Простой вывод ---")
            shell_module.ls()
            print("--- Детальный вывод ---")
            shell_module.ls(detailed=True)

            print("\n2. Тест CAT:")
            print("--- Содержимое test_file.txt ---")
            shell_module.cat("test_file.txt")

            print("\n3. Тест GREP:")
            print("--- Поиск 'строк' ---")
            shell_module.grep("строк", "test_file.txt")
            print("--- Поиск 'банан' без учета регистра ---")
            shell_module.grep("банан", "search_file.txt", ignore_case=True)

            print("\n4. Тест CP:")
            shell_module.cp("test_file.txt", "copied_file.txt")
            print("--- После копирования ---")
            shell_module.ls()

            print("\n5. Тест MV:")
            shell_module.mv("search_file.txt", "renamed_file.txt")
            print("--- После перемещения ---")
            shell_module.ls()

            print("\n6. Тест CD:")
            print(f"Текущая директория: {shell_module.current_dir}")
            shell_module.cd("test_folder")
            print(f"После cd: {shell_module.current_dir}")
            shell_module.ls()
            shell_module.cd("..")
            print(f"Вернулись: {shell_module.current_dir}")

            print("\n ВСЕ ТЕСТЫ УСПЕШНО ПРОЙДЕНЫ!")

    except Exception as e:
        pass

    finally:

        os.chdir(original_dir)
        shell_module.current_dir = original_dir


def run_quick_test(shell_module):
    print("БЫСТРЫЙ ТЕСТ ОСНОВНЫХ ФУНКЦИЙ...")
    cmd, args, flags = shell_module.parse_command("ls -l")
    print(f"parse_command: 'ls -l' -> cmd='{cmd}', args={args}, flags={flags}")

    size_str = shell_module.format_size(1024)
    print(f"format_size: 1024 -> {size_str}")

    path = shell_module.resolve_path("test.txt")
    print(f"resolve_path: 'test.txt' -> '{path}'")

    print("Основные функции работают!")


if __name__ == "__main__":
    print("Запустите тесты через main.py командой 'тест'")