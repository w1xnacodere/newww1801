"""
AURORA Platform - Setup Script
Автоматическая настройка структуры проекта
"""
import os
import sys

def create_directory_structure():
    """Создать структуру папок"""
    print("📁 Создание структуры папок...")
    
    directories = [
        'config',
        'database',
        'handlers',
        'handlers/partner_bot',
        'handlers/shop_bot',
        'keyboards',
        'texts',
        'services',
        'utils',
        'middlewares'
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"  ✅ {directory}/")
    
    print()


def create_init_files():
    """Создать __init__.py файлы"""
    print("📄 Создание __init__.py файлов...")
    
    init_files = [
        'config/__init__.py',
        'database/__init__.py',
        'handlers/__init__.py',
        'handlers/partner_bot/__init__.py',
        'handlers/shop_bot/__init__.py',
        'keyboards/__init__.py',
        'texts/__init__.py',
        'services/__init__.py',
        'utils/__init__.py',
        'middlewares/__init__.py'
    ]
    
    for init_file in init_files:
        if not os.path.exists(init_file):
            with open(init_file, 'w', encoding='utf-8') as f:
                f.write('"""\nAURORA Platform\n"""\n')
            print(f"  ✅ {init_file}")
        else:
            print(f"  ⏭️  {init_file} (уже существует)")
    
    print()


def check_required_files():
    """Проверить наличие необходимых файлов"""
    print("🔍 Проверка необходимых файлов...")
    
    required_files = {
        'main.py': 'Главный файл запуска',
        'init_db.py': 'Скрипт инициализации БД',
        'requirements.txt': 'Зависимости',
        '.env': 'Конфигурация (создайте из .env.example)',
        'config/settings.py': 'Настройки',
        'config/constants.py': 'Константы',
        'database/connection.py': 'Подключение к БД',
        'database/models.py': 'Модели БД',
        'services/bot_manager.py': 'Менеджер ботов',
    }
    
    missing_files = []
    
    for file, description in required_files.items():
        if os.path.exists(file):
            print(f"  ✅ {file}")
        else:
            print(f"  ❌ {file} - {description}")
            missing_files.append(file)
    
    print()
    
    if missing_files:
        print("⚠️  ВНИМАНИЕ: Не хватает следующих файлов:")
        for file in missing_files:
            print(f"  - {file}")
        print()
        return False
    
    return True


def check_env_file():
    """Проверить .env файл"""
    print("🔧 Проверка .env файла...")
    
    if not os.path.exists('.env'):
        if os.path.exists('.env.example'):
            print("  ⚠️  .env не найден")
            print("  💡 Скопируйте .env.example в .env и заполните его")
            print("     Windows: copy .env.example .env")
            print("     Linux/Mac: cp .env.example .env")
        else:
            print("  ❌ Ни .env, ни .env.example не найдены")
        print()
        return False
    else:
        print("  ✅ .env файл найден")
        
        # Проверяем основные переменные
        with open('.env', 'r', encoding='utf-8') as f:
            content = f.read()
            
            checks = {
                'MAIN_BOT_TOKEN': 'Токен бота',
                'ADMIN_IDS': 'ID админов'
            }
            
            for var, desc in checks.items():
                if var in content and not content.split(f'{var}=')[1].split('\n')[0].strip() in ['', 'your_', 'xxx']:
                    print(f"    ✅ {desc} настроен")
                else:
                    print(f"    ⚠️  {desc} не настроен")
    
    print()
    return True


def check_dependencies():
    """Проверить установку зависимостей"""
    print("📦 Проверка зависимостей...")
    
    try:
        import aiogram
        print(f"  ✅ aiogram {aiogram.__version__}")
    except ImportError:
        print("  ❌ aiogram не установлен")
        print("     Установите: pip install aiogram")
        return False
    
    try:
        import sqlalchemy
        print(f"  ✅ sqlalchemy {sqlalchemy.__version__}")
    except ImportError:
        print("  ❌ sqlalchemy не установлен")
        return False
    
    print()
    return True


def main():
    """Главная функция"""
    print("=" * 50)
    print("🌟 AURORA Platform - Setup Script")
    print("=" * 50)
    print()
    
    # Создаём структуру
    create_directory_structure()
    create_init_files()
    
    # Проверяем файлы
    files_ok = check_required_files()
    env_ok = check_env_file()
    deps_ok = check_dependencies()
    
    print("=" * 50)
    
    if files_ok and env_ok and deps_ok:
        print("✅ Всё готово к запуску!")
        print()
        print("Следующие шаги:")
        print("1. Убедитесь что .env заполнен правильно")
        print("2. Запустите: python init_db.py")
        print("3. Запустите: python main.py")
    else:
        print("⚠️  Есть проблемы, которые нужно исправить")
        print()
        
        if not files_ok:
            print("❌ Не хватает необходимых файлов")
        if not env_ok:
            print("❌ Настройте .env файл")
        if not deps_ok:
            print("❌ Установите зависимости: pip install -r requirements.txt")
    
    print("=" * 50)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Прервано пользователем")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n❌ Ошибка: {e}")
        sys.exit(1)