import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackContext,
    CallbackQueryHandler, MessageHandler, filters,
    ConversationHandler
)
from telegram.request import HTTPXRequest

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('bot_ai.log', encoding='utf-8')
    ]
)
log = logging.getLogger(__name__)

(
    CHECK_START,
    CPU_SOCKET,
    CPU_TDP,
    MB_SOCKET,
    MB_CHIPSET,
    MB_DDR,
    MB_M2_SLOTS,
    MB_SATA_PORTS,
    MB_FAN_HEADERS,
    RAM_TYPE,
    RAM_SIZE,
    GPU_MODEL,
    GPU_LENGTH,
    GPU_POWER_CONNECTORS,
    GPU_TDP,
    CASE_MAX_GPU_LENGTH,
    CASE_MAX_COOLER_HEIGHT,
    PSU_WATTAGE,
    PSU_PCIE_CONNECTORS,
    COOLER_TDP,
    COOLER_HEIGHT,
    STORAGE_COUNT_SSD_M2,
    STORAGE_COUNT_SSD_SATA,
    STORAGE_COUNT_HDD,
) = range(24)

ALL_SOCKETS = [
    # Intel Desktop (современные)
    'LGA1700', 'LGA1200', 'LGA1151', 'LGA1150', 'LGA1155', 'LGA1156',
    'LGA2011', 'LGA2011-3', 'LGA2066',
    # Intel Desktop (устаревшие)
    'LGA775', 'LGA771', 'LGA1366', 'LGA1356', 'LGA1248',
    # Intel Server
    'LGA3647', 'LGA4189', 'LGA4677', 'LGA7529',
    # AMD Desktop (современные)
    'AM5', 'AM4', 'AM3+', 'AM3', 'AM2+', 'AM2',
    'FM2+', 'FM2', 'FM1',
    # AMD TR/Threadripper
    'TR5', 'TR4', 'sTRX4', 'sTR4', 'SP5', 'SP6',
    # AMD Server
    'SP3', 'SP4', 'SP7',
    # AMD (устаревшие)
    '939', '940', '754', '462', 'A',
    # ARM серверные
    'LGA6096', 'LGA4189-4',
    # Другие
    'BGA', 'PGA', 'LGA'
]

ALL_CHIPSETS = [
    # Intel 14/13/12-gen (Alder/Raptor Lake)
    'Z790', 'H770', 'B760', 'H710', 'W680', 'Q670',
    'Z690', 'H670', 'B660', 'H610',
    # Intel 11/10-gen (Rocket/Comet Lake)
    'Z590', 'H570', 'B560', 'H510', 'Z490', 'H470',
    'B460', 'H410', 'W480', 'Q470',
    # Intel 9/8-gen (Coffee Lake)
    'Z390', 'H370', 'B365', 'B360', 'H310', 'Z370',
    'H310C', 'Q370', 'C246',
    # Intel 7/6-gen (Kaby/Sky Lake)
    'Z270', 'H270', 'B250', 'H110', 'Z170', 'H170',
    'B150', 'Q170', 'Q150', 'C232', 'C236',
    # Intel 5/4-gen (Haswell/Broadwell)
    'Z97', 'H97', 'Z87', 'H87', 'B85', 'H81',
    'Q87', 'Q85', 'C226', 'C224',
    # Intel 3/2-gen (Ivy/Sandy Bridge)
    'Z77', 'H77', 'Z75', 'B75', 'H61', 'Z68',
    'P67', 'H67', 'Q67', 'Q65', 'B65',
    # Intel X299/X99 (HEDT)
    'X299', 'X99', 'C612', 'C622',
    # AMD AM5 (Ryzen 7000/8000)
    'X670E', 'X670', 'B650E', 'B650', 'A620',
    # AMD AM4 (Ryzen 1000-5000)
    'X570', 'B550', 'A520', 'X470', 'B450',
    'X370', 'B350', 'A320', 'X300', 'B300',
    # AMD AM3/AM3+ (FX)
    '990FX', '990X', '970', '980G', '890FX',
    '890GX', '880G', '870', '790FX', '790X',
    '770', '760G',
    # AMD FM2+/FM2 (APU)
    'A88X', 'A85X', 'A78', 'A75', 'A68H', 'A58',
    'A55', 'A52',
    # AMD TRX40/sTRX4 (Threadripper)
    'TRX40', 'WRX80',
    # AMD sTR4/TR4 (Threadripper)
    'X399',
    # AMD Server
    'SP5', 'SP6', 'WRX90', 'TRX50',
    # NVIDIA чипсеты (устаревшие)
    'nForce', 'GeForce', 'ION',
    # VIA/SIS
    'KT', 'PT', 'P4', 'K8', 'K7'
]

ALL_RAM_TYPES = [
    'DDR5', 'DDR4', 'DDR3', 'DDR2', 'DDR',
    'LPDDR5', 'LPDDR5X', 'LPDDR4', 'LPDDR4X', 'LPDDR3',
    'GDDR6', 'GDDR6X', 'GDDR5', 'GDDR5X', 'GDDR3',
    'HBM', 'HBM2', 'HBM2E', 'HBM3', 'HBM3E'
]

MEMORY_SUPPORT_VARIANTS = [
    'DDR5', 'DDR4', 'DDR3', 'DDR2',
    'DDR4/DDR5', 'DDR3/DDR4', 'DDR2/DDR3',
    'DDR5 только', 'DDR4 только', 'DDR3 только',
    'DDR5 4800+', 'DDR5 5200+', 'DDR5 5600+', 'DDR5 6000+', 'DDR5 6400+',
    'DDR4 2133-2666', 'DDR4 2666-3200', 'DDR4 3200-3600', 'DDR4 3600-4400', 'DDR4 4400+',
    'DDR3 1066-1333', 'DDR3 1333-1600', 'DDR3 1600-1866', 'DDR3 1866-2133', 'DDR3 2133+',
    'Unbuffered', 'Registered', 'ECC', 'Non-ECC',
    'Single Channel', 'Dual Channel', 'Quad Channel'
]

