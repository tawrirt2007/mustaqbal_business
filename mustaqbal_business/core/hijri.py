"""
تقويم هجري كامل مع التحويل بين الميلادي والهجري
+ العطل المغربية الرسمية (ثابتة وهجرية)
"""

from datetime import date, datetime, timedelta
from dataclasses import dataclass
from typing import Optional, Tuple, List
import math


@dataclass
class HijriDate:
    """تاريخ هجري"""
    year: int
    month: int
    day: int

    def __str__(self) -> str:
        return f'{self.day:02d}/{self.month:02d}/{self.year:04d}'

    def to_arabic(self) -> str:
        months = [
            'محرم', 'صفر', 'ربيع الأول', 'ربيع الآخر',
            'جمادى الأولى', 'جمادى الآخرة', 'رجب', 'شعبان',
            'رمضان', 'شوال', 'ذو القعدة', 'ذو الحجة'
        ]
        return f'{self.day} {months[self.month - 1]} {self.year} هـ'


# بداية التقويم الهجري (1 محرم 1 هـ = 19 يوليو 622 م)
HIJRI_EPOCH = date(622, 7, 19)

# أسماء الشهور
HIJRI_MONTHS = [
    'محرم', 'صفر', 'ربيع الأول', 'ربيع الآخر',
    'جمادى الأولى', 'جمادى الآخرة', 'رجب', 'شعبان',
    'رمضان', 'شوال', 'ذو القعدة', 'ذو الحجة'
]

# أيام الشهور الهجرية (سنة كبيسة = 355 يوم، عادية = 354)
HIJRI_MONTH_DAYS_COMMON = [30, 29, 30, 29, 30, 29, 30, 29, 30, 29, 30, 29]
HIJRI_MONTH_DAYS_LEAP = [30, 29, 30, 29, 30, 29, 30, 29, 30, 29, 30, 30]


def is_hijri_leap_year(year: int) -> bool:
    """التحقق من سنة هجرية كبيسة (دورة 30 سنة)"""
    # السنوات الكبيسة في الدورة: 2, 5, 7, 10, 13, 16, 18, 21, 24, 26, 29
    leap_years = {2, 5, 7, 10, 13, 16, 18, 21, 24, 26, 29}
    return (year % 30) in leap_years


def hijri_year_days(year: int) -> int:
    """عدد أيام السنة الهجرية"""
    return 355 if is_hijri_leap_year(year) else 354


def hijri_month_days(year: int, month: int) -> int:
    """أيام الشهر الهجري"""
    if month == 12 and is_hijri_leap_year(year):
        return 30
    return HIJRI_MONTH_DAYS_COMMON[month - 1]


def gregorian_to_hijri(d: date) -> HijriDate:
    """تحويل ميلادي إلى هجري (خوارزمية دقيقة)"""
    # الأيام منذ بداية التقويم الهجري
    delta = d - HIJRI_EPOCH
    days = delta.days

    if days < 0:
        raise ValueError('التاريخ قبل بداية التقويم الهجري')

    # تقدير السنة
    year = int((days * 30 + 10646) / 10631)
    if year < 1:
        year = 1

    # البحث عن السنة الصحيحة
    while True:
        year_start = hijri_to_gregorian(HijriDate(year, 1, 1))
        if year_start > d:
            year -= 1
        else:
            next_year_start = hijri_to_gregorian(HijriDate(year + 1, 1, 1))
            if next_year_start <= d:
                year += 1
            else:
                break

    # إيجاد الشهر واليوم
    year_start = hijri_to_gregorian(HijriDate(year, 1, 1))
    day_of_year = (d - year_start).days + 1

    month = 1
    for m in range(1, 13):
        mdays = hijri_month_days(year, m)
        if day_of_year <= mdays:
            month = m
            break
        day_of_year -= mdays

    return HijriDate(year, month, day_of_year)


def hijri_to_gregorian(h: HijriDate) -> date:
    """تحويل هجري إلى ميلادي"""
    # حساب الأيام منذ بداية التقويم
    days = 0

    # إضافة أيام السنوات السابقة
    for y in range(1, h.year):
        days += hijri_year_days(y)

    # إضافة أيام الشهور السابقة في السنة الحالية
    for m in range(1, h.month):
        days += hijri_month_days(h.year, m)

    # إضافة الأيام
    days += h.day - 1

    return HIJRI_EPOCH + timedelta(days=days)


def get_hijri_month_name(month: int) -> str:
    """اسم الشهر الهجري"""
    if 1 <= month <= 12:
        return HIJRI_MONTHS[month - 1]
    return ''


def get_today_hijri() -> HijriDate:
    """التاريخ الهجري اليوم"""
    return gregorian_to_hijri(date.today())


def format_hijri_date(h: HijriDate) -> str:
    """تنسيق التاريخ الهجري بالعربي"""
    return f'{h.day} {get_hijri_month_name(h.month)} {h.year} هـ'


def get_hijri_month_range(year: int, month: int) -> Tuple[date, date]:
    """نطاق الشهر الهجري بالميلادي"""
    start = hijri_to_gregorian(HijriDate(year, month, 1))
    if month == 12:
        end = hijri_to_gregorian(HijriDate(year + 1, 1, 1)) - timedelta(days=1)
    else:
        end = hijri_to_gregorian(HijriDate(year, month + 1, 1)) - timedelta(days=1)
    return start, end


