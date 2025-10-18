"""
AURORA Platform - Bot Admins Handler
Управление админами бота
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
from typing import Dict, List

from database.connection import db
from database.models import PartnerBot, Partner
from keyboards.partner_keyboards import get_back_button
from config.constants import BotAdminPermission, PERMISSION_NAMES

router = Router()

import logging
logger = logging.getLogger(__name__)


class BotAdminStates(StatesGroup):
    """Состояния для управления админами"""
    waiting_for_admin_username = State()
    selecting_permissions = State()


# Хранилище админов бота (в продакшене использовать БД)
# Формат: {bot_id: {admin_telegram_id: [permissions]}}
bot_admins: Dict[int, Dict[int, List[str]]] = {}


@router.callback_query(F.data.startswith("bot_admins:"))
async def show_bot_admins(callback: CallbackQuery):
    """Показать админов бота"""
    try:
        bot_id = int(callback.data.split(":")[1])
        
        async with db.session() as session:
            stmt = select(PartnerBot).where(PartnerBot.id == bot_id)
            result = await session.execute(stmt)
            bot = result.scalar_one_or_none()
            
            if not bot:
                await callback.answer("❌ Бот не найден", show_alert=True)
                return
            
            # Получаем список админов
            admins_list = bot_admins.get(bot_id, {})
            
            text = f"🔐 <b>Админы бота @{bot.username}</b>\n\n"
            
            if not admins_list:
                text += "❌ Админы не назначены\n\n"
                text += "Вы можете добавить админов, которые смогут управлять определёнными функциями бота."
            else:
                text += f"Всего админов: <b>{len(admins_list)}</b>\n\n"
                
                for admin_id, permissions in admins_list.items():
                    # Получаем информацию об админе
                    stmt = select(Partner).where(Partner.telegram_id == admin_id)
                    result = await session.execute(stmt)
                    admin = result.scalar_one_or_none()
                    
                    admin_name = f"@{admin.username}" if admin and admin.username else f"ID: {admin_id}"
                    
                    text += f"👤 <b>{admin_name}</b>\n"
                    text += f"   Прав: {len(permissions)}\n\n"
            
            # Кнопки
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            from aiogram.types import InlineKeyboardButton
            
            builder = InlineKeyboardBuilder()
            
            builder.row(
                InlineKeyboardButton(text="➕ Добавить админа", callback_data=f"add_admin:{bot_id}")
            )
            
            if admins_list:
                builder.row(
                    InlineKeyboardButton(text="📋 Управление админами", callback_data=f"manage_admins:{bot_id}")
                )
            
            builder.row(
                InlineKeyboardButton(text="‹ Назад", callback_data=f"bot:{bot_id}")
            )
            
            await callback.message.edit_text(text, reply_markup=builder.as_markup())
            await callback.answer()
            
    except Exception as e:
        logger.error(f"Error in show_bot_admins: {e}", exc_info=True)
        await callback.answer("❌ Ошибка загрузки админов", show_alert=True)

@router.callback_query(F.data.startswith("change_perms:"))
async def change_permissions_start(callback: CallbackQuery, state: FSMContext):
    """Начать изменение прав"""
    parts = callback.data.split(":")
    bot_id = int(parts[1])
    admin_id = int(parts[2])
    
    # Получаем текущие права
    current_perms = bot_admins.get(bot_id, {}).get(admin_id, [])
    
    await state.update_data(
        bot_id=bot_id,
        admin_telegram_id=admin_id,
        selected_permissions=current_perms.copy()
    )
    await state.set_state(BotAdminStates.selecting_permissions)
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == admin_id)
        result = await session.execute(stmt)
        admin = result.scalar_one_or_none()
        
        admin_name = f"@{admin.username}" if admin and admin.username else f"ID: {admin_id}"
        
        text = (
            f"👤 <b>Изменение прав: {admin_name}</b>\n\n"
            f"Выберите права доступа:"
        )
    
    # Кнопки с правами
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    
    builder = InlineKeyboardBuilder()
    
    for permission in BotAdminPermission:
        checked = "☑" if permission.value in current_perms else "☐"
        builder.row(
            InlineKeyboardButton(
                text=f"{checked} {PERMISSION_NAMES[permission]}",
                callback_data=f"toggle_perm:{permission.value}"
            )
        )
    
    builder.row(
        InlineKeyboardButton(text="✅ Сохранить", callback_data="save_admin_perms")
    )
    builder.row(
        InlineKeyboardButton(text="❌ Отмена", callback_data=f"edit_admin:{bot_id}:{admin_id}")
    )
    
    await callback.message.edit_text(text, reply_markup=builder.as_markup())
    await callback.answer()

@router.callback_query(F.data.startswith("add_admin:"))
async def add_admin_start(callback: CallbackQuery, state: FSMContext):
    """Начать добавление админа"""
    bot_id = int(callback.data.split(":")[1])
    
    await state.update_data(bot_id=bot_id)
    await state.set_state(BotAdminStates.waiting_for_admin_username)
    
    text = (
        "👤 <b>Добавление админа</b>\n\n"
        "Отправьте @username или Telegram ID пользователя, "
        "которого хотите назначить админом бота.\n\n"
        "<i>Пользователь должен быть партнёром платформы</i>"
    )
    
    await callback.message.edit_text(text, reply_markup=get_back_button(f"bot_admins:{bot_id}"))
    await callback.answer()


@router.message(BotAdminStates.waiting_for_admin_username)
async def process_admin_username(message: Message, state: FSMContext):
    """Обработка username админа"""
    user_input = message.text.strip()
    data = await state.get_data()
    bot_id = data.get('bot_id')
    
    # Проверяем владельца бота
    user_id = message.from_user.id
    
    async with db.session() as session:
        # Проверяем что это владелец бота
        stmt = select(PartnerBot).where(PartnerBot.id == bot_id)
        result = await session.execute(stmt)
        bot = result.scalar_one_or_none()
        
        if not bot:
            await message.answer("❌ Бот не найден")
            await state.clear()
            return
        
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        owner = result.scalar_one_or_none()
        
        if not owner or bot.owner_id != owner.id:
            await message.answer("❌ У вас нет прав на управление этим ботом")
            await state.clear()
            return
        
        # Ищем партнёра для назначения
        if user_input.startswith("@"):
            username = user_input.replace("@", "")
            stmt = select(Partner).where(Partner.username == username)
        elif user_input.isdigit():
            telegram_id = int(user_input)
            stmt = select(Partner).where(Partner.telegram_id == telegram_id)
        else:
            await message.answer("❌ Неверный формат. Отправьте @username или ID")
            return
        
        result = await session.execute(stmt)
        admin_partner = result.scalar_one_or_none()
        
        if not admin_partner:
            await message.answer("❌ Пользователь не найден в системе партнёров")
            return
        
        # Сохраняем ID будущего админа
        await state.update_data(admin_telegram_id=admin_partner.telegram_id)
        await state.set_state(BotAdminStates.selecting_permissions)
        
        # Показываем выбор прав
        text = (
            f"👤 <b>Назначение админа</b>\n\n"
            f"Админ: <b>@{admin_partner.username or admin_partner.telegram_id}</b>\n\n"
            f"Выберите права доступа:"
        )
        
        # Кнопки с правами
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        from aiogram.types import InlineKeyboardButton
        
        builder = InlineKeyboardBuilder()
        
        for permission in BotAdminPermission:
            builder.row(
                InlineKeyboardButton(
                    text=f"☐ {PERMISSION_NAMES[permission]}",
                    callback_data=f"toggle_perm:{permission.value}"
                )
            )
        
        builder.row(
            InlineKeyboardButton(text="✅ Сохранить", callback_data="save_admin_perms")
        )
        builder.row(
            InlineKeyboardButton(text="❌ Отмена", callback_data=f"bot_admins:{bot_id}")
        )
        
        await message.answer(text, reply_markup=builder.as_markup())


@router.callback_query(F.data.startswith("toggle_perm:"), BotAdminStates.selecting_permissions)
async def toggle_permission(callback: CallbackQuery, state: FSMContext):
    """Переключить право"""
    permission = callback.data.split(":")[1]
    
    # Получаем текущие права из state
    data = await state.get_data()
    selected_perms = data.get('selected_permissions', [])
    
    # Переключаем
    if permission in selected_perms:
        selected_perms.remove(permission)
    else:
        selected_perms.append(permission)
        
        # Если выбрали "Все права" - добавляем все
        if permission == BotAdminPermission.ALL_RIGHTS.value:
            selected_perms = [p.value for p in BotAdminPermission if p != BotAdminPermission.TRANSFER_OWNERSHIP]
    
    await state.update_data(selected_permissions=selected_perms)
    
    # Обновляем кнопки
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    
    builder = InlineKeyboardBuilder()
    
    for perm in BotAdminPermission:
        checked = "☑" if perm.value in selected_perms else "☐"
        builder.row(
            InlineKeyboardButton(
                text=f"{checked} {PERMISSION_NAMES[perm]}",
                callback_data=f"toggle_perm:{perm.value}"
            )
        )
    
    bot_id = data.get('bot_id')
    builder.row(
        InlineKeyboardButton(text="✅ Сохранить", callback_data="save_admin_perms")
    )
    builder.row(
        InlineKeyboardButton(text="❌ Отмена", callback_data=f"bot_admins:{bot_id}")
    )
    
    await callback.message.edit_reply_markup(reply_markup=builder.as_markup())
    await callback.answer()


@router.callback_query(F.data == "save_admin_perms", BotAdminStates.selecting_permissions)
async def save_admin_permissions(callback: CallbackQuery, state: FSMContext):
    """Сохранить права админа"""
    data = await state.get_data()
    bot_id = data.get('bot_id')
    admin_telegram_id = data.get('admin_telegram_id')
    selected_perms = data.get('selected_permissions', [])
    
    if not selected_perms:
        await callback.answer("❌ Выберите хотя бы одно право", show_alert=True)
        return
    
    # Сохраняем админа
    if bot_id not in bot_admins:
        bot_admins[bot_id] = {}
    
    bot_admins[bot_id][admin_telegram_id] = selected_perms
    
    await callback.answer("✅ Админ добавлен!", show_alert=True)
    
    # Возвращаемся к списку админов
    await state.clear()
    
    fake_callback = type('obj', (object,), {
        'data': f'bot_admins:{bot_id}',
        'message': callback.message,
        'answer': callback.answer,
        'bot': callback.bot,
        'from_user': callback.from_user
    })()
    await show_bot_admins(fake_callback)


@router.callback_query(F.data.startswith("manage_admins:"))
async def manage_admins_list(callback: CallbackQuery):
    """Управление списком админов"""
    bot_id = int(callback.data.split(":")[1])
    
    admins_list = bot_admins.get(bot_id, {})
    
    if not admins_list:
        await callback.answer("❌ Нет админов для управления", show_alert=True)
        return
    
    async with db.session() as session:
        text = f"📋 <b>Управление админами</b>\n\nВыберите админа:"
        
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        from aiogram.types import InlineKeyboardButton
        
        builder = InlineKeyboardBuilder()
        
        for admin_id in admins_list.keys():
            stmt = select(Partner).where(Partner.telegram_id == admin_id)
            result = await session.execute(stmt)
            admin = result.scalar_one_or_none()
            
            admin_name = f"@{admin.username}" if admin and admin.username else f"ID: {admin_id}"
            
            builder.row(
                InlineKeyboardButton(
                    text=admin_name,
                    callback_data=f"edit_admin:{bot_id}:{admin_id}"
                )
            )
        
        builder.row(
            InlineKeyboardButton(text="‹ Назад", callback_data=f"bot_admins:{bot_id}")
        )
        
        await callback.message.edit_text(text, reply_markup=builder.as_markup())
        await callback.answer()


@router.callback_query(F.data.startswith("edit_admin:"))
async def edit_admin(callback: CallbackQuery):
    """Редактировать админа"""
    parts = callback.data.split(":")
    bot_id = int(parts[1])
    admin_id = int(parts[2])
    
    admins_list = bot_admins.get(bot_id, {})
    permissions = admins_list.get(admin_id, [])
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == admin_id)
        result = await session.execute(stmt)
        admin = result.scalar_one_or_none()
        
        admin_name = f"@{admin.username}" if admin and admin.username else f"ID: {admin_id}"
        
        text = f"👤 <b>Админ: {admin_name}</b>\n\n"
        text += f"<b>Права доступа:</b>\n"
        
        for perm in permissions:
            perm_enum = BotAdminPermission(perm)
            text += f"▫️ {PERMISSION_NAMES[perm_enum]}\n"
        
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        from aiogram.types import InlineKeyboardButton
        
        builder = InlineKeyboardBuilder()
        
        builder.row(
            InlineKeyboardButton(text="✏️ Изменить права", callback_data=f"change_perms:{bot_id}:{admin_id}")
        )
        builder.row(
            InlineKeyboardButton(text="🗑 Удалить админа", callback_data=f"remove_admin:{bot_id}:{admin_id}")
        )
        builder.row(
            InlineKeyboardButton(text="‹ Назад", callback_data=f"manage_admins:{bot_id}")
        )
        
        await callback.message.edit_text(text, reply_markup=builder.as_markup())
        await callback.answer()


@router.callback_query(F.data.startswith("remove_admin:"))
async def remove_admin(callback: CallbackQuery):
    """Удалить админа"""
    parts = callback.data.split(":")
    bot_id = int(parts[1])
    admin_id = int(parts[2])
    
    if bot_id in bot_admins and admin_id in bot_admins[bot_id]:
        del bot_admins[bot_id][admin_id]
        await callback.answer("✅ Админ удалён", show_alert=True)
    else:
        await callback.answer("❌ Админ не найден", show_alert=True)
    
    # Возвращаемся к списку
    fake_callback = type('obj', (object,), {
        'data': f'manage_admins:{bot_id}',
        'message': callback.message,
        'answer': callback.answer,
        'bot': callback.bot,
        'from_user': callback.from_user
    })()
    await manage_admins_list(fake_callback)