GPU_MODELS_DB = [
    # === NVIDIA GeForce RTX 50 Series (Blackwell) ===
    'RTX 5090', 'RTX 5080', 'RTX 5070 Ti', 'RTX 5070', 'RTX 5060 Ti', 'RTX 5060',
    'RTX 5050', 'RTX 5050 Ti', 'RTX 5040', 'RTX 5030',

    # === NVIDIA GeForce RTX 40 Series ===
    'RTX 4090', 'RTX 4080 SUPER', 'RTX 4080', 'RTX 4070 Ti SUPER', 'RTX 4070 Ti',
    'RTX 4070 SUPER', 'RTX 4070', 'RTX 4060 Ti 16GB', 'RTX 4060 Ti 8GB', 'RTX 4060',
    'RTX 4050', 'RTX 4000 Ada', 'RTX 4000 SFF Ada',

    # === NVIDIA GeForce RTX 30 Series ===
    'RTX 3090 Ti', 'RTX 3090', 'RTX 3080 Ti', 'RTX 3080 12GB', 'RTX 3080 10GB',
    'RTX 3070 Ti', 'RTX 3070', 'RTX 3060 Ti', 'RTX 3060 12GB', 'RTX 3060 8GB',
    'RTX 3050', 'RTX 3050 6GB', 'RTX 3050 8GB', 'RTX 3040',

    # === NVIDIA GeForce RTX 20 Series ===
    'RTX 2080 Ti', 'RTX 2080 SUPER', 'RTX 2080', 'RTX 2070 SUPER', 'RTX 2070',
    'RTX 2060 SUPER', 'RTX 2060', 'RTX 2050',

    # === NVIDIA GeForce GTX 16 Series ===
    'GTX 1660 Ti', 'GTX 1660 SUPER', 'GTX 1660', 'GTX 1650 SUPER', 'GTX 1650',
    'GTX 1650 GDDR6', 'GTX 1650 GDDR5', 'GTX 1630',

    # === NVIDIA GeForce GTX 10 Series ===
    'GTX 1080 Ti', 'GTX 1080', 'GTX 1070 Ti', 'GTX 1070', 'GTX 1060 6GB',
    'GTX 1060 3GB', 'GTX 1050 Ti', 'GTX 1050', 'GTX 1030',

    # === NVIDIA Titan Series ===
    'Titan RTX', 'Titan V', 'Titan Xp', 'Titan X', 'Titan Black', 'Titan Z',

    # === NVIDIA Quadro/Professional ===
    'RTX A6000', 'RTX A5000', 'RTX A4000', 'RTX A2000',
    'Quadro P6000', 'Quadro P5000', 'Quadro P4000', 'Quadro P2000',
    'Quadro T1000', 'Quadro T600', 'Quadro T400',

    # === AMD Radeon RX 8000 Series (RDNA 4) ===
    'RX 8900 XTX', 'RX 8900 XT', 'RX 8800 XT', 'RX 8800',
    'RX 8700 XT', 'RX 8700', 'RX 8600 XT', 'RX 8600',
    'RX 8500 XT', 'RX 8500', 'RX 8400', 'RX 8300',

    # === AMD Radeon RX 7000 Series (RDNA 3) ===
    'RX 7900 XTX', 'RX 7900 XT', 'RX 7800 XT', 'RX 7700 XT', 'RX 7600 XT',
    'RX 7600', 'RX 7500 XT', 'RX 7400',

    # === AMD Radeon RX 6000 Series (RDNA 2) ===
    'RX 6950 XT', 'RX 6900 XT', 'RX 6800 XT', 'RX 6800', 'RX 6750 XT',
    'RX 6700 XT', 'RX 6700', 'RX 6650 XT', 'RX 6600 XT', 'RX 6600',
    'RX 6500 XT', 'RX 6400', 'RX 6300',

    # === AMD Radeon RX 5000 Series (RDNA 1) ===
    'RX 5700 XT', 'RX 5700', 'RX 5600 XT', 'RX 5600', 'RX 5500 XT',
    'RX 5500', 'RX 5300',

    # === AMD Radeon RX 500/400 Series ===
    'RX 590', 'RX 580', 'RX 570', 'RX 560', 'RX 550',
    'RX 480', 'RX 470', 'RX 460',

    # === AMD Radeon R9/R7 Series ===
    'R9 390X', 'R9 390', 'R9 380X', 'R9 380', 'R9 370X', 'R9 370',
    'R7 360', 'R7 350', 'R7 340',

    # === Intel Arc Series ===
    'ARC A770', 'ARC A770M', 'ARC A750', 'ARC A750M', 'ARC A580',
    'ARC A570M', 'ARC A550M', 'ARC A530M', 'ARC A380', 'ARC A350',
    'ARC A310', 'ARC A30M',

    # === Intel Battlemage (новое поколение) ===
    'BATTLEMAGE X2', 'BATTLEMAGE X1', 'BATTLEMAGE C1',

    # === Intel Xe Graphics ===
    'Iris Xe MAX', 'Iris Xe', 'UHD Graphics',

    # === Старые/легендарные модели ===
    'GeForce 9800 GTX', 'GeForce 8800 GTX', 'Radeon HD 7970',
    'Radeon HD 6990', 'Voodoo2', '3dfx Voodoo',

    # === Популярные брендовые серии ===
    # ASUS
    'ROG STRIX', 'TUF GAMING', 'DUAL', 'PHOENIX',
    # MSI
    'GAMING X TRIO', 'VENTUS', 'SUPRIM', 'MECH',
    # Gigabyte
    'AORUS MASTER', 'GAMING OC', 'EAGLE', 'WINDFORCE',
    # ASRock
    'PHANTOM GAMING', 'TAICHI', 'STEEL LEGEND',
    # PowerColor
    'RED DEVIL', 'HELLHOUND', 'FIGHTER',
    # Sapphire
    'NITRO+', 'PULSE', 'TOXIC',
    # Zotac
    'AMP EXTREME', 'TRINITY', 'TWIN EDGE',
    # PNY
    'XLR8', 'REVEL', 'VERTIO',
    # Palit
    'GAMINGPRO', 'SUPER', 'STORMX',
    # Gainward
    'PHOENIX', 'GLH', 'GLH GS',
    # Inno3D
    'ICHILL', 'TWIN X2', 'X3'
]

GPU_LENGTH_DB = {
    # RTX 50 Series (оценка)
    'rtx 5090': 350, 'rtx 5080': 330, 'rtx 5070 ti': 320, 'rtx 5070': 305,
    'rtx 5060 ti': 290, 'rtx 5060': 280, 'rtx 5050': 240, 'rtx 5050 ti': 250,

    # RTX 40 Series
    'rtx 4090': 304, 'rtx 4080 super': 304, 'rtx 4080': 304,
    'rtx 4070 ti super': 305, 'rtx 4070 ti': 305, 'rtx 4070 super': 305,
    'rtx 4070': 245, 'rtx 4060 ti': 240, 'rtx 4060': 240,

    # RTX 30 Series
    'rtx 3090 ti': 336, 'rtx 3090': 313, 'rtx 3080 ti': 320,
    'rtx 3080': 285, 'rtx 3070 ti': 295, 'rtx 3070': 242,
    'rtx 3060 ti': 242, 'rtx 3060': 242, 'rtx 3050': 200,

    # GTX 16/10 Series
    'gtx 1660 ti': 229, 'gtx 1660 super': 229, 'gtx 1660': 229,
    'gtx 1650 super': 229, 'gtx 1650': 229, 'gtx 1080 ti': 269,
    'gtx 1080': 269, 'gtx 1070 ti': 269, 'gtx 1070': 269,

    # AMD RX 8000 Series (оценка)
    'rx 8900 xtx': 340, 'rx 8900 xt': 330, 'rx 8800 xt': 320, 'rx 8800': 310,
    'rx 8700 xt': 300, 'rx 8700': 290, 'rx 8600 xt': 280, 'rx 8600': 270,
    'rx 8500 xt': 260, 'rx 8500': 250,

    # AMD RX 7000 Series
    'rx 7900 xtx': 287, 'rx 7900 xt': 276, 'rx 7800 xt': 267,
    'rx 7700 xt': 267, 'rx 7600 xt': 204, 'rx 7600': 204,

    # AMD RX 6000 Series
    'rx 6950 xt': 320, 'rx 6900 xt': 320, 'rx 6800 xt': 267,
    'rx 6800': 267, 'rx 6750 xt': 267, 'rx 6700 xt': 267,
    'rx 6650 xt': 240, 'rx 6600 xt': 240, 'rx 6600': 190,

    # Intel ARC
    'arc a770': 269, 'arc a750': 269, 'arc a580': 242,
    'arc a380': 190, 'arc a310': 168,

    # Intel Battlemage (оценка)
    'battlemage x2': 320, 'battlemage x1': 300, 'battlemage c1': 280,

    # Брендовые модели
    'rog strix': 320, 'gaming x trio': 323, 'suprim': 336,
    'aorus master': 320, 'ventus': 305, 'dual': 242,
    'phoenix': 178, 'nitro+': 320, 'red devil': 320,
    'pulse': 260, 'tuf gaming': 300
}


def estimate_gpu_length(name: str) -> int:
    name = name.lower()
    for k, v in GPU_LENGTH_DB.items():
        if k in name:
            return v

    # NVIDIA RTX 50 Series
    if '5090' in name:
        return 340
    if '5080' in name:
        return 330
    if '5070' in name:
        return 320
    if '5060' in name:
        return 280
    if '5050' in name:
        return 240

    # NVIDIA RTX 40 Series
    if '4090' in name:
        return 340
    if '4080' in name:
        return 320
    if '4070' in name:
        return 305
    if '4060' in name:
        return 240

    # AMD RX 8000 Series
    if '8900' in name:
        return 340
    if '8800' in name:
        return 320
    if '8700' in name:
        return 300
    if '8600' in name:
        return 280
    if '8500' in name or '8400' in name:
        return 250

    # AMD RX 7000 Series
    if '7900' in name:
        return 320
    if '7800' in name:
        return 280
    if '7700' in name or '7600' in name:
        return 240

    # Проверяем брендовые серии
    if 'suprim' in name or 'aorus xtreme' in name:
        return 340
    if 'gaming x' in name or 'phantom gaming' in name or 'red devil' in name:
        return 330
    if 'tuf gaming' in name or 'nitro+' in name or 'ichill' in name:
        return 320
    if 'dual' in name or 'pulse' in name or 'ventus 3x' in name:
        return 290
    if 'phoenix' in name or 'gaming oc' in name or 'eagle' in name:
        return 250
    if 'fe' in name or 'founders' in name or 'reference' in name:
        return 304

    return 300  # среднее значение


