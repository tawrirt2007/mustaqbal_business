"""
نظام التخزين المحلي المشفر باستخدام AES-256-GCM
بديل لـ localStorage مع أمان عالي
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional, List
from datetime import datetime

from mustaqbal_business.core.crypto import crypto_manager
from mustaqbal_business.utils.helpers import get_app_data_dir
from mustaqbal_business.constants import STORAGE_KEY
from mustaqbal_business.models.dataclasses import AppState


class EncryptedStorage:
    """
    تخزين مشفر للبيانات الحساسة
    يستخدم تشفير AES-256-GCM مع مفتاح مشتق من الجهاز
    """

    def __init__(self):
        from mustaqbal_business.utils.helpers import get_app_data_dir
        self._data_dir = get_app_data_dir()
        self._storage_file = self._data_dir / f'{STORAGE_KEY}.enc'
        self._backup_dir = self._data_dir / 'backups'
        self._cache = None
        self._is_loaded = False

        # إنشاء المجلدات
        self._data_dir.mkdir(parents=True, exist_ok=True)
        self._backup_dir.mkdir(parents=True, exist_ok=True)

    def load(self):
        """تحميل حالة التطبيق"""
        if self._is_loaded and self._cache:
            return self._cache

        try:
            if self._storage_file.exists():
                with open(self._storage_file, 'r', encoding='utf-8') as f:
                    encrypted_data = json.load(f)

                # فك التشفير
                decrypted = crypto_manager.decrypt(encrypted_data)
                state = AppState.from_dict(decrypted)
            else:
                # أول تشغيل - إنشاء حالة فارغة
                from mustaqbal_business.models.dataclasses import AppState
                state = AppState()
                state.settings = self._get_default_settings()

            self._cache = state
            self._is_loaded = True
            return state

        except Exception as e:
            print(f'EncryptedStorage: خطأ في التحميل: {e}')
            # في حالة تلف البيانات، نبدأ من الصفر
            from mustaqbal_business.models.dataclasses import AppState
            state = AppState()
            state.settings = self._get_default_settings()
            self._cache = state
            return state

    def save(self, state) -> bool:
        """حفظ حالة التطبيق"""
        try:
            # تحديث البيانات الوصفية
            state.meta['last_save'] = datetime.now().isoformat()
            state.meta['version'] = '1.0.0'

            # تشفير البيانات
            encrypted = crypto_manager.encrypt(state.to_dict())

            # كتابة ذرية (كتابة لملف مؤقت ثم نقل)
            temp_file = self._storage_file.with_suffix('.tmp')
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(encrypted, f, ensure_ascii=False, separators=(',', ':'))

            # نقل ذري
            temp_file.replace(self._storage_file)

            # تحديث الكاش
            self._cache = state
            return True

        except Exception as e:
            print(f'EncryptedStorage: خطأ في الحفظ: {e}')
            return False

    def _get_default_settings(self) -> Dict:
        """الإعدادات الافتراضية"""
        from mustaqbal_business.constants import DEFAULT_SETTINGS
        return DEFAULT_SETTINGS.copy()

    def create_backup(self, state, name: str = None):
        """إنشاء نسخة احتياطية"""
        try:
            if not name:
                name = f'backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'

            backup_path = self._backup_dir / name
            encrypted = crypto_manager.encrypt(state.to_dict())

            with open(backup_path, 'w', encoding='utf-8') as f:
                json.dump(encrypted, f, ensure_ascii=False, indent=2)

            # الاحتفاظ بآخر 10 نسخ فقط
            self._cleanup_old_backups(keep=10)

            return backup_path

        except Exception as e:
            print(f'EncryptedStorage: خطأ في إنشاء النسخة الاحتياطية: {e}')
            return None

    def restore_backup(self, backup_path):
        """استعادة من نسخة احتياطية"""
        try:
            with open(backup_path, 'r', encoding='utf-8') as f:
                encrypted_data = json.load(f)

            decrypted = crypto_manager.decrypt(encrypted_data)
            state = AppState.from_dict(decrypted)
            return state

        except Exception as e:
            print(f'EncryptedStorage: خطأ في استعادة النسخة الاحتياطية: {e}')
            return None

    def list_backups(self):
        """قائمة النسخ الاحتياطية"""
        backups = []
        try:
            for file in sorted(self._backup_dir.glob('*.json'), reverse=True):
                stat = file.stat()
                backups.append({
                    'name': file.name,
                    'path': str(file),
                    'size': stat.st_size,
                    'created': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                })
        except Exception:
            pass
        return backups

    def _cleanup_old_backups(self, keep: int = 10):
        """تنظيف النسخ القديمة"""
        try:
            backups = sorted(self._backup_dir.glob('*.json'), key=lambda f: f.stat().st_mtime, reverse=True)
            for old_backup in backups[keep:]:
                old_backup.unlink()
        except Exception:
            pass

    def export_unencrypted(self, state, path):
        """تصدير غير مشفر (للنسخ الاحتياطي اليدوي)"""
        try:
            data = state.to_dict()
            data['_exported_at'] = datetime.now().isoformat()
            data['_version'] = '1.0.0'

            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f'EncryptedStorage: خطأ في التصدير: {e}')
            return False

    def import_unencrypted(self, path):
        """استيراد من ملف غير مشفر"""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # إزالة الحقول الوصفية
            data.pop('_exported_at', None)
            data.pop('_version', None)

            return AppState.from_dict(data)
        except Exception as e:
            print(f'EncryptedStorage: خطأ في الاستيراد: {e}')
            return None

    def wipe(self):
        """مسح جميع البيانات (للخروج الآمن)"""
        try:
            if self._storage_file.exists():
                self._storage_file.unlink()
            self._cache = None
            self._is_loaded = False
            return True
        except Exception as e:
            print(f'EncryptedStorage: خطأ في المسح: {e}')
            return False

    @property
    def is_loaded(self):
        return self._is_loaded

    @property
    def current_state(self):
        return self._cache


# مثيل عام
encrypted_storage = EncryptedStorage()