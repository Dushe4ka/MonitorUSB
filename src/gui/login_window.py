"""
Окно авторизации
"""
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QPushButton, QMessageBox)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QIcon
from pathlib import Path
from src.utils.logger_config import get_logger

logger = get_logger(__name__)


class LoginWindow(QWidget):
    """Окно авторизации пользователей"""
    
    login_success = pyqtSignal(dict)  # Сигнал успешной авторизации
    
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.init_ui()
    
    def init_ui(self):
        """Инициализация интерфейса"""
        self.setWindowTitle("MonitorUSB - Авторизация")
        
        # Установка иконки
        icon_path = Path(__file__).parent.parent.parent / "icons" / "main_icon.png"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))
        
        # Основной layout с центрированием
        main_layout = QVBoxLayout()
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(40, 40, 40, 40)
        
        # Добавляем растяжку сверху для центрирования
        main_layout.addStretch()
        
        # Контейнер для формы (центрирование)
        form_container = QWidget()
        form_container.setMaximumWidth(500)
        form_container_layout = QVBoxLayout()
        form_container_layout.setSpacing(20)
        
        # Заголовок
        title_label = QLabel("MonitorUSB")
        title_font = QFont()
        title_font.setPointSize(32)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        form_container_layout.addWidget(title_label)
        
        subtitle_label = QLabel("Система мониторинга USB устройств")
        subtitle_font = QFont()
        subtitle_font.setPointSize(14)
        subtitle_label.setFont(subtitle_font)
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle_label.setStyleSheet("color: #666;")
        form_container_layout.addWidget(subtitle_label)
        
        form_container_layout.addSpacing(40)
        
        # Поля ввода
        input_layout = QVBoxLayout()
        input_layout.setSpacing(15)
        
        # Логин
        login_label = QLabel("Логин:")
        login_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        input_layout.addWidget(login_label)
        
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Введите логин")
        self.username_input.setMinimumHeight(45)
        self.username_input.setStyleSheet("""
            QLineEdit {
                padding: 10px;
                border: 2px solid #ddd;
                border-radius: 5px;
                font-size: 14px;
            }
            QLineEdit:focus {
                border: 2px solid #4CAF50;
            }
        """)
        input_layout.addWidget(self.username_input)
        
        # Пароль
        password_label = QLabel("Пароль:")
        password_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        input_layout.addWidget(password_label)
        
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Введите пароль")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setMinimumHeight(45)
        self.password_input.setStyleSheet("""
            QLineEdit {
                padding: 10px;
                border: 2px solid #ddd;
                border-radius: 5px;
                font-size: 14px;
            }
            QLineEdit:focus {
                border: 2px solid #4CAF50;
            }
        """)
        input_layout.addWidget(self.password_input)
        
        form_container_layout.addLayout(input_layout)
        
        form_container_layout.addSpacing(25)
        
        # Кнопка входа
        login_button = QPushButton("Войти")
        login_button.setMinimumHeight(50)
        login_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:pressed {
                background-color: #3d8b40;
            }
        """)
        login_button.clicked.connect(self.handle_login)
        form_container_layout.addWidget(login_button)
        
        form_container.setLayout(form_container_layout)
        
        # Центрируем контейнер формы
        main_layout.addWidget(form_container, alignment=Qt.AlignmentFlag.AlignCenter)
        
        # Подсказка для Enter
        self.password_input.returnPressed.connect(self.handle_login)
        self.username_input.returnPressed.connect(lambda: self.password_input.setFocus())
        
        # Добавляем растяжку снизу для центрирования
        main_layout.addStretch()
        
        self.setLayout(main_layout)
        
        # Установка стиля окна
        self.setStyleSheet("""
            QWidget {
                background-color: #f5f5f5;
            }
        """)
        
        # Полноэкранный режим (после полной инициализации UI)
        self.showFullScreen()
    
    def handle_login(self):
        """Обработка попытки входа"""
        username = self.username_input.text().strip()
        password = self.password_input.text()
        
        if not username or not password:
            QMessageBox.warning(self, "Ошибка", "Пожалуйста, введите логин и пароль")
            return
        
        user = self.db_manager.authenticate_user(username, password)
        
        if user:
            logger.info(f"Успешная авторизация пользователя: {username}")
            self.login_success.emit(user)
        else:
            logger.warning(f"Неудачная попытка входа: {username}")
            QMessageBox.warning(self, "Ошибка", "Неверный логин или пароль")
            self.password_input.clear()
    
    def showEvent(self, event):
        """При показе окна фокус на поле логина"""
        super().showEvent(event)
        # Проверяем, что username_input уже создан
        if hasattr(self, 'username_input') and self.username_input:
            self.username_input.setFocus()

