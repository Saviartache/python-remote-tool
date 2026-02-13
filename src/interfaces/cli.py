"""Command-line interface for silent (non-GUI) operation."""

import argparse
import sys
from pathlib import Path

from src.domain.file_deployer import FileDeployer
from src.domain.qbs_processor import QbsProcessor
from src.infrastructure.file_system import FileSystemService
from src.infrastructure.path_resolver import PathResolverService


def _run_silent(args: argparse.Namespace, comp_value: str) -> None:
    fs = FileSystemService()
    path_resolver = PathResolverService()
    processor = QbsProcessor(file_system=fs)

    if not args.folder and not comp_value:
        print("Ошибка: Нужно указать либо --folder, либо --computer (или /comp:)")
        sys.exit(1)

    mappings = []
    if args.mapping:
        mappings = fs.parse_mapping_file(Path(args.mapping))
        if not mappings:
            print(f"Ошибка: Файл сопоставления {args.mapping} пуст или некорректен")
            sys.exit(1)
    else:
        mappings = [
            {
                "old_prefix": "",
                "old_qta": "",
                "new_prefix": args.prefix or "",
                "new_qta": args.qta or "",
            }
        ]

    computers = path_resolver.get_computers(comp_value)
    total_processed = 0

    for comp in computers:
        folders = path_resolver.get_target_folders(comp, args.folder)
        if not folders:
            label = comp or "текущий пользователь"
            print(f"Предупреждение: Не найдено подходящих папок ({label})")
            continue

        for folder in folders:
            folder_path = Path(folder)
            print(f"Обработка папки: {folder_path}")

            backup_path = fs.create_backup(folder_path)
            if backup_path:
                print(f"  Создан бэкап: {backup_path}")

            count = processor.process_mass_mappings(
                folder, mappings, skip_backup=True, delete_replaced_files=None,
            )
            total_processed += count

    print(f"Обработка завершена успешно. Всего обработано файлов: {total_processed}")


def _run_deploy_silent(args: argparse.Namespace, comp_value: str) -> None:
    path_resolver = PathResolverService()
    deployer = FileDeployer()

    if not args.deploy_file and not args.deploy_folder:
        print("Ошибка: Нужно указать --deploy-file или --deploy-folder")
        sys.exit(1)
    if args.deploy_file and args.deploy_folder:
        print("Ошибка: Укажите только один из параметров --deploy-file или --deploy-folder")
        sys.exit(1)

    computers = path_resolver.get_computers(comp_value)
    if not computers:
        print("Ошибка: Не найдено компьютеров для обработки")
        sys.exit(1)

    destination = args.deploy_dest or "desktop"
    if args.deploy_folder:
        total = deployer.deploy_folder(args.deploy_folder, computers, destination)
    else:
        total = deployer.deploy_file(
            args.deploy_file, computers, destination,
            replace_local_user=bool(args.deploy_local_user),
        )
    print(f"Копирование завершено. Всего файлов: {total}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Утилита для массовой правки файлов QBS (QueryTemplateAddress и префиксы файлов).\n"
            "Поддерживает работу с локальными папками, удаленными компьютерами и списками машин.\n"
            "Перед любым изменением автоматически создает ZIP-бэкап в папку 'Документы/QBS_Backups'."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
  1. Запуск графического интерфейса:
     qbs.exe

  2. Тихая обработка всех пользователей на конкретном ПК:
     qbs.exe --silent --computer COMP01 --prefix NEW --qta http://server/qbs

  3. Использование файла сопоставления для сложных замен:
     qbs.exe --silent -c COMP01 --mapping rules.txt

  4. Обработка списка компьютеров из файла:
     qbs.exe --silent --computer computers.txt --prefix TEST

  5. Массовая рассылка файла по списку компьютеров:
     qbs.exe --silent --deploy --computer computers.txt --deploy-file "C:\\Temp\\notice.txt" --deploy-dest desktop
        """,
    )
    parser.add_argument("--silent", action="store_true", help="Тихий режим: работа без GUI")
    parser.add_argument("--folder", "-f", help="Путь к папке")
    parser.add_argument("--computer", "-c", help="Имя ПК, IP или путь к .txt файлу")
    parser.add_argument("--mapping", "-m", help="Путь к файлу правил (old_p|old_q|new_p|new_q)")
    parser.add_argument("--prefix", "-p", help="Новый префикс")
    parser.add_argument("--qta", "-q", help="Новый QueryTemplateAddress")
    parser.add_argument("--deploy", action="store_true", help="Режим рассылки файла")
    parser.add_argument("--deploy-file", help="Путь к файлу для рассылки")
    parser.add_argument("--deploy-folder", help="Путь к папке для рассылки")
    parser.add_argument("--deploy-dest", default="desktop", help="Куда копировать")
    parser.add_argument("--deploy-local-user", action="store_true", help="Заменить C:\\Users\\<user>")
    return parser


def run_cli() -> None:
    """Entry point for CLI mode."""
    # Extract /comp: custom argument before argparse
    comp_value = None
    new_argv = []
    for arg in sys.argv:
        if arg.startswith("/comp:"):
            comp_value = arg[len("/comp:"):]
        elif arg == "/comp":
            pass
        else:
            new_argv.append(arg)
    sys.argv = new_argv

    parser = build_parser()
    args = parser.parse_args()

    final_comp = args.computer if args.computer else comp_value

    if args.silent:
        try:
            if args.deploy:
                _run_deploy_silent(args, final_comp)
            else:
                _run_silent(args, final_comp)
        except Exception as e:
            print(f"Ошибка во время обработки: {e}")
            sys.exit(1)
    else:
        try:
            from src.interfaces.gui.app import QbsGUI

            app = QbsGUI()
            app.run()
        except Exception as e:
            print(f"Ошибка: Не удалось запустить GUI. {e}")
            sys.exit(1)
