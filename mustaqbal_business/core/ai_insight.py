"""
محرك الذكاء الاصطناعي المحلي (On-Device AI)
تحليل أنماط الإنفاق، كشف الشذوذ، تنبؤات بسيطة - كلها تعمل أوفلاين
"""

from datetime import date, datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict
import statistics
import random

from mustaqbal_business.models.dataclasses import Transaction, Goal, Habit
from mustaqbal_business.core.finance import FinanceCalculator


class AIInsightEngine:
    """
    محرك رؤى ذكية يعمل محلياً 100%
    لا يرسل أي بيانات للخارج
    """

    def __init__(self, finance_calculator: FinanceCalculator):
        self.finance = finance_calculator
        self.transactions = finance_calculator.transactions
        self.goals = finance_calculator.goals
        self.settings = finance_calculator.settings

    def analyze_spending_patterns(self) -> Dict[str, Any]:
        """تحليل أنماط الإنفاق"""
        if not self.transactions:
            return {}

        expenses = [t for t in self.transactions if t.type == 'expense']
        if not expenses:
            return {}

        # تحليل حسب اليوم من الأسبوع
        weekday_spending = defaultdict(list)
        for t in expenses:
            try:
                d = datetime.strptime(t.date, '%Y-%m-%d')
                weekday_spending[d.weekday()].append(t.amount)
            except ValueError:
                continue

        avg_by_weekday = {}
        for day, amounts in weekday_spending.items():
            avg_by_weekday[day] = statistics.mean(amounts) if amounts else 0

        # أعلى يوم إنفاق
        peak_day = max(avg_by_weekday, key=avg_by_weekday.get) if avg_by_weekday else 0
        day_names = ['الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد']

        # تحليل حسب الفئة
        category_totals = defaultdict(float)
        category_counts = defaultdict(int)
        for t in expenses:
            category_totals[t.category] += t.amount
            category_counts[t.category] += 1

        # كشف الشذوذ (المعاملات الكبيرة غير المعتادة)
        amounts = [t.amount for t in expenses]
        if len(amounts) >= 5:
            mean_amt = statistics.mean(amounts)
            stdev_amt = statistics.stdev(amounts) if len(amounts) > 1 else 0
            threshold = mean_amt + 2 * stdev_amt
            outliers = [t for t in expenses if t.amount > threshold]
        else:
            outliers = []

        return {
            'peak_spending_day': day_names[peak_day] if peak_day < 7 else 'غير محدد',
            'peak_day_avg': round(avg_by_weekday.get(peak_day, 0), 2),
            'weekday_averages': {day_names[k]: round(v, 2) for k, v in avg_by_weekday.items()},
            'category_breakdown': dict(category_totals),
            'category_frequency': dict(category_counts),
            'outlier_transactions': [
                {'date': t.date, 'amount': t.amount, 'category': t.category, 'desc': t.description}
                for t in outliers[:5]
            ],
            'total_expenses': sum(category_totals.values()),
            'avg_transaction': round(statistics.mean(amounts), 2) if amounts else 0,
            'median_transaction': round(statistics.median(amounts), 2) if amounts else 0,
        }

    def predict_next_month_expense(self) -> Dict[str, Any]:
        """تنبؤ بسيط بمصروفات الشهر القادم"""
        monthly_stats = self.finance.get_last_n_months(6)
        if len(monthly_stats) < 2:
            return {'prediction': None, 'confidence': 'low'}

        expenses = [s.expense for s in monthly_stats]
        incomes = [s.income for s in monthly_stats]

        # متوسط متحرك بسيط
        avg_expense = statistics.mean(expenses)
        avg_income = statistics.mean(incomes) if incomes else 0

        # اتجاه (ترند)
        if len(expenses) >= 3:
            # انحدار خطي بسيط
            x = list(range(len(expenses)))
            y = expenses
            n = len(x)
            sum_x = sum(x)
            sum_y = sum(y)
            sum_xy = sum(x[i] * y[i] for i in range(n))
            sum_x2 = sum(xi * xi for xi in x)

            slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x) if (n * sum_x2 - sum_x * sum_x) != 0 else 0
            trend = 'increasing' if slope > 10 else 'decreasing' if slope < -10 else 'stable'
        else:
            trend = 'stable'

        # التنبؤ = متوسط + نصف الميل
        prediction = avg_expense + (slope * 0.5 if 'slope' in locals() else 0)

        return {
            'prediction': round(max(0, prediction), 2),
            'avg_expense': round(avg_expense, 2),
            'avg_income': round(avg_income, 2),
            'trend': trend,
            'confidence': 'medium' if len(monthly_stats) >= 3 else 'low',
            'suggested_budget': round(prediction * 1.1, 2),  # مع هامش 10%
        }

    def detect_anomalies(self) -> List[Dict[str, Any]]:
        """كشف السلوكيات غير الطبيعية"""
        anomalies = []
        expenses = [t for t in self.transactions if t.type == 'expense']

        if len(expenses) < 10:
            return anomalies

        # 1. معاملات متكررة بنفس المبلغ (اشتراكات محتملة)
        amount_counts = defaultdict(list)
        for t in expenses:
            amount_counts[round(t.amount, 2)].append(t)

        for amount, txns in amount_counts.items():
            if len(txns) >= 3:
                # التحقق من التواريخ (شهري تقريباً)
                dates = sorted([datetime.strptime(t.date, '%Y-%m-%d') for t in txns])
                intervals = [(dates[i+1] - dates[i]).days for i in range(len(dates)-1)]
                avg_interval = statistics.mean(intervals) if intervals else 0
                if 25 <= avg_interval <= 35:
                    anomalies.append({
                        'type': 'recurring_subscription',
                        'amount': amount,
                        'count': len(txns),
                        'avg_interval_days': round(avg_interval),
                        'last_date': dates[-1].strftime('%Y-%m-%d'),
                        'description': f'اشتراك محتمل: {amount} {self.finance.currency} كل {round(avg_interval)} يوم',
                    })

        # 2. إنفاق في أوقات غير معتادة (ليلاً)
        night_txns = [t for t in expenses
                      if 'T' in t.created_at and
                      0 <= datetime.fromisoformat(t.created_at.replace('Z', '+00:00')).hour <= 5]
        if len(night_txns) > len(expenses) * 0.15:
            anomalies.append({
                'type': 'night_spending',
                'count': len(night_txns),
                'percentage': round(len(night_txns) / len(expenses) * 100, 1),
                'description': f'إنفاق ليلي غير معتاد: {len(night_txns)} معاملة ({round(len(night_txns)/len(expenses)*100,1)}%)',
            })

        # 3. مصروفات تفوق الدخل لشهرين متتاليين
        monthly = self.finance.get_last_n_months(3)
        deficit_months = sum(1 for m in monthly if m.expense > m.income and m.income > 0)
        if deficit_months >= 2:
            anomalies.append({
                'type': 'consecutive_deficit',
                'months': deficit_months,
                'description': f'عجز مالي لـ {deficit_months} أشهر متتالية',
            })

        return anomalies

    def get_smart_suggestions(self) -> List[Dict[str, Any]]:
        """اقتراحات ذكية مخصصة"""
        suggestions = []
        patterns = self.analyze_spending_patterns()
        anomalies = self.detect_anomalies()
        current = self.finance.get_monthly_stats()

        # بناء صندوق طوارئ
        emergency_goal = next((g for g in self.goals if g.category == 'emergency'), None)
        if not emergency_goal:
            target = current.expense * 3  # 3 أشهر مصروفات
            suggestions.append({
                'type': 'create_emergency_fund',
                'priority': 'high',
                'title': '🛡️ أنشئ صندوق طوارئ',
                'description': f'هدف مقترح: {target:,.0f} {self.finance.currency} (3 أشهر مصروفات)',
                'action': 'create_goal',
                'params': {'title': 'صندوق طوارئ', 'target': target, 'category': 'emergency'},
            })

        # تقليل أعلى فئة إنفاق
        if patterns.get('category_breakdown'):
            top_cat = max(patterns['category_breakdown'], key=patterns['category_breakdown'].get)
            top_amt = patterns['category_breakdown'][top_cat]
            cat_names = {
                'food': 'الطعام', 'transport': 'التنقل', 'shopping': 'التسوق',
                'bills': 'الفواتير', 'health': 'الصحة', 'education': 'التعليم'
            }
            if top_amt > current.income * 0.3 and current.income > 0:
                suggestions.append({
                    'type': 'reduce_category',
                    'priority': 'high',
                    'title': f'📉 قلل إنفاق {cat_names.get(top_cat, top_cat)}',
                    'description': f'هذا البند ({top_amt:,.0f} {self.finance.currency}) يتجاوز 30% من الدخل',
                    'action': 'review_category',
                    'params': {'category': top_cat},
                })

        # مراجعة الاشتراكات
        for anomaly in anomalies:
            if anomaly['type'] == 'recurring_subscription':
                suggestions.append({
                    'type': 'review_subscription',
                    'priority': 'medium',
                    'title': '🔍 راجع اشتراكاتك',
                    'description': anomaly['description'],
                    'action': 'view_transactions',
                    'params': {'category': 'all', 'filter': 'recurring'},
                })

        # تنويع الدخل
        income_sources = set(t.category for t in self.transactions if t.type == 'income')
        if len(income_sources) <= 1:
            suggestions.append({
                'type': 'diversify_income',
                'priority': 'medium',
                'title': '💼 نوّع مصادر دخلك',
                'description': 'الاعتماد على مصدر دخل واحد مخاطرة. فكر في عمل حر، استثمار، أو مشروع جانبي.',
                'action': 'read_article',
                'params': {'topic': 'income_diversification'},
            })

        # الزكاة
        zakat = self.finance.calculate_zakat()
        if zakat.is_due:
            suggestions.append({
                'type': 'pay_zakat',
                'priority': 'high',
                'title': '🕌 أخرج زكاتك',
                'description': f'زكاتك مستحقة: {zakat.zakat_amount:,.2f} {self.finance.currency}',
                'action': 'create_zakat_transaction',
                'params': {'amount': zakat.zakat_amount},
            })

        # ترتيب حسب الأولوية
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        suggestions.sort(key=lambda x: priority_order.get(x['priority'], 3))

        return suggestions[:5]  # أعلى 5 اقتراحات

    def get_weekly_report(self) -> Dict[str, Any]:
        """تقرير أسبوعي"""
        week_ago = date.today() - timedelta(days=7)
        weekly_txns = [t for t in self.transactions
                       if datetime.strptime(t.date, '%Y-%m-%d').date() >= week_ago]

        income = sum(t.amount for t in weekly_txns if t.type == 'income')
        expense = sum(t.amount for t in weekly_txns if t.type == 'expense')

        by_category = defaultdict(float)
        for t in weekly_txns:
            if t.type == 'expense':
                by_category[t.category] += t.amount

        top_cat = max(by_category, key=by_category.get) if by_category else None

        return {
            'period': f'{week_ago} إلى {date.today()}',
            'income': income,
            'expense': expense,
            'net': income - expense,
            'transaction_count': len(weekly_txns),
            'top_category': top_cat,
            'top_category_amount': by_category.get(top_cat, 0) if top_cat else 0,
            'daily_average': expense / 7 if expense else 0,
        }

    def get_monthly_report(self) -> Dict[str, Any]:
        """تقرير شهري"""
        stats = self.finance.get_monthly_stats()
        patterns = self.analyze_spending_patterns()
        health = self.finance.calculate_financial_health()
        suggestions = self.get_smart_suggestions()

        return {
            'month': f'{stats.month:02d}/{stats.year}',
            'income': stats.income,
            'expense': stats.expense,
            'net': stats.net,
            'savings_rate': stats.savings_rate,
            'transaction_count': stats.transaction_count,
            'by_category': stats.by_category,
            'health_score': health.score,
            'health_level': health.level,
            'insights': health.insights,
            'recommendations': health.recommendations,
            'spending_patterns': patterns,
            'suggestions': suggestions,
        }


# دوال مساعدة
def create_ai_engine(transactions: List, goals: List, settings: Dict) -> AIInsightEngine:
    """إنشاء محرك ذكاء اصطناعي"""
    from mustaqbal_business.core.finance import FinanceCalculator
    finance = FinanceCalculator(transactions, goals, [], settings)
    return AIInsightEngine(finance)