"""
معالجة النصوص العربية للعرض الصحيح في Kivy
يتطلب: arabic-reshaper, python-bidi
"""

import arabic_reshaper
from bidi.algorithm import get_display
from functools import lru_cache
from typing import Optional


@lru_cache(maxsize=1024)
def reshape_arabic(text: str, rtl: bool = True) -> str:
    """
    تشكيل النص العربي وعكس الاتجاه للعرض الصحيح
    يستخدم LRU cache للأداء
    """
    if not text:
        return ''

    try:
        # تشكيل الحروف (ربط الحروف)
        reshaped = arabic_reshaper.reshape(text)

        # تطبيق خوارزمية BiDi
        if rtl:
            display = get_display(reshaped)
        else:
            display = reshaped

        return display
    except Exception:
        return text


def reshape_arabic_rtl(text: str) -> str:
    """اختصار للنصوص RTL"""
    return reshape_arabic(text, rtl=True)


def reshape_arabic_ltr(text: str) -> str:
    """للنصوص LTR (أرقام، إنجليزي)"""
    return reshape_arabic(text, rtl=False)


class ArabicTextProcessor:
    """
    معالج نصوص عربي متقدم
    """

    def __init__(self):
        self._cache = {}

    def process(self, text: str, rtl: bool = True) -> str:
        """معالجة نص واحد"""
        return reshape_arabic(text, rtl)

    def process_batch(self, texts: list, rtl: bool = True) -> list:
        """معالجة دفعة"""
        return [self.process(t, rtl) for t in texts]

    def format_number(self, number: float, decimals: int = 2, arabic_numerals: bool = False) -> str:
        """تنسيق رقم مع خيار الأرقام العربية"""
        formatted = f'{number:,.{decimals}f}'

        if arabic_numerals:
            # تحويل للأرقام العربية-الهندية
            arabic_digits = '٠١٢٣٤٥٦٧٨٩'
            english_digits = '0123456789'
            trans = str.maketrans(english_digits, arabic_digits)
            formatted = formatted.translate(trans)

        return formatted

    def format_currency(self, amount: float, currency: str = 'د.م', decimals: int = 2) -> str:
        """تنسيق عملة مع تشكيل عربي"""
        formatted = self.format_number(amount, decimals)
        return f'{formatted} {currency}'

    def format_date(self, date_str: str, format_type: str = 'full') -> str:
        """تنسيق تاريخ بالعربي"""
        try:
            from datetime import datetime
            d = datetime.strptime(date_str, '%Y-%m-%d').date()

            months = [
                'يناير', 'فبراير', 'مارس', 'إبريل', 'مايو', 'يونيو',
                'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'
            ]

            if format_type == 'full':
                return f'{d.day} {months[d.month - 1]} {d.year}'
            elif format_type == 'short':
                return f'{d.day}/{d.month}/{d.year}'
            elif format_type == 'day_month':
                return f'{d.day} {months[d.month - 1]}'
            else:
                return date_str
        except Exception:
            return date_str

    def format_time(self, time_str: str) -> str:
        """تنسيق وقت (HH:MM)"""
        return time_str  # الأرقام لا تحتاج تشكيل

    def pluralize(self, count: int, singular: str, dual: str, plural: str) -> str:
        """جمع عربي صحيح"""
        if count == 1:
            return singular
        elif count == 2:
            return dual
        elif 3 <= count <= 10:
            return plural
        else:
            return plural  # للتبسيط


# مثيل عام
arabic_processor = ArabicTextProcessor()


def ar(text: str, rtl: bool = True) -> str:
    """اختصار سريع: ar('نص') -> نص مشكل"""
    return reshape_arabic(text, rtl)


def ar_num(number: float, decimals: int = 2, arabic: bool = False) -> str:
    """تنسيق رقم"""
    return arabic_processor.format_number(number, decimals, arabic)


def ar_currency(amount: float, currency: str = 'د.م', decimals: int = 2) -> str:
    """تنسيق عملة"""
    return arabic_processor.format_currency(amount, currency, decimals)