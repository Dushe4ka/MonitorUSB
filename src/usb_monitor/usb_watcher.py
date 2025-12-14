"""
Модуль для отслеживания подключения USB устройств в реальном времени
"""
import threading
import time
from typing import Optional
from src.utils.logger_config import get_logger

logger = get_logger(__name__)


class USBWatcher:
    """Класс для отслеживания подключения USB устройств"""
    
    def __init__(self, usb_monitor, user_id: int, username: str, check_interval: int = 2):
        """
        Инициализация наблюдателя
        
        Args:
            usb_monitor: Экземпляр USBMonitor
            user_id: ID пользователя
            username: Имя пользователя
            check_interval: Интервал проверки в секундах
        """
        self.usb_monitor = usb_monitor
        self.user_id = user_id
        self.username = username
        self.check_interval = check_interval
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.known_devices = set()  # Множество известных устройств
    
    def start(self):
        """Запустить наблюдение"""
        if self.running:
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._watch_loop, daemon=True)
        self.thread.start()
        logger.info("USB Watcher запущен")
    
    def stop(self):
        """Остановить наблюдение"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("USB Watcher остановлен")
    
    def _watch_loop(self):
        """Основной цикл наблюдения"""
        while self.running:
            try:
                devices = self.usb_monitor.get_usb_devices()
                current_devices = {d.get('serial', '') for d in devices if d.get('serial')}
                
                # Находим новые устройства
                new_devices = current_devices - self.known_devices
                
                if new_devices:
                    # Проверяем и обрабатываем новые устройства
                    self.usb_monitor.check_and_handle_usb(self.user_id, self.username)
                    self.known_devices = current_devices
                
                time.sleep(self.check_interval)
            
            except Exception as e:
                logger.error(f"Ошибка в цикле наблюдения USB: {e}")
                time.sleep(self.check_interval)

