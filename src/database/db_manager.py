"""
Менеджер базы данных SQLite для MonitorUSB
"""
import sqlite3
import os
from pathlib import Path
from typing import Optional, List, Dict, Tuple
from datetime import datetime
from src.utils.logger_config import get_logger

logger = get_logger(__name__)


class DatabaseManager:
    """Класс для управления базой данных SQLite"""
    
    def __init__(self, db_path: str = "monitor_usb.db"):
        """
        Инициализация менеджера БД
        
        Args:
            db_path: Путь к файлу базы данных
        """
        self.db_path = db_path
        self.conn: Optional[sqlite3.Connection] = None
        self._init_database()
    
    def _get_connection(self) -> sqlite3.Connection:
        """Получить соединение с БД"""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
        return self.conn
    
    def _init_database(self):
        """Инициализация структуры БД"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Таблица пользователей
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                full_name TEXT NOT NULL,
                is_admin INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Таблица правил USB
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usb_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                usb_serial TEXT NOT NULL,
                usb_vendor_id TEXT,
                usb_product_id TEXT,
                usb_vendor_name TEXT,
                usb_product_name TEXT,
                is_allowed INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                UNIQUE(user_id, usb_serial)
            )
        """)
        
        # Таблица журнала событий
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS event_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT NOT NULL,
                usb_serial TEXT NOT NULL,
                usb_vendor_id TEXT,
                usb_product_id TEXT,
                usb_vendor_name TEXT,
                usb_product_name TEXT,
                event_type TEXT NOT NULL,
                event_message TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            )
        """)
        
        # Создание индексов
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_rules_user_id ON usb_rules(user_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_rules_serial ON usb_rules(usb_serial)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_log_user_id ON event_log(user_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_log_timestamp ON event_log(timestamp)")
        
        conn.commit()
        
        # Создание администратора по умолчанию
        self._create_default_admin()
        
        logger.info("База данных инициализирована")
    
    def _create_default_admin(self):
        """Создание администратора по умолчанию"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Проверяем, существует ли уже админ
        cursor.execute("SELECT id FROM users WHERE username = ?", ("admin",))
        if cursor.fetchone() is None:
            # Простой хеш пароля (в продакшене использовать bcrypt)
            import hashlib
            password_hash = hashlib.sha256("admin".encode()).hexdigest()
            cursor.execute("""
                INSERT INTO users (username, password, full_name, is_admin)
                VALUES (?, ?, ?, ?)
            """, ("admin", password_hash, "Администратор", 1))
            conn.commit()
            logger.info("Создан администратор по умолчанию")
    
    # Методы для работы с пользователями
    def authenticate_user(self, username: str, password: str) -> Optional[Dict]:
        """
        Аутентификация пользователя
        
        Args:
            username: Имя пользователя
            password: Пароль
            
        Returns:
            Словарь с данными пользователя или None
        """
        import hashlib
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, username, full_name, is_admin
            FROM users
            WHERE username = ? AND password = ?
        """, (username, password_hash))
        
        row = cursor.fetchone()
        if row:
            return {
                'id': row[0],
                'username': row[1],
                'full_name': row[2],
                'is_admin': bool(row[3])
            }
        return None
    
    def get_all_users(self) -> List[Dict]:
        """Получить всех пользователей"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, username, full_name, is_admin, created_at
            FROM users
            ORDER BY username
        """)
        
        return [dict(row) for row in cursor.fetchall()]
    
    def add_user(self, username: str, password: str, full_name: str) -> bool:
        """
        Добавить пользователя
        
        Args:
            username: Имя пользователя
            password: Пароль
            full_name: Полное имя
            
        Returns:
            True если успешно, False если пользователь уже существует
        """
        import hashlib
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO users (username, password, full_name)
                VALUES (?, ?, ?)
            """, (username, password_hash, full_name))
            conn.commit()
            logger.info(f"Добавлен пользователь: {username}")
            return True
        except sqlite3.IntegrityError:
            logger.warning(f"Пользователь {username} уже существует")
            return False
    
    def update_user(self, user_id: int, username: str, password: Optional[str], full_name: str) -> bool:
        """
        Обновить данные пользователя
        
        Args:
            user_id: ID пользователя
            username: Новое имя пользователя
            password: Новый пароль (None если не менять)
            full_name: Новое полное имя
            
        Returns:
            True если успешно
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            if password:
                import hashlib
                password_hash = hashlib.sha256(password.encode()).hexdigest()
                cursor.execute("""
                    UPDATE users
                    SET username = ?, password = ?, full_name = ?
                    WHERE id = ?
                """, (username, password_hash, full_name, user_id))
            else:
                cursor.execute("""
                    UPDATE users
                    SET username = ?, full_name = ?
                    WHERE id = ?
                """, (username, full_name, user_id))
            
            conn.commit()
            logger.info(f"Обновлен пользователь ID: {user_id}")
            return True
        except sqlite3.IntegrityError:
            logger.warning(f"Пользователь {username} уже существует")
            return False
    
    def delete_user(self, user_id: int) -> bool:
        """
        Удалить пользователя
        
        Args:
            user_id: ID пользователя
            
        Returns:
            True если успешно
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        logger.info(f"Удален пользователь ID: {user_id}")
        return True
    
    # Методы для работы с правилами USB
    def add_usb_rule(self, user_id: Optional[int], usb_serial: str, 
                     usb_vendor_id: str = None, usb_product_id: str = None,
                     usb_vendor_name: str = None, usb_product_name: str = None) -> bool:
        """
        Добавить правило для USB устройства
        
        Args:
            user_id: ID пользователя (None для всех пользователей)
            usb_serial: Серийный номер USB устройства
            usb_vendor_id: ID производителя
            usb_product_id: ID продукта
            usb_vendor_name: Имя производителя
            usb_product_name: Имя продукта
            
        Returns:
            True если успешно
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO usb_rules (user_id, usb_serial, usb_vendor_id, usb_product_id,
                                      usb_vendor_name, usb_product_name, is_allowed)
                VALUES (?, ?, ?, ?, ?, ?, 1)
            """, (user_id, usb_serial, usb_vendor_id, usb_product_id, usb_vendor_name, usb_product_name))
            conn.commit()
            logger.info(f"Добавлено правило USB: {usb_serial} для пользователя {user_id}")
            return True
        except sqlite3.IntegrityError:
            logger.warning(f"Правило для {usb_serial} уже существует")
            return False
    
    def get_usb_rules(self, user_id: Optional[int] = None) -> List[Dict]:
        """
        Получить правила USB
        
        Args:
            user_id: ID пользователя (None для всех правил)
            
        Returns:
            Список правил
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        if user_id is not None:
            cursor.execute("""
                SELECT id, user_id, usb_serial, usb_vendor_id, usb_product_id,
                       usb_vendor_name, usb_product_name, is_allowed, created_at
                FROM usb_rules
                WHERE user_id = ? OR user_id IS NULL
                ORDER BY user_id, usb_serial
            """, (user_id,))
        else:
            cursor.execute("""
                SELECT id, user_id, usb_serial, usb_vendor_id, usb_product_id,
                       usb_vendor_name, usb_product_name, is_allowed, created_at
                FROM usb_rules
                ORDER BY user_id, usb_serial
            """)
        
        return [dict(row) for row in cursor.fetchall()]
    
    def delete_usb_rule(self, rule_id: int) -> bool:
        """
        Удалить правило USB
        
        Args:
            rule_id: ID правила
            
        Returns:
            True если успешно
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM usb_rules WHERE id = ?", (rule_id,))
        conn.commit()
        logger.info(f"Удалено правило USB ID: {rule_id}")
        return True
    
    def is_usb_allowed(self, user_id: int, usb_serial: str) -> bool:
        """
        Проверить, разрешено ли USB устройство для пользователя
        
        Args:
            user_id: ID пользователя
            usb_serial: Серийный номер USB устройства
            
        Returns:
            True если разрешено, False если запрещено
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Сначала проверяем правила для конкретного пользователя
        cursor.execute("""
            SELECT is_allowed FROM usb_rules
            WHERE user_id = ? AND usb_serial = ?
        """, (user_id, usb_serial))
        
        result = cursor.fetchone()
        if result:
            return bool(result[0])
        
        # Затем проверяем общие правила (user_id IS NULL)
        cursor.execute("""
            SELECT is_allowed FROM usb_rules
            WHERE user_id IS NULL AND usb_serial = ?
        """, (usb_serial,))
        
        result = cursor.fetchone()
        if result:
            return bool(result[0])
        
        # По умолчанию запрещено (правило для всех - запрещены все кроме разрешенных)
        return False
    
    # Методы для работы с журналом событий
    def add_event(self, user_id: Optional[int], username: str, usb_serial: str,
                  usb_vendor_id: str = None, usb_product_id: str = None,
                  usb_vendor_name: str = None, usb_product_name: str = None,
                  event_type: str = "info", event_message: str = None):
        """
        Добавить событие в журнал
        
        Args:
            user_id: ID пользователя
            username: Имя пользователя
            usb_serial: Серийный номер USB
            usb_vendor_id: ID производителя
            usb_product_id: ID продукта
            usb_vendor_name: Имя производителя
            usb_product_name: Имя продукта
            event_type: Тип события (info/warning)
            event_message: Сообщение события
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO event_log (user_id, username, usb_serial, usb_vendor_id, usb_product_id,
                                  usb_vendor_name, usb_product_name, event_type, event_message)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, username, usb_serial, usb_vendor_id, usb_product_id,
              usb_vendor_name, usb_product_name, event_type, event_message))
        conn.commit()
        logger.info(f"Добавлено событие: {event_type} для пользователя {username}")
    
    def get_events(self, limit: int = 1000, user_id: Optional[int] = None) -> List[Dict]:
        """
        Получить события из журнала
        
        Args:
            limit: Максимальное количество событий
            user_id: ID пользователя (None для всех)
            
        Returns:
            Список событий
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        if user_id is not None:
            cursor.execute("""
                SELECT id, user_id, username, usb_serial, usb_vendor_id, usb_product_id,
                       usb_vendor_name, usb_product_name, event_type, event_message, timestamp
                FROM event_log
                WHERE user_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (user_id, limit))
        else:
            cursor.execute("""
                SELECT id, user_id, username, usb_serial, usb_vendor_id, usb_product_id,
                       usb_vendor_name, usb_product_name, event_type, event_message, timestamp
                FROM event_log
                ORDER BY timestamp DESC
                LIMIT ?
            """, (limit,))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def close(self):
        """Закрыть соединение с БД"""
        if self.conn:
            self.conn.close()
            self.conn = None
            logger.info("Соединение с БД закрыто")

