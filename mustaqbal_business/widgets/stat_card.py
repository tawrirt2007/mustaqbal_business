"""
بطاقة إحصائية متحركة للوحة التحكم
"""

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.properties import StringProperty, ColorProperty, BooleanProperty
from kivy.graphics import Color, RoundedRectangle, Rectangle
from kivy.animation import Animation
from kivy.metrics import dp, sp
from kivy.clock import Clock

from mustaqbal_business.utils.arabic import ar, ar_currency
from mustaqbal_business.constants import THEME_COLORS


class StatCard(BoxLayout):
    """
    بطاقة إحصائية مع:
    - أيقونة ملونة
    - قيمة كبيرة
    - تسمية
    - أنيميشن دخول
    - تأثير ضغط عند اللمس
    """

    title = StringProperty('')
    value = StringProperty('0')
    icon = StringProperty('📊')
    icon_bg_color = ColorProperty([0, 0.83, 0.67, 0.15])  # primary مع opacity
    icon_color = ColorProperty([0, 0.83, 0.67, 1])  # primary
    value_color = ColorProperty([1, 1, 1, 1])
    trend = StringProperty('')  # نص الاتجاه (اختياري)
    trend_positive = BooleanProperty(True)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.padding = dp(16)
        self.spacing = dp(8)
        self.size_hint_y = None
        self.height = dp(100)

        # خلفية البطاقة
        with self.canvas.before:
            self.bg_color = Color(*THEME_COLORS['surface'])
            self.bg_rect = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[dp(16)]
            )
            # خط علوي ملون (مخفي افتراضياً)
            self.accent_color = Color(*THEME_COLORS['primary'], 0)
            self.accent_rect = Rectangle(
                pos=(self.x, self.top - dp(3)),
                size=(self.width, dp(3))
            )

        self.bind(pos=self._update_graphics, size=self._update_graphics)

        # بناء الواجهة
        self._build_ui()

        # أنيميشن الدخول
        self.opacity = 0
        self.y -= dp(20)
        Clock.schedule_once(lambda dt: self.animate_in(), 0.1)

    def _build_ui(self):
        # صف الأيقونة والقيمة
        top_row = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48), spacing=dp(12))

        # دائرة الأيقونة
        from kivy.uix.widget import Widget
        icon_container = Widget(size_hint=(None, None), size=(dp(44), dp(44)))
        with icon_container.canvas:
            self.icon_bg = Color(*self.icon_bg_color)
            self.icon_circle = RoundedRectangle(
                pos=icon_container.pos,
                size=icon_container.size,
                radius=[dp(12)]
            )
        icon_container.bind(pos=self._update_icon_graphics, size=self._update_icon_graphics)

        self.icon_label = Label(
            text=self.icon,
            font_size=sp(20),
            color=self.icon_color,
            size_hint=(None, None),
            size=(dp(44), dp(44)),
            pos=icon_container.pos,
        )
        icon_container.add_widget(self.icon_label)
        top_row.add_widget(icon_container)

        # القيمة والاتجاه
        value_container = BoxLayout(orientation='vertical', spacing=dp(2))

        self.value_label = Label(
            text=self.value,
            font_size=sp(24),
            bold=True,
            color=self.value_color,
            halign='left',
            valign='middle',
            size_hint_y=None,
            height=dp(32),
            text_size=(None, None),
        )
        self.value_label.bind(size=lambda *x: setattr(self.value_label, 'text_size', self.value_label.size))

        self.trend_label = Label(
            text=self.trend,
            font_size=sp(11),
            color=THEME_COLORS['success'] if self.trend_positive else THEME_COLORS['error'],
            halign='left',
            valign='middle',
            size_hint_y=None,
            height=dp(16),
        )

        value_container.add_widget(self.value_label)
        value_container.add_widget(self.trend_label)
        top_row.add_widget(value_container)

        self.add_widget(top_row)

        # التسمية
        self.title_label = Label(
            text=ar(self.title),
            font_size=sp(11),
            color=THEME_COLORS['on_surface_variant'],
            halign='left',
            valign='top',
            size_hint_y=None,
            height=dp(16),
            text_size=(None, None),
        )
        self.title_label.bind(size=lambda *x: setattr(self.title_label, 'text_size', self.title_label.size))
        self.add_widget(self.title_label)

        # ربط الخصائص
        self.bind(title=lambda *x: setattr(self.title_label, 'text', ar(self.title)))
        self.bind(value=lambda *x: setattr(self.value_label, 'text', self.value))
        self.bind(trend=lambda *x: setattr(self.trend_label, 'text', self.trend))
        self.bind(trend_positive=lambda *x: setattr(
            self.trend_label, 'color',
            THEME_COLORS['success'] if self.trend_positive else THEME_COLORS['error']
        ))

    def _update_graphics(self, *args):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size
        self.accent_rect.pos = (self.x, self.top - dp(3))
        self.accent_rect.size = (self.width, dp(3))

    def _update_icon_graphics(self, *args):
        self.icon_circle.pos = self.icon_container.pos
        self.icon_circle.size = self.icon_container.size
        self.icon_label.pos = self.icon_container.pos

    def animate_in(self, delay: float = 0):
        """أنيميشن الدخول"""
        anim = Animation(opacity=1, y=self.y + dp(20), duration=0.4, t='out_cubic')
        if delay:
            Clock.schedule_once(lambda dt: anim.start(self), delay)
        else:
            anim.start(self)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            Animation(scale=0.97, duration=0.05).start(self)
        return super().on_touch_down(touch)

    def on_touch_up(self, touch):
        Animation(scale=1.0, duration=0.1, t='out_back').start(self)
        return super().on_touch_up(touch)

    def show_accent(self, show: bool = True):
        """إظهار/إخفاء الخط العلوي الملون"""
        target_opacity = 1 if show else 0
        Animation(opacity=target_opacity, duration=0.2).start(self.accent_color)