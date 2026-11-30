"""
Label يدعم العربية RTL مع تشكيل تلقائي
"""

from kivy.uix.label import Label
from kivy.properties import BooleanProperty, StringProperty, ListProperty
from kivy.clock import Clock
from kivy.metrics import sp

from mustaqbal_business.utils.arabic import reshape_arabic


class RTLLabel(Label):
    """
    Label يدعم النص العربي مع:
    - تشكيل تلقائي (arabic-reshaper)
    - دعم RTL (python-bidi)
    - خط عربي مخصص
    - تخزين مؤقت للأداء
    """

    rtl = BooleanProperty(True)
    arabic_font = StringProperty('assets/fonts/Tajawal-Regular.ttf')
    auto_reshape = BooleanProperty(True)

    def __init__(self, **kwargs):
        # إعدادات افتراضية للعربية
        kwargs.setdefault('halign', 'right')
        kwargs.setdefault('valign', 'middle')
        kwargs.setdefault('text_size', (None, None))
        super().__init__(**kwargs)

        # ربط تحديث النص
        self.bind(text=self._on_text_change)
        self.bind(rtl=self._on_text_change)
        self.bind(auto_reshape=self._on_text_change)

        # تطبيق الخط
        if self.arabic_font:
            self.font_name = self.arabic_font

    def _on_text_change(self, *args):
        """تحديث النص عند التغيير"""
        if self.auto_reshape and self.text:
            # جدولة التحديث لتجنب الحلقات
            Clock.schedule_once(lambda dt: self._apply_reshaping(), 0)

    def _apply_reshaping(self):
        """تطبيق التشكيل والاتجاه"""
        if not self.text:
            return

        try:
            # تشكيل فقط إذا كان النص يحتوي على حروف عربية
            if any('؀' <= c <= 'ۿ' for c in self.text):
                processed = reshape_arabic(self.text, self.rtl)
                # تحديث بدون تفعيل bind مرة أخرى
                if hasattr(self, '_processed_text') and self._processed_text == processed:
                    return
                self._processed_text = processed
                super(Label, self.__class__).text.fset(self, processed)
        except Exception:
            pass  # في حالة خطأ، استخدم النص كما هو


class ArabicButton(Label):
    """زر بنص عربي مشكل"""

    def __init__(self, **kwargs):
        kwargs.setdefault('markup', True)
        super().__init__(**kwargs)
        self.bind(on_touch_down=self._on_press)

    def _on_press(self, instance, touch):
        if self.collide_point(*touch.pos):
            self.dispatch('on_press')
            return True
        return False

    def on_press(self):
        pass