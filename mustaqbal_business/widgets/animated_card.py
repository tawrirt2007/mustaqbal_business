"""
بطاقة متحركة قابلة لإعادة الاستخدام
"""

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.properties import StringProperty
from kivy.metrics import dp, sp
from kivy.graphics import Color, RoundedRectangle
from kivy.animation import Animation
from kivy.clock import Clock

from mustaqbal_business.utils.arabic import ar
from mustaqbal_business.constants import THEME_COLORS


class AnimatedCard(BoxLayout):
    """بطاقة مع أنيميشن دخول ومحتوى قابل للتخصيص"""

    title = StringProperty('')
    subtitle = StringProperty('')

    def __init__(self, title='', subtitle='', **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.spacing = dp(8)
        self.padding = dp(16)
        self.size_hint_y = None

        # خلفية
        with self.canvas.before:
            Color(*THEME_COLORS['surface'])
            self.bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(16)])
            self.bind(pos=lambda *a: setattr(self.bg, 'pos', self.pos),
                      size=lambda *a: setattr(self.bg, 'size', self.size))

        # منطقة الرأس
        if title or subtitle:
            header = BoxLayout(orientation='vertical', spacing=dp(2), size_hint_y=None, height=dp(40))
            if title:
                self.title_label = Label(
                    text=ar(title),
                    font_size=sp(15),
                    bold=True,
                    color=THEME_COLORS['on_surface'],
                    halign='right',
                    valign='middle',
                    size_hint_y=None,
                    height=dp(24),
                )
                header.add_widget(self.title_label)
            if subtitle:
                self.subtitle_label = Label(
                    text=ar(subtitle),
                    font_size=sp(11),
                    color=THEME_COLORS['on_surface_variant'],
                    halign='right',
                    valign='middle',
                    size_hint_y=None,
                    height=dp(18),
                )
                header.add_widget(self.subtitle_label)
            self.add_widget(header)

        # منطقة المحتوى
        self.content_area = BoxLayout(orientation='vertical', spacing=dp(8), size_hint_y=None)
        self.content_area.bind(minimum_height=self.content_area.setter('height'))
        self.add_widget(self.content_area)

        # أنيميشن الدخول
        self.opacity = 0
        self.y -= dp(20)
        Clock.schedule_once(lambda dt: self.animate_in(), 0.1)

    def animate_in(self, delay=0):
        """أنيميشن الدخول"""
        anim = Animation(opacity=1, y=self.y + dp(20), duration=0.4, t='out_cubic')
        if delay:
            Clock.schedule_once(lambda dt: anim.start(self), delay)
        else:
            anim.start(self)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            Animation(scale=0.98, duration=0.05).start(self)
        return super().on_touch_down(touch)

    def on_touch_up(self, touch):
        Animation(scale=1.0, duration=0.1, t='out_back').start(self)
        return super().on_touch_up(touch)