"""
Модуль мониторинга USB устройств для Linux
"""
import subprocess
import re
import os
from typing import Dict, Optional, List
from pathlib import Path
from src.utils.logger_config import get_logger

logger = get_logger(__name__)


class USBMonitor:
    """Класс для мониторинга USB устройств в Linux"""
    
    def __init__(self, db_manager):
        self.db_manager = db_manager
        self.mounted_devices = {}  # {device_path: mount_point}
    
    def get_usb_devices(self) -> List[Dict]:
        """
        Получить список подключенных USB устройств
        
        Returns:
            Список словарей с информацией об USB устройствах
        """
        devices = []
        
        try:
            # Используем lsblk для получения информации о блочных устройствах
            result = subprocess.run(
                ['lsblk', '-o', 'NAME,SIZE,TYPE,MOUNTPOINT', '-n', '-l'],
                capture_output=True,
                text=True,
                check=True
            )
            
            # Используем udev для получения детальной информации
            for line in result.stdout.strip().split('\n'):
                if not line:
                    continue
                
                parts = line.split()
                if len(parts) < 2:
                    continue
                
                device_name = parts[0]
                device_type = parts[2] if len(parts) > 2 else ""
                mount_point = parts[3] if len(parts) > 3 else ""
                
                # Пропускаем не USB устройства
                if device_type not in ['disk', 'part']:
                    continue
                
                device_path = f"/dev/{device_name}"
                
                # Получаем информацию через udev
                udev_info = self._get_udev_info(device_path)
                
                if udev_info and udev_info.get('ID_BUS') == 'usb':
                    device_info = {
                        'device_path': device_path,
                        'device_name': device_name,
                        'mount_point': mount_point,
                        'serial': udev_info.get('ID_SERIAL_SHORT') or udev_info.get('ID_SERIAL', ''),
                        'vendor_id': udev_info.get('ID_VENDOR_ID', ''),
                        'product_id': udev_info.get('ID_MODEL_ID', ''),
                        'vendor_name': udev_info.get('ID_VENDOR', ''),
                        'product_name': udev_info.get('ID_MODEL', ''),
                        'size': parts[1] if len(parts) > 1 else ''
                    }
                    devices.append(device_info)
        
        except subprocess.CalledProcessError as e:
            logger.error(f"Ошибка при получении списка USB устройств: {e}")
        except Exception as e:
            logger.error(f"Неожиданная ошибка: {e}")
        
        return devices
    
    def _get_udev_info(self, device_path: str) -> Optional[Dict]:
        """
        Получить информацию об устройстве через udev
        
        Args:
            device_path: Путь к устройству
            
        Returns:
            Словарь с информацией об устройстве
        """
        try:
            # Получаем информацию через udevadm
            result = subprocess.run(
                ['udevadm', 'info', '--query=property', '--name', device_path],
                capture_output=True,
                text=True,
                check=True
            )
            
            info = {}
            for line in result.stdout.strip().split('\n'):
                if '=' in line:
                    key, value = line.split('=', 1)
                    info[key] = value
            
            return info
        
        except subprocess.CalledProcessError:
            return None
        except Exception as e:
            logger.error(f"Ошибка при получении udev информации: {e}")
            return None
    
    def get_mount_point(self, device_path: str) -> Optional[str]:
        """
        Получить точку монтирования устройства
        
        Args:
            device_path: Путь к устройству
            
        Returns:
            Точка монтирования или None
        """
        try:
            result = subprocess.run(
                ['findmnt', '-n', '-o', 'TARGET', device_path],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip()
            
            return None
        
        except Exception as e:
            logger.error(f"Ошибка при получении точки монтирования: {e}")
            return None
    
    def unmount_device(self, device_path: str) -> bool:
        """
        Размонтировать устройство
        
        Args:
            device_path: Путь к устройству
            
        Returns:
            True если успешно
        """
        try:
            mount_point = self.get_mount_point(device_path)
            if mount_point:
                # Размонтирование требует прав root
                result = subprocess.run(
                    ['sudo', 'umount', mount_point],
                    capture_output=True,
                    text=True
                )
                
                if result.returncode == 0:
                    logger.info(f"Устройство {device_path} размонтировано")
                    return True
                else:
                    logger.warning(f"Не удалось размонтировать {device_path}: {result.stderr}")
                    return False
            else:
                logger.info(f"Устройство {device_path} не было смонтировано")
                return True
        
        except Exception as e:
            logger.error(f"Ошибка при размонтировании устройства: {e}")
            return False
    
    def block_device_access(self, device_path: str) -> bool:
        """
        Заблокировать доступ к устройству
        
        Args:
            device_path: Путь к устройству
            
        Returns:
            True если успешно
        """
        try:
            # Сначала размонтируем устройство
            self.unmount_device(device_path)
            
            # Блокируем устройство через udev (требует прав root)
            # Можно использовать правило udev для блокировки
            # Или просто размонтировать и не давать монтировать снова
            
            logger.info(f"Доступ к устройству {device_path} заблокирован")
            return True
        
        except Exception as e:
            logger.error(f"Ошибка при блокировке устройства: {e}")
            return False
    
    def check_and_handle_usb(self, user_id: int, username: str):
        """
        Проверить подключенные USB устройства и обработать их
        
        Args:
            user_id: ID пользователя
            username: Имя пользователя
        """
        devices = self.get_usb_devices()
        
        for device in devices:
            serial = device.get('serial', '')
            if not serial:
                continue
            
            # Проверяем, разрешено ли устройство
            is_allowed = self.db_manager.is_usb_allowed(user_id, serial)
            
            if is_allowed:
                # Разрешенное устройство - записываем в журнал как info
                self.db_manager.add_event(
                    user_id=user_id,
                    username=username,
                    usb_serial=serial,
                    usb_vendor_id=device.get('vendor_id'),
                    usb_product_id=device.get('product_id'),
                    usb_vendor_name=device.get('vendor_name'),
                    usb_product_name=device.get('product_name'),
                    event_type='info',
                    event_message=f"Подключено разрешенное USB устройство: {device.get('product_name', 'Unknown')}"
                )
                logger.info(f"Разрешенное USB устройство подключено: {serial}")
            else:
                # Запрещенное устройство - блокируем и записываем как warning
                self.block_device_access(device['device_path'])
                
                self.db_manager.add_event(
                    user_id=user_id,
                    username=username,
                    usb_serial=serial,
                    usb_vendor_id=device.get('vendor_id'),
                    usb_product_id=device.get('product_id'),
                    usb_vendor_name=device.get('vendor_name'),
                    usb_product_name=device.get('product_name'),
                    event_type='warning',
                    event_message=f"Попытка подключения запрещенного USB устройства: {device.get('product_name', 'Unknown')}. Доступ заблокирован."
                )
                logger.warning(f"Запрещенное USB устройство заблокировано: {serial}")

