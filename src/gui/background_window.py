"""
Окно фонового режима для обычных пользователей
"""
from PyQt6.QtWidgets import QSystemTrayIcon, QMenu, QApplication, QStyle
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QAction
from typing import Optional
from pathlib import Path
from src.utils.logger_config import get_logger

logger = get_logger(__name__)


class BackgroundWindow:
    """Класс для работы в фоновом режиме (системный трей)"""
    
    def __init__(self, usb_watcher):
        """
        Инициализация фонового окна
        
        Args:
            usb_watcher: Экземпляр USBWatcher
        """
        self.usb_watcher = usb_watcher
        self.tray_icon: Optional[QSystemTrayIcon] = None
        self.init_tray()
    
    def init_tray(self):
        """Инициализация системного трея"""
        if not QSystemTrayIcon.isSystemTrayAvailable():
            logger.warning("Системный трей недоступен")
            return
        
        # Создаем иконку трея
        icon_path = Path(__file__).parent.parent.parent / "icons" / "main_icon.png"
        if icon_path.exists():
            icon = QIcon(str(icon_path))
        else:
            # Правильный синтаксис для PyQt6
            app = QApplication.instance()
            if app:
                icon = app.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)
            else:
                icon = QIcon()  # Пустая иконка если приложение не инициализировано
        
        self.tray_icon = QSystemTrayIcon(icon, QApplication.instance())
        self.tray_icon.setToolTip("MonitorUSB - Мониторинг USB устройств")
        
        # Создаем меню
        menu = QMenu()
        
        show_action = QAction("Показать информацию", QApplication.instance())
        show_action.triggered.connect(self.show_info)
        menu.addAction(show_action)
        
        menu.addSeparator()
        
        exit_action = QAction("Выход", QApplication.instance())
        exit_action.triggered.connect(self.exit_application)
        menu.addAction(exit_action)
        
        self.tray_icon.setContextMenu(menu)
        self.tray_icon.activated.connect(self.tray_icon_activated)
        
        self.tray_icon.show()
        logger.info("Системный трей инициализирован")
    
    def tray_icon_activated(self, reason):
        """Обработка активации иконки трея"""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_info()
    
    def show_info(self):
        """Показать информацию о программе"""
        from PyQt6.QtWidgets import QMessageBox
        msg = QMessageBox()
        msg.setWindowTitle("MonitorUSB")
        msg.setText("MonitorUSB работает в фоновом режиме")
        msg.setInformativeText("Программа отслеживает подключение USB устройств.\nВсе события записываются в журнал.")
        msg.setIcon(QMessageBox.Icon.Information)
        msg.exec()
    
    def exit_application(self):
        """Выход из приложения"""
        if self.usb_watcher:
            self.usb_watcher.stop()
        QApplication.instance().quit()
    
    def show_message(self, title: str, message: str, icon=QSystemTrayIcon.MessageIcon.Information):
        """
        Показать уведомление
        
        Args:
            title: Заголовок
            message: Сообщение
            icon: Иконка уведомления
        """
        if self.tray_icon:
            self.tray_icon.showMessage(title, message, icon, 5000)