async def send_msg(update, text, reply_markup=None):
    try:
        if hasattr(update, 'callback_query') and update.callback_query:
            await update.callback_query.edit_message_text(
                text=text,
                reply_markup=reply_markup,
                parse_mode='Markdown',
                disable_web_page_preview=True
            )
        else:
            await update.message.reply_text(
                text=text,
                reply_markup=reply_markup,
                parse_mode='Markdown',
                disable_web_page_preview=True
            )
        return True
    except Exception as e:
        log.error(f"Ошибка отправки: {e}")
        try:
            if hasattr(update, 'callback_query') and update.callback_query:
                await update.callback_query.edit_message_text(
                    text=text,
                    reply_markup=reply_markup,
                    parse_mode=None,
                    disable_web_page_preview=True
                )
            else:
                await update.message.reply_text(
                    text=text,
                    reply_markup=reply_markup,
                    parse_mode=None,
                    disable_web_page_preview=True
                )
            log.info("Сообщение отправлено без форматирования Markdown")
            return True
        except Exception as e2:
            log.error(f"Ошибка повторной отправки: {e2}")
            return False


def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔍 Проверка совместимости", callback_data='check_compat')],
        [InlineKeyboardButton("📖 Гайд по сборке", callback_data='guide')],
        [InlineKeyboardButton("💡 Советы", callback_data='tips')]
    ])


async def start(update: Update, context: CallbackContext) -> None:
    text = (
        '🤖 *Помощник по сборке ПК*\n\n'
        '✅ Этот бот **проверяет совместимость** выбранных вами компонентов.\n\n'
        '🔍 *Как это работает?*\n'
        '1. Вы вводите параметры компонентов\n'
        '2. Бот проверяет 10+ критических совместимостей\n'
        '3. Вы получаете детальный отчёт\n\n'
        '💡 *Совет:* Подготовьте характеристики компонентов заранее.\n\n'
        'Выберите действие:'
    )
    await send_msg(update, text, main_menu())


async def check_compat_start(update: Update, context: CallbackContext) -> int:
    query = update.callback_query
    await query.answer()
    context.user_data.clear()

    await send_msg(
        update,
        "🔍 *Проверка совместимости компонентов*\n\n"
        "ℹ️ Вводите точные параметры из спецификаций(максимально честно и по теме для лучшей эффективности бота).\n"
        "Все параметры можно найти на сайте, где вы выбираете комплектующие.\n"
        "Бот будет подсказывать допустимые значения.\n\n"
        "Начнём с процессора.\n\n"
        "⚙️ *Сокет процессора:*",
        None
    )
    return CPU_SOCKET


async def cpu_socket(update: Update, context: CallbackContext) -> int:
    text = update.message.text.strip().upper()

    if text.startswith('LGA'):
        socket_num = text[3:]
        if socket_num.replace('-', '').isdigit():
            text = f"LGA{socket_num}"
    elif text.startswith('AM'):
        socket_num = text[2:]
        if socket_num.replace('+', '').isdigit():
            text = f"AM{socket_num}"
    elif text.startswith('TR'):
        text = text.upper()
    elif text.isdigit():
        if len(text) == 3 or len(text) == 4:
            text = f"LGA{text}"

    if text not in ALL_SOCKETS:
        suggestions = [s for s in ALL_SOCKETS if text in s or s in text]
        if suggestions:
            suggestions_text = "\n".join([f"• `{s}`" for s in suggestions[:5]])
            msg = f"❌ *Сокет не найден!*\n\nВозможно, вы имели в виду:\n{suggestions_text}\n\nВведите правильный сокет:"
        else:
            common_sockets = "\n".join([f"• `{s}`" for s in ALL_SOCKETS[:15]])
            msg = f"❌ *Неверный сокет!*\n\nРаспространённые сокеты:\n{common_sockets}\n\nВведите сокет из списка:"

        await update.message.reply_text(msg, parse_mode='Markdown')
        return CPU_SOCKET

    context.user_data['cpu_socket'] = text
    await send_msg(
        update,
        f"✅ Сокет: **{text}**\n\n"
        "🔥 *TDP процессора (Вт):*\n"
        "Введите **целое** число от 35 до 400 Вт\n"
        "Пример: `65`, `105`, `170`, `253`",
        None
    )
    return CPU_TDP


async def cpu_tdp(update: Update, context: CallbackContext) -> int:
    text = update.message.text.strip()

    if not text.isdigit():
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** числовое значение TDP\n"
            "Пример: `125` (не 125.5)",
            parse_mode='Markdown'
        )
        return CPU_TDP

    try:
        tdp = int(text)
        if tdp < 35 or tdp > 400:
            await update.message.reply_text(
                "❌ *Неверное значение TDP!*\n\n"
                "Введите **целое** число от 35 до 400 Вт.\n"
                "Пример: `65`, `105`, `125`, `170`, `253`",
                parse_mode='Markdown'
            )
            return CPU_TDP
        context.user_data['cpu_tdp'] = tdp
        await send_msg(
            update,
            f"✅ TDP CPU: **{tdp} Вт**\n\n"
            "🔌 *Сокет материнской платы:*\n"
            "Введите сокет (должен совпадать с сокетом процессора)",
            None
        )
        return MB_SOCKET
    except ValueError:
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** числовое значение TDP\n"
            "Пример: `125`",
            parse_mode='Markdown'
        )
        return CPU_TDP


async def mb_socket(update: Update, context: CallbackContext) -> int:
    text = update.message.text.strip().upper()

    if text.startswith('LGA'):
        socket_num = text[3:]
        if socket_num.replace('-', '').isdigit():
            text = f"LGA{socket_num}"
    elif text.startswith('AM'):
        socket_num = text[2:]
        if socket_num.replace('+', '').isdigit():
            text = f"AM{socket_num}"
    elif text.startswith('TR'):
        text = text.upper()
    elif text.isdigit():
        if len(text) == 3 or len(text) == 4:
            text = f"LGA{text}"

    if text not in ALL_SOCKETS:
        suggestions = [s for s in ALL_SOCKETS if text in s or s in text]
        if suggestions:
            suggestions_text = "\n".join([f"• `{s}`" for s in suggestions[:5]])
            msg = f"❌ *Сокет не найден!*\n\nВозможно, вы имели в виду:\n{suggestions_text}\n\nВведите правильный сокет:"
        else:
            common_sockets = "\n".join([f"• `{s}`" for s in ALL_SOCKETS[:15]])
            msg = f"❌ *Неверный сокет!*\n\nРаспространённые сокеты:\n{common_sockets}\n\nВведите сокет из списка:"

        await update.message.reply_text(msg, parse_mode='Markdown')
        return MB_SOCKET

    context.user_data['mb_socket'] = text
    await send_msg(
        update,
        f"✅ Сокет MB: **{text}**\n\n"
        "📟 *Чипсет материнской платы:*\n"
        "Пример: `B760`, `X670`, `Z790`, `B550`, `X570`",
        None
    )
    return MB_CHIPSET


async def mb_chipset(update: Update, context: CallbackContext) -> int:
    chipset = update.message.text.strip().upper()

    if chipset not in ALL_CHIPSETS:
        suggestions = [c for c in ALL_CHIPSETS if chipset in c or c in chipset]
        if suggestions:
            suggestions_text = "\n".join([f"• `{s}`" for s in suggestions[:10]])
            msg = f"❌ *Чипсет не найден!*\n\nВозможно, вы имели в виду:\n{suggestions_text}\n\nВведите правильный чипсет:"
        else:
            common_chipsets = "\n".join([f"• `{c}`" for c in ALL_CHIPSETS[:20]])
            msg = f"❌ *Неверный чипсет!*\n\nРаспространённые чипсеты:\n{common_chipsets}\n\nВведите чипсет из списка:"

        await update.message.reply_text(msg, parse_mode='Markdown')
        return MB_CHIPSET

    context.user_data['mb_chipset'] = chipset
    await send_msg(
        update,
        f"✅ Чипсет: **{chipset}**\n\n"
        "🧠 *Тип поддерживаемой оперативной памяти:*\n"
        "Пример: `DDR4`, `DDR5`, `DDR4/DDR5`, `DDR4 3200-4400`",
        None
    )
    return MB_DDR


