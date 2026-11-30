"""
شريط التنقل السفلي
"""

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.metrics import dp, sp
from kivy.graphics import Color, RoundedRectangle
from kivy.properties import StringProperty, ListProperty

from mustaqbal_business.utils.arabic import ar
from mustaqbal_business.constants import THEME_COLORS


class NavBar(BoxLayout):
    """شريط التنقل السفلي مع 9 تبويبات"""

    active_tab = StringProperty('dashboard')

    def __init__(self, app_instance, **kwargs):
        super().__init__(**kwargs)
        self.app = app_instance
        self.orientation = 'horizontal'
        self.size_hint_y = None
        self.height = dp(64)
        self.padding = [dp(8), dp(4), dp(8), dp(8)]
        self.spacing = dp(4)

        # خلفية
        with self.canvas.before:
            Color(*THEME_COLORS['surface'], 0.98)
            self.bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(20), dp(20), 0, 0])
            self.bind(pos=lambda *a: setattr(self.bg, 'pos', self.pos),
                      size=lambda *a: setattr(self.bg, 'size', self.size))

        # التبويبات
        self.tabs = {}
        tabs_data = [
            ('dashboard', '🏠', 'الرئيسية'),
            ('transactions', '💰', 'المالية'),
            ('products', '📦', 'المنتجات'),
            ('customers', '👥', 'العملاء'),
            ('sales', '🧾', 'المبيعات'),
            ('purchases', '📦', 'المشتريات'),
            ('inventory', '📦', 'المخزون'),
            ('reports', '📊', 'التقارير'),
            ('settings', '⚙️', 'الإعدادات'),
        ]

        for tab_id, icon, label in tabs_data:
            btn = self._create_tab_button(tab_id, icon, label)
            self.tabs[tab_id] = btn
            self.add_widget(btn)

        # تعيين التبويب النشط
        self.set_active('dashboard')

    def _create_tab_button(self, tab_id, icon, label):
        """إنشاء زر تبويب"""
        btn = Button(
            text=f'{icon}\n{ar(label)}',
            font_size=dp(10),
            bold=True,
            markup=True,
            background_color=[0, 0, 0, 0],
            color=THEME_COLORS['on_surface_variant'],
            halign='center',
            valign='middle',
        )
        btn.tab_id = tab_id
        btn.bind(on_press=lambda *a: self.app.navigate_to(tab_id))
        return btn

    def set_active(self, tab_id):
        """تعيين التبويب النشط"""
        self.active_tab = tab_id
        for tid, btn in self.tabs.items():
            if tid == tab_id:
                btn.color = THEME_COLORS['primary']
                btn.bold = True
            else:
                btn.color = THEME_COLORS['on_surface_variant']
                btn.bold = False