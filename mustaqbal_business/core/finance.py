"""
محرك الحسابات المالية والزكاة
"""

from datetime import date, datetime, timedelta
from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple
from collections import defaultdict
import math

from mustaqbal_business.models.dataclasses import Transaction, TransactionType, Goal, Member
from mustaqbal_business.constants import (
    SILVER_NISAB_GRAMS, GOLD_NISAB_GRAMS,
    SILVER_PRICE_PER_GRAM_MAD, GOLD_PRICE_PER_GRAM_MAD
)


@dataclass
class MonthlyStats:
    """إحصائيات شهرية"""
    year: int
    month: int
    income: float = 0.0
    expense: float = 0.0
    net: float = 0.0
    savings_rate: float = 0.0
    transaction_count: int = 0
    by_category: Dict[str, float] = None

    def __post_init__(self):
        if self.by_category is None:
            self.by_category = {}


@dataclass
class ZakatCalculation:
    """نتيجة حساب الزكاة"""
    total_assets: float = 0.0
    nisab_value: float = 0.0
    is_due: bool = False
    zakat_amount: float = 0.0
    breakdown: Dict[str, float] = None

    def __post_init__(self):
        if self.breakdown is None:
            self.breakdown = {}


@dataclass
class FinancialHealth:
    """مؤشرات الصحة المالية"""
    score: int = 0  # 0-100
    level: str = 'ضعيف'  # ضعيف، متوسط، جيد، ممتاز
    insights: List[str] = None
    recommendations: List[str] = None

    def __post_init__(self):
        if self.insights is None:
            self.insights = []
        if self.recommendations is None:
            self.recommendations = []