async def mb_ddr(update: Update, context: CallbackContext) -> int:
    ddr = update.message.text.strip().upper()

    is_valid = any(variant in ddr for variant in ALL_RAM_TYPES)
    if not is_valid and ddr not in MEMORY_SUPPORT_VARIANTS:
        suggestions = "\n".join([f"• `{v}`" for v in MEMORY_SUPPORT_VARIANTS[:10]])
        await update.message.reply_text(
            f"❌ *Неверный тип памяти!*\n\n"
            f"Допустимые варианты:\n{suggestions}\n\n"
            f"Введите тип поддерживаемой памяти:",
            parse_mode='Markdown'
        )
        return MB_DDR

    context.user_data['mb_ddr'] = ddr
    await send_msg(
        update,
        f"✅ Тип RAM MB: **{ddr}**\n\n"
        "💾 *Количество слотов M.2 (NVMe) на материнской плате:*\n"
        "Введите **целое** число от 0 до 8",
        None
    )
    return MB_M2_SLOTS


async def mb_m2_slots(update: Update, context: CallbackContext) -> int:
    text = update.message.text.strip()

    if not text.isdigit():
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 0 до 8",
            parse_mode='Markdown'
        )
        return MB_M2_SLOTS

    try:
        slots = int(text)
        if slots < 0 or slots > 8:
            await update.message.reply_text(
                "❌ *Неверное количество!*\n\n"
                "Введите **целое** число от 0 до 8",
                parse_mode='Markdown'
            )
            return MB_M2_SLOTS
        context.user_data['mb_m2_slots'] = slots
        await send_msg(
            update,
            f"✅ M.2 слотов: **{slots}**\n\n"
            "💾 *Количество SATA-портов на MB:*\n"
            "Введите **целое** число от 2 до 12",
            None
        )
        return MB_SATA_PORTS
    except ValueError:
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 0 до 8",
            parse_mode='Markdown'
        )
        return MB_M2_SLOTS


async def mb_sata_ports(update: Update, context: CallbackContext) -> int:
    text = update.message.text.strip()

    if not text.isdigit():
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 2 до 12",
            parse_mode='Markdown'
        )
        return MB_SATA_PORTS

    try:
        ports = int(text)
        if ports < 2 or ports > 12:
            await update.message.reply_text(
                "❌ *Неверное количество!*\n\n"
                "Введите **целое** число от 2 до 12",
                parse_mode='Markdown'
            )
            return MB_SATA_PORTS
        context.user_data['mb_sata_ports'] = ports
        await send_msg(
            update,
            f"✅ SATA-портов: **{ports}**\n\n"
            "🌀 *Количество разъёмов для вентиляторов (SYS_FAN / CHA_FAN) на MB:*\n"
            "Введите **целое** число от 1 до 10",
            None
        )
        return MB_FAN_HEADERS
    except ValueError:
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 2 до 12",
            parse_mode='Markdown'
        )
        return MB_SATA_PORTS


async def mb_fan_headers(update: Update, context: CallbackContext) -> int:
    text = update.message.text.strip()

    if not text.isdigit():
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 1 до 10",
            parse_mode='Markdown'
        )
        return MB_FAN_HEADERS

    try:
        fans = int(text)
        if fans < 1 or fans > 10:
            await update.message.reply_text(
                "❌ *Неверное количество!*\n\n"
                "Введите **целое** число от 1 до 10",
                parse_mode='Markdown'
            )
            return MB_FAN_HEADERS
        context.user_data['mb_fan_headers'] = fans
        await send_msg(
            update,
            f"✅ Вентиляторных разъёмов: **{fans}**\n\n"
            "🧠 *Тип вашей оперативной памяти:*\n"
            "Выберите: `DDR5`, `DDR4`, `DDR3`, `DDR2`",
            None
        )
        return RAM_TYPE
    except ValueError:
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 1 до 10",
            parse_mode='Markdown'
        )
        return MB_FAN_HEADERS


async def ram_type(update: Update, context: CallbackContext) -> int:
    ram = update.message.text.strip().upper()

    if ram not in ALL_RAM_TYPES[:4]:  # Только DDR5, DDR4, DDR3, DDR2
        await update.message.reply_text(
            "❌ *Неверный тип памяти!*\n\n"
            "Выберите один из вариантов:\n"
            "• `DDR5` (современные системы)\n"
            "• `DDR4` (актуальные системы)\n"
            "• `DDR3` (старые системы)\n"
            "• `DDR2` (очень старые системы)",
            parse_mode='Markdown'
        )
        return RAM_TYPE

    context.user_data['ram_type'] = ram
    await send_msg(
        update,
        f"✅ Тип RAM: **{ram}**\n\n"
        "📊 *Общий объём ОЗУ (GB):*\n"
        "Введите **целое** число от 1 до 128\n"
        "Пример: `4`, `8`, `16`, `32`, `64`, `128`",
        None
    )
    return RAM_SIZE


async def ram_size(update: Update, context: CallbackContext) -> int:
    text = update.message.text.strip()

    if not text.isdigit():
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 1 до 128 GB",
            parse_mode='Markdown'
        )
        return RAM_SIZE

    try:
        size = int(text)
        if size < 1 or size > 128:
            await update.message.reply_text(
                "❌ *Неверный объём памяти!*\n\n"
                "Введите **целое** число от 1 до 128 GB\n"
                "Стандартные значения: 1, 2, 4, 8, 16, 32, 64, 128",
                parse_mode='Markdown'
            )
            return RAM_SIZE
        context.user_data['ram_size'] = size

        gpu_examples = "\n".join([f"• {gpu}" for gpu in GPU_MODELS_DB[:15]])
        await send_msg(
            update,
            f"✅ Объём RAM: **{size} GB**\n\n"
            "🎮 *Модель видеокарты:*\n"
            f"Выберите модель из списка:\n{gpu_examples}\n\n"
            "Введите точное название модели из списка выше:",
            None
        )
        return GPU_MODEL
    except ValueError:
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 1 до 128",
            parse_mode='Markdown'
        )
        return RAM_SIZE


async def gpu_model(update: Update, context: CallbackContext) -> int:
    model = update.message.text.strip()

    model_found = None
    for gpu_model in GPU_MODELS_DB:
        if model.upper() == gpu_model.upper():
            model_found = gpu_model
            break

    if not model_found:
        suggestions = []
        model_upper = model.upper()

        for gpu_model in GPU_MODELS_DB:
            if model_upper in gpu_model.upper() or gpu_model.upper() in model_upper:
                suggestions.append(gpu_model)

        if suggestions:
            suggestions_text = "\n".join([f"• {s}" for s in suggestions[:10]])
            await update.message.reply_text(
                f"❌ *Модель не найдена!*\n\n"
                f"Возможно, вы имели в виду:\n{suggestions_text}\n\n"
                f"Введите точное название модели из списка:",
                parse_mode='Markdown'
            )
        else:
            examples = "\n".join([f"• {gpu}" for gpu in GPU_MODELS_DB[:20]])
            await update.message.reply_text(
                f"❌ *Неверная модель видеокарты!*\n\n"
                f"Выберите модель из списка (включая новейшие RTX 50 серии и AMD RX 8000):\n{examples}\n\n"
                f"Примеры: `RTX 5090`, `RTX 4070 SUPER`, `RX 8900 XTX`, `RX 7800 XT`, `ARC A770`\n\n"
                f"Введите точное название модели:",
                parse_mode='Markdown'
            )
        return GPU_MODEL

    context.user_data['gpu_model'] = model_found
    length = estimate_gpu_length(model_found)
    context.user_data['gpu_length_est'] = length

    await send_msg(
        update,
        f"✅ Модель GPU: **{model_found}**\n\n"
        f"📏 *Фактическая длина видеокарты (мм):*\n"
        f"ℹ️ Ориентировочно: **{length} мм**\n"
        f"Введите точное значение (можно десятичное, например: `254.5`):",
        None
    )
    return GPU_LENGTH


async def gpu_length(update: Update, context: CallbackContext) -> int:
    try:
        length = float(update.message.text.strip().replace(',', '.'))
        if length < 100 or length > 450:
            await update.message.reply_text(
                "❌ *Неверная длина!*\n\n"
                "Введите значение от 100.0 до 450.0 мм\n"
                "Можно использовать десятичные дроби: `254.5`, `305.2`",
                parse_mode='Markdown'
            )
            return GPU_LENGTH
        context.user_data['gpu_length'] = round(length, 3)
        await send_msg(
            update,
            f"✅ Длина GPU: **{round(length, 3)} мм**\n\n"
            "🔌 *Количество разъёмов питания на видеокарте (6+2 pin):*\n"
            "Введите **целое** число: `0`, `1`, `2`, `3` или `4`",
            None
        )
        return GPU_POWER_CONNECTORS
    except ValueError:
        await update.message.reply_text(
            "❌ *Введите число!*\n\n"
            "Введите длину в мм от 100.0 до 450.0\n"
            "Можно использовать десятичные дроби",
            parse_mode='Markdown'
        )
        return GPU_LENGTH


