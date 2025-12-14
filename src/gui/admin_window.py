"""
Главное окно администратора
"""
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
                             QTableWidget, QTableWidgetItem, QPushButton,
                             QDialog, QLabel, QLineEdit, QMessageBox, QHeaderView,
                             QAbstractItemView, QComboBox, QGroupBox, QFormLayout)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QColor, QFont
from pathlib import Path
from src.utils.logger_config import get_logger

logger = get_logger(__name__)


class AdminWindow(QWidget):
    """Главное окно администратора с вкладками"""
    
    def __init__(self, db_manager, user_data):
        super().__init__()
        self.db_manager = db_manager
        self.user_data = user_data
        self.init_ui()
        self.load_data()
    
    def init_ui(self):
        """Инициализация интерфейса"""
        self.setWindowTitle("MonitorUSB - Панель администратора")
        self.setMinimumSize(1200, 800)
        
        # Установка иконки
        icon_path = Path(__file__).parent.parent.parent / "icons" / "main_icon.png"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))
        
        # Основной layout
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Заголовок
        header_layout = QHBoxLayout()
        title_label = QLabel("Панель администратора")
        title_font = QFont()
        title_font.setPointSize(20)
        title_font.setBold(True)
        title_label.setFont(title_font)
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        
        user_info = QLabel(f"Пользователь: {self.user_data['full_name']} ({self.user_data['username']})")
        user_info.setStyleSheet("color: #666; font-size: 12px;")
        header_layout.addWidget(user_info)
        
        main_layout.addLayout(header_layout)
        main_layout.addSpacing(20)
        
        # Вкладки
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #ddd;
                border-radius: 5px;
                background-color: white;
            }
            QTabBar::tab {
                background-color: #f0f0f0;
                padding: 10px 20px;
                margin-right: 2px;
                border-top-left-radius: 5px;
                border-top-right-radius: 5px;
            }
            QTabBar::tab:selected {
                background-color: white;
                border-bottom: 2px solid #4CAF50;
            }
        """)
        
        # Вкладка 1: Редактирование пользователей
        self.users_tab = UsersTab(self.db_manager)
        self.tabs.addTab(self.users_tab, "Пользователи")
        
        # Вкладка 2: Редактирование правил
        self.rules_tab = RulesTab(self.db_manager)
        self.tabs.addTab(self.rules_tab, "Правила USB")
        
        # Вкладка 3: Журнал событий
        self.log_tab = EventLogTab(self.db_manager)
        self.tabs.addTab(self.log_tab, "Журнал событий")
        
        main_layout.addWidget(self.tabs)
        
        self.setLayout(main_layout)
        
        # Подключение сигналов обновления
        self.users_tab.data_changed.connect(self.load_data)
        self.rules_tab.data_changed.connect(self.load_data)
    
    def load_data(self):
        """Загрузка данных во все вкладки"""
        self.users_tab.load_users()
        self.rules_tab.load_rules()
        self.log_tab.load_events()
    
    def closeEvent(self, event):
        """При закрытии окна"""
        self.db_manager.close()
        event.accept()


class UsersTab(QWidget):
    """Вкладка управления пользователями"""
    
    data_changed = pyqtSignal()
    
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.init_ui()
    
    def init_ui(self):
        """Инициализация интерфейса"""
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Кнопки управления
        buttons_layout = QHBoxLayout()
        
        add_button = QPushButton("Добавить пользователя")
        add_button.setStyleSheet(self._button_style("#4CAF50"))
        add_button.clicked.connect(self.add_user)
        buttons_layout.addWidget(add_button)
        
        edit_button = QPushButton("Редактировать")
        edit_button.setStyleSheet(self._button_style("#2196F3"))
        edit_button.clicked.connect(self.edit_user)
        buttons_layout.addWidget(edit_button)
        
        delete_button = QPushButton("Удалить")
        delete_button.setStyleSheet(self._button_style("#f44336"))
        delete_button.clicked.connect(self.delete_user)
        buttons_layout.addWidget(delete_button)
        
        buttons_layout.addStretch()
        
        refresh_button = QPushButton("Обновить")
        refresh_button.setStyleSheet(self._button_style("#757575"))
        refresh_button.clicked.connect(self.load_users)
        buttons_layout.addWidget(refresh_button)
        
        layout.addLayout(buttons_layout)
        
        # Таблица пользователей
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["ID", "Логин", "Полное имя", "Администратор"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet("""
            QTableWidget {
                border: 1px solid #ddd;
                border-radius: 5px;
                gridline-color: #e0e0e0;
            }
            QTableWidget::item {
                padding: 5px;
            }
        """)
        
        layout.addWidget(self.table)
        self.setLayout(layout)
    
    def _button_style(self, color):
        """Стиль для кнопок"""
        return f"""
            QPushButton {{
                background-color: {color};
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 16px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {self._darken_color(color)};
            }}
        """
    
    def _darken_color(self, color):
        """Затемнить цвет"""
        # Простое затемнение (в реальном приложении использовать более сложную логику)
        color_map = {
            "#4CAF50": "#45a049",
            "#2196F3": "#1976D2",
            "#f44336": "#d32f2f",
            "#757575": "#616161"
        }
        return color_map.get(color, color)
    
    def load_users(self):
        """Загрузка списка пользователей"""
        users = self.db_manager.get_all_users()
        self.table.setRowCount(len(users))
        
        for row, user in enumerate(users):
            self.table.setItem(row, 0, QTableWidgetItem(str(user['id'])))
            self.table.setItem(row, 1, QTableWidgetItem(user['username']))
            self.table.setItem(row, 2, QTableWidgetItem(user['full_name']))
            admin_text = "Да" if user['is_admin'] else "Нет"
            self.table.setItem(row, 3, QTableWidgetItem(admin_text))
        
        self.table.resizeColumnsToContents()
    
    def add_user(self):
        """Добавить пользователя"""
        dialog = UserDialog(self)
        if dialog.exec():
            username, password, full_name = dialog.get_data()
            if self.db_manager.add_user(username, password, full_name):
                QMessageBox.information(self, "Успех", "Пользователь успешно добавлен")
                self.load_users()
                self.data_changed.emit()
            else:
                QMessageBox.warning(self, "Ошибка", "Пользователь с таким логином уже существует")
    
    def edit_user(self):
        """Редактировать пользователя"""
        selected = self.table.currentRow()
        if selected < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите пользователя для редактирования")
            return
        
        user_id = int(self.table.item(selected, 0).text())
        username = self.table.item(selected, 1).text()
        full_name = self.table.item(selected, 2).text()
        
        dialog = UserDialog(self, username=username, full_name=full_name, edit_mode=True)
        if dialog.exec():
            new_username, password, new_full_name = dialog.get_data()
            if self.db_manager.update_user(user_id, new_username, password, new_full_name):
                QMessageBox.information(self, "Успех", "Данные пользователя обновлены")
                self.load_users()
                self.data_changed.emit()
            else:
                QMessageBox.warning(self, "Ошибка", "Пользователь с таким логином уже существует")
    
    def delete_user(self):
        """Удалить пользователя"""
        selected = self.table.currentRow()
        if selected < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите пользователя для удаления")
            return
        
        user_id = int(self.table.item(selected, 0).text())
        username = self.table.item(selected, 1).text()
        
        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Вы уверены, что хотите удалить пользователя '{username}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.db_manager.delete_user(user_id)
            QMessageBox.information(self, "Успех", "Пользователь удален")
            self.load_users()
            self.data_changed.emit()


class UserDialog(QDialog):
    """Диалог добавления/редактирования пользователя"""
    
    def __init__(self, parent=None, username="", full_name="", edit_mode=False):
        super().__init__(parent)
        self.edit_mode = edit_mode
        self.init_ui(username, full_name)
    
    def init_ui(self, username, full_name):
        """Инициализация интерфейса"""
        self.setWindowTitle("Редактировать пользователя" if self.edit_mode else "Добавить пользователя")
        self.setFixedSize(400, 250)
        
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        form_layout = QFormLayout()
        form_layout.setSpacing(10)
        
        self.username_input = QLineEdit()
        self.username_input.setText(username)
        form_layout.addRow("Логин:", self.username_input)
        
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        if not self.edit_mode:
            form_layout.addRow("Пароль:", self.password_input)
        else:
            self.password_input.setPlaceholderText("Оставьте пустым, чтобы не менять")
            form_layout.addRow("Новый пароль:", self.password_input)
        
        self.full_name_input = QLineEdit()
        self.full_name_input.setText(full_name)
        form_layout.addRow("Полное имя:", self.full_name_input)
        
        layout.addLayout(form_layout)
        layout.addStretch()
        
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()
        
        ok_button = QPushButton("OK")
        ok_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        ok_button.clicked.connect(self.accept)
        buttons_layout.addWidget(ok_button)
        
        cancel_button = QPushButton("Отмена")
        cancel_button.setStyleSheet("""
            QPushButton {
                background-color: #757575;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 20px;
            }
            QPushButton:hover {
                background-color: #616161;
            }
        """)
        cancel_button.clicked.connect(self.reject)
        buttons_layout.addWidget(cancel_button)
        
        layout.addLayout(buttons_layout)
        self.setLayout(layout)
    
    def get_data(self):
        """Получить данные из формы"""
        return (
            self.username_input.text().strip(),
            self.password_input.text() if self.password_input.text() else None,
            self.full_name_input.text().strip()
        )


class RulesTab(QWidget):
    """Вкладка управления правилами USB"""
    
    data_changed = pyqtSignal()
    
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.init_ui()
    
    def init_ui(self):
        """Инициализация интерфейса"""
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Группа для выбора пользователя
        user_group = QGroupBox("Применить правило")
        user_layout = QHBoxLayout()
        
        user_layout.addWidget(QLabel("Пользователь:"))
        self.user_combo = QComboBox()
        self.user_combo.addItem("Для всех пользователей", None)
        user_layout.addWidget(self.user_combo)
        
        user_layout.addStretch()
        
        add_button = QPushButton("Добавить правило")
        add_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        add_button.clicked.connect(self.add_rule)
        user_layout.addWidget(add_button)
        
        user_group.setLayout(user_layout)
        layout.addWidget(user_group)
        
        # Кнопки управления
        buttons_layout = QHBoxLayout()
        
        delete_button = QPushButton("Удалить правило")
        delete_button.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
        """)
        delete_button.clicked.connect(self.delete_rule)
        buttons_layout.addWidget(delete_button)
        
        buttons_layout.addStretch()
        
        refresh_button = QPushButton("Обновить")
        refresh_button.setStyleSheet("""
            QPushButton {
                background-color: #757575;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background-color: #616161;
            }
        """)
        refresh_button.clicked.connect(self.load_rules)
        buttons_layout.addWidget(refresh_button)
        
        layout.addLayout(buttons_layout)
        
        # Таблица правил
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "ID", "Пользователь", "Серийный номер", "Vendor ID", "Product ID",
            "Производитель", "Модель"
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet("""
            QTableWidget {
                border: 1px solid #ddd;
                border-radius: 5px;
                gridline-color: #e0e0e0;
            }
        """)
        
        layout.addWidget(self.table)
        self.setLayout(layout)
    
    def load_rules(self):
        """Загрузка правил"""
        # Обновление списка пользователей
        self.user_combo.clear()
        self.user_combo.addItem("Для всех пользователей", None)
        users = self.db_manager.get_all_users()
        for user in users:
            if not user['is_admin']:
                self.user_combo.addItem(f"{user['full_name']} ({user['username']})", user['id'])
        
        # Загрузка правил
        rules = self.db_manager.get_usb_rules()
        self.table.setRowCount(len(rules))
        
        for row, rule in enumerate(rules):
            self.table.setItem(row, 0, QTableWidgetItem(str(rule['id'])))
            
            if rule['user_id'] is None:
                user_text = "Все пользователи"
            else:
                users_dict = {u['id']: u for u in users}
                user = users_dict.get(rule['user_id'], {})
                user_text = f"{user.get('full_name', '')} ({user.get('username', '')})"
            
            self.table.setItem(row, 1, QTableWidgetItem(user_text))
            self.table.setItem(row, 2, QTableWidgetItem(rule['usb_serial'] or ""))
            self.table.setItem(row, 3, QTableWidgetItem(rule['usb_vendor_id'] or ""))
            self.table.setItem(row, 4, QTableWidgetItem(rule['usb_product_id'] or ""))
            self.table.setItem(row, 5, QTableWidgetItem(rule['usb_vendor_name'] or ""))
            self.table.setItem(row, 6, QTableWidgetItem(rule['usb_product_name'] or ""))
        
        self.table.resizeColumnsToContents()
    
    def add_rule(self):
        """Добавить правило"""
        dialog = RuleDialog(self)
        if dialog.exec():
            user_id = self.user_combo.currentData()
            usb_data = dialog.get_data()
            
            if self.db_manager.add_usb_rule(
                user_id, usb_data['serial'],
                usb_data['vendor_id'], usb_data['product_id'],
                usb_data['vendor_name'], usb_data['product_name']
            ):
                QMessageBox.information(self, "Успех", "Правило успешно добавлено")
                self.load_rules()
                self.data_changed.emit()
            else:
                QMessageBox.warning(self, "Ошибка", "Такое правило уже существует")
    
    def delete_rule(self):
        """Удалить правило"""
        selected = self.table.currentRow()
        if selected < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите правило для удаления")
            return
        
        rule_id = int(self.table.item(selected, 0).text())
        
        reply = QMessageBox.question(
            self, "Подтверждение",
            "Вы уверены, что хотите удалить это правило?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.db_manager.delete_usb_rule(rule_id)
            QMessageBox.information(self, "Успех", "Правило удалено")
            self.load_rules()
            self.data_changed.emit()


class RuleDialog(QDialog):
    """Диалог добавления правила USB"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
    
    def init_ui(self):
        """Инициализация интерфейса"""
        self.setWindowTitle("Добавить правило USB")
        self.setFixedSize(500, 300)
        
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        form_layout = QFormLayout()
        form_layout.setSpacing(10)
        
        self.serial_input = QLineEdit()
        self.serial_input.setPlaceholderText("Обязательное поле")
        form_layout.addRow("Серийный номер *:", self.serial_input)
        
        self.vendor_id_input = QLineEdit()
        form_layout.addRow("Vendor ID:", self.vendor_id_input)
        
        self.product_id_input = QLineEdit()
        form_layout.addRow("Product ID:", self.product_id_input)
        
        self.vendor_name_input = QLineEdit()
        form_layout.addRow("Производитель:", self.vendor_name_input)
        
        self.product_name_input = QLineEdit()
        form_layout.addRow("Модель:", self.product_name_input)
        
        layout.addLayout(form_layout)
        layout.addStretch()
        
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()
        
        ok_button = QPushButton("OK")
        ok_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        ok_button.clicked.connect(self.accept)
        buttons_layout.addWidget(ok_button)
        
        cancel_button = QPushButton("Отмена")
        cancel_button.setStyleSheet("""
            QPushButton {
                background-color: #757575;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 20px;
            }
            QPushButton:hover {
                background-color: #616161;
            }
        """)
        cancel_button.clicked.connect(self.reject)
        buttons_layout.addWidget(cancel_button)
        
        layout.addLayout(buttons_layout)
        self.setLayout(layout)
    
    def get_data(self):
        """Получить данные из формы"""
        return {
            'serial': self.serial_input.text().strip(),
            'vendor_id': self.vendor_id_input.text().strip() or None,
            'product_id': self.product_id_input.text().strip() or None,
            'vendor_name': self.vendor_name_input.text().strip() or None,
            'product_name': self.product_name_input.text().strip() or None
        }
    
    def accept(self):
        """Проверка перед принятием"""
        if not self.serial_input.text().strip():
            QMessageBox.warning(self, "Ошибка", "Серийный номер обязателен для заполнения")
            return
        super().accept()


class EventLogTab(QWidget):
    """Вкладка журнала событий"""
    
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.init_ui()
    
    def init_ui(self):
        """Инициализация интерфейса"""
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Кнопки управления
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()
        
        refresh_button = QPushButton("Обновить")
        refresh_button.setStyleSheet("""
            QPushButton {
                background-color: #757575;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background-color: #616161;
            }
        """)
        refresh_button.clicked.connect(self.load_events)
        buttons_layout.addWidget(refresh_button)
        
        layout.addLayout(buttons_layout)
        
        # Таблица событий
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "ID", "Пользователь", "Серийный номер", "Производитель", "Модель",
            "Тип события", "Сообщение", "Время"
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setStyleSheet("""
            QTableWidget {
                border: 1px solid #ddd;
                border-radius: 5px;
                gridline-color: #e0e0e0;
            }
        """)
        
        layout.addWidget(self.table)
        self.setLayout(layout)
    
    def load_events(self):
        """Загрузка событий"""
        events = self.db_manager.get_events(limit=1000)
        self.table.setRowCount(len(events))
        
        for row, event in enumerate(events):
            self.table.setItem(row, 0, QTableWidgetItem(str(event['id'])))
            self.table.setItem(row, 1, QTableWidgetItem(event['username']))
            self.table.setItem(row, 2, QTableWidgetItem(event['usb_serial'] or ""))
            self.table.setItem(row, 3, QTableWidgetItem(event['usb_vendor_name'] or ""))
            self.table.setItem(row, 4, QTableWidgetItem(event['usb_product_name'] or ""))
            
            event_type_item = QTableWidgetItem(event['event_type'].upper())
            if event['event_type'] == 'warning':
                event_type_item.setForeground(QColor("#f44336"))
            else:
                event_type_item.setForeground(QColor("#4CAF50"))
            self.table.setItem(row, 5, event_type_item)
            
            self.table.setItem(row, 6, QTableWidgetItem(event['event_message'] or ""))
            self.table.setItem(row, 7, QTableWidgetItem(event['timestamp']))
        
        self.table.resizeColumnsToContents()