# ============================================================
# العطل المغربية الرسمية
# ============================================================

# عطل ثابتة (ميلادية)
MOROCCO_FIXED_HOLIDAYS = [
    (1, 1, 'رأس السنة الميلادية'),
    (1, 11, 'تقديم وثيقة الاستقلال'),
    (5, 1, 'عيد الشغل'),
    (7, 30, 'عيد العرش'),
    (8, 14, 'ذكرى استرجاع وادي الذهب'),
    (8, 20, 'ثورة الملك والشعب'),
    (8, 21, 'عيد الشباب'),
    (11, 6, 'المسيرة الخضراء'),
    (11, 18, 'عيد الاستقلال'),
]

# عطل دينية هجرية
MOROCCO_HIJRI_HOLIDAYS = [
    (1, 1, 'رأس السنة الهجرية'),
    (1, 10, 'عاشوراء'),
    (3, 12, 'المولد النبوي الشريف'),
    (7, 27, 'الإسراء والمعراج'),
    (9, 1, 'أول رمضان'),
    (9, 27, 'ليلة القدر (المتوقعة)'),
    (10, 1, 'عيد الفطر'),
    (10, 2, 'ثاني عيد الفطر'),
    (10, 3, 'ثالث عيد الفطر'),
    (12, 10, 'عيد الأضحى'),
    (12, 11, 'ثاني عيد الأضحى'),
    (12, 12, 'ثالث عيد الأضحى'),
]


@dataclass
class Holiday:
    """نموذج عطلة"""
    date: date
    name: str
    type: str  # 'fixed' أو 'hijri'
    hijri_date: str = ''


def get_morocco_holidays(year: int) -> List[Holiday]:
    """إرجاع قائمة عطل المغرب لسنة معينة مع التواريخ الميلادية"""
    holidays = []

    # عطل ثابتة
    for month, day, name in MOROCCO_FIXED_HOLIDAYS:
        try:
            holiday_date = date(year, month, day)
            h = gregorian_to_hijri(holiday_date)
            holidays.append(Holiday(
                date=holiday_date,
                name=name,
                type='fixed',
                hijri_date=h.to_arabic()
            ))
        except ValueError:
            pass

    # عطل هجرية - نحتاج لحساب التواريخ الميلادية المقابلة
    try:
        hijri_start = gregorian_to_hijri(date(year, 1, 1))
        hijri_end = gregorian_to_hijri(date(year, 12, 31))

        for h_year in range(hijri_start.year, hijri_end.year + 1):
            for h_month, h_day, name in MOROCCO_HIJRI_HOLIDAYS:
                try:
                    greg_date = hijri_to_gregorian(HijriDate(h_year, h_month, h_day))
                    if greg_date.year == year:
                        h = gregorian_to_hijri(greg_date)
                        holidays.append(Holiday(
                            date=greg_date,
                            name=name,
                            type='hijri',
                            hijri_date=h.to_arabic()
                        ))
                except ValueError:
                    pass
    except Exception:
        pass

    # ترتيب حسب التاريخ
    holidays.sort(key=lambda x: x.date)
    return holidays


def get_upcoming_holidays(days: int = 30) -> List[Holiday]:
    """العطل القادمة خلال الأيام المحددة"""
    today = date.today()
    holidays = get_morocco_holidays(today.year)
    # إضافة عطل السنة القادمة إذا كنا في نهاية السنة
    if today.month >= 11:
        holidays.extend(get_morocco_holidays(today.year + 1))

    upcoming = [h for h in holidays if h.date >= today]
    upcoming.sort(key=lambda x: x.date)
    return upcoming[:days]


def is_holiday_today() -> Optional[Holiday]:
    """التحقق مما إذا كان اليوم عطلة"""
    today = date.today()
    holidays = get_morocco_holidays(today.year)
    for h in holidays:
        if h.date == today:
            return h
    return None


# المناسبات الهجرية الثابتة (للاستخدام السريع)
HIJRI_EVENTS = {
    (1, 1): 'رأس السنة الهجرية',
    (1, 10): 'عاشوراء',
    (3, 12): 'المولد النبوي الشريف',
    (7, 27): 'الإسراء والمعراج',
    (9, 1): 'أول رمضان',
    (9, 27): 'ليلة القدر (المتوقعة)',
    (10, 1): 'عيد الفطر',
    (10, 2): 'ثاني عيد الفطر',
    (10, 3): 'ثالث عيد الفطر',
    (12, 10): 'عيد الأضحى',
    (12, 11): 'ثاني عيد الأضحى',
    (12, 12): 'ثالث عيد الأضحى',
}


def get_hijri_event(h: HijriDate) -> Optional[str]:
    """المناسبة الهجرية لهذا اليوم"""
    return HIJRI_EVENTS.get((h.month, h.day))


def get_upcoming_hijri_events(days: int = 30) -> List[Tuple[date, str]]:
    """المناسبات الهجرية القادمة"""
    today = date.today()
    events = []

    for i in range(days):
        d = today + timedelta(days=i)
        h = gregorian_to_hijri(d)
        event = get_hijri_event(h)
        if event:
            events.append((d, f'{event} ({format_hijri_date(h)})'))

    return events