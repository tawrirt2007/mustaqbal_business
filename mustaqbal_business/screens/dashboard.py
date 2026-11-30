"""
شاشة لوحة التحكم الرئيسية
"""

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.widget import Widget
from kivy.metrics import dp, sp
from kivy.clock import Clock
from kivy.animation import Animation
from kivy.graphics import Color, RoundedRectangle, Line

from mustaqbal_business.screens.base import BaseScreen
from mustaqbal_business.widgets.stat_card import StatCard
from mustaqbal_business.widgets.animated_card import AnimatedCard
from mustaqbal_business.widgets.nav_bar import NavBar
from mustaqbal_business.utils.arabic import ar, ar_currency
from mustaqbal_business.constants import THEME_COLORS, TransactionCategory


class DashboardScreen(BaseScreen):
    """الشاشة الرئيسية - لوحة التحكم"""

    def __init__(self, app_instance, **kwargs):
        super().__init__(app_instance, **kwargs)
        self.name = 'dashboard'
        self._build_ui()
        Clock.schedule_once(self._animate_entrance, 0.1)

    def _build_ui(self):
        # حاوية رئيسية مع تمرير
        self.scroll = ScrollView(
            do_scroll_x=False,
            do_scroll_y=True,
            bar_width=dp(4),
            bar_color=THEME_COLORS['primary'],
            bar_inactive_color=THEME_COLORS['outline'],
        )

        self.content = BoxLayout(
            orientation='vertical',
            spacing=dp(20),
            padding=dp(20),
            size_hint_y=None,
        )
        self.content.bind(minimum_height=self.content.setter('height'))

        self.scroll.add_widget(self.content)
        self.add_widget(self.scroll)

        # بناء الأقسام
        self._build_stats_section()
        self._build_balance_card()
        self._build_quick_actions()
        self._build_recent_transactions()
        self._build_insight_card()

    def _build_stats_section(self):
        """بطاقات الإحصائيات الأربع"""
        stats_container = BoxLayout(
            orientation='vertical',
            spacing=dp(12),
            size_hint_y=None,
        )
        stats_container.bind(minimum_height=stats_container.setter('height'))

        # شبكة 2x2
        row1 = BoxLayout(spacing=dp(12), size_hint_y=None, height=dp(100))
        row2 = BoxLayout(spacing=dp(12), size_hint_y=None, height=dp(100))

        self.stat_net_worth = StatCard(
            title='الصافي',
            value='0.00',
            icon='📈',
            icon_bg_color=[0, 0.83, 0.67, 0.15],
            icon_color=THEME_COLORS['primary'],
        )
        self.stat_savings = StatCard(
            title='معدل الادخار',
            value='0%',
            icon='💰',
            icon_bg_color=[0.18, 0.84, 0.45, 0.15],
            icon_color=THEME_COLORS['success'],
        )
        self.stat_days = StatCard(
            title='أيام للراتب',
            value='-',
            icon='📅',
            icon_bg_color=[1, 0.84, 0, 0.15],
            icon_color=THEME_COLORS['warning'],
        )
        self.stat_zakat = StatCard(
            title='الزكاة المستحقة',
            value='0.00',
            icon='🕌',
            icon_bg_color=[1, 0.28, 0.34, 0.15],
            icon_color=THEME_COLORS['error'],
        )

        row1.add_widget(self.stat_net_worth)
        row1.add_widget(self.stat_savings)
        row2.add_widget(self.stat_days)
        row2.add_widget(self.stat_zakat)

        stats_container.add_widget(row1)
        stats_container.add_widget(row2)
        self.content.add_widget(stats_container)

    def _build_balance_card(self):
        """بطاقة الرصيد الرئيسي"""
        self.balance_card = AnimatedCard(
            title=ar('الرصيد الحالي'),
            subtitle='',
            size_hint_y=None,
            height=dp(140),
        )

        # محتوى مخصص
        self.balance_amount = Label(
            text='0.00 د.م',
            font_size=sp(32),
            bold=True,
            color=THEME_COLORS['primary'],
            halign='center',
            valign='middle',
            size_hint_y=None,
            height=dp(50),
        )

        self.balance_change = Label(
            text='+0% هذا الشهر',
            font_size=sp(13),
            color=THEME_COLORS['success'],
            halign='center',
            valign='middle',
            size_hint_y=None,
            height=dp(24),
        )

        self.balance_card.content_area.add_widget(self.balance_amount)
        self.balance_card.content_area.add_widget(self.balance_change)
        self.content.add_widget(self.balance_card)

    def _build_quick_actions(self):
        """أزرار الإجراءات السريعة"""
        actions_card = AnimatedCard(
            title=ar('إجراءات سريعة'),
            subtitle='',
            size_hint_y=None,
            height=dp(110),
        )

        actions_row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(60))

        actions = [
            ('➕', 'معاملة', 'add_transaction'),
            ('💰', 'دخل', 'add_income'),
            ('💸', 'مصروف', 'add_expense'),
        ]

        for icon, label, action in actions:
            btn = Button(
                text=f'{icon}\n{ar(label)}',
                font_size=sp(11),
                bold=True,
                background_color=THEME_COLORS['surface_variant'],
                color=THEME_COLORS['on_surface'],
                size_hint_x=None,
                width=dp(80),
                markup=True,
            )
            btn.bind(on_press=lambda *a, act=action: self.app.navigate_to(act))
            # إضافة خلفية مستديرة
            with btn.canvas.before:
                from kivy.graphics import Color, RoundedRectangle
                Color(*THEME_COLORS['surface_variant'])
                btn.bg = RoundedRectangle(pos=btn.pos, size=btn.size, radius=[dp(12)])
                btn.bind(pos=lambda *a: setattr(btn.bg, 'pos', btn.pos),
                         size=lambda *a: setattr(btn.bg, 'size', btn.size))
            actions_row.add_widget(btn)

        actions_card.content_area.add_widget(actions_row)
        self.content.add_widget(actions_card)

    def _build_recent_transactions(self):
        """أحدث المعاملات"""
        from kivy.uix.boxlayout import BoxLayout

        self.transactions_card = AnimatedCard(
            title=ar('أحدث المعاملات'),
            subtitle='',
            size_hint_y=None,
        )
        self.transactions_card.content_area.bind(minimum_height=self.transactions_card.content_area.setter('height'))

        # سنحدث المحتوى ديناميكياً
        self.transactions_container = BoxLayout(
            orientation='vertical',
            spacing=dp(8),
            size_hint_y=None,
        )
        self.transactions_container.bind(minimum_height=self.transactions_container.setter('height'))

        self.transactions_card.content_area.add_widget(self.transactions_container)
        self.content.add_widget(self.transactions_card)

    def _build_insight_card(self):
        """بطاقة الرؤية الذكية"""
        self.insight_card = AnimatedCard(
            title='',
            subtitle='',
            size_hint_y=None,
            height=dp(120),
        )

        # أيقونة + نص
        insight_row = BoxLayout(orientation='horizontal', spacing=dp(12), size_hint_y=None, height=dp(80))

        self.insight_icon = Label(
            text='💡',
            font_size=sp(28),
            size_hint=(None, None),
            size=(dp(50), dp(50)),
            halign='center',
            valign='middle',
        )
        with self.insight_icon.canvas.before:
            from kivy.graphics import Color, RoundedRectangle
            Color(*[1, 0.84, 0, 0.15])
            self.insight_icon_bg = RoundedRectangle(pos=self.insight_icon.pos, size=self.insight_icon.size, radius=[dp(12)])
            self.insight_icon.bind(pos=lambda *a: setattr(self.insight_icon_bg, 'pos', self.insight_icon.pos),
                                   size=lambda *a: setattr(self.insight_icon_bg, 'size', self.insight_icon.size))

        insight_text_container = BoxLayout(orientation='vertical', spacing=dp(4))

        self.insight_title = Label(
            text=ar('جاري التحليل...'),
            font_size=sp(14),
            bold=True,
            color=THEME_COLORS['on_surface'],
            halign='right',
            valign='middle',
            size_hint_y=None,
            height=dp(28),
            text_size=(None, None),
        )
        self.insight_title.bind(size=lambda *x: setattr(self.insight_title, 'text_size', (self.insight_title.width, None)))

        self.insight_text = Label(
            text=ar('نحن نحلل بياناتك لنقدم لك نصائح مالية مخصصة.'),
            font_size=sp(12),
            color=THEME_COLORS['on_surface_variant'],
            halign='right',
            valign='top',
            size_hint_y=None,
            height=dp(40),
            text_size=(None, None),
        )
        self.insight_text.bind(size=lambda *x: setattr(self.insight_text, 'text_size', (self.insight_text.width, None)))

        insight_text_container.add_widget(self.insight_title)
        insight_text_container.add_widget(self.insight_text)

        insight_row.add_widget(self.insight_icon)
        insight_row.add_widget(insight_text_container)

        self.insight_card.content_area.add_widget(insight_row)
        self.content.add_widget(self.insight_card)

    def _animate_entrance(self, dt):
        """أنيميشن دخول متسلسل"""
        cards = [
            self.stat_net_worth, self.stat_savings,
            self.stat_days, self.stat_zakat,
            self.balance_card, self.transactions_card, self.insight_card
        ]
        for i, card in enumerate(cards):
            if hasattr(card, 'animate_in'):
                card.animate_in(delay=i * 0.05)
            else:
                Animation(opacity=1, y=card.y + dp(20), duration=0.4, t='out_cubic').start(card)

    def refresh(self):
        """تحديث البيانات من الحالة"""
        if not self.app.finance:
            return

        finance = self.app.finance

        # تحديث الإحصائيات
        self.stat_net_worth.value = ar_currency(finance.get_current_balance(), finance.currency)
        monthly = finance.get_monthly_stats()
        self.stat_savings.value = f'{monthly.savings_rate:.1f}%'
        self.stat_days.value = f'{finance.get_days_to_salary()} يوم'
        zakat = finance.calculate_zakat()
        self.stat_zakat.value = ar_currency(zakat.zakat_amount, finance.currency)

        # بطاقة الرصيد
        self.balance_amount.text = ar_currency(finance.get_current_balance(), finance.currency)
        pct = ((monthly.income - monthly.expense) / monthly.income * 100) if monthly.income > 0 else 0
        self.balance_change.text = f'{"+" if pct >= 0 else ""}{pct:.1f}% هذا الشهر'
        self.balance_change.color = THEME_COLORS['success'] if pct >= 0 else THEME_COLORS['error']

        # أحدث المعاملات
        self._update_transactions()

        # الرؤية الذكية
        insight = self.app.ai_engine.generate_ai_insight()
        self.insight_title.text = ar(insight.get('title', ''))
        self.insight_text.text = ar(insight.get('text', ''))
        icon_map = {'success': '✅', 'warning': '⚠️', 'danger': '🔴', 'info': '💡'}
        self.insight_icon.text = icon_map.get(insight.get('type', 'info'), '💡')

    def _update_transactions(self):
        """تحديث قائمة المعاملات"""
        self.transactions_container.clear_widgets()

        recent = self.app.state.transactions[:5]
        if not recent:
            empty = Label(
                text=ar('لا توجد معاملات\nابدأ بإضافة أول معاملة'),
                font_size=sp(13),
                color=THEME_COLORS['on_surface_variant'],
                halign='center',
                valign='middle',
                size_hint_y=None,
                height=dp(60),
            )
            self.transactions_container.add_widget(empty)
            self.transactions_card.height = dp(140)
            return

        # أيقونات الفئات
        cat_icons = {
            'salary': '💰', 'food': '🍽️', 'transport': '🚌',
            'shopping': '🛍️', 'bills': '📄', 'health': '🏥',
            'education': '📚', 'charity': '🤲', 'investment': '📈', 'other': '📦'
        }
        cat_names = {
            'salary': 'راتب', 'food': 'طعام', 'transport': 'تنقل',
            'shopping': 'تسوق', 'bills': 'فواتير', 'health': 'صحة',
            'education': 'تعليم', 'charity': 'صدقة', 'investment': 'استثمار', 'other': 'أخرى'
        }

        for txn in recent:
            from kivy.uix.boxlayout import BoxLayout
            from kivy.uix.label import Label
            from kivy.uix.button import Button
            from kivy.uix.widget import Widget
            from kivy.graphics import Color, RoundedRectangle, Line
            from kivy.metrics import dp, sp

            row = BoxLayout(orientation='horizontal', spacing=dp(12), size_hint_y=None, height=dp(56))

            # أيقونة الفئة
            icon = cat_icons.get(txn.category, '📦')
            bg_color = THEME_COLORS['success'] if txn.type == 'income' else THEME_COLORS['error']

            icon_widget = Label(
                text=icon,
                font_size=sp(20),
                color=bg_color,
                size_hint=(None, None),
                size=(dp(40), dp(40)),
                halign='center',
                valign='middle',
            )
            with icon_widget.canvas.before:
                Color(*bg_color, 0.15)
                icon_widget.bg = RoundedRectangle(pos=icon_widget.pos, size=icon_widget.size, radius=[dp(10)])
                icon_widget.bind(pos=lambda *a: setattr(icon_widget.bg, 'pos', icon_widget.pos),
                                 size=lambda *a: setattr(icon_widget.bg, 'size', icon_widget.size))

            row.add_widget(icon_widget)

            # معلومات المعاملة
            info_col = BoxLayout(orientation='vertical', spacing=dp(2))

            name_label = Label(
                text=ar(txn.description or cat_names.get(txn.category, 'معاملة')),
                font_size=sp(13),
                bold=True,
                color=THEME_COLORS['on_surface'],
                halign='right',
                valign='middle',
                size_hint_y=None,
                height=dp(22),
                text_size=(None, None),
            )
            name_label.bind(size=lambda *x: setattr(name_label, 'text_size', (name_label.width, None)))

            meta_parts = []
            if txn.category:
                meta_parts.append(cat_names.get(txn.category, txn.category))
            if txn.account:
                meta_parts.append(txn.account)
            meta_parts.append(txn.date)

            meta_label = Label(
                text=ar(' · '.join(meta_parts)),
                font_size=sp(10),
                color=THEME_COLORS['on_surface_variant'],
                halign='right',
                valign='middle',
                size_hint_y=None,
                height=dp(18),
                text_size=(None, None),
            )
            meta_label.bind(size=lambda *x: setattr(meta_label, 'text_size', (meta_label.width, None)))

            info_col.add_widget(name_label)
            info_col.add_widget(meta_label)
            row.add_widget(info_col)

            # المبلغ
            amount_label = Label(
                text=f'{"+" if txn.type == "income" else "-"}{ar_currency(txn.amount, self.app.finance.currency)}',
                font_size=sp(13),
                bold=True,
                color=bg_color,
                halign='left',
                valign='middle',
                size_hint=(None, None),
                size=(dp(100), dp(56)),
                text_size=(None, None),
            )

            row.add_widget(amount_label)

            self.transactions_container.add_widget(row)

            # خط فاصل
            if txn != recent[-1]:
                sep = Widget(size_hint_y=None, height=dp(1))
                with sep.canvas:
                    Color(*THEME_COLORS['outline'])
                    sep.line = Line(points=[dp(52), 0, self.width - dp(20), 0], width=dp(1))
                self.transactions_container.add_widget(sep)

        # تحديث ارتفاع البطاقة
        self.transactions_card.height = dp(80) + self.transactions_container.height