class FinanceCalculator:
    """
    محرك الحسابات المالية المتقدم
    """

    def __init__(self, transactions: List, goals: List,
                 members: List, settings: Dict):
        self.transactions = transactions
        self.goals = goals
        self.members = members
        self.settings = settings
        self.currency = settings.get('currency', 'MAD')
        self.salary_date = settings.get('salary_date', 25)
        self.salary_amount = settings.get('salary_amount', 0.0)

    def get_current_balance(self) -> float:
        """الرصيد الإجمالي الحالي"""
        balance = 0.0
        for t in self.transactions:
            if t.type == 'income':
                balance += t.amount
            else:
                balance -= t.amount
        return balance

    def get_monthly_stats(self, year: int = None, month: int = None) -> MonthlyStats:
        """إحصائيات شهر محدد"""
        if year is None or month is None:
            from datetime import date
            today = date.today()
            year, month = today.year, today.month

        monthly_txns = [
            t for t in self.transactions
            if t.date.startswith(f'{year}-{month:02d}')
        ]

        income = sum(t.amount for t in monthly_txns if t.type == 'income')
        expense = sum(t.amount for t in monthly_txns if t.type == 'expense')

        by_category = defaultdict(float)
        for t in monthly_txns:
            if t.type == 'expense':
                by_category[t.category] += t.amount

        savings_rate = 0.0
        if income > 0:
            savings_rate = ((income - expense) / income) * 100

        return MonthlyStats(
            year=year,
            month=month,
            income=income,
            expense=expense,
            net=income - expense,
            savings_rate=round(savings_rate, 1),
            transaction_count=len(monthly_txns),
            by_category=dict(by_category),
        )

    def get_last_n_months(self, n: int = 6) -> List[MonthlyStats]:
        """إحصائيات آخر N شهور"""
        from datetime import date
        today = date.today()
        stats = []
        for i in range(n):
            month = today.month - i
            year = today.year
            while month <= 0:
                month += 12
                year -= 1
            stats.append(self.get_monthly_stats(year, month))
        return list(reversed(stats))

    def get_days_to_salary(self) -> int:
        """الأيام المتبقية للراتب"""
        from datetime import date
        today = date.today()
        next_salary = date(today.year, today.month, self.salary_date)
        if next_salary <= today:
            # راتب الشهر القادم
            if today.month == 12:
                next_salary = date(today.year + 1, 1, self.salary_date)
            else:
                next_salary = date(today.year, today.month + 1, self.salary_date)

        delta = next_salary - today
        return max(0, delta.days)

    def calculate_zakat(self, silver_price: float = None, gold_price: float = None) -> ZakatCalculation:
        """
        حساب الزكاة الشرعية
        النصاب: الأدنى بين نصاب الذهب ونصاب الفضة
        """
        from mustaqbal_business.constants import SILVER_PRICE_PER_GRAM_MAD, GOLD_PRICE_PER_GRAM_MAD
        from mustaqbal_business.constants import SILVER_NISAB_GRAMS, GOLD_NISAB_GRAMS

        if silver_price is None:
            silver_price = SILVER_PRICE_PER_GRAM_MAD
        if gold_price is None:
            gold_price = GOLD_PRICE_PER_GRAM_MAD

        # الأصول الزكوية (النقود، الاستثمارات، السلع التجارية، الديون المستحقة)
        zakatable_assets = self.get_current_balance()

        # نصاب الفضة (الأقل عادةً)
        silver_nisab = SILVER_NISAB_GRAMS * silver_price
        gold_nisab = GOLD_NISAB_GRAMS * gold_price

        # نأخذ النصاب الأقل (الأكثر فائدة للفقير)
        nisab = min(silver_nisab, gold_nisab)

        is_due = zakatable_assets >= nisab
        zakat_amount = zakatable_assets * 0.025 if is_due else 0.0

        breakdown = {
            'النقد والرصيد': self.get_current_balance(),
            'نصاب الفضة': round(silver_nisab, 2),
            'نصاب الذهب': round(gold_nisab, 2),
            'النصاب المعتمد': round(nisab, 2),
            'نسبة الزكاة': '2.5%',
        }

        return ZakatCalculation(
            total_assets=zakatable_assets,
            nisab_value=nisab,
            is_due=is_due,
            zakat_amount=round(zakat_amount, 2),
            breakdown=breakdown,
        )

    def get_top_expense_categories(self, limit: int = 5, year: int = None, month: int = None) -> List[Tuple[str, float]]:
        """أعلى فئات المصروفات"""
        stats = self.get_monthly_stats(year, month)
        sorted_cats = sorted(stats.by_category.items(), key=lambda x: x[1], reverse=True)
        return sorted_cats[:limit]

    def get_expense_trend(self, months: int = 6) -> List[Tuple[str, float]]:
        """اتجاه المصروفات (للرسوم البيانية)"""
        stats = self.get_last_n_months(months)
        return [(f'{s.month:02d}/{s.year}', s.expense) for s in stats]

    def get_income_trend(self, months: int = 6) -> List[Tuple[str, float]]:
        """اتجاه الدخل"""
        stats = self.get_last_n_months(months)
        return [(f'{s.month:02d}/{s.year}', s.income) for s in stats]

    def calculate_financial_health(self) -> FinancialHealth:
        """تقييم الصحة المالية"""
        current_month = self.get_monthly_stats()
        last_3_months = self.get_last_n_months(3)

        score = 0
        insights = []
        recommendations = []

        # 1. معدل الادخار (30 نقطة)
        if current_month.income > 0:
            if current_month.savings_rate >= 20:
                score += 30
                insights.append('✅ معدل ادخار ممتاز (20%+)')
            elif current_month.savings_rate >= 10:
                score += 20
                insights.append('👍 معدل ادخار جيد (10-20%)')
                recommendations.append('حاول زيادة الادخار لـ 20%')
            elif current_month.savings_rate > 0:
                score += 10
                insights.append('⚠️ معدل ادخار منخفض (<10%)')
                recommendations.append('راجع المصروفات غير الضرورية')
            else:
                insights.append('🔴 مصروفات تفوق الدخل!')
                recommendations.append('عاجل: أوقف المصروفات غير الأساسية')

        # 2. الانتظام في التسجيل (15 نقطة)
        recent_txns = [t for t in self.transactions
                       if (date.today() - datetime.strptime(t.date, '%Y-%m-%d').date()).days <= 7]
        if len(recent_txns) >= 3:
            score += 15
            insights.append('📝 تسجيل منتظم للمعاملات')
        elif len(recent_txns) > 0:
            score += 8
        else:
            recommendations.append('سجل معاملاتك يومياً للوعي المالي')

        # 3. وجود أهداف مالية (15 نقطة)
        active_goals = [g for g in self.goals if not g.is_completed]
        if len(active_goals) >= 2:
            score += 15
            insights.append('🎯 أهداف مالية واضحة')
        elif len(active_goals) == 1:
            score += 8
        else:
            recommendations.append('أضف هدفاً مالياً (طوارئ، حج، استثمار)')

        # 4. صندوق الطوارئ (20 نقطة)
        emergency_goal = next((g for g in self.goals if g.category == 'emergency'), None)
        if emergency_goal and emergency_goal.progress_percent >= 50:
            score += 20
            insights.append('🛡️ صندوق طوارئ جيد')
        elif emergency_goal:
            score += 10
        else:
            recommendations.append('أنشئ هدف "صندوق طوارئ" بـ 3-6 أشهر مصروفات')

        # 5. الزكاة (10 نقاط)
        zakat = self.calculate_zakat()
        if zakat.is_due:
            score += 5
            insights.append('🕌 زكاة مستحقة - احرص على إخراجها')
            recommendations.append(f'زكاتك تقدر بـ {zakat.zakat_amount:.2f} {self.currency}')
        else:
            score += 10
            insights.append('💰 أصول دون النصاب حالياً')

        # 6. تنوع الدخل (10 نقاط)
        income_sources = set(t.category for t in self.transactions if t.type == 'income')
        if len(income_sources) >= 2:
            score += 10
            insights.append('💼 مصادر دخل متعددة')
        elif len(income_sources) == 1:
            recommendations.append('فكر في تنويع مصادر الدخل')

        # تحديد المستوى
        if score >= 80:
            level = 'ممتاز'
        elif score >= 60:
            level = 'جيد'
        elif score >= 40:
            level = 'متوسط'
        else:
            level = 'يحتاج تحسين'

        return FinancialHealth(
            score=min(100, score),
            level=level,
            insights=insights,
            recommendations=recommendations,
        )

    def generate_ai_insight(self) -> Dict[str, str]:
        """توليد رؤية ذكية واحدة"""
        health = self.calculate_financial_health()
        current = self.get_monthly_stats()
        zakat = self.calculate_zakat()

        insights_pool = []

        # إنفاق يفوق الدخل
        if current.expense > current.income and current.income > 0:
            insights_pool.append({
                'title': '⚠️ إنفاق يفوق الدخل',
                'text': f'مصروفات هذا الشهر ({current.expense:,.2f} {self.currency}) تجاوزت دخلك ({current.income:,.2f} {self.currency}). راجع البنود غير الضرورية فوراً.',
                'type': 'danger',
            })

        # معدل ادخار منخفض
        elif current.savings_rate < 10 and current.income > 0:
            insights_pool.append({
                'title': '📉 معدل ادخار منخفض',
                'text': f'معدل ادخارك {current.savings_rate:.1f}% فقط. القاعدة الذهبية: ادخر 20% على الأقل. حاول تقليل المصروفات المتغيرة.',
                'type': 'warning',
            })

        # معدل ادخار ممتاز
        elif current.savings_rate >= 20:
            insights_pool.append({
                'title': '🎯 ممتاز! معدل ادخار صحي',
                'text': f'أنت تدخر {current.savings_rate:.1f}% من دخلك. استمر في هذا النهج وفكر في استثمار الفائض.',
                'type': 'success',
            })

        # أعلى فئة مصروفات
        top_cats = self.get_top_expense_categories(1)
        if top_cats and current.income > 0:
            cat, amount = top_cats[0]
            pct = (amount / current.income) * 100
            if pct > 30:
                cat_names = {
                    'food': 'الطعام', 'transport': 'التنقل', 'shopping': 'التسوق',
                    'bills': 'الفواتير', 'health': 'الصحة', 'education': 'التعليم'
                }
                insights_pool.append({
                    'title': f'📊 {cat_names.get(cat, cat)} يستهلك {pct:.0f}% من الدخل',
                    'text': f'هذا البند وحده ({amount:,.2f} {self.currency}) يشكل ثقلاً كبيراً. هل يمكن تحسينه أو إيجاد بديل أقل تكلفة؟',
                    'type': 'info',
                })

        # الزكاة مستحقة
        if zakat.is_due:
            insights_pool.append({
                'title': '🕌 الزكاة مستحقة',
                'text': f'بناءً على صافيك الحالي، زكاتك تقدر بـ {zakat.zakat_amount:,.2f} {self.currency}. احرص على إخراجها في وقتها.',
                'type': 'info',
            })

        # صندوق الطوارئ
        emergency_goal = next((g for g in self.goals if g.category == 'emergency'), None)
        if not emergency_goal:
            insights_pool.append({
                'title': '🛡️ لا يوجد صندوق طوارئ',
                'text': 'يُنصح بإنشاء هدف "صندوق طوارئ" يغطي 3-6 أشهر من المصروفات الأساسية.',
                'type': 'warning',
            })
        elif emergency_goal and emergency_goal.progress_percent < 50:
            insights_pool.append({
                'title': '🛡️ صندوق طوارئ غير مكتمل',
                'text': f'صندوق الطوارئ عند {emergency_goal.progress_percent:.0f}% فقط. اهدف لإكماله بسرعة.',
                'type': 'warning',
            })

        # نصيحة عامة
        if not insights_pool:
            insights_pool.append({
                'title': '💡 نصيحة اليوم',
                'text': 'سجل كل معاملة فوراً. الوعي بالإنفاق هو أول خطوة نحو الحرية المالية.',
                'type': 'info',
            })

        # اختيار عشوائي مع وزن للأهم
        import random
        return random.choice(insights_pool)