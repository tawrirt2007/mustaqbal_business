"""
مستقبل بيزنس (Mustaqbal Business) - نظام إدارة أعمال ذكي للتجار والحرفيين المغاربة
"""

__version__ = '1.0.0'
__author__ = 'محمد القادري'
__contact__ = '06 80 89 83 84'
__location__ = 'حي العراسي رقم 94 - الناظور، المغرب'
__copyright__ = '© 2025 جميع الحقوق محفوظة'
__license__ = 'Proprietary - جميع الحقوق محفوظة للمطور'

# تصدير الوحدات الرئيسية
from .main import MustaqbalBusinessApp
from .constants import (
    THEME_COLORS, DEFAULT_SETTINGS, SUPPORTED_CURRENCIES,
    MOROCCO_CITIES, MOROCCO_HOLIDAYS, MOROCCO_HIJRI_HOLIDAYS,
    ROLE_PERMISSIONS, STORAGE_KEY, SETTINGS_KEY,
    SILVER_NISAB_GRAMS, GOLD_NISAB_GRAMS,
    SILVER_PRICE_PER_GRAM_MAD, GOLD_PRICE_PER_GRAM_MAD,
)

__all__ = [
    'MustaqbalBusinessApp',
    'THEME_COLORS', 'DEFAULT_SETTINGS', 'SUPPORTED_CURRENCIES',
    'MOROCCO_CITIES', 'MOROCCO_HOLIDAYS', 'MOROCCO_HIJRI_HOLIDAYS',
    'ROLE_PERMISSIONS', 'STORAGE_KEY', 'SETTINGS_KEY',
    'SILVER_NISAB_GRAMS', 'GOLD_NISAB_GRAMS',
    'SILVER_PRICE_PER_GRAM_MAD', 'GOLD_PRICE_PER_GRAM_MAD',
]