async def gpu_power_connectors(update: Update, context: CallbackContext) -> int:
    text = update.message.text.strip()

    if not text.isdigit():
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число: `0`, `1`, `2`, `3` или `4`",
            parse_mode='Markdown'
        )
        return GPU_POWER_CONNECTORS

    try:
        conns = int(text)
        if conns not in [0, 1, 2, 3, 4]:
            await update.message.reply_text(
                "❌ *Неверное количество!*\n\n"
                "Введите **целое** число: `0`, `1`, `2`, `3` или `4`",
                parse_mode='Markdown'
            )
            return GPU_POWER_CONNECTORS
        context.user_data['gpu_pcie_power'] = conns
        await send_msg(
            update,
            f"✅ Разъёмов на GPU: **{conns} × 6+2 pin**\n\n"
            "🔥 *TDP видеокарты (Вт):*\n"
            "Введите **целое** число от 50 до 600 Вт",
            None
        )
        return GPU_TDP
    except ValueError:
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число: 0, 1, 2, 3 или 4",
            parse_mode='Markdown'
        )
        return GPU_POWER_CONNECTORS


async def gpu_tdp(update: Update, context: CallbackContext) -> int:
    text = update.message.text.strip()

    if not text.isdigit():
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 50 до 600 Вт",
            parse_mode='Markdown'
        )
        return GPU_TDP

    try:
        tdp = int(text)
        if tdp < 50 or tdp > 600:
            await update.message.reply_text(
                "❌ *Неверное значение TDP!*\n\n"
                "Введите **целое** число от 50 до 600 Вт",
                parse_mode='Markdown'
            )
            return GPU_TDP
        context.user_data['gpu_tdp'] = tdp
        await send_msg(
            update,
            f"✅ TDP GPU: **{tdp} Вт**\n\n"
            "📦 *Максимальная длина видеокарты, поддерживаемая корпусом (мм):*\n"
            "Введите значение от 200.0 до 500.0 мм (можно десятичное)",
            None
        )
        return CASE_MAX_GPU_LENGTH
    except ValueError:
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 50 до 600",
            parse_mode='Markdown'
        )
        return GPU_TDP


async def case_max_gpu_length(update: Update, context: CallbackContext) -> int:
    try:
        length = float(update.message.text.strip().replace(',', '.'))
        if length < 200 or length > 500:
            await update.message.reply_text(
                "❌ *Неверная длина!*\n\n"
                "Введите значение от 200.0 до 500.0 мм",
                parse_mode='Markdown'
            )
            return CASE_MAX_GPU_LENGTH
        context.user_data['case_gpu_max'] = round(length, 3)
        await send_msg(
            update,
            f"✅ Макс. длина GPU в корпусе: **{round(length, 3)} мм**\n\n"
            "❄️ *Максимальная высота кулера процессора, допустимая в корпусе (мм):*\n"
            "Введите значение от 50.0 до 200.0 мм (можно десятичное)",
            None
        )
        return CASE_MAX_COOLER_HEIGHT
    except ValueError:
        await update.message.reply_text(
            "❌ *Введите число!*\n\n"
            "Введите число от 200.0 до 500.0",
            parse_mode='Markdown'
        )
        return CASE_MAX_GPU_LENGTH


async def case_max_cooler_height(update: Update, context: CallbackContext) -> int:
    try:
        height = float(update.message.text.strip().replace(',', '.'))
        if height < 50 or height > 200:
            await update.message.reply_text(
                "❌ *Неверная высота!*\n\n"
                "Введите значение от 50.0 до 200.0 мм",
                parse_mode='Markdown'
            )
            return CASE_MAX_COOLER_HEIGHT
        context.user_data['case_cooler_max'] = round(height, 3)
        await send_msg(
            update,
            f"✅ Макс. высота кулера: **{round(height, 3)} мм**\n\n"
            "⚡ *Мощность блока питания (Вт):*\n"
            "Введите **целое** число от 300 до 2000 Вт",
            None
        )
        return PSU_WATTAGE
    except ValueError:
        await update.message.reply_text(
            "❌ *Введите число!*\n\n"
            "Введите число от 50.0 до 200.0",
            parse_mode='Markdown'
        )
        return CASE_MAX_COOLER_HEIGHT


async def psu_wattage(update: Update, context: CallbackContext) -> int:
    text = update.message.text.strip()

    if not text.isdigit():
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 300 до 2000 Вт",
            parse_mode='Markdown'
        )
        return PSU_WATTAGE

    try:
        watt = int(text)
        if watt < 300 or watt > 2000:
            await update.message.reply_text(
                "❌ *Неверная мощность!*\n\n"
                "Введите **целое** число от 300 до 2000 Вт",
                parse_mode='Markdown'
            )
            return PSU_WATTAGE
        context.user_data['psu_wattage'] = watt
        await send_msg(
            update,
            f"✅ Мощность БП: **{watt} Вт**\n\n"
            "🔌 *Количество разъёмов PCIe 6+2 pin на блоке питания:*\n"
            "Введите **целое** число от 1 до 8",
            None
        )
        return PSU_PCIE_CONNECTORS
    except ValueError:
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 300 до 2000",
            parse_mode='Markdown'
        )
        return PSU_WATTAGE


async def psu_pcie_connectors(update: Update, context: CallbackContext) -> int:
    text = update.message.text.strip()

    if not text.isdigit():
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 1 до 8",
            parse_mode='Markdown'
        )
        return PSU_PCIE_CONNECTORS

    try:
        conns = int(text)
        if conns < 1 or conns > 8:
            await update.message.reply_text(
                "❌ *Неверное количество!*\n\n"
                "Введите **целое** число от 1 до 8",
                parse_mode='Markdown'
            )
            return PSU_PCIE_CONNECTORS
        context.user_data['psu_pcie_power'] = conns
        await send_msg(
            update,
            f"✅ PCIe-разъёмов на БП: **{conns}**\n\n"
            "❄️ *Максимальная рассеиваемая мощность кулера процессора (TDP, Вт):*\n"
            "Введите **целое** число от 65 до 500 Вт",
            None
        )
        return COOLER_TDP
    except ValueError:
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 1 до 8",
            parse_mode='Markdown'
        )
        return PSU_PCIE_CONNECTORS


async def cooler_tdp(update: Update, context: CallbackContext) -> int:
    text = update.message.text.strip()

    if not text.isdigit():
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 65 до 500 Вт",
            parse_mode='Markdown'
        )
        return COOLER_TDP

    try:
        tdp = int(text)
        if tdp < 65 or tdp > 500:
            await update.message.reply_text(
                "❌ *Неверное значение TDP!*\n\n"
                "Введите **целое** число от 65 до 500 Вт",
                parse_mode='Markdown'
            )
            return COOLER_TDP
        context.user_data['cooler_tdp'] = tdp
        await send_msg(
            update,
            f"✅ TDP кулера: **{tdp} Вт**\n\n"
            "📏 *Высота кулера (мм):*\n"
            "Введите значение от 30.0 до 200.0 мм (можно десятичное)",
            None
        )
        return COOLER_HEIGHT
    except ValueError:
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 65 до 500",
            parse_mode='Markdown'
        )
        return COOLER_TDP


async def cooler_height(update: Update, context: CallbackContext) -> int:
    try:
        height = float(update.message.text.strip().replace(',', '.'))
        if height < 30 or height > 200:
            await update.message.reply_text(
                "❌ *Неверная высота!*\n\n"
                "Введите значение от 30.0 до 200.0 мм",
                parse_mode='Markdown'
            )
            return COOLER_HEIGHT
        context.user_data['cooler_height'] = round(height, 3)
        await send_msg(
            update,
            f"✅ Высота кулера: **{round(height, 3)} мм**\n\n"
            "💾 *Количество SSD M.2 (NVMe), которые вы планируете установить:*\n"
            "Введите **целое** число от 0 до 8\n"
            "Рекомендуется минимум 1 накопитель для системы",
            None
        )
        return STORAGE_COUNT_SSD_M2
    except ValueError:
        await update.message.reply_text(
            "❌ *Введите число!*\n\n"
            "Введите число от 30.0 до 200.0",
            parse_mode='Markdown'
        )
        return COOLER_HEIGHT


