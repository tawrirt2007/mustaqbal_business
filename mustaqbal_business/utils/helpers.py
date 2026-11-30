"""
دوال مساعدة مشتركة
"""

import os
import sys
from pathlib import Path
from datetime import date, datetime
from typing import Any, Dict, List, Optional
import re


def get_app_data_dir() -> Path:
    """مجلد بيانات التطبيق (متعدد المنصات)"""
    if sys.platform == 'android':
        # على أندرويد، استخدم الملفات الداخلية
        try:
            from android import activity  # type: ignore
            context = activity.getApplicationContext()
            files_dir = context.getFilesDir()
            return Path(files_dir.getAbsolutePath()) / 'mustaqbal_business'
        except Exception:
            pass
    elif sys.platform == 'ios':
        # على iOS (عبر Kivy iOS)
        return Path(os.environ.get('HOME', '/tmp')) / 'Documents' / 'mustaqbal_business'
    else:
        # سطح المكتب - استخدم مجلد البيانات المحلي
        if sys.platform == 'win32':
            base = Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData' / 'Local'))
        elif sys.platform == 'darwin':
            base = Path.home() / 'Library' / 'Application Support'
        else:  # Linux
            base = Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local' / 'share'))

        return base / 'mustaqbal_business'


def format_currency(amount: float, currency_code: str = 'MAD', show_symbol: bool = True) -> str:
    """تنسيق المبلغ بالعملة"""
    from mustaqbal_business.constants import SUPPORTED_CURRENCIES
    currency = SUPPORTED_CURRENCIES.get(currency_code, {'symbol': currency_code})
    symbol = currency['symbol'] if show_symbol else ''
    formatted = f'{amount:,.2f}'
    return f'{formatted} {symbol}' if show_symbol else formatted


def parse_currency(text: str, currency_code: str = 'MAD') -> float:
    """استخراج المبلغ من نص"""
    # إزالة الرموز والفواصل
    cleaned = re.sub(r'[^\d.,\-]', '', text)
    cleaned = cleaned.replace(',', '')
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def format_date_arabic(d: date) -> str:
    """تنسيق التاريخ بالعربي"""
    months = [
        'يناير', 'فبراير', 'مارس', 'إبريل', 'مايو', 'يونيو',
        'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'
    ]
    return f'{d.day} {months[d.month - 1]} {d.year}'


def format_datetime_arabic(dt: datetime) -> str:
    """تنسيق التاريخ والوقت بالعربي"""
    return f'{format_date_arabic(dt.date())} - {dt.strftime("%H:%M")}'


def get_relative_time_arabic(target: datetime, reference: datetime = None) -> str:
    """وقت نسبي بالعربي (منذ 5 دقائق، قبل ساعة، إلخ)"""
    if reference is None:
        reference = datetime.now()

    delta = reference - target
    seconds = delta.total_seconds()

    if seconds < 60:
        return 'الآن'
    elif seconds < 3600:
        mins = int(seconds / 60)
        return f'منذ {mins} دقيقة' if mins > 1 else 'منذ دقيقة'
    elif seconds < 86400:
        hours = int(seconds / 3600)
        return f'منذ {hours} ساعة' if hours > 1 else 'منذ ساعة'
    elif seconds < 604800:
        days = int(seconds / 86400)
        return f'منذ {days} يوم' if days > 1 else 'أمس'
    else:
        return format_date_arabic(target.date())


def normalize_arabic_text(text: str) -> str:
    """تطبيع النص العربي (إزالة التشكيل، توحيد الهمزات)"""
    # إزالة التشكيل
    text = re.sub(r'[ً-ٰٟ]', '', text)
    # توحيد الهمزات
    text = text.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ئ', 'ء').replace('ؤ', 'ء')
    # توحيد التاء المربوطة
    text = text.replace('ة', 'ه')
    # إزالة المسافات الزائدة
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def search_arabic(text: str, query: str) -> bool:
    """بحث في النص العربي (يتجاهل التشكيل والهمزات)"""
    norm_text = normalize_arabic_text(text)
    norm_query = normalize_arabic_text(query)
    return norm_query in norm_text


def get_greeting_arabic() -> str:
    """تحية حسب الوقت"""
    hour = datetime.now().hour
    if 5 <= hour < 12:
        return 'صباح الخير ☀️'
    elif 12 <= hour < 17:
        return 'مساء الخير 🌤️'
    elif 17 <= hour < 21:
        return 'مساء الخير 🌆'
    else:
        return 'ليلة سعيدة 🌙'


def validate_amount(text: str):
    """التحقق من صحة المبلغ"""
    try:
        amount = float(text.replace(',', ''))
        return amount >= 0, amount
    except ValueError:
        return False, 0.0


def chunk_list(lst: List, chunk_size: int) -> List[List]:
    """تقسيم قائمة إلى قطع"""
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]


def safe_get(d: Dict, *keys, default=None) -> Any:
    """جلب قيمة متداخلة بأمان"""
    current = d
    for key in keys:
        if isinstance(current, dict):
            current = current.get(key, default)
        else:
            return default
    return current if current is not None else default


def debounce(wait_ms: int):
    """ديكوريتور Debounce للأحداث"""
    def decorator(func):
        last_call = [0]

        def wrapper(*args, **kwargs):
            import time
            now = time.time() * 1000
            if now - last_call[0] >= wait_ms:
                last_call[0] = now
                return func(*args, **kwargs)
        return wrapper
    return decorator


def run_in_thread(func):
    """تشغيل دالة في خيط منفصل"""
    import threading
    def wrapper(*args, **kwargs):
        thread = threading.Thread(target=func, args=args, kwargs=kwargs, daemon=True)
        thread.start()
        return thread
    return wrapper