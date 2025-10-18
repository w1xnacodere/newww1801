"""
AURORA Platform - Database Initialization Script
Скрипт для первоначальной настройки БД
"""
import asyncio
from sqlalchemy import select

from database.connection import db
from database.models import Direction
from config.constants import DirectionType, PartnerRank


async def init_directions():
    """Инициализация направлений"""
    async with db.session() as session:
        # Проверяем, есть ли уже направления
        stmt = select(Direction)
        result = await session.execute(stmt)
        existing = result.scalars().all()
        
        if existing:
            print("✅ Направления уже существуют")
            return
        
        # Создаём направление "Магазин"
        shop_direction = Direction(
            type=DirectionType.SHOP,
            name="Магазин",
            description=(
                "Создайте свой интернет-магазин с готовыми товарами.\n\n"
                "✅ Готовый каталог товаров\n"
                "✅ Система оплаты\n"
                "✅ Автоматическая выдача товаров\n"
                "✅ Реферальная программа для покупателей\n"
                "✅ Полная статистика продаж"
            ),
            min_rank=PartnerRank.STARTER,
            is_active=True,
            is_frozen=False
        )
        
        session.add(shop_direction)
        await session.commit()
        
        print("✅ Направление 'Магазин' создано")


async def main():
    """Главная функция инициализации"""
    print("🚀 Инициализация базы данных AURORA...")
    
    # Инициализируем подключение
    db.init()
    
    # Создаём таблицы
    print("📊 Создание таблиц...")
    await db.create_tables()
    print("✅ Таблицы созданы")
    
    # Инициализируем направления
    print("⚜️ Инициализация направлений...")
    await init_directions()
    
    print("\n✅ Инициализация завершена!")
    print("\n📝 Следующие шаги:")
    print("1. Настройте .env файл с вашими токенами")
    print("2. Запустите бота: python main.py")


if __name__ == "__main__":
    asyncio.run(main())