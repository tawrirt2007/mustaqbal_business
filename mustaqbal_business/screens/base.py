"""
شاشة أساسية مع دعم RTL والتنقل
"""

from kivy.uix.screen import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.metrics import dp
from kivy.clock import Clock

from mustaqbal_business.utils.arabic import ar


class BaseScreen(Screen):
    """فئة أساسية لجميع الشاشات"""

    def __init__(self, app_instance, **kwargs):
        super().__init__(**kwargs)
        self.app = app_instance
        self._is_active = False

    def on_enter(self, *args):
        """عند دخول الشاشة"""
        self._is_active = True
        self.refresh()

    def on_leave(self, *args):
        """عند مغادرة الشاشة"""
        self._is_active = False

    def refresh(self):
        """تحديث محتوى الشاشة - يتم تجاوزها في الفئات الفرعية"""
        pass

    def show_toast(self, message):
        """إظهار رسالة Toast"""
        self.app.show_toast(message)