async def storage_count_ssd_m2(update: Update, context: CallbackContext) -> int:
    text = update.message.text.strip()

    if not text.isdigit():
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 0 до 8",
            parse_mode='Markdown'
        )
        return STORAGE_COUNT_SSD_M2

    try:
        count = int(text)
        if count < 0 or count > 8:
            await update.message.reply_text(
                "❌ *Неверное количество!*\n\n"
                "Введите **целое** число от 0 до 8",
                parse_mode='Markdown'
            )
            return STORAGE_COUNT_SSD_M2
        context.user_data['ssd_m2_count'] = count
        await send_msg(
            update,
            f"✅ SSD M.2: **{count} шт.**\n\n"
            "💾 *Количество SSD 2.5\" (SATA):*\n"
            "Введите **целое** число от 0 до 6",
            None
        )
        return STORAGE_COUNT_SSD_SATA
    except ValueError:
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 0 до 8",
            parse_mode='Markdown'
        )
        return STORAGE_COUNT_SSD_M2


async def storage_count_ssd_sata(update: Update, context: CallbackContext) -> int:
    text = update.message.text.strip()

    if not text.isdigit():
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 0 до 6",
            parse_mode='Markdown'
        )
        return STORAGE_COUNT_SSD_SATA

    try:
        count = int(text)
        if count < 0 or count > 6:
            await update.message.reply_text(
                "❌ *Неверное количество!*\n\n"
                "Введите **целое** число от 0 до 6",
                parse_mode='Markdown'
            )
            return STORAGE_COUNT_SSD_SATA
        context.user_data['ssd_sata_count'] = count
        await send_msg(
            update,
            f"✅ SSD SATA: **{count} шт.**\n\n"
            "💾 *Количество HDD 3.5\" (SATA):*\n"
            "Введите **целое** число от 0 до 6\n"
            "⚠️ *Внимание:* Должен быть хотя бы один накопитель (M.2, SATA SSD или HDD)",
            None
        )
        return STORAGE_COUNT_HDD
    except ValueError:
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 0 до 6",
            parse_mode='Markdown'
        )
        return STORAGE_COUNT_SSD_SATA


async def storage_count_hdd(update: Update, context: CallbackContext) -> int:
    text = update.message.text.strip()

    if not text.isdigit():
        await update.message.reply_text(
            "❌ *Введите целое число!*\n\n"
            "Введите **целое** число от 0 до 6",
            parse_mode='Markdown'
        )
        return STORAGE_COUNT_HDD

    try:
        count = int(text)
        if count < 0 or count > 6:
            await update.message.reply_text(
                "❌ *Неверное количество!*\n\n"
                "Введите **целое** число от 0 до 6",
                parse_mode='Markdown'
            )
            return STORAGE_COUNT_HDD
        context.user_data['hdd_count'] = count

        ssd_m2 = context.user_data.get('ssd_m2_count', 0)
        ssd_sata = context.user_data.get('ssd_sata_count', 0)
        hdd = count

        if ssd_m2 == 0 and ssd_sata == 0 and hdd == 0:
            await update.message.reply_text(
                "⚠️ *Внимание!*\n\n"
                "Вы не указали ни одного накопителя.\n"
                "Для работы системы необходим хотя бы один накопитель:\n"
                "• SSD M.2 (рекомендуется для системы)\n"
                "• SSD 2.5\" SATA\n"
                "• HDD 3.5\"\n\n"
                "Введите количество HDD 3.5\" еще раз или 0 если передумаете:",
                parse_mode='Markdown'
            )
            return STORAGE_COUNT_HDD

        errors = []
        warnings = []
        recommendations = []

        # 1. Сокет CPU ↔ MB
        cpu_s = context.user_data['cpu_socket']
        mb_s = context.user_data['mb_socket']
        if cpu_s != mb_s:
            errors.append(f"❌ Сокет процессора ({cpu_s}) не совпадает с сокетом материнской платы ({mb_s})")
        else:
            warnings.append(f"✅ Сокеты совпадают: {cpu_s}")

        # 2. Чипсет ↔ сокет (базовая проверка)
        chipset = context.user_data['mb_chipset']
        warnings.append(f"✅ Чипсет: {chipset}")

        # 3. RAM тип ↔ MB поддержка
        ram_type = context.user_data['ram_type']
        mb_ddr = context.user_data['mb_ddr']
        if ram_type not in mb_ddr and not any(ram_type in v for v in MEMORY_SUPPORT_VARIANTS):
            errors.append(f"❌ RAM {ram_type} может быть несовместима с MB (поддерживает: {mb_ddr})")
        else:
            warnings.append(f"✅ RAM {ram_type} → MB {mb_ddr}")

        # 4. Объём RAM
        ram_size = context.user_data['ram_size']
        if ram_size < 8:
            recommendations.append(f"⚠️ Объём RAM {ram_size} GB маловат для современных систем (рекомендуется 16+ GB)")
        elif ram_size >= 64:
            warnings.append(f"✅ Большой объём RAM: {ram_size} GB")

        # 5. GPU длина ↔ корпус
        gpu_len = context.user_data['gpu_length']
        case_gpu_max = context.user_data['case_gpu_max']
        if gpu_len > case_gpu_max:
            errors.append(f"❌ Видеокарта ({gpu_len} мм) не поместится в корпус (макс. {case_gpu_max} мм)")
        elif gpu_len > case_gpu_max * 0.9:
            warnings.append(f"⚠️ Видеокарта ({gpu_len} мм) впритык к максимальной длине ({case_gpu_max} мм)")
        else:
            warnings.append(f"✅ GPU длина: {gpu_len} мм → корпус {case_gpu_max} мм")

        # 6. Высота кулера ↔ корпус
        cooler_h = context.user_data['cooler_height']
        case_cooler_max = context.user_data['case_cooler_max']
        if cooler_h > case_cooler_max:
            errors.append(f"❌ Кулер ({cooler_h} мм) не поместится в корпус (макс. {case_cooler_max} мм)")
        else:
            warnings.append(f"✅ Кулер: {cooler_h} мм → корпус {case_cooler_max} мм")

        # 7. Питание GPU ↔ БП
        gpu_pcie = context.user_data['gpu_pcie_power']
        psu_pcie = context.user_data['psu_pcie_power']
        if psu_pcie < gpu_pcie:
            errors.append(f"❌ На БП недостаточно PCIe-разъёмов: нужно {gpu_pcie}, есть {psu_pcie}")
        else:
            warnings.append(f"✅ PCIe разъёмы: GPU {gpu_pcie} → БП {psu_pcie}")

        # 8. TDP CPU ↔ кулер
        cpu_tdp = context.user_data['cpu_tdp']
        cooler_tdp = context.user_data['cooler_tdp']
        if cooler_tdp < cpu_tdp:
            errors.append(f"❌ Кулер слабый: TDP {cooler_tdp} Вт < процессора {cpu_tdp} Вт")
        elif cooler_tdp < cpu_tdp * 1.2:
            warnings.append(f"⚠️ Кулер на пределе: {cooler_tdp} Вт для CPU {cpu_tdp} Вт")
        else:
            warnings.append(f"✅ Охлаждение: CPU {cpu_tdp} Вт → кулер {cooler_tdp} Вт")

        # 9. Общее потребление ↔ БП
        gpu_tdp = context.user_data['gpu_tdp']
        total_power = cpu_tdp + gpu_tdp + 50  # +50Вт для остального
        psu_watt = context.user_data['psu_wattage']

        if psu_watt < total_power:
            errors.append(f"❌ БП слишком слабый: {psu_watt} Вт < минимально требуемых {total_power} Вт")
        elif psu_watt < total_power * 1.3:
            warnings.append(f"⚠️ БП на пределе: {psu_watt} Вт при нагрузке ~{total_power} Вт")
        else:
            warnings.append(f"✅ Мощность БП: {psu_watt} Вт → нагрузка ~{total_power} Вт")

        # 10. M.2 NVMe ↔ слоты
        ssd_m2 = context.user_data['ssd_m2_count']
        mb_m2 = context.user_data['mb_m2_slots']
        if ssd_m2 > mb_m2:
            errors.append(f"❌ Не хватает M.2 слотов: нужно {ssd_m2}, есть {mb_m2}")
        elif ssd_m2 == mb_m2:
            warnings.append(f"⚠️ Все M.2 слоты заняты: {ssd_m2}/{mb_m2}")
        else:
            warnings.append(f"✅ M.2: {ssd_m2} шт → {mb_m2} слотов")

        # 11. SATA ↔ порты
        sata_devs = context.user_data['ssd_sata_count'] + context.user_data['hdd_count']
        mb_sata = context.user_data['mb_sata_ports']
        if sata_devs > mb_sata:
            errors.append(f"❌ Не хватает SATA-портов: нужно {sata_devs}, есть {mb_sata}")
        elif sata_devs == mb_sata:
            warnings.append(f"⚠️ Все SATA порты заняты: {sata_devs}/{mb_sata}")
        else:
            warnings.append(f"✅ SATA: {sata_devs} шт → {mb_sata} портов")

        # 12. Накопители
        if ssd_m2 == 0 and ssd_sata == 0 and hdd > 0:
            recommendations.append("💡 Рекомендуется добавить SSD для системы (ускорит загрузку и работу)")
        elif ssd_m2 > 0 or ssd_sata > 0:
            warnings.append("✅ SSD накопитель присутствует")

        # Формирование отчёта
        if errors:
            text = "❌ *ПРОБЛЕМЫ С СОВМЕСТИМОСТЬЮ*\n\n"
            text += "📊 *Статус проверки:*\n"
            for warn in warnings:
                text += f"{warn}\n"

            text += "\n❗ *Критические ошибки:*\n"
            for i, err in enumerate(errors, 1):
                text += f"{i}. {err}\n"

            if recommendations:
                text += "\n💡 *Рекомендации:*\n"
                for rec in recommendations:
                    text += f"• {rec}\n"

            text += "\n🛠️ *Действия:*\n"
            text += "1. Исправьте выявленные проблемы\n"
            text += "2. Перепроверьте спецификации компонентов\n"
            text += "3. Проконсультируйтесь с продавцом\n"
        else:
            text = "✅ *СБОРКА СОВМЕСТИМА*\n\n"
            text += "🎉 Все основные проверки пройдены!\n\n"
            text += "📋 *Результаты проверки:*\n"
            for warn in warnings:
                text += f"{warn}\n"

            if recommendations:
                text += "\n💡 *Рекомендации для улучшения:*\n"
                for rec in recommendations:
                    text += f"• {rec}\n"

            text += "\n📊 *Сводка конфигурации:*\n"
            text += f"• **CPU:** {cpu_s}, {cpu_tdp} Вт\n"
            text += f"• **Материнка:** {chipset}, {mb_socket}\n"
            text += f"• **RAM:** {ram_type} {ram_size} GB\n"
            text += f"• **GPU:** {context.user_data['gpu_model']}, {gpu_tdp} Вт\n"
            text += f"• **БП:** {psu_watt} Вт, {psu_pcie} PCIe\n"
            text += f"• **Корпус:** GPU до {case_gpu_max} мм, кулер до {case_cooler_max} мм\n"
            text += f"• **Накопители:** {ssd_m2} M.2 + {ssd_sata} SATA SSD + {hdd} HDD\n\n"

            text += "⚠️ *Важно:*\n"
            text += "• Проверьте физические размеры в корпусе\n"
            text += "• Убедитесь в наличии всех кабелей\n"
            text += "• Проверьте совместимость на сайтах производителей\n"

        await send_msg(update, text, main_menu())
        return ConversationHandler.END

    except Exception as e:
        log.error(f"Ошибка при проверке: {e}")
        await update.message.reply_text(
            "❌ *Ошибка обработки!*\n\n"
            "Введите **целое** число от 0 до 6",
            parse_mode='Markdown'
        )
        return STORAGE_COUNT_HDD



async def show_guide(update: Update, context: CallbackContext):
    query = update.callback_query
    await query.answer()

    guide_text = """
📖 ПОЛНЫЙ ГАЙД ПО СБОРКЕ ПК: ОТ А ДО Я

🛠️ ШАГ 4: ПРОЦЕСС СБОРКИ (ПОДРОБНЫЙ РАЗБОР)

🛠️ 4.1 ПОДГОТОВКА К РАБОТЕ

Что нужно приготовить:
1. Рабочее место: Чистый стол с хорошим освещением
2. Инструменты:
   • Крестообразная отвертка PH2
   • Антистатический браслет (обязательно!)
   • Пинцет для мелких деталей
   • Фонарик или настольная лампа
   • Кабельные стяжки (от 10-15 штук)

⚡ 4.2 АНТИСТАТИЧЕСКИЕ МЕРЫ

Правила безопасности:
1. Наденьте антистатический браслет
2. Работайте в хлопчатобумажной одежде
3. Не ставьте компоненты на ковры
4. Перед прикосновением дотроньтесь до заземленного металла

💡 4.3 ПРЕДВАРИТЕЛЬНАЯ СБОРКА (ВНЕ КОРПУСА)

Рекомендуемый порядок:
1. Установка процессора в сокет материнской платы
2. Установка оперативной памяти
3. Установка системы охлаждения процессора
4. Подключение питания материнской платы
5. Тестовый запуск вне корпуса

📦 4.4 УСТАНОВКА В КОРПУС

1. Подготовка корпуса
2. Установка блока питания
3. Установка материнской платы
4. Установка накопителей

🔌 4.5 ПОДКЛЮЧЕНИЕ ПРОВОДОВ

Фронтальная панель корпуса:
• PWR_SW - кнопка включения
• RESET_SW - кнопка перезагрузки
• HDD_LED - индикатор активности диска
• PWR_LED - индикатор питания

🎮 4.6 УСТАНОВКА ВИДЕОКАРТЫ

1. Снимите заглушки
2. Откройте защелку слота PCIe
3. Вставьте видеокарту до щелчка
4. Закрепите винтом
5. Подключите питание

🌀 4.7 КАБЕЛЬ-МЕНЕДЖМЕНТ

Правильная укладка проводов:
1. Используйте стяжки
2. Группируйте кабели
3. Не пережимайте провода
4. Стремитесь к эстетике

⚡ 4.8 ПЕРВОЕ ВКЛЮЧЕНИЕ

Что должно произойти:
• Загорятся индикаторы
• Закрутятся вентиляторы
• Появится логотип материнской платы
• Начнется процесс POST

🔧 4.9 ВХОД В BIOS/UEFI

Клавиши для входа:
• DEL - большинство плат
• F2 - ASUS, некоторые другие
• F12 - выбор загрузочного устройства

⚙️ 4.10 НАСТРОЙКА BIOS

Основные настройки:
1. Включить XMP/DOCP для оперативной памяти
2. Настроить приоритет загрузки
3. Настроить вентиляторы
4. Сохранить настройки

💿 4.11 УСТАНОВКА ОС

Создание загрузочной флешки:
1. Скачайте Media Creation Tool
2. Вставьте флешку 8+ ГБ
3. Создайте установочный носитель

🔄 4.12 УСТАНОВКА ДРАЙВЕРОВ

Порядок установки:
1. Материнская плата (чипсет, аудио, сеть)
2. Видеокарта
3. Периферия
4. Перезагрузите компьютер

📊 4.13 ТЕСТИРОВАНИЕ

Программы для тестирования:
• HWMonitor - мониторинг температуры
• Prime95 - тест стабильности CPU
• FurMark - тест стабильности GPU
• CrystalDiskMark - тест дисков

🛠️ 4.14 ФИНАЛЬНЫЕ НАСТРОЙКИ

1. Обновите Windows
2. Настройте электропитание
3. Отключите ненужные службы
4. Создайте точку восстановления

✅ 4.15 ПРОВЕРКА РАБОТОСПОСОБНОСТИ

Что должно работать:
• Все USB порты
• Аудиовыходы
• Сеть
• Вентиляторы
• Накопители

⚠️ 4.16 РЕШЕНИЕ ПРОБЛЕМ

Если ПК не включается:
1. Проверьте кабель питания
2. Проверьте выключатель на БП
3. Проверьте кнопку POWER

🎉 4.17 ЗАВЕРШЕНИЕ СБОРКИ

1. Установите боковую крышку
2. Протрите корпус
3. Уберите рабочее место
4. Сохраните упаковку и чеки

💡 СОВЕТЫ:
• Не торопитесь
• Делайте перерывы
• Смотрите видео-туториалы
• Сохраняйте гарантийные талоны

Теперь ваш ПК готов к работе! 🚀
"""

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Назад", callback_data='back')]
    ])

    await send_msg(update, guide_text, keyboard)



async def show_tips(update: Update, context: CallbackContext):
    query = update.callback_query
    await query.answer()

    tips_text = """
💡 СОВЕТЫ ПО СБОРКЕ ПК

🎯 Общие советы:

1. *Не экономьте на блоке питания* - плохой БП может испортить все компоненты
2. *Соотношение цена/производительность* - после определенной суммы прирост минимален
3. *Баланс компонентов* - не ставьте слабый процессор с мощной видеокартой
4. *Планируйте апгрейд* - оставляйте место для улучшений

⚙️ Процессор:
• Для игр важна частота, для работы - количество ядер
• Процессоры с суффиксом "F" (Intel) не имеют встроенной графики
• У AMD обращайте внимание на кэш (X3D модели лучше для игр)
• Не переплачивайте за топовые модели, если не занимаетесь рендерингом

🖥️ Материнская плата:
• Более дорогая плата не даст прироста производительности
• Обращайте внимание на систему питания процессора (VRM)
• Проверьте, сколько слотов M.2 и SATA портов
• Встроенный Wi-Fi удобен, но можно добавить отдельным адаптером

💾 Оперативная память:
• Двухканальный режим (2 модуля) быстрее одного
• Частота важна, но не критична (разница 5-10% в играх)
• Тайминги (CL) тоже влияют на производительность
• Проверьте QVL список на сайте производителя материнки

🎮 Видеокарта:
• Длина карты - самая частая проблема совместимости
• Мощность карты влияет на выбор блока питания
• Система охлаждения важна для тихой работы
• Новые модели выходят каждый год, цены на старые падают

⚡ Блок питания:
• Мощность = (TDP CPU + TDP GPU) × 1.5 + 100 Вт запас
• Сертификат 80 PLUS Bronze - минимум, Gold - оптимально
• Модульные БП удобнее для кабель-менеджмента
• Известные бренды: Seasonic, Corsair, be quiet!, Super Flower

📦 Корпус:
• Размер должен соответствовать материнской плате
• Проверьте максимальную длину видеокарты
• Хорошая вентиляция = более низкие температуры
• Пылевые фильтры упрощают обслуживание

❄️ Охлаждение:
• Температура процессора под нагрузкой должна быть 60-80°C
• Кулер должен справляться с TDP процессора
• Термопаста наносится тонким слоем (рисунок "X" или точка)
• Водяное охлаждение эффективнее, но дороже

💾 Накопители:
• SSD M.2 NVMe - лучший выбор для системы
• HDD подходит для хранения больших файлов
• Объём SSD: 500 ГБ минимум, 1 ТБ комфортно
• Проверьте скорость чтения/записи

🔧 Сборка:
1. Собирайте на столе, а не на полу
2. Используйте антистатический браслет
3. Сначала протестируйте вне корпуса
4. Не затягивайте винты слишком сильно
5. Укладывайте провода аккуратно

🛠️ После сборки:
1. Обновите BIOS материнской платы
2. Установите все драйверы с официальных сайтов
3. Настройте профиль вентиляторов
4. Протестируйте температуру под нагрузкой

💰 Когда покупать:
• Черная пятница (конец ноября)
• Новогодние распродажи
• Летом цены обычно ниже
• При выходе новых моделей старые дешевеют

❌ Частые ошибки:
1. Несовместимость сокетов
2. Видеокарта не помещается в корпус
3. Недостаточно разъёмов питания
4. Плохой воздушный поток в корпусе
5. Экономия на блоке питания

✅ Проверка перед покупкой:
1. Совместимость сокетов CPU и материнки
2. Длина видеокарты и размер корпуса
3. Достаточно ли разъёмов питания
4. Поместится ли кулер в корпус
5. Хватит ли портов SATA/M.2

📊 Бюджетное распределение (игровой ПК 100к ₽):
• Видеокарта: 40-50к ₽ (40-50%)
• Процессор: 20-25к ₽ (20-25%)
• Материнка: 10-15к ₽ (10-15%)
• Остальное: 15-25к ₽ (15-25%)

🔍 Полезные сайты:
• YouTube - обзоры и сборки
• DNS/Citilink - цены и наличие

🌟 Золотые правила:
1. Изучайте отзывы перед покупкой
2. Проверяйте гарантию
3. Сохраняйте чеки и коробки
4. Не бойтесь спрашивать совета
5. Начинайте с простых сборок

Удачной сборки! 🖥️✨
"""

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Назад", callback_data='back')]
    ])

    await send_msg(update, tips_text, keyboard)


async def go_back(update: Update, context: CallbackContext):
    await start(update, context)


def main():
    TOKEN = '7782340186:AAErwb-buz3FwhMBOoZZTiT1ZAZwpkfwIJE'
    try:
        req = HTTPXRequest(connect_timeout=30.0, read_timeout=30.0, write_timeout=30.0)
        app = Application.builder().token(TOKEN).request(req).build()

        compat_conv = ConversationHandler(
            entry_points=[CallbackQueryHandler(check_compat_start, pattern='^check_compat$')],
            states={
                CPU_SOCKET: [MessageHandler(filters.TEXT & ~filters.COMMAND, cpu_socket)],
                CPU_TDP: [MessageHandler(filters.TEXT & ~filters.COMMAND, cpu_tdp)],
                MB_SOCKET: [MessageHandler(filters.TEXT & ~filters.COMMAND, mb_socket)],
                MB_CHIPSET: [MessageHandler(filters.TEXT & ~filters.COMMAND, mb_chipset)],
                MB_DDR: [MessageHandler(filters.TEXT & ~filters.COMMAND, mb_ddr)],
                MB_M2_SLOTS: [MessageHandler(filters.TEXT & ~filters.COMMAND, mb_m2_slots)],
                MB_SATA_PORTS: [MessageHandler(filters.TEXT & ~filters.COMMAND, mb_sata_ports)],
                MB_FAN_HEADERS: [MessageHandler(filters.TEXT & ~filters.COMMAND, mb_fan_headers)],
                RAM_TYPE: [MessageHandler(filters.TEXT & ~filters.COMMAND, ram_type)],
                RAM_SIZE: [MessageHandler(filters.TEXT & ~filters.COMMAND, ram_size)],
                GPU_MODEL: [MessageHandler(filters.TEXT & ~filters.COMMAND, gpu_model)],
                GPU_LENGTH: [MessageHandler(filters.TEXT & ~filters.COMMAND, gpu_length)],
                GPU_POWER_CONNECTORS: [MessageHandler(filters.TEXT & ~filters.COMMAND, gpu_power_connectors)],
                GPU_TDP: [MessageHandler(filters.TEXT & ~filters.COMMAND, gpu_tdp)],
                CASE_MAX_GPU_LENGTH: [MessageHandler(filters.TEXT & ~filters.COMMAND, case_max_gpu_length)],
                CASE_MAX_COOLER_HEIGHT: [MessageHandler(filters.TEXT & ~filters.COMMAND, case_max_cooler_height)],
                PSU_WATTAGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, psu_wattage)],
                PSU_PCIE_CONNECTORS: [MessageHandler(filters.TEXT & ~filters.COMMAND, psu_pcie_connectors)],
                COOLER_TDP: [MessageHandler(filters.TEXT & ~filters.COMMAND, cooler_tdp)],
                COOLER_HEIGHT: [MessageHandler(filters.TEXT & ~filters.COMMAND, cooler_height)],
                STORAGE_COUNT_SSD_M2: [MessageHandler(filters.TEXT & ~filters.COMMAND, storage_count_ssd_m2)],
                STORAGE_COUNT_SSD_SATA: [MessageHandler(filters.TEXT & ~filters.COMMAND, storage_count_ssd_sata)],
                STORAGE_COUNT_HDD: [MessageHandler(filters.TEXT & ~filters.COMMAND, storage_count_hdd)],
            },
            fallbacks=[CallbackQueryHandler(go_back, pattern='^back$')]
        )

        app.add_handler(CommandHandler("start", start))
        app.add_handler(compat_conv)
        app.add_handler(CallbackQueryHandler(show_guide, pattern='^guide$'))
        app.add_handler(CallbackQueryHandler(show_tips, pattern='^tips$'))
        app.add_handler(CallbackQueryHandler(go_back, pattern='^back$'))

        app.run_polling(poll_interval=2.0, timeout=30, drop_pending_updates=True)

    except Exception as e:
        log.error(f"Ошибка запуска: {e}")
        print(f"❌ {e}")


if __name__ == '__main__':
    main()