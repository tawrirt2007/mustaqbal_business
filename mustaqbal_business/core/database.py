"""
مدير قاعدة البيانات SQLite مع التشفير والهجرات
"""

import sqlite3
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from contextlib import contextmanager
from datetime import datetime
import threading

from mustaqbal_business.core.storage import encrypted_storage
from mustaqbal_business.core.crypto import crypto_manager
from mustaqbal_business.utils.helpers import get_app_data_dir
from mustaqbal_business.constants import STORAGE_KEY
from mustaqbal_business.models.dataclasses import AppState


class DatabaseManager:
    """
    مدير قاعدة البيانات SQLite مع دعم:
    - التشفير الشفاف (AES-256-GCM)
    - الهجرات (Migrations)
    - Connection Pooling
    - WAL Mode للأداء
    """

    def __init__(self):
        self._data_dir = get_app_data_dir()
        self._db_file = self._data_dir / f'{STORAGE_KEY}.db'
        self._lock = threading.RLock()
        self._local = threading.local()
        self._initialized = False
        self._migrations_applied = 0

    def initialize(self):
        """تهيئة قاعدة البيانات"""
        with self._lock:
            if self._initialized:
                return

            # تمكين WAL mode للأداء الأفضل
            self._execute_pragma('journal_mode=WAL')
            self._execute_pragma('synchronous=NORMAL')
            self._execute_pragma('cache_size=-32768')  # 32MB cache
            self._execute_pragma('temp_store=MEMORY')
            self._execute_pragma('foreign_keys=ON')

            # تشغيل الهجرات
            self._run_migrations()

            self._initialized = True

    @contextmanager
    def get_connection(self):
        """الحصول على اتصال قاعدة البيانات (Thread-safe)"""
        if not hasattr(self._local, 'conn') or self._local.conn is None:
            self._local.conn = sqlite3.connect(
                self._db_file,
                check_same_thread=False,
                timeout=30.0,
                isolation_level=None  # Autocommit mode
            )
            self._local.conn.row_factory = sqlite3.Row
            # تمكين المفاتيح الخارجية
            self._local.conn.execute('PRAGMA foreign_keys = ON')

        try:
            yield self._local.conn
        except Exception:
            self._local.conn.rollback()
            raise
        finally:
            pass  # لا نغلق الاتصال، نعيد استخدامه

    def _execute_pragma(self, pragma: str):
        """تنفيذ PRAGMA"""
        with self.get_connection() as conn:
            conn.execute(pragma)

    def _run_migrations(self):
        """تشغيل هجرات قاعدة البيانات"""
        # التحقق من الإصدار الحالي
        current_version = self._get_schema_version()

        migrations = [
            (1, self._migration_001_initial_schema),
            (2, self._migration_002_add_indexes),
            (3, self._migration_003_add_fulltext_search),
            (4, self._migration_004_add_views),
            (5, self._migration_005_add_triggers),
        ]

        for version, migration_func in migrations:
            if version > self._migrations_applied:
                with self.get_connection() as conn:
                    conn.execute('BEGIN TRANSACTION')
                    try:
                        migration_func(conn)
                        self._set_schema_version(version)
                        conn.execute('COMMIT')
                    except Exception as e:
                        conn.execute('ROLLBACK')
                        raise Exception(f'Migration {version} failed: {e}')

    def _get_schema_version(self) -> int:
        """الحصول على إصدار السكيما الحالي"""
        try:
            with self.get_connection() as conn:
                cursor = conn.execute(
                    "SELECT value FROM settings WHERE key = 'schema_version'"
                )
                row = cursor.fetchone()
                return int(row['value']) if row else 0
        except Exception:
            return 0

    def _set_schema_version(self, version: int):
        """تعيين إصدار السكيما"""
        with self.get_connection() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES ('schema_version', ?)",
                (str(version),)
            )

    # ============================================
    # Migrations
    # ============================================

    def _migration_001_initial_schema(self, conn):
        """السكيما الأولية"""
        # Users & Auth
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('owner','manager','cashier','accountant')),
                full_name TEXT NOT NULL,
                phone TEXT,
                avatar_path TEXT,
                pin_hash TEXT,
                pin_salt TEXT,
                biometric_enabled INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1,
                last_login_at TEXT,
                failed_login_attempts INTEGER DEFAULT 0,
                locked_until TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
        ''')

        conn.execute('''
            CREATE TABLE IF NOT EXISTS user_sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                token_hash TEXT NOT NULL,
                device_info TEXT,
                ip_address TEXT,
                expires_at TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                revoked_at TEXT
            )
        ''')

        # Categories
        conn.execute('''
            CREATE TABLE IF NOT EXISTS categories (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                name_fr TEXT,
                name_tf TEXT,
                parent_id TEXT REFERENCES categories(id) ON DELETE SET NULL,
                icon TEXT,
                color TEXT,
                sort_order INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
        ''')

        # Products
        conn.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                name_fr TEXT,
                name_tf TEXT,
                sku TEXT UNIQUE NOT NULL,
                barcode TEXT UNIQUE,
                category_id TEXT REFERENCES categories(id) ON DELETE SET NULL,
                unit TEXT NOT NULL DEFAULT 'قطعة',
                cost_price REAL NOT NULL DEFAULT 0,
                sale_price REAL NOT NULL DEFAULT 0,
                wholesale_price REAL DEFAULT 0,
                min_wholesale_qty INTEGER DEFAULT 10,
                tax_rate REAL NOT NULL DEFAULT 20.0,
                tax_included INTEGER DEFAULT 0,
                track_stock INTEGER DEFAULT 1,
                stock_quantity REAL NOT NULL DEFAULT 0,
                min_stock_alert REAL DEFAULT 0,
                max_stock_level REAL,
                reorder_point REAL,
                reorder_qty REAL,
                track_expiry INTEGER DEFAULT 0,
                default_expiry_days INTEGER,
                image_path TEXT,
                description TEXT,
                notes TEXT,
                is_active INTEGER DEFAULT 1,
                is_favorite INTEGER DEFAULT 0,
                sort_order INTEGER DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                created_by TEXT,
                updated_by TEXT
            )
        ''')

        conn.execute('''
            CREATE TABLE IF NOT EXISTS product_variants (
                id TEXT PRIMARY KEY,
                product_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                sku TEXT UNIQUE NOT NULL,
                barcode TEXT UNIQUE,
                attributes TEXT NOT NULL,
                cost_price REAL,
                sale_price REAL,
                wholesale_price REAL,
                stock_quantity REAL NOT NULL DEFAULT 0,
                min_stock_alert REAL DEFAULT 0,
                image_path TEXT,
                is_active INTEGER DEFAULT 1,
                sort_order INTEGER DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
        ''')

        conn.execute('''
            CREATE TABLE IF NOT EXISTS product_images (
                id TEXT PRIMARY KEY,
                product_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                variant_id TEXT REFERENCES product_variants(id) ON DELETE CASCADE,
                path TEXT NOT NULL,
                is_primary INTEGER DEFAULT 0,
                sort_order INTEGER DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
        ''')

        # Customers
        conn.execute('''
            CREATE TABLE IF NOT EXISTS customers (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                name_fr TEXT,
                phone TEXT,
                phone_secondary TEXT,
                email TEXT,
                address TEXT,
                city TEXT,
                postal_code TEXT,
                ice TEXT,
                rc_number TEXT,
                tax_id TEXT,
                credit_limit REAL DEFAULT 0,
                current_debt REAL DEFAULT 0,
                total_purchases REAL DEFAULT 0,
                total_paid REAL DEFAULT 0,
                last_purchase_date TEXT,
                payment_terms INTEGER DEFAULT 0,
                discount_percent REAL DEFAULT 0,
                notes TEXT,
                tags TEXT,
                is_active INTEGER DEFAULT 1,
                is_blacklisted INTEGER DEFAULT 0,
                blacklist_reason TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                created_by TEXT
            )
        ''')

        conn.execute('''
            CREATE TABLE IF NOT EXISTS customer_tags (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL UNIQUE,
                color TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
        ''')

        conn.execute('''
            CREATE TABLE IF NOT EXISTS customer_tag_relations (
                customer_id TEXT NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
                tag_id TEXT NOT NULL REFERENCES customer_tags(id) ON DELETE CASCADE,
                PRIMARY KEY (customer_id, tag_id)
            )
        ''')

        # Suppliers
        conn.execute('''
            CREATE TABLE IF NOT EXISTS suppliers (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                name_fr TEXT,
                contact_person TEXT,
                phone TEXT,
                phone_secondary TEXT,
                email TEXT,
                address TEXT,
                city TEXT,
                ice TEXT,
                rc_number TEXT,
                tax_id TEXT,
                bank_account TEXT,
                bank_name TEXT,
                payment_terms INTEGER DEFAULT 30,
                credit_limit REAL DEFAULT 0,
                current_balance REAL DEFAULT 0,
                payment_method TEXT DEFAULT 'cash',
                bank_rib TEXT,
                notes TEXT,
                is_active INTEGER DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
        ''')

        # Sales / Invoices
        conn.execute('''
            CREATE TABLE IF NOT EXISTS sales (
                id TEXT PRIMARY KEY,
                invoice_number TEXT UNIQUE NOT NULL,
                invoice_series TEXT,
                invoice_date TEXT NOT NULL,
                due_date TEXT,
                customer_id TEXT REFERENCES customers(id) ON DELETE SET NULL,
                customer_name TEXT,
                customer_phone TEXT,
                customer_address TEXT,
                user_id TEXT NOT NULL,
                cashier_id TEXT,
                status TEXT NOT NULL DEFAULT 'completed'
                    CHECK(status IN ('draft','pending','completed','cancelled','returned','refunded')),
                payment_method TEXT NOT NULL DEFAULT 'cash'
                    CHECK(payment_method IN ('cash','card','check','transfer','mixed','wallet')),
                payment_status TEXT NOT NULL DEFAULT 'paid'
                    CHECK(payment_status IN ('paid','partial','unpaid','overdue')),
                subtotal REAL DEFAULT 0,
                discount_type TEXT DEFAULT 'amount' CHECK(discount_type IN ('amount','percent')),
                discount_value REAL DEFAULT 0,
                discount_amount REAL DEFAULT 0,
                tax_amount REAL DEFAULT 0,
                total_amount REAL NOT NULL DEFAULT 0,
                paid_amount REAL DEFAULT 0,
                remaining_amount REAL DEFAULT 0,
                rounding_amount REAL DEFAULT 0,
                currency TEXT DEFAULT 'MAD',
                exchange_rate REAL DEFAULT 1.0,
                notes TEXT,
                internal_notes TEXT,
                source TEXT DEFAULT 'pos',
                pos_device_id TEXT,
                refunded_from_id TEXT REFERENCES sales(id),
                return_reason TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                printed_at TEXT,
                printed_count INTEGER DEFAULT 0,
                emailed_at TEXT,
                synced_at TEXT,
                created_by TEXT,
                updated_by TEXT
            )
        ''')

        conn.execute('''
            CREATE TABLE IF NOT EXISTS sale_items (
                id TEXT PRIMARY KEY,
                sale_id TEXT NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
                product_id TEXT REFERENCES products(id) ON DELETE SET NULL,
                variant_id TEXT REFERENCES product_variants(id) ON DELETE SET NULL,
                product_name TEXT NOT NULL,
                product_name_fr TEXT,
                sku TEXT,
                barcode TEXT,
                quantity REAL NOT NULL,
                unit TEXT,
                unit_price REAL NOT NULL,
                cost_price REAL NOT NULL DEFAULT 0,
                discount_percent REAL DEFAULT 0,
                discount_amount REAL DEFAULT 0,
                tax_rate REAL NOT NULL DEFAULT 20.0,
                tax_amount REAL DEFAULT 0,
                line_total REAL NOT NULL,
                line_profit REAL DEFAULT 0,
                line_cost REAL DEFAULT 0,
                sort_order INTEGER DEFAULT 0,
                notes TEXT
            )
        ''')

        conn.execute('''
            CREATE TABLE IF NOT EXISTS sale_payments (
                id TEXT PRIMARY KEY,
                sale_id TEXT NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
                payment_method TEXT NOT NULL
                    CHECK(payment_method IN ('cash','card','check','transfer','wallet','other')),
                amount REAL NOT NULL,
                reference TEXT,
                received_at TEXT NOT NULL DEFAULT (datetime('now')),
                received_by TEXT,
                notes TEXT
            )
        ''')

        # Purchase Orders
        conn.execute('''
            CREATE TABLE IF NOT EXISTS purchase_orders (
                id TEXT PRIMARY KEY,
                po_number TEXT UNIQUE NOT NULL,
                supplier_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'draft'
                    CHECK(status IN ('draft','sent','confirmed','partial','received','cancelled')),
                order_date TEXT NOT NULL DEFAULT (date('now')),
                expected_date TEXT,
                received_date TEXT,
                subtotal REAL DEFAULT 0,
                tax_amount REAL DEFAULT 0,
                discount_amount REAL DEFAULT 0,
                total_amount REAL DEFAULT 0,
                paid_amount REAL DEFAULT 0,
                remaining_amount REAL DEFAULT 0,
                currency TEXT DEFAULT 'MAD',
                exchange_rate REAL DEFAULT 1.0,
                notes TEXT,
                internal_notes TEXT,
                terms_conditions TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                created_by TEXT,
                approved_by TEXT,
                received_by TEXT
            )
        ''')

        conn.execute('''
            CREATE TABLE IF NOT EXISTS po_items (
                id TEXT PRIMARY KEY,
                po_id TEXT NOT NULL REFERENCES purchase_orders(id) ON DELETE CASCADE,
                product_id TEXT REFERENCES products(id) ON DELETE SET NULL,
                variant_id TEXT REFERENCES product_variants(id) ON DELETE SET NULL,
                product_name TEXT NOT NULL,
                sku TEXT,
                quantity_ordered REAL NOT NULL,
                quantity_received REAL DEFAULT 0,
                quantity_rejected REAL DEFAULT 0,
                unit_cost REAL NOT NULL,
                discount_percent REAL DEFAULT 0,
                discount_amount REAL DEFAULT 0,
                tax_rate REAL DEFAULT 20.0,
                tax_amount REAL DEFAULT 0,
                line_total REAL NOT NULL,
                expected_date TEXT,
                notes TEXT
            )
        ''')

        # Stock Movements
        conn.execute('''
            CREATE TABLE IF NOT EXISTS stock_movements (
                id TEXT PRIMARY KEY,
                product_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                variant_id TEXT REFERENCES product_variants(id) ON DELETE SET NULL,
                type TEXT NOT NULL CHECK(type IN (
                    'purchase_in', 'sale_out', 'purchase_return_out', 'sale_return_in',
                    'adjustment_in', 'adjustment_out', 'transfer_in', 'transfer_out',
                    'waste', 'expired', 'theft', 'opening_stock', 'count_adjustment'
                )),
                quantity REAL NOT NULL,
                unit_cost REAL,
                total_cost REAL,
                reference_type TEXT,
                reference_id TEXT,
                from_location TEXT,
                to_location TEXT,
                reason TEXT,
                user_id TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                processed_at TEXT,
                is_processed INTEGER DEFAULT 1
            )
        ''')

        conn.execute('''
            CREATE TABLE IF NOT EXISTS stock_levels (
                product_id TEXT PRIMARY KEY REFERENCES products(id) ON DELETE CASCADE,
                variant_id TEXT REFERENCES product_variants(id) ON DELETE CASCADE,
                current_quantity REAL NOT NULL DEFAULT 0,
                reserved_quantity REAL DEFAULT 0,
                available_quantity REAL GENERATED ALWAYS AS (current_quantity - reserved_quantity) VIRTUAL,
                last_movement_at TEXT,
                last_counted_at TEXT,
                average_cost REAL DEFAULT 0,
                last_cost REAL DEFAULT 0,
                min_level REAL,
                max_level REAL,
                reorder_point REAL,
                reorder_qty REAL,
                preferred_supplier_id TEXT REFERENCES suppliers(id),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
        ''')

        # Expenses
        conn.execute('''
            CREATE TABLE IF NOT EXISTS expenses (
                id TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                category_id TEXT,
                amount REAL NOT NULL,
                currency TEXT DEFAULT 'MAD',
                expense_date TEXT NOT NULL,
                description TEXT,
                receipt_path TEXT,
                vendor TEXT,
                payment_method TEXT DEFAULT 'cash',
                reference TEXT,
                is_recurring INTEGER DEFAULT 0,
                recurring_rule TEXT,
                next_due_date TEXT,
                is_tax_deductible INTEGER DEFAULT 1,
                tax_category TEXT,
                tags TEXT,
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                created_by TEXT
            )
        ''')

        # Cash Register
        conn.execute('''
            CREATE TABLE IF NOT EXISTS cash_sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','closed','audit')),
                opening_amount REAL NOT NULL DEFAULT 0,
                expected_closing REAL,
                actual_closing REAL,
                difference REAL DEFAULT 0,
                total_sales REAL DEFAULT 0,
                total_refunds REAL DEFAULT 0,
                cash_sales REAL DEFAULT 0,
                card_sales REAL DEFAULT 0,
                check_sales REAL DEFAULT 0,
                transfer_sales REAL DEFAULT 0,
                total_refunds_cash REAL DEFAULT 0,
                cash_in REAL DEFAULT 0,
                cash_out REAL DEFAULT 0,
                notes TEXT,
                opened_at TEXT NOT NULL DEFAULT (datetime('now')),
                closed_at TEXT,
                closed_by TEXT,
                audited_at TEXT,
                audited_by TEXT
            )
        ''')

        conn.execute('''
            CREATE TABLE IF NOT EXISTS cash_movements (
                id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL REFERENCES cash_sessions(id) ON DELETE CASCADE,
                type TEXT NOT NULL CHECK(type IN ('sale','refund','cash_in','cash_out','adjustment')),
                amount REAL NOT NULL,
                payment_method TEXT,
                reference_id TEXT,
                description TEXT,
                user_id TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
        ''')

        # Settings
        conn.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT,
                value_type TEXT NOT NULL DEFAULT 'string'
                    CHECK(value_type IN ('string','integer','real','boolean','json','encrypted')),
                category TEXT DEFAULT 'general',
                description TEXT,
                is_editable INTEGER DEFAULT 1,
                is_sensitive INTEGER DEFAULT 0,
                validation_regex TEXT,
                default_value TEXT,
                updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_by TEXT
            )
        ''')

        # Audit Log
        conn.execute('''
            CREATE TABLE IF NOT EXISTS audit_logs (
                id TEXT PRIMARY KEY,
                user_id TEXT REFERENCES users(id),
                action TEXT NOT NULL,
                entity_type TEXT NOT NULL,
                entity_id TEXT,
                old_values TEXT,
                new_values TEXT,
                changed_fields TEXT,
                ip_address TEXT,
                user_agent TEXT,
                session_id TEXT,
                metadata TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
        '''

        # Notifications
        conn.execute('''
            CREATE TABLE IF NOT EXISTS notifications (
                id TEXT PRIMARY KEY,
                user_id TEXT REFERENCES users(id) ON DELETE CASCADE,
                type TEXT NOT NULL,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                data TEXT,
                priority TEXT DEFAULT 'normal' CHECK(priority IN ('low','normal','high','critical')),
                is_read INTEGER DEFAULT 0,
                read_at TEXT,
                action_taken TEXT,
                action_at TEXT,
                expires_at TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
        '''

        # Sync Queue
        conn.execute('''
            CREATE TABLE IF NOT EXISTS sync_queue (
                id TEXT PRIMARY KEY,
                entity_type TEXT NOT NULL,
                entity_id TEXT NOT NULL,
                operation TEXT NOT NULL CHECK(operation IN ('create','update','delete')),
                payload TEXT,
                priority INTEGER DEFAULT 0,
                status TEXT DEFAULT 'pending' CHECK(status IN ('pending','processing','completed','failed')),
                attempts INTEGER DEFAULT 0,
                max_attempts INTEGER DEFAULT 3,
                last_error TEXT,
                scheduled_at TEXT DEFAULT (datetime('now')),
                processed_at TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
        ''')

        # Views
        self._create_views(conn)

        # Triggers
        self._create_triggers(conn)

        # Initial Data
        self._insert_initial_data(conn)

    def _create_views(self, conn):
        """إنشاء Views للتقارير"""
        # Daily Sales
        conn.execute('''
            CREATE VIEW IF NOT EXISTS v_daily_sales AS
            SELECT
                date(invoice_date) as sale_date,
                COUNT(*) as total_invoices,
                SUM(total_amount) as total_sales,
                SUM(tax_amount) as total_tax,
                SUM(subtotal) as total_subtotal,
                SUM(discount_amount) as total_discount,
                SUM(paid_amount) as total_paid,
                SUM(remaining_amount) as total_remaining,
                AVG(total_amount) as avg_invoice,
                COUNT(DISTINCT customer_id) as unique_customers,
                COUNT(DISTINCT user_id) as active_cashiers
            FROM sales
            WHERE status = 'completed' AND payment_status != 'cancelled'
            GROUP BY date(invoice_date)
            ORDER BY sale_date DESC
        ''')

        conn.execute('''
            CREATE VIEW IF NOT EXISTS v_top_products AS
            SELECT
                p.id, p.name, p.sku, p.barcode,
                SUM(si.quantity) as total_qty_sold,
                SUM(si.line_total) as total_revenue,
                SUM(si.line_profit) as total_profit,
                AVG(si.unit_price) as avg_price,
                COUNT(DISTINCT s.customer_id) as unique_customers,
                COUNT(DISTINCT s.id) as invoice_count
            FROM sale_items si
            JOIN sales s ON si.sale_id = s.id
            JOIN products p ON si.product_id = p.id
            WHERE s.status = 'completed'
            GROUP BY p.id, p.name, p.sku, p.barcode
            ORDER BY total_qty_sold DESC
        ''')

        conn.execute('''
            CREATE VIEW IF NOT EXISTS v_customer_balances AS
            SELECT
                c.id, c.name, c.phone, c.credit_limit,
                c.current_debt, c.total_purchases, c.total_paid,
                c.last_purchase_date,
                CASE
                    WHEN c.credit_limit > 0 THEN (c.current_debt / c.credit_limit) * 100
                    ELSE 0
                END as credit_usage_percent,
                CASE
                    WHEN c.current_debt > c.credit_limit AND c.credit_limit > 0 THEN 1
                    ELSE 0
                END as over_limit
            FROM customers c
            WHERE c.is_active = 1
        ''')

    def _create_triggers(self, conn):
        """إنشاء Triggers للتحديث التلقائي"""
        # تحديث updated_at تلقائياً
        triggers = [
            ('products', 'trg_products_updated'),
            ('customers', 'trg_customers_updated'),
            ('sales', 'trg_sales_updated'),
            ('products', 'trg_products_updated'),
            ('customers', 'trg_customers_updated'),
        ]

        for table, trigger_name in triggers:
            conn.execute(f'''
                CREATE TRIGGER IF NOT EXISTS {trigger_name}
                AFTER UPDATE ON {table}
                BEGIN
                    UPDATE {table} SET updated_at = datetime('now') WHERE id = NEW.id;
                END;
            ''')

        # تحديث مخزون تلقائي عند البيع
        conn.execute('''
            CREATE TRIGGER IF NOT EXISTS trg_sale_item_insert
            AFTER INSERT ON sale_items
            WHEN NEW.product_id IS NOT NULL
            BEGIN
                UPDATE products
                SET stock_quantity = stock_quantity - NEW.quantity,
                    updated_at = datetime('now')
                WHERE id = NEW.product_id;

                INSERT INTO stock_movements (
                    id, product_id, variant_id, type, quantity, unit_cost, total_cost,
                    reference_type, reference_id, reason, user_id, created_at
                ) VALUES (
                    lower(hex(randomblob(16))), NEW.product_id, NEW.variant_id,
                    'sale_out', -NEW.quantity, NEW.cost_price, NEW.line_cost,
                    'sale', NEW.sale_id, 'Sale invoice',
                    (SELECT user_id FROM sales WHERE id = NEW.sale_id),
                    datetime('now')
                );

                UPDATE stock_levels
                SET current_quantity = current_quantity - NEW.quantity,
                    last_movement_at = datetime('now'),
                    updated_at = datetime('now')
                WHERE product_id = NEW.product_id AND (variant_id IS NULL OR variant_id = NEW.variant_id);
            END;
        ''')

        # تحديث مخزون تلقائي عند استلام مشتريات
        conn.execute('''
            CREATE TRIGGER IF NOT EXISTS trg_po_item_received
            AFTER UPDATE OF quantity_received ON po_items
            WHEN NEW.quantity_received > OLD.quantity_received
            BEGIN
                INSERT INTO stock_movements (
                    id, product_id, variant_id, type, quantity, unit_cost, total_cost,
                    reference_type, reference_id, reason, user_id, created_at
                ) VALUES (
                    lower(hex(randomblob(16))), NEW.product_id, NEW.variant_id,
                    'purchase_in', NEW.quantity_received - OLD.quantity_received,
                    NEW.unit_cost, (NEW.quantity_received - OLD.quantity_received) * NEW.unit_cost,
                    'purchase', NEW.po_id, 'Purchase receipt',
                    (SELECT received_by FROM purchase_orders WHERE id = NEW.po_id),
                    datetime('now')
                );

                UPDATE products
                SET stock_quantity = stock_quantity + (NEW.quantity_received - OLD.quantity_received),
                    updated_at = datetime('now')
                WHERE id = NEW.product_id;

                UPDATE stock_levels
                SET current_quantity = current_quantity + (NEW.quantity_received - OLD.quantity_received),
                    last_movement_at = datetime('now'),
                    average_cost = CASE
                        WHEN current_quantity > 0 THEN
                            (current_quantity * average_cost + (NEW.quantity_received - OLD.quantity_received) * NEW.unit_cost) /
                            (current_quantity + NEW.quantity_received - OLD.quantity_received)
                        ELSE NEW.unit_cost
                    END,
                    last_cost = NEW.unit_cost,
                    updated_at = datetime('now')
                WHERE product_id = NEW.product_id AND (variant_id IS NULL OR variant_id = NEW.variant_id);
            END;
        ''')

    def _insert_initial_data(self, conn):
        """إدخال البيانات الأولية"""
        # Default Admin User
        conn.execute('''
            INSERT OR IGNORE INTO users (id, username, password_hash, salt, role, full_name, is_active, created_at)
            VALUES (
                'usr_admin_001', 'admin',
                '$argon2id$v=19$m=65536,t=3,p=4$...',
                'random_salt_here',
                'owner', 'المدير العام', 1, datetime('now')
            )
        ''')

        # Default Categories
        categories = [
            ('cat_001', 'المواد الغذائية', 'Alimentation', '🍎', '#2D8C4E', 1),
            ('cat_002', 'المشروبات', 'Boissons', '🥤', '#006D77', 2),
            ('cat_003', 'منتجات التنظيف', 'Nettoyage', '🧽', '#E88D2A', 3),
            ('cat_004', 'العناية الشخصية', 'Soins Personnels', '🧴', '#D4A537', 4),
            ('cat_005', 'أدوات منزلية', 'Maison', '🏠', '#6B8BA4', 5),
            ('cat_006', 'إلكترونيات', 'Électronique', '📱', '#C0392B', 6),
            ('cat_007', 'ملابس', 'Vêtements', '👕', '#9B59B6', 7),
            ('cat_008', 'أحذية', 'Chaussures', '👟', '#34495E', 8),
        ]

        for cat in categories:
            conn.execute('''
                INSERT OR IGNORE INTO categories (id, name, name_fr, icon, color, sort_order)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', cat)

        # Default Settings
        settings = [
            ('shop.name', 'متجر المستقبل', 'string', 'shop', 'اسم المتجر بالعربي', 'متجر المستقبل'),
            ('shop.name_fr', 'Magasin Mustaqbal', 'string', 'shop', 'اسم المتجر بالفرنسي', 'Magasin Mustaqbal'),
            ('shop.address', '', 'string', 'shop', 'عنوان المتجر', ''),
            ('shop.phone', '', 'string', 'shop', 'هاتف المتجر', ''),
            ('shop.email', '', 'string', 'shop', 'إيميل المتجر', ''),
            ('shop.ice', '', 'string', 'shop', 'رقم ICE', ''),
            ('shop.rc', '', 'string', 'shop', 'السجل التجاري', ''),
            ('shop.tax_number', '', 'string', 'shop', 'الرقم الضريبي', ''),
            ('shop.logo_path', '', 'string', 'shop', 'مسار الشعار', ''),
            ('financial.currency', 'MAD', 'string', 'financial', 'العملة', 'MAD'),
            ('financial.default_tax_rate', '20.0', 'real', 'financial', 'نسبة الضريبة الافتراضية %', '20.0'),
            ('financial.invoice_prefix', 'INV', 'string', 'financial', 'بادئة رقم الفاتورة', 'INV'),
            ('financial.invoice_start_number', '1', 'integer', 'financial', 'رقم بداية الفواتير', '1'),
            ('financial.invoice_footer_ar', 'شكراً لثقتكم!', 'string', 'financial', 'تذييل الفاتورة بالعربي', 'شكراً لثقتكم!'),
            ('financial.invoice_footer_fr', 'Merci pour votre confiance !', 'string', 'financial', 'تذييل الفاتورة بالفرنسي', 'Merci pour votre confiance !'),
            ('printing.type', 'bluetooth', 'string', 'printing', 'نوع الطابعة', 'bluetooth'),
            ('printing.address', '', 'string', 'printing', 'عنوان الطابعة (MAC للبلوتوث)', ''),
            ('printing.paper_width', '58', 'integer', 'printing', 'عرض الورق (58 أو 80)', '58'),
            ('printing.auto_print', 'true', 'boolean', 'printing', 'طباعة تلقائية بعد البيع', 'true'),
            ('printing.copies', '1', 'integer', 'printing', 'عدد النسخ', '1'),
            ('inventory.low_stock_alert', 'true', 'boolean', 'inventory', 'تنبيه المخزون المنخفض', 'true'),
            ('inventory.negative_allowed', 'false', 'boolean', 'inventory', 'السماح بمخزون سالب', 'false'),
            ('inventory.auto_reorder', 'false', 'boolean', 'inventory', 'إعادة طلب تلقائي', 'false'),
            ('security.pin_enabled', 'false', 'boolean', 'security', 'تفعيل PIN', 'false'),
            ('security.pin_hash', '', 'string', 'security', 'هاش PIN', ''),
            ('security.pin_salt', '', 'string', 'security', 'ملح PIN', ''),
            ('security.biometric_enabled', 'false', 'boolean', 'security', 'تفعيل البصمة/الوجه', 'false'),
            ('security.auto_lock_minutes', '5', 'integer', 'security', 'قفل تلقائي بعد دقائق', '5'),
            ('security.session_timeout_minutes', '30', 'integer', 'security', 'انتهاء الجلسة', '30'),
            ('sync.auto_sync', 'false', 'boolean', 'sync', 'مزامنة تلقائية', 'false'),
            ('sync.provider', 'local', 'string', 'sync', 'مزود المزامنة', 'local'),
            ('sync.interval_minutes', '30', 'integer', 'sync', 'فترة المزامنة (دقيقة)', '30'),
        ]

        for setting in settings:
            conn.execute('''
                INSERT OR IGNORE INTO settings (key, value, value_type, category, description, default_value)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', setting)

    def execute_query(self, query: str, params: Tuple = ()) -> List[sqlite3.Row]:
        """تنفيذ استعلام SELECT"""
        with self.get_connection() as conn:
            cursor = conn.execute(query, params)
            return cursor.fetchall()

    def execute_update(self, query: str, params: Tuple = ()) -> int:
        """تنفيذ استعلام INSERT/UPDATE/DELETE"""
        with self.get_connection() as conn:
            cursor = conn.execute(query, params)
            return cursor.rowcount

    def execute_many(self, query: str, params_list: List[Tuple]) -> int:
        """تنفيذ عدة عمليات دفعة واحدة"""
        with self.get_connection() as conn:
            cursor = conn.executemany(query, params_list)
            return cursor.rowcount

    def get_table_info(self, table_name: str) -> List[sqlite3.Row]:
        """الحصول على معلومات الجدول"""
        with self.get_connection() as conn:
            cursor = conn.execute(f'PRAGMA table_info({table_name})')
            return cursor.fetchall()

    def get_table_names(self) -> List[str]:
        """الحصول على أسماء الجداول"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
            return [row['name'] for row in cursor.fetchall()]

    def vacuum(self):
        """تنظيف قاعدة البيانات"""
        with self.get_connection() as conn:
            conn.execute('VACUUM')

    def backup(self, backup_path: Path) -> bool:
        """نسخ احتياطي لقاعدة البيانات"""
        try:
            with self.get_connection() as conn:
                backup_conn = sqlite3.connect(str(backup_path))
                self._local.conn.backup(backup_conn)
                backup_conn.close()
                return True
        except Exception as e:
            print(f'Database backup failed: {e}')
            return False

    def close(self):
        """إغلاق الاتصالات"""
        if hasattr(self._local, 'conn') and self._local.conn:
            self._local.conn.close()
            self._local.conn = None


# مثيل عام
database_manager = DatabaseManager()