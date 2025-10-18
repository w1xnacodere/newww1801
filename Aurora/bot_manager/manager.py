"""
AURORA Platform - Bot Manager (ПОЛНОСТЬЮ ИСПРАВЛЕННЫЙ)
"""
import asyncio
import logging
from typing import Dict, Optional
from aiogram import Bot, Dispatcher, Router, F
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from sqlalchemy import select

from database.connection import db
from database.models import PartnerBot, ShopUser, RequiredChannel
from config.constants import BotStatus

logger = logging.getLogger(__name__)


def create_shop_handlers(bot_id: int) -> Router:
    """Создать хэндлеры для бота-магазина"""
    router = Router()
    
    # ========== START ==========
    @router.message(CommandStart())
    async def shop_start(message: Message):
        """Команда /start в магазине"""
        from handlers.shop_bot.start import shop_start as original_start
        # Вызываем оригинальный хэндлер
        await original_start(message)
    
    # ========== ГЛАВНОЕ МЕНЮ ==========
    @router.message(F.text == "🏠 Главное меню")
    @router.callback_query(F.data == "shop_main")
    async def shop_main_menu(event: Message | CallbackQuery):
        from handlers.shop_bot.start import shop_main_menu as original_main
        await original_main(event)
    
    # ========== КАТАЛОГ ==========
    @router.message(F.text == "🛍 Каталог")
    async def show_catalog(message: Message):
        from handlers.shop_bot.catalog import show_catalog as original_catalog
        await original_catalog(message)
    
    @router.callback_query(F.data == "back_to_categories")
    async def back_to_categories(callback: CallbackQuery):
        from handlers.shop_bot.catalog import back_to_categories as original_back
        await original_back(callback)
    
    @router.callback_query(F.data.startswith("category:"))
    async def show_category(callback: CallbackQuery):
        from handlers.shop_bot.catalog import show_category as original_category
        await original_category(callback)
    
    @router.callback_query(F.data.startswith("product:"))
    async def show_product(callback: CallbackQuery):
        from handlers.shop_bot.catalog import show_product as original_product
        await original_product(callback)
    
    @router.callback_query(F.data.startswith("buy:"))
    async def start_purchase(callback: CallbackQuery):
        from handlers.shop_bot.catalog import start_purchase as original_buy
        await original_buy(callback)
    
    @router.callback_query(F.data.startswith("qty:"))
    async def select_quantity(callback: CallbackQuery):
        from handlers.shop_bot.catalog import select_quantity as original_qty
        await original_qty(callback)
    
    # ========== ПРОФИЛЬ ==========
    @router.message(F.text == "👤 Профиль")
    async def show_profile(message: Message):
        from handlers.shop_bot.profile import show_profile as original_profile
        await original_profile(message)
    
    @router.callback_query(F.data == "my_purchases")
    async def show_purchases(callback: CallbackQuery):
        from handlers.shop_bot.profile import show_purchases as original_purchases
        await original_purchases(callback)
    
    @router.message(F.text == "💰 Баланс")
    @router.callback_query(F.data == "shop_balance")
    async def show_balance(event: Message | CallbackQuery):
        from handlers.shop_bot.profile import show_balance as original_balance
        await original_balance(event)
    
    @router.callback_query(F.data == "refill_balance")
    async def refill_balance_menu(callback: CallbackQuery):
        from handlers.shop_bot.profile import refill_balance_menu as original_refill
        await original_refill(callback)
    
    @router.callback_query(F.data.startswith("refill:"))
    async def process_refill(callback: CallbackQuery):
        from handlers.shop_bot.profile import process_refill as original_process
        await original_process(callback)
    
    # ========== РЕФЕРАЛЬНАЯ ПРОГРАММА ==========
    @router.message(F.text == "🎁 Реферальная программа")
    async def show_referral(message: Message):
        from handlers.shop_bot.referral import show_referral as original_referral
        await original_referral(message)
    
    @router.callback_query(F.data == "my_referrals")
    async def show_my_referrals(callback: CallbackQuery):
        from handlers.shop_bot.referral import show_my_referrals as original_my_refs
        await original_my_refs(callback)
    
    # ========== ПЛАТЕЖИ ==========
    @router.callback_query(F.data.startswith("pay:balance:"))
    async def pay_with_balance(callback: CallbackQuery):
        from handlers.shop_bot.payments import pay_with_balance as original_pay
        await original_pay(callback)
    
    @router.callback_query(F.data.startswith("pay:crypto:"))
    async def pay_with_cryptobot(callback: CallbackQuery):
        from handlers.shop_bot.payments import pay_with_cryptobot as original_crypto
        await original_crypto(callback)
    
    # ========== ПОДДЕРЖКА ==========
    @router.message(F.text == "💬 Поддержка")
    async def show_support(message: Message):
        from handlers.shop_bot.support import show_support as original_support
        await original_support(message)
    
    @router.callback_query(F.data == "create_ticket")
    async def create_ticket_start(callback: CallbackQuery, state):
        from handlers.shop_bot.support import create_ticket_start as original_ticket
        await original_ticket(callback, state)
    
    # ========== ПРОВЕРКА ПОДПИСОК ==========
    @router.callback_query(F.data == "check_subscriptions")
    async def verify_subscriptions(callback: CallbackQuery):
        from handlers.shop_bot.start import verify_subscriptions as original_verify
        await original_verify(callback)
    
    return router


class BotInstance:
    """Экземпляр запущенного бота"""
    
    def __init__(self, bot_id: int, token: str, username: str):
        self.bot_id = bot_id
        self.token = token
        self.username = username
        self.bot: Optional[Bot] = None
        self.dispatcher: Optional[Dispatcher] = None
        self.task: Optional[asyncio.Task] = None
        self.is_running = False
    
    async def start(self):
        """Запустить бота"""
        try:
            # Создаём бота
            self.bot = Bot(
                token=self.token,
                default=DefaultBotProperties(parse_mode=ParseMode.HTML)
            )
            
            # Создаём НОВЫЙ диспетчер для этого бота
            self.dispatcher = Dispatcher()
            
            # Создаём хэндлеры специально для этого бота
            shop_router = create_shop_handlers(self.bot_id)
            self.dispatcher.include_router(shop_router)
            
            logger.info(f"Starting bot @{self.username} (ID: {self.bot_id})")
            
            # Удаляем вебхук
            await self.bot.delete_webhook(drop_pending_updates=True)
            
            # Запускаем polling в фоне
            self.task = asyncio.create_task(
                self.dispatcher.start_polling(
                    self.bot,
                    allowed_updates=self.dispatcher.resolve_used_update_types()
                )
            )
            
            self.is_running = True
            logger.info(f"✅ Bot @{self.username} started successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to start bot @{self.username}: {e}", exc_info=True)
            self.is_running = False
            raise
    
    async def stop(self):
        """Остановить бота"""
        try:
            logger.info(f"Stopping bot @{self.username}")
            
            if self.task and not self.task.done():
                self.task.cancel()
                try:
                    await self.task
                except asyncio.CancelledError:
                    pass
            
            if self.bot:
                await self.bot.session.close()
            
            self.is_running = False
            logger.info(f"✅ Bot @{self.username} stopped")
            
        except Exception as e:
            logger.error(f"Error stopping bot @{self.username}: {e}")
    
    async def restart(self):
        """Перезапустить бота"""
        await self.stop()
        await asyncio.sleep(1)
        await self.start()


class BotManager:
    """Менеджер для управления всеми ботами"""
    
    def __init__(self):
        self.bots: Dict[int, BotInstance] = {}
        self.monitor_task: Optional[asyncio.Task] = None
    
    async def start_bot(self, bot_id: int, token: str, username: str) -> bool:
        """Запустить конкретного бота"""
        # Если уже запущен - перезапускаем
        if bot_id in self.bots:
            logger.info(f"Bot @{username} already exists, restarting...")
            await self.stop_bot(bot_id)
            await asyncio.sleep(0.5)
        
        try:
            bot_instance = BotInstance(bot_id, token, username)
            await bot_instance.start()
            self.bots[bot_id] = bot_instance
            return True
            
        except Exception as e:
            logger.error(f"Failed to start bot {bot_id} (@{username}): {e}")
            return False
    
    async def stop_bot(self, bot_id: int) -> bool:
        """Остановить конкретного бота"""
        if bot_id not in self.bots:
            logger.warning(f"Bot {bot_id} not found in running bots")
            return False
        
        try:
            bot_instance = self.bots[bot_id]
            await bot_instance.stop()
            del self.bots[bot_id]
            return True
            
        except Exception as e:
            logger.error(f"Failed to stop bot {bot_id}: {e}")
            return False
    
    async def restart_bot(self, bot_id: int) -> bool:
        """Перезапустить конкретного бота"""
        if bot_id not in self.bots:
            logger.warning(f"Bot {bot_id} not found")
            return False
        
        try:
            await self.bots[bot_id].restart()
            return True
        except Exception as e:
            logger.error(f"Failed to restart bot {bot_id}: {e}")
            return False
    
    async def start_all_active_bots(self):
        """Запустить все активные боты из БД"""
        logger.info("Starting all active bots from database...")
        
        async with db.session() as session:
            stmt = select(PartnerBot).where(PartnerBot.status == BotStatus.ACTIVE)
            result = await session.execute(stmt)
            active_bots = result.scalars().all()
            
            logger.info(f"Found {len(active_bots)} active bots")
            
            success_count = 0
            for bot in active_bots:
                try:
                    if await self.start_bot(bot.id, bot.token, bot.username):
                        success_count += 1
                    await asyncio.sleep(0.5)
                except Exception as e:
                    logger.error(f"Error starting bot {bot.id}: {e}")
                    continue
        
        logger.info(f"✅ Started {success_count}/{len(active_bots)} bots successfully")
    
    async def stop_all_bots(self):
        """Остановить все боты"""
        logger.info("Stopping all bots...")
        
        bot_ids = list(self.bots.keys())
        for bot_id in bot_ids:
            await self.stop_bot(bot_id)
        
        logger.info("✅ All bots stopped")
    
    async def monitor_bots(self):
        """Мониторинг работоспособности ботов"""
        logger.info("Starting bot monitoring...")
        
        while True:
            try:
                await asyncio.sleep(60)
                
                for bot_id, bot_instance in list(self.bots.items()):
                    if bot_instance.task and bot_instance.task.done():
                        try:
                            exception = bot_instance.task.exception()
                            if exception:
                                logger.error(f"Bot {bot_id} crashed: {exception}")
                                logger.info(f"Restarting bot {bot_id}...")
                                await self.restart_bot(bot_id)
                        except Exception:
                            logger.warning(f"Bot {bot_id} stopped unexpectedly")
                            bot_instance.is_running = False
                
            except Exception as e:
                logger.error(f"Error in bot monitoring: {e}")
    
    async def start_monitoring(self):
        """Запустить мониторинг"""
        if self.monitor_task is None or self.monitor_task.done():
            self.monitor_task = asyncio.create_task(self.monitor_bots())
    
    async def stop_monitoring(self):
        """Остановить мониторинг"""
        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass
    
    def get_running_bots_count(self) -> int:
        """Получить количество запущенных ботов"""
        return len([b for b in self.bots.values() if b.is_running])
    
    def is_bot_running(self, bot_id: int) -> bool:
        """Проверить, запущен ли бот"""
        return bot_id in self.bots and self.bots[bot_id].is_running

async def start_all_mirrors(self):
    """Запустить все активные зеркала"""
    from database.models import MirrorBot
    
    async with db.session() as session:
        stmt = select(MirrorBot).where(MirrorBot.status == BotStatus.ACTIVE)
        result = await session.execute(stmt)
        mirrors = result.scalars().all()
        
        for mirror in mirrors:
            # Зеркало = копия главного бота
            # Просто запускаем как обычного бота с главными хэндлерами
            # TODO: тут будет ошибка с роутерами
            pass

# Глобальный экземпляр менеджера
bot_manager = BotManager()