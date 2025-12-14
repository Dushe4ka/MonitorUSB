#!/usr/bin/env python3
"""
Главный файл приложения MonitorUSB
"""
import sys
import os
from pathlib import Path
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon

# Добавляем путь к модулям
sys.path.insert(0, str(Path(__file__).parent))

from src.database.db_manager import DatabaseManager
from src.gui.login_window import LoginWindow
from src.gui.admin_window import AdminWindow
from src.gui.background_window import BackgroundWindow
from src.usb_monitor.usb_monitor import USBMonitor
from src.usb_monitor.usb_watcher import USBWatcher
from src.utils.logger_config import get_logger
from PyQt6.QtWidgets import QSystemTrayIcon

logger = get_logger(__name__)


class MonitorUSBApp:
    """Главный класс приложения"""
    
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setApplicationName("MonitorUSB")
        self.app.setQuitOnLastWindowClosed(False)  # Не закрывать при закрытии окна
        
        # Установка иконки приложения
        icon_path = Path(__file__).parent / "icons" / "main_icon.png"
        if icon_path.exists():
            self.app.setWindowIcon(QIcon(str(icon_path)))
        
        self.db_manager = DatabaseManager()
        self.usb_monitor = USBMonitor(self.db_manager)
        self.usb_watcher = None
        self.background_window = None
        
        # Проверка прав root (для блокировки USB)
        self._check_permissions()
    
    def _check_permissions(self):
        """Проверка прав доступа"""
        if os.geteuid() != 0:
            logger.warning("Приложение запущено без прав root. Блокировка USB может не работать.")
            # Не показываем предупреждение пользователю, просто логируем
    
    def show_login(self):
        """Показать окно авторизации"""
        self.login_window = LoginWindow(self.db_manager)
        self.login_window.login_success.connect(self.handle_login)
        self.login_window.show()
    
    def handle_login(self, user_data: dict):
        """Обработка успешной авторизации"""
        self.login_window.close()
        
        if user_data['is_admin']:
            # Администратор - показываем панель управления
            self.admin_window = AdminWindow(self.db_manager, user_data)
            self.admin_window.show()
        else:
            # Обычный пользователь - работаем в фоновом режиме
            self.start_background_mode(user_data)
    
    def start_background_mode(self, user_data: dict):
        """Запустить фоновый режим для обычного пользователя"""
        # Создаем наблюдатель USB
        self.usb_watcher = USBWatcher(
            self.usb_monitor,
            user_data['id'],
            user_data['username'],
            check_interval=2
        )
        self.usb_watcher.start()
        
        # Создаем фоновое окно (системный трей)
        self.background_window = BackgroundWindow(self.usb_watcher)
        
        # Проверяем уже подключенные устройства
        self.usb_monitor.check_and_handle_usb(user_data['id'], user_data['username'])
        
        logger.info(f"Фоновый режим запущен для пользователя: {user_data['username']}")
        
        # Показываем уведомление
        if self.background_window.tray_icon:
            self.background_window.show_message(
                "MonitorUSB",
                f"Мониторинг USB запущен для пользователя {user_data['full_name']}",
                QSystemTrayIcon.MessageIcon.Information
            )
    
    def run(self):
        """Запустить приложение"""
        try:
            self.show_login()
            return self.app.exec()
        except Exception as e:
            logger.error(f"Критическая ошибка: {e}", exc_info=True)
            QMessageBox.critical(
                None,
                "Критическая ошибка",
                f"Произошла критическая ошибка:\n{str(e)}\n\nПроверьте логи для подробностей."
            )
            return 1
        finally:
            # Очистка ресурсов
            if self.usb_watcher:
                self.usb_watcher.stop()
            if self.db_manager:
                self.db_manager.close()


def main():
    """Точка входа"""
    app = MonitorUSBApp()
    sys.exit(app.run())


if __name__ == "__main__":
    main()

