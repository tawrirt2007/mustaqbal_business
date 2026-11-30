"""
مدير التشفير باستخدام cryptography (AES-256-GCM)
بديل لـ Web Crypto API في بيئة بايثون
"""

import os
import json
import base64
from typing import Optional, Dict, Any
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from mustaqbal_business.utils.helpers import get_app_data_dir


class CryptoManager:
    """
    مدير التشفير باستخدام AES-256-GCM
    يولد مفتاح من كلمة مرور المستخدم أو ينشئ مفتاحاً عشوائياً مخزناً محلياً
    """

    def __init__(self, password: Optional[str] = None):
        self._key: Optional[bytes] = None
        self._salt: Optional[bytes] = None
        self._password = password
        from mustaqbal_business.utils.helpers import get_app_data_dir
        self._key_file = get_app_data_dir() / '.mustaqbal_business_key'

    def initialize(self) -> bool:
        """تهيئة مفتاح التشفير"""
        try:
            from pathlib import Path
            if self._key_file.exists():
                # تحميل المفتاح الموجود
                import json
                with open(self._key_file, 'rb') as f:
                    stored = json.loads(f.read().decode())
                self._salt = base64.b64decode(stored['salt'])
                encrypted_key = base64.b64decode(stored['encrypted_key'])

                if self._password:
                    # اشتقاق المفتاح من كلمة المرور
                    self._key = self._derive_key(self._password, self._salt)
                    # فك تشفير المفتاح الرئيسي
                    aesgcm = AESGCM(self._key)
                    nonce = base64.b64decode(stored['nonce'])
                    self._key = aesgcm.decrypt(nonce, encrypted_key, None)
                else:
                    # استخدام المفتاح كما هو (للتوافق مع النسخة القديمة)
                    self._key = encrypted_key
            else:
                # إنشاء مفتاح جديد
                self._key = AESGCM.generate_key(bit_length=256)
                self._salt = os.urandom(16)
                self._save_key()
            return True
        except Exception as e:
            print(f'CryptoManager: خطأ في التهيئة: {e}')
            return False

    def _derive_key(self, password: str, salt: bytes) -> bytes:
        """اشتقاق مفتاح من كلمة مرور باستخدام Scrypt"""
        kdf = Scrypt(
            salt=salt,
            length=32,
            n=2**14,
            r=8,
            p=1,
        )
        return kdf.derive(password.encode('utf-8'))

    def _save_key(self):
        """حفظ المفتاح مشفراً"""
        if not self._key or not self._salt:
            return

        if self._password:
            # تشفير المفتاح الرئيسي بكلمة المرور
            derived_key = self._derive_key(self._password, self._salt)
            aesgcm = AESGCM(derived_key)
            nonce = os.urandom(12)
            encrypted_key = aesgcm.encrypt(nonce, self._key, None)
            stored = {
                'salt': base64.b64encode(self._salt).decode(),
                'nonce': base64.b64encode(nonce).decode(),
                'encrypted_key': base64.b64encode(encrypted_key).decode(),
            }
        else:
            # حفظ كما هو (للتطوير)
            stored = {
                'salt': base64.b64encode(self._salt).decode(),
                'nonce': '',
                'encrypted_key': base64.b64encode(self._key).decode(),
            }

        with open(self._key_file, 'wb') as f:
            f.write(json.dumps(stored).encode())

    def encrypt(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """تشفير البيانات"""
        if not self._key:
            raise RuntimeError('مفتاح التشفير غير مهيأ')

        aesgcm = AESGCM(self._key)
        nonce = os.urandom(12)
        plaintext = json.dumps(data, ensure_ascii=False).encode('utf-8')
        ciphertext = aesgcm.encrypt(nonce, plaintext, None)

        return {
            'v': 1,  # إصدار التنسيق
            'nonce': base64.b64encode(nonce).decode(),
            'data': base64.b64encode(ciphertext).decode(),
        }

    def decrypt(self, encrypted: Dict[str, Any]) -> Dict[str, Any]:
        """فك تشفير البيانات"""
        if not self._key:
            raise RuntimeError('مفتاح التشفير غير مهيأ')

        aesgcm = AESGCM(self._key)
        nonce = base64.b64decode(encrypted['nonce'])
        ciphertext = base64.b64decode(encrypted['data'])
        plaintext = aesgcm.decrypt(nonce, ciphertext, None)

        return json.loads(plaintext.decode('utf-8'))

    def rotate_key(self, new_password: Optional[str] = None) -> bool:
        """تدوير المفتاح (تغيير كلمة المرور)"""
        try:
            # فك تشفير البيانات الحالية
            # ملاحظة: في التطبيق الحقيقي، نعيد تشفير كل البيانات
            self._password = new_password
            self._key = AESGCM.generate_key(bit_length=256)
            self._salt = os.urandom(16)
            self._save_key()
            return True
        except Exception as e:
            print(f'CryptoManager: خطأ في تدوير المفتاح: {e}')
            return False

    @property
    def is_ready(self) -> bool:
        return self._key is not None

    def wipe(self):
        """مسح المفتاح (للخروج الآمن)"""
        self._key = None
        self._salt = None
        from pathlib import Path
        if self._key_file.exists():
            self._key_file.unlink()


# مثيل عام للتطبيق
crypto_manager = CryptoManager()