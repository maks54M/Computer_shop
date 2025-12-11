import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import pymysql
import random
from PIL import Image, ImageTk
from datetime import datetime
import customtkinter as ctk
import math
import os
import glob
import webbrowser
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import fonts
from io import BytesIO
from pathlib import Path

# Конфигурация базы данных
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '555666',  # Замените на ваш пароль MySQL
    'database': 'shop',
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor
}

# Настройка темы
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class ScrollableFrame(ctk.CTkScrollableFrame):
    """Кастомный скроллируемый фрейм"""
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        
    def create_scrollbar_frame(self, parent, width, height):
        """Создание фрейма с прокруткой"""
        frame = ScrollableFrame(parent, width=width, height=height)
        return frame

class Database:
    @staticmethod
    def get_connection():
        try:
            connection = pymysql.connect(**DB_CONFIG)
            return connection
        except pymysql.err.OperationalError as e:
            messagebox.showerror("Ошибка подключения", 
                f"Не удалось подключиться к базе данных.\n"
                f"Проверьте:\n"
                f"1. Запущен ли MySQL сервер\n"
                f"2. Правильность настроек подключения\n"
                f"3. Существует ли база данных 'shop'\n\n"
                f"Ошибка: {str(e)}")
            return None

class CaptchaPuzzle:
    def __init__(self):
        self.pieces = []
        self.correct_order = []
        self.current_order = []
        self.selected_piece = None  # Для выбора элементов капчи
        self.piece_images = []  # Хранение CTkImage
        self.images = []  # Загруженные изображения
        self.image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp']
        self.load_images()
        
    def load_images(self):
        """Загрузка изображений из корневой директории как в примере"""
        valid_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp']
        
        # Ищем изображения в корне проекта
        for ext in valid_extensions:
            for file in Path('.').glob(f'*{ext}'):
                try:
                    img = Image.open(file)
                    # Ресайзим до 150x150 как в примере
                    img = img.resize((150, 150), Image.Resampling.LANCZOS)
                    self.images.append(img)
                    if len(self.images) >= 4:  # Нужно минимум 4 изображения
                        break
                except Exception as e:
                    print(f"Не удалось загрузить {file}: {e}")
        
        # Если изображений недостаточно, создаем простые как в примере
        while len(self.images) < 4:
            img = Image.new('RGB', (150, 150), color=(random.randint(50, 200), 
                                                      random.randint(50, 200), 
                                                      random.randint(50, 200)))
            self.images.append(img)
    
    def create_puzzle(self):
        """Создание пазла из загруженных изображений как в примере"""
        self.pieces = self.images[:4]  # Берем первые 4 изображения
        self.correct_order = list(range(4))
        self.current_order = self.correct_order.copy()
        random.shuffle(self.current_order)
        self.selected_piece = None
        self.piece_images = []  # Очищаем старые изображения
        
        return self.pieces, self.current_order
    
    def find_images_in_project(self):
        """Резервный метод поиска изображений"""
        image_files = []
        for ext in self.image_extensions:
            for pattern in [f'*{ext}', f'*{ext.upper()}']:
                image_files.extend(glob.glob(pattern))
        
        if not image_files:
            image_files = self.create_test_images()
        
        return image_files
    
    def create_test_images(self):
        """Создание тестовых изображений если их нет в проекте"""
        from PIL import Image, ImageDraw
        
        image_files = []
        colors = [
            (255, 107, 107),   # Красный
            (78, 205, 196),    # Бирюзовый
            (255, 230, 109),   # Желтый
            (26, 83, 92),      # Темно-бирюзовый
        ]
        
        shapes = ['circle', 'square', 'triangle', 'star']
        
        for i in range(4):
            img = Image.new('RGB', (200, 200), color=colors[i])
            draw = ImageDraw.Draw(img)
            
            shape = shapes[i]
            if shape == 'circle':
                draw.ellipse([50, 50, 150, 150], fill=(255, 255, 255, 128), outline='white', width=3)
            elif shape == 'square':
                draw.rectangle([50, 50, 150, 150], fill=(255, 255, 255, 128), outline='white', width=3)
            elif shape == 'triangle':
                draw.polygon([(100, 50), (50, 150), (150, 150)], fill=(255, 255, 255, 128), outline='white', width=3)
            elif shape == 'star':
                points = []
                for j in range(5):
                    angle = 4 * 3.14159 * j / 5 - 3.14159 / 2
                    x = 100 + 60 * (0.4 if j % 2 == 0 else 1.0) * math.cos(angle)
                    y = 100 + 60 * (0.4 if j % 2 == 0 else 1.0) * math.sin(angle)
                    points.append((x, y))
                draw.polygon(points, fill=(255, 255, 255, 128), outline='white', width=3)
            
            filename = f"puzzle_part_{i+1}.png"
            img.save(filename)
            image_files.append(filename)
        
        return image_files
    
    def check_solution(self, user_order):
        """Проверка правильности сборки пазла"""
        return user_order == self.correct_order

class PDFReportGenerator:
    """Генератор PDF отчетов с поддержкой русского языка"""
    @staticmethod
    def generate_repairs_report(repairs_data, filename="repairs_report.pdf"):
        """Генерация отчета по ремонтам в PDF с поддержкой русского языка"""
        try:
            # Регистрируем шрифт с поддержкой кириллицы (если доступен)
            try:
                # Попробуем использовать стандартный шрифт Arial или DejaVu
                pdfmetrics.registerFont(TTFont('Arial', 'arial.ttf'))
                font_name = 'Arial'
            except:
                try:
                    pdfmetrics.registerFont(TTFont('DejaVu', 'DejaVuSans.ttf'))
                    font_name = 'DejaVu'
                except:
                    font_name = 'Helvetica'  # Стандартный шрифт
            
            c = canvas.Canvas(filename, pagesize=letter)
            width, height = letter
            
            # Заголовок отчета
            c.setFont(font_name, 18)
            c.drawCentredString(width/2, height - 50, "ОТЧЕТ ПО РЕМОНТАМ")
            c.setFont(font_name, 12)
            c.drawString(50, height - 80, f"Дата формирования: {datetime.now().strftime('%d.%m.%Y %H:%M')}")
            
            # Статистика
            y_position = height - 120
            c.setFont(font_name, 14)
            c.drawString(50, y_position, "СТАТИСТИКА:")
            
            c.setFont(font_name, 12)
            y_position -= 25
            total_repairs = len(repairs_data)
            completed = sum(1 for r in repairs_data if r.get('статус') in ['готов', 'выдан'])
            in_progress = sum(1 for r in repairs_data if r.get('статус') in ['в_работе', 'ожидает_запчасти'])
            total_revenue = sum(float(r.get('цена', 0) or 0) for r in repairs_data)
            
            c.drawString(70, y_position, f"Всего заявок: {total_repairs}")
            y_position -= 20
            c.drawString(70, y_position, f"Завершено: {completed}")
            y_position -= 20
            c.drawString(70, y_position, f"В работе: {in_progress}")
            y_position -= 20
            c.drawString(70, y_position, f"Общая выручка: {total_revenue:,.2f} ₽")
            
            # Таблица ремонтов
            y_position -= 40
            c.setFont(font_name, 14)
            c.drawString(50, y_position, "ДЕТАЛИ РЕМОНТОВ:")
            
            # Заголовки таблицы
            y_position -= 25
            c.setFont(font_name, 10)
            headers = ["ID", "Клиент", "Устройство", "Дата", "Статус", "Цена"]
            col_positions = [50, 80, 200, 350, 420, 500]
            
            for i, header in enumerate(headers):
                c.drawString(col_positions[i], y_position, header)
            
            # Разделительная линия
            y_position -= 10
            c.line(50, y_position, width - 50, y_position)
            
            # Данные ремонтов
            y_position -= 15
            c.setFont(font_name, 9)
            
            for repair in repairs_data[:50]:  # Ограничиваем 50 записями на странице
                if y_position < 50:  # Новая страница если не хватает места
                    c.showPage()
                    c.setFont(font_name, 9)
                    y_position = height - 50
                
                # Статус на русском
                status_map = {
                    'принят': 'Принят',
                    'в_работе': 'В работе',
                    'ожидает_запчасти': 'Ожидает запчасти',
                    'готов': 'Готов',
                    'выдан': 'Выдан',
                    'отменен': 'Отменен'
                }
                status = status_map.get(repair.get('статус', ''), repair.get('статус', ''))
                
                # Форматируем данные
                row_data = [
                    str(repair.get('id_ремонта', '')),
                    repair.get('логин_клиента', '')[:15],
                    repair.get('устройство', '')[:20],
                    repair.get('дата_приема', '').strftime('%d.%m.%Y') if isinstance(repair.get('дата_приема'), datetime) else str(repair.get('дата_приема', '')),
                    status[:15],
                    f"{float(repair.get('цена', 0) or 0):,.2f} ₽"
                ]
                
                for i, data in enumerate(row_data):
                    c.drawString(col_positions[i], y_position, str(data))
                
                y_position -= 20
            
            # Подпись
            c.showPage()
            c.setFont(font_name, 12)
            c.drawString(50, height - 100, "Отчет сгенерирован автоматически")
            c.drawString(50, height - 130, "Сервис ремонта компьютеров")
            
            c.save()
            
            # Открываем PDF после сохранения
            try:
                webbrowser.open(f"file://{os.path.abspath(filename)}")
            except:
                pass
            
            return True
            
        except Exception as e:
            print(f"Ошибка генерации PDF: {e}")
            return False

class LoginWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Авторизация - Компьютерный магазин")
        self.geometry("800x700")
        self.resizable(True, True)
        
        # Центрирование окна
        self.center_window(800, 700)
        
        self.captcha = CaptchaPuzzle()
        self.failed_attempts = 0
        self.current_user = None
        self.selected_piece = None
        self.puzzle_buttons = []
        
        self.setup_ui()
        
    def center_window(self, width, height):
        """Центрирование окна на экране"""
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")
        
    def setup_ui(self):
        # Основной контейнер с прокруткой
        main_container = ScrollableFrame(self)
        main_container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Заголовок
        title_label = ctk.CTkLabel(
            main_container,
            text="КОМПЬЮТЕРНЫЙ МАГАЗИН",
            font=("Arial", 28, "bold")
        )
        title_label.pack(pady=(20, 10))
        
        subtitle_label = ctk.CTkLabel(
            main_container,
            text="Система управления ремонтами",
            font=("Arial", 18)
        )
        subtitle_label.pack(pady=(0, 30))
        
        # Фрейм для формы входа
        login_frame = ctk.CTkFrame(main_container, fg_color="#2B2B2B", corner_radius=15)
        login_frame.pack(pady=10, padx=20, fill="x")
        
        # Заголовок формы
        form_title = ctk.CTkLabel(
            login_frame,
            text="ВХОД В СИСТЕМУ",
            font=("Arial", 20, "bold")
        )
        form_title.pack(pady=(20, 15))
        
        # Поле логина
        ctk.CTkLabel(login_frame, text="ЛОГИН:", font=("Arial", 14, "bold")).pack(pady=(10, 5))
        self.username_entry = ctk.CTkEntry(
            login_frame,
            placeholder_text="Введите ваш логин",
            width=400,
            height=45,
            font=("Arial", 14),
            corner_radius=10
        )
        self.username_entry.pack(pady=5, padx=20)
        
        # Поле пароля
        ctk.CTkLabel(login_frame, text="ПАРОЛЬ:", font=("Arial", 14, "bold")).pack(pady=(15, 5))
        self.password_entry = ctk.CTkEntry(
            login_frame,
            placeholder_text="Введите ваш пароль",
            show="*",
            width=400,
            height=45,
            font=("Arial", 14),
            corner_radius=10
        )
        self.password_entry.pack(pady=5, padx=20)
        
        # Капча
        captcha_frame = ctk.CTkFrame(main_container, fg_color="#2B2B2B", corner_radius=15)
        captcha_frame.pack(pady=15, padx=20, fill="x")
        
        ctk.CTkLabel(captcha_frame, text="ПРОВЕРКА КАПЧИ:", font=("Arial", 14, "bold")).pack(pady=(15, 10))
        
        # Инструкция к капче как в примере
        ctk.CTkLabel(captcha_frame, 
                     text="Нажмите на два квадрата, чтобы поменять их местами",
                     font=("Arial", 12),
                     justify="center").pack(pady=(0, 10))
        
        # Фрейм для пазла
        self.puzzle_frame = ctk.CTkFrame(captcha_frame)
        self.puzzle_frame.pack(pady=10)
        
        # Генерация нового пазла
        self.generate_new_captcha()
        
        # Кнопка перемешивания
        ctk.CTkButton(captcha_frame, text="Перемешать пазл", 
                     command=self.shuffle_puzzle, width=200, fg_color="#FF6B6B",
                     font=("Arial", 13, "bold")).pack(pady=5)
        
        # Кнопка входа
        login_btn = ctk.CTkButton(
            main_container,
            text="ВОЙТИ В СИСТЕМУ",
            command=self.login,
            width=350,
            height=50,
            font=("Arial", 16, "bold"),
            corner_radius=12,
            fg_color="#4ECDC4",
            hover_color="#45B7B0"
        )
        login_btn.pack(pady=25)
        
        # Кнопка регистрации
        register_btn = ctk.CTkButton(
            main_container,
            text="📝 РЕГИСТРАЦИЯ",
            command=self.open_registration,
            width=200,
            height=40,
            font=("Arial", 14),
            corner_radius=10,
            fg_color="#6C63FF",
            hover_color="#5A52E0"
        )
        register_btn.pack(pady=10)
        
    def generate_new_captcha(self):
        # Очищаем старый пазл
        for widget in self.puzzle_frame.winfo_children():
            widget.destroy()
        
        # Создаем пазл как в примере
        pieces, order = self.captcha.create_puzzle()
        self.puzzle_buttons = []
        self.selected_piece = None
        
        # Создаем кнопки для частей пазла как в примере
        for i, piece_idx in enumerate(order):
            piece = pieces[piece_idx]
            piece_img = ctk.CTkImage(light_image=piece, dark_image=piece, size=(100, 100))
            
            piece_btn = ctk.CTkButton(
                self.puzzle_frame,
                image=piece_img,
                text="",
                width=110,
                height=110,
                command=lambda idx=i: self.select_piece(idx),
                fg_color="transparent",
                border_width=2,
                border_color="#4ECDC4"
            )
            piece_btn.grid(row=i//2, column=i%2, padx=5, pady=5)
            self.puzzle_buttons.append(piece_btn)
    
    def select_piece(self, idx):
        """Выбор элемента пазла как в примере"""
        if self.selected_piece is None:
            # Первое нажатие - выделяем элемент
            self.selected_piece = idx
            self.puzzle_buttons[idx].configure(border_color="#FFD166")
        else:
            # Второе нажатие - меняем местами
            if idx != self.selected_piece:
                # Меняем элементы местами в current_order
                self.captcha.current_order[self.selected_piece], self.captcha.current_order[idx] = \
                    self.captcha.current_order[idx], self.captcha.current_order[self.selected_piece]
                
                # Меняем изображения местами в отображении
                self.update_puzzle_display()
                
                # Снимаем выделение
                self.puzzle_buttons[self.selected_piece].configure(border_color="#4ECDC4")
                self.selected_piece = None
            else:
                # Нажали на тот же элемент - снимаем выделение
                self.puzzle_buttons[idx].configure(border_color="#4ECDC4")
                self.selected_piece = None
    
    def shuffle_puzzle(self):
        """Перемешивание пазла"""
        if self.selected_piece is not None:
            self.puzzle_buttons[self.selected_piece].configure(border_color="#4ECDC4")
            self.selected_piece = None
        
        random.shuffle(self.captcha.current_order)
        self.update_puzzle_display()
    
    def update_puzzle_display(self):
        """Обновляем отображение пазла после изменения порядка"""
        # Создаем новые CTkImage на основе текущего порядка
        for i, piece_idx in enumerate(self.captcha.current_order):
            piece = self.captcha.pieces[piece_idx]  # Берем оригинальное изображение
            piece_img = ctk.CTkImage(light_image=piece, dark_image=piece, size=(100, 100))
            self.puzzle_buttons[i].configure(image=piece_img)
    
    def login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        
        if not username or not password:
            messagebox.showwarning("Ошибка", "Пожалуйста, заполните все поля")
            return
        
        # Проверка капчи
        if not self.captcha.check_solution(self.captcha.current_order):
            self.failed_attempts += 1
            messagebox.showerror("Ошибка", "Пазл собран неправильно! Попробуйте еще раз.")
            self.generate_new_captcha()
            
            if self.failed_attempts >= 3:
                self.block_user(username)
                messagebox.showerror("Блокировка", 
                    "Вы заблокированы. Обратитесь к администратору.")
                return
            return
        
        # Проверка учетных данных
        try:
            connection = Database.get_connection()
            if connection is None:
                return
                
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM Пользователи WHERE логин = %s",
                    (username,)
                )
                user = cursor.fetchone()
                
                if user:
                    if user['заблокирован']:
                        messagebox.showerror("Блокировка",
                            "Ваш аккаунт заблокирован. Обратитесь к администратору.")
                        return
                    
                    # Проверка пароля
                    if password == user['пароль']:
                        # Сброс счетчика неудачных попыток
                        cursor.execute(
                            "UPDATE Пользователи SET неудачные_попытки = 0 WHERE id_пользователя = %s",
                            (user['id_пользователя'],)
                        )
                        connection.commit()
                        
                        messagebox.showinfo("Успех", f"Добро пожаловать, {user['полное_имя']}!")
                        self.current_user = user
                        self.open_main_app()
                    else:
                        self.handle_failed_attempt(user)
                else:
                    messagebox.showerror("Ошибка",
                        "Вы ввели неверный логин или пароль. Пожалуйста проверьте ещё раз введенные данные")
                    
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка подключения: {str(e)}")
        finally:
            if connection:
                connection.close()
    
    def handle_failed_attempt(self, user):
        """Обработка неудачной попытки входа"""
        try:
            connection = Database.get_connection()
            if connection is None:
                return
                
            with connection.cursor() as cursor:
                new_attempts = user['неудачные_попытки'] + 1
                cursor.execute(
                    "UPDATE Пользователи SET неудачные_попытки = %s WHERE id_пользователя = %s",
                    (new_attempts, user['id_пользователя'])
                )
                
                if new_attempts >= 3:
                    cursor.execute(
                        "UPDATE Пользователи SET заблокирован = TRUE WHERE id_пользователя = %s",
                        (user['id_пользователя'],)
                    )
                    messagebox.showerror("Блокировка",
                        "Вы ввели неправильный пароль 3 раза. Ваш аккаунт заблокирован.\n"
                        "Обратитесь к администратору.")
                else:
                    messagebox.showerror("Ошибка",
                        f"Неверный пароль. Осталось попыток: {3 - new_attempts}")
                
                connection.commit()
                self.generate_new_captcha()
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка базы данных: {str(e)}")
        finally:
            if connection:
                connection.close()
    
    def block_user(self, username):
        """Блокировка пользователя"""
        try:
            connection = Database.get_connection()
            if connection is None:
                return
                
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE Пользователи SET заблокирован = TRUE WHERE логин = %s",
                    (username,)
                )
                connection.commit()
        except Exception as e:
            print(f"Ошибка блокировки пользователя: {e}")
        finally:
            if connection:
                connection.close()
    
    def open_registration(self):
        """Открытие окна регистрации"""
        RegistrationWindow(self)
    
    def open_main_app(self):
        """Открытие главного приложения"""
        self.withdraw()
        if self.current_user['роль'] == 'администратор':
            AdminApp(self, self.current_user)
        else:
            UserApp(self, self.current_user)

class RegistrationWindow(ctk.CTkToplevel):
    """Окно регистрации нового пользователя"""
    def __init__(self, parent):
        super().__init__(parent)
        
        self.title("Регистрация - Компьютерный магазин")
        self.geometry("500x500")  # Уменьшили высоту, так как убрали email и телефон
        self.resizable(False, False)
        
        # Центрирование окна
        self.center_window(500, 500)
        
        self.setup_ui()
    
    def center_window(self, width, height):
        """Центрирование окна на экране"""
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")
    
    def setup_ui(self):
        # Основной контейнер с прокруткой
        main_container = ScrollableFrame(self)
        main_container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Заголовок
        title_label = ctk.CTkLabel(
            main_container,
            text="📝 РЕГИСТРАЦИЯ",
            font=("Arial", 24, "bold")
        )
        title_label.pack(pady=(0, 20))
        
        # Поля формы (убрали email и телефон)
        fields = [
            ("Логин", "Придумайте логин", False),
            ("Пароль", "Придумайте пароль", True),
            ("Подтверждение пароля", "Повторите пароль", True),
            ("Полное имя", "Иванов Иван Иванович", False)
        ]
        
        self.entries = {}
        
        for label, placeholder, is_password in fields:
            ctk.CTkLabel(main_container, text=label, font=("Arial", 14)).pack(pady=(10, 5))
            
            if is_password:
                entry = ctk.CTkEntry(
                    main_container,
                    placeholder_text=placeholder,
                    width=400,
                    height=40,
                    font=("Arial", 13),
                    show="*"
                )
            else:
                entry = ctk.CTkEntry(
                    main_container,
                    placeholder_text=placeholder,
                    width=400,
                    height=40,
                    font=("Arial", 13)
                )
            
            entry.pack(pady=5)
            self.entries[label] = entry
        
        # Кнопки
        button_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        button_frame.pack(pady=20)
        
        register_btn = ctk.CTkButton(
            button_frame,
            text="✅ ЗАРЕГИСТРИРОВАТЬСЯ",
            command=self.register,
            width=200,
            height=45,
            font=("Arial", 14, "bold"),
            corner_radius=10,
            fg_color="#4ECDC4",
            hover_color="#45B7B0"
        )
        register_btn.pack(side="left", padx=10)
        
        cancel_btn = ctk.CTkButton(
            button_frame,
            text="❌ ОТМЕНА",
            command=self.destroy,
            width=150,
            height=45,
            font=("Arial", 14),
            corner_radius=10,
            fg_color="#6C757D",
            hover_color="#5A6268"
        )
        cancel_btn.pack(side="left", padx=10)
    
    def register(self):
        """Регистрация нового пользователя"""
        # Получаем данные из полей
        username = self.entries["Логин"].get().strip()
        password = self.entries["Пароль"].get().strip()
        confirm_password = self.entries["Подтверждение пароля"].get().strip()
        fullname = self.entries["Полное имя"].get().strip()
        
        # Проверка данных
        if not username or not password or not fullname:
            messagebox.showwarning("Ошибка", "Заполните все обязательные поля")
            return
        
        if password != confirm_password:
            messagebox.showwarning("Ошибка", "Пароли не совпадают")
            return
        
        if len(password) < 6:
            messagebox.showwarning("Ошибка", "Пароль должен содержать минимум 6 символов")
            return
        
        # Регистрация в базе данных
        try:
            connection = Database.get_connection()
            if connection is None:
                return
            
            with connection.cursor() as cursor:
                # Проверяем, существует ли пользователь с таким логином
                cursor.execute(
                    "SELECT * FROM Пользователи WHERE логин = %s",
                    (username,)
                )
                if cursor.fetchone():
                    messagebox.showerror("Ошибка", "Пользователь с таким логином уже существует")
                    return
                
                # Добавляем нового пользователя
                cursor.execute("""
                    INSERT INTO Пользователи (логин, пароль, полное_имя, роль)
                    VALUES (%s, %s, %s, 'пользователь')
                """, (username, password, fullname))
                
                connection.commit()
                messagebox.showinfo("Успех", "Регистрация прошла успешно! Теперь вы можете войти в систему.")
                self.destroy()
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка регистрации: {str(e)}")
        finally:
            if connection:
                connection.close()

class MainApp(ctk.CTkToplevel):
    def __init__(self, parent, user):
        super().__init__(parent)
        self.user = user
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        
    def on_closing(self):
        self.master.deiconify()
        self.destroy()

class UserApp(MainApp):
    def __init__(self, parent, user):
        super().__init__(parent, user)
        self.title(f"Компьютерный магазин - Пользователь: {user['полное_имя']}")
        self.geometry("1300x800")
        self.center_window(1300, 800)
        self.setup_ui()
        
    def center_window(self, width, height):
        """Центрирование окна на экране"""
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")
        
    def setup_ui(self):
        # Заголовок
        header_frame = ctk.CTkFrame(self, height=80, fg_color="#1A535C")
        header_frame.pack(fill="x", padx=0, pady=0)
        header_frame.pack_propagate(False)
        
        ctk.CTkLabel(
            header_frame,
            text=f"👤 ПОЛЬЗОВАТЕЛЬСКИЙ КАБИНЕТ",
            font=("Arial", 24, "bold")
        ).pack(side="left", padx=30, pady=20)
        
        user_info = ctk.CTkLabel(
            header_frame,
            text=f"Пользователь: {self.user['полное_имя']}",
            font=("Arial", 16)
        )
        user_info.pack(side="right", padx=30, pady=20)
        
        # Создаем вкладки
        self.tabview = ctk.CTkTabview(self)
        self.tabview.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Увеличиваем шрифт вкладок
        self.tabview._segmented_button.configure(font=("Arial", 14, "bold"))
        
        # Вкладка ремонтов
        self.tabview.add("🔧 МОИ РЕМОНТЫ")
        self.setup_repairs_tab()
        
        # Вкладка создания ремонта
        self.tabview.add("➕ НОВЫЙ РЕМОНТ")
        self.setup_new_repair_tab()
        
        # Панель с кнопками
        button_frame = ctk.CTkFrame(self, height=60)
        button_frame.pack(fill="x", padx=20, pady=(0, 10))
        button_frame.pack_propagate(False)
        
        # Кнопка выхода
        logout_btn = ctk.CTkButton(
            button_frame,
            text="🚪 ВЫЙТИ ИЗ СИСТЕМЫ",
            command=self.on_closing,
            width=200,
            height=45,
            font=("Arial", 14, "bold"),
            corner_radius=10,
            fg_color="#FF6B6B",
            hover_color="#FF4757"
        )
        logout_btn.pack(pady=10)
    
    def setup_repairs_tab(self):
        tab = self.tabview.tab("🔧 МОИ РЕМОНТЫ")
        
        # Создаем скроллируемый фрейм для вкладки
        scrollable_frame = ScrollableFrame(tab)
        scrollable_frame.pack(fill="both", expand=True)
        
        # Панель управления
        control_frame = ctk.CTkFrame(scrollable_frame, height=70)
        control_frame.pack(fill="x", padx=15, pady=15)
        control_frame.pack_propagate(False)
        
        ctk.CTkLabel(
            control_frame,
            text="🔧 МОИ ЗАЯВКИ НА РЕМОНТ",
            font=("Arial", 16, "bold")
        ).pack(side="left", padx=15, pady=20)
        
        refresh_btn = ctk.CTkButton(
            control_frame,
            text="🔄 ОБНОВИТЬ",
            command=self.load_repairs,
            width=150,
            height=40,
            font=("Arial", 13),
            corner_radius=8
        )
        refresh_btn.pack(side="right", padx=10)
        
        # Фрейм для таблицы
        table_frame = ctk.CTkFrame(scrollable_frame)
        table_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        
        # Таблица ремонтов
        columns = ("ID", "УСТРОЙСТВО", "ПРОБЛЕМА", "ДАТА ПРИЕМА", "СТАТУС", "ЦЕНА (₽)")
        self.repairs_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=20
        )
        
        # Стиль для таблицы
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", 
                       background="#2A2D2E",
                       foreground="white",
                       rowheight=35,
                       fieldbackground="#2A2D2E",
                       font=("Arial", 12))
        style.configure("Treeview.Heading", 
                       background="#1A535C",
                       foreground="white",
                       font=("Arial", 13, "bold"))
        style.map('Treeview', background=[('selected', '#4ECDC4')])
        
        # Настройка столбцов
        column_widths = [80, 200, 350, 150, 150, 120]
        for i, col in enumerate(columns):
            self.repairs_tree.heading(col, text=col, anchor="center")
            self.repairs_tree.column(col, width=column_widths[i], minwidth=80, anchor="center")
        
        # Полоса прокрутки
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.repairs_tree.yview)
        self.repairs_tree.configure(yscrollcommand=scrollbar.set)
        
        # Упаковка
        self.repairs_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Загрузка ремонтов
        self.load_repairs()
    
    def load_repairs(self):
        try:
            connection = Database.get_connection()
            if connection is None:
                return
                
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT * FROM Ремонты 
                    WHERE id_клиента = %s 
                    ORDER BY дата_приема DESC
                """, (self.user['id_пользователя'],))
                repairs = cursor.fetchall()
                
                # Очистка таблицы
                for item in self.repairs_tree.get_children():
                    self.repairs_tree.delete(item)
                
                # Добавление данных
                for repair in repairs:
                    status_text = self.get_status_text(repair['статус'])
                    price_text = f"{repair['цена']:,.2f}" if repair['цена'] else "---"
                    self.repairs_tree.insert("", "end", values=(
                        repair['id_ремонта'],
                        repair['устройство'],
                        repair['описание_проблемы'][:100] + "..." if len(repair['описание_проблемы']) > 100 else repair['описание_проблемы'],
                        repair['дата_приема'].strftime("%d.%m.%Y"),
                        status_text,
                        price_text
                    ))
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить ремонты: {str(e)}")
        finally:
            if connection:
                connection.close()
    
    def get_status_text(self, status):
        """Получение текста статуса с эмодзи"""
        status_map = {
            'принят': "📥 ПРИНЯТ",
            'в_работе': "🔧 В РАБОТЕ",
            'ожидает_запчасти': "⏳ ОЖИДАЕТ ЗАПЧАСТИ",
            'готов': "✅ ГОТОВ",
            'выдан': "📤 ВЫДАН",
            'отменен': "❌ ОТМЕНЕН"
        }
        return status_map.get(status, status)
    
    def setup_new_repair_tab(self):
        tab = self.tabview.tab("➕ НОВЫЙ РЕМОНТ")
        
        # Создаем скроллируемый фрейм
        scrollable_frame = ScrollableFrame(tab)
        scrollable_frame.pack(fill="both", expand=True)
        
        # Заголовок
        ctk.CTkLabel(
            scrollable_frame,
            text="➕ СОЗДАНИЕ НОВОЙ ЗАЯВКИ НА РЕМОНТ",
            font=("Arial", 20, "bold")
        ).pack(pady=20)
        
        # Форма для создания ремонта
        form_frame = ctk.CTkFrame(scrollable_frame, fg_color="#2B2B2B", corner_radius=15)
        form_frame.pack(pady=10, padx=50, fill="both", expand=True)
        
        # Поля формы
        ctk.CTkLabel(form_frame, text="УСТРОЙСТВО:", font=("Arial", 14, "bold")).pack(pady=(30, 5))
        self.device_entry = ctk.CTkEntry(
            form_frame,
            placeholder_text="Например: Ноутбук ASUS, iPhone 12 и т.д.",
            width=600,
            height=45,
            font=("Arial", 13)
        )
        self.device_entry.pack(pady=5, padx=50)
        
        ctk.CTkLabel(form_frame, text="ТИП УСТРОЙСТВА:", font=("Arial", 14, "bold")).pack(pady=(20, 5))
        self.device_type_var = tk.StringVar(value="ноутбук")
        device_type_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        device_type_frame.pack(pady=5)
        
        device_types = [
            ("💻 НОУТБУК", "ноутбук"),
            ("🖥️ КОМПЬЮТЕР", "компьютер"),
            ("📱 СМАРТФОН", "смартфон"),
            ("⌨️ ПЕРИФЕРИЯ", "периферия"),
            ("🖨️ ОРГТЕХНИКА", "оргтехника"),
            ("🎮 ИГРОВАЯ", "игровая")
        ]
        
        for text, value in device_types:
            btn = ctk.CTkRadioButton(
                device_type_frame,
                text=text,
                variable=self.device_type_var,
                value=value,
                font=("Arial", 12)
            )
            btn.pack(side="left", padx=10)
        
        ctk.CTkLabel(form_frame, text="ОПИСАНИЕ ПРОБЛЕМЫ:", font=("Arial", 14, "bold")).pack(pady=(20, 5))
        self.problem_text = ctk.CTkTextbox(
            form_frame,
            width=600,
            height=150,
            font=("Arial", 12),
            corner_radius=10
        )
        self.problem_text.pack(pady=5, padx=50)
        
        ctk.CTkLabel(form_frame, text="СРОЧНОСТЬ:", font=("Arial", 14, "bold")).pack(pady=(20, 5))
        self.urgency_var = tk.StringVar(value="стандартный")
        urgency_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        urgency_frame.pack(pady=5)
        
        urgency_options = [
            ("⚡ СРОЧНЫЙ (1-2 дня)", "срочный"),
            ("📅 СТАНДАРТНЫЙ (3-5 дней)", "стандартный"),
            ("📆 НЕСРОЧНЫЙ (от 5 дней)", "несрочный")
        ]
        
        for text, value in urgency_options:
            btn = ctk.CTkRadioButton(
                urgency_frame,
                text=text,
                variable=self.urgency_var,
                value=value,
                font=("Arial", 12)
            )
            btn.pack(side="left", padx=10)
        
        # Кнопка создания заявки
        button_frame = ctk.CTkFrame(scrollable_frame)
        button_frame.pack(pady=20)
        
        submit_btn = ctk.CTkButton(
            button_frame,
            text="✅ СОЗДАТЬ ЗАЯВКУ НА РЕМОНТ",
            command=self.create_repair,
            width=250,
            height=50,
            font=("Arial", 14, "bold"),
            corner_radius=10,
            fg_color="#4ECDC4",
            hover_color="#45B7B0"
        )
        submit_btn.pack()
    
    def create_repair(self):
        device = self.device_entry.get().strip()
        device_type = self.device_type_var.get()
        problem = self.problem_text.get("1.0", "end-1c").strip()
        urgency = self.urgency_var.get()
        
        if not device or not problem:
            messagebox.showwarning("Ошибка", "Пожалуйста, заполните все обязательные поля")
            return
        
        if len(problem) < 10:
            messagebox.showwarning("Ошибка", "Описание проблемы должно содержать не менее 10 символов")
            return
        
        try:
            connection = Database.get_connection()
            if connection is None:
                return
                
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO Ремонты (id_клиента, устройство, тип_устройства, описание_проблемы, срочность, статус)
                    VALUES (%s, %s, %s, %s, %s, 'принят')
                """, (self.user['id_пользователя'], device, device_type, problem, urgency))
                
                connection.commit()
                messagebox.showinfo("Успех", 
                    f"Заявка на ремонт успешно создана!\n"
                    f"Устройство: {device}\n"
                    f"Номер заявки: {cursor.lastrowid}\n\n"
                    f"С вами свяжется наш специалист для уточнения деталей.")
                
                # Очистка формы
                self.device_entry.delete(0, "end")
                self.problem_text.delete("1.0", "end")
                
                # Переход на вкладку ремонтов
                self.tabview.set("🔧 МОИ РЕМОНТЫ")
                self.load_repairs()
                    
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось создать заявку: {str(e)}")
        finally:
            if connection:
                connection.close()

class AdminApp(MainApp):
    def __init__(self, parent, user):
        super().__init__(parent, user)
        self.title(f"Компьютерный магазин - Администратор: {user['полное_имя']}")
        self.geometry("1400x850")
        self.center_window(1400, 850)
        self.setup_ui()
        
    def center_window(self, width, height):
        """Центрирование окна на экране"""
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")
        
    def setup_ui(self):
        # Заголовок
        header_frame = ctk.CTkFrame(self, height=90, fg_color="#1A535C")
        header_frame.pack(fill="x", padx=0, pady=0)
        header_frame.pack_propagate(False)
        
        ctk.CTkLabel(
            header_frame,
            text=f"👑 ПАНЕЛЬ АДМИНИСТРАТОРА",
            font=("Arial", 26, "bold")
        ).pack(side="left", padx=30, pady=25)
        
        user_info = ctk.CTkLabel(
            header_frame,
            text=f"Администратор: {self.user['полное_имя']}",
            font=("Arial", 16)
        )
        user_info.pack(side="right", padx=30, pady=25)
        
        # Создаем вкладки
        self.tabview = ctk.CTkTabview(self)
        self.tabview.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Увеличиваем шрифт вкладок
        self.tabview._segmented_button.configure(font=("Arial", 14, "bold"))
        
        # Вкладка пользователей
        self.tabview.add("👥 ПОЛЬЗОВАТЕЛИ")
        self.setup_users_tab()
        
        # Вкладка ремонтов
        self.tabview.add("🔧 РЕМОНТЫ")
        self.setup_repairs_tab()
        
        # Вкладка отчетов
        self.tabview.add("📊 ОТЧЕТЫ")
        self.setup_reports_tab()
        
        # Панель с кнопками
        button_frame = ctk.CTkFrame(self, height=70)
        button_frame.pack(fill="x", padx=20, pady=(0, 10))
        button_frame.pack_propagate(False)
        
        # Кнопка выхода
        logout_btn = ctk.CTkButton(
            button_frame,
            text="🚪 ВЫЙТИ ИЗ СИСТЕМЫ",
            command=self.on_closing,
            width=250,
            height=50,
            font=("Arial", 16, "bold"),
            corner_radius=10,
            fg_color="#FF6B6B",
            hover_color="#FF4757"
        )
        logout_btn.pack(pady=10)
    
    def setup_users_tab(self):
        tab = self.tabview.tab("👥 ПОЛЬЗОВАТЕЛИ")
        
        # Создаем скроллируемый фрейм
        scrollable_frame = ScrollableFrame(tab)
        scrollable_frame.pack(fill="both", expand=True)
        
        # Панель управления
        control_frame = ctk.CTkFrame(scrollable_frame, height=80)
        control_frame.pack(fill="x", padx=15, pady=15)
        control_frame.pack_propagate(False)
        
        ctk.CTkLabel(
            control_frame,
            text="👥 УПРАВЛЕНИЕ ПОЛЬЗОВАТЕЛЯМИ",
            font=("Arial", 18, "bold")
        ).pack(side="left", padx=20, pady=20)
        
        # Кнопки управления
        buttons_frame = ctk.CTkFrame(control_frame, fg_color="transparent")
        buttons_frame.pack(side="right", padx=20)
        
        buttons = [
            ("➕ ДОБАВИТЬ", self.add_user, "#4ECDC4"),
            ("✏️ РЕДАКТИРОВАТЬ", self.edit_user, "#FFD166"),
            ("🔒 БЛОКИРОВАТЬ", self.toggle_user_block, "#FF6B6B"),
            ("🔓 РАЗБЛОКИРОВАТЬ", self.unblock_user, "#06D6A0"),
            ("🔄 ОБНОВИТЬ", self.load_users, "#118AB2")
        ]
        
        for text, command, color in buttons:
            btn = ctk.CTkButton(
                buttons_frame,
                text=text,
                command=command,
                width=140,
                height=35,
                font=("Arial", 12, "bold"),
                corner_radius=8,
                fg_color=color,
                hover_color=self.adjust_color(color, -20)
            )
            btn.pack(side="left", padx=5)
        
        # Фрейм для таблицы
        table_frame = ctk.CTkFrame(scrollable_frame)
        table_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        
        # Таблица пользователей
        columns = ("ID", "ЛОГИН", "ПОЛНОЕ ИМЯ", "РОЛЬ", "СТАТУС", "ДАТА РЕГИСТРАЦИИ")
        self.users_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=18
        )
        
        # Стиль для таблицы
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", 
                       background="#2A2D2E",
                       foreground="white",
                       rowheight=40,
                       fieldbackground="#2A2D2E",
                       font=("Arial", 12))
        style.configure("Treeview.Heading", 
                       background="#1A535C",
                       foreground="white",
                       font=("Arial", 13, "bold"))
        
        # Настройка столбцов
        column_widths = [80, 150, 250, 150, 120, 180]
        for i, col in enumerate(columns):
            self.users_tree.heading(col, text=col, anchor="center")
            self.users_tree.column(col, width=column_widths[i], minwidth=80, anchor="center")
        
        # Полоса прокрутки
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.users_tree.yview)
        self.users_tree.configure(yscrollcommand=scrollbar.set)
        
        # Упаковка
        self.users_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Загрузка пользователей
        self.load_users()
    
    def adjust_color(self, hex_color, adjustment):
        """Корректировка цвета для hover эффекта"""
        return hex_color
    
    def load_users(self):
        try:
            connection = Database.get_connection()
            if connection is None:
                return
                
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM Пользователи ORDER BY id_пользователя")
                users = cursor.fetchall()
                
                # Очистка таблицы
                for item in self.users_tree.get_children():
                    self.users_tree.delete(item)
                
                # Добавление данных
                for user in users:
                    status = "🔒 ЗАБЛОКИРОВАН" if user['заблокирован'] else "✅ АКТИВЕН"
                    role = "👑 АДМИН" if user['роль'] == 'администратор' else "👤 ПОЛЬЗОВАТЕЛЬ"
                    
                    self.users_tree.insert("", "end", values=(
                        user['id_пользователя'],
                        user['логин'],
                        user['полное_имя'],
                        role,
                        status,
                        user['дата_регистрации'].strftime("%d.%m.%Y %H:%M")
                    ))
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить пользователей: {str(e)}")
        finally:
            if connection:
                connection.close()
    
    def add_user(self):
        """Открытие окна регистрации для администратора"""
        reg_window = RegistrationWindow(self)
        reg_window.title("Добавление нового пользователя - Администратор")
        
        def on_registration_success():
            self.load_users()
            reg_window.destroy()
        
        # Перенаправляем закрытие окна
        reg_window.protocol("WM_DELETE_WINDOW", on_registration_success)
    
    def edit_user(self):
        selected = self.users_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Пожалуйста, выберите пользователя для редактирования")
            return
        
        user_data = self.users_tree.item(selected[0])['values']
        
        dialog = ctk.CTkToplevel(self)
        dialog.title("Редактирование пользователя")
        dialog.geometry("500x500")  # Уменьшили высоту
        dialog.transient(self)
        dialog.grab_set()
        
        # Центрирование диалога
        dialog.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() - dialog.winfo_width()) // 2
        y = self.winfo_y() + (self.winfo_height() - dialog.winfo_height()) // 2
        dialog.geometry(f"+{x}+{y}")
        
        # Заголовок
        ctk.CTkLabel(
            dialog,
            text=f"✏️ РЕДАКТИРОВАНИЕ ПОЛЬЗОВАТЕЛЯ",
            font=("Arial", 18, "bold")
        ).pack(pady=20)
        
        # Информация о пользователе
        ctk.CTkLabel(
            dialog,
            text=f"Логин: {user_data[1]}",
            font=("Arial", 14, "bold"),
            text_color="#4ECDC4"
        ).pack(pady=10)
        
        # Поля для редактирования
        ctk.CTkLabel(dialog, text="НОВЫЙ ПАРОЛЬ (оставьте пустым, если не меняется):", 
                    font=("Arial", 13)).pack(pady=(15, 5))
        password_entry = ctk.CTkEntry(
            dialog,
            placeholder_text="Введите новый пароль",
            width=400,
            height=45,
            font=("Arial", 13)
        )
        password_entry.pack(pady=5, padx=20)
        
        ctk.CTkLabel(dialog, text="ПОЛНОЕ ИМЯ:", font=("Arial", 14, "bold")).pack(pady=(15, 5))
        fullname_entry = ctk.CTkEntry(
            dialog,
            width=400,
            height=45,
            font=("Arial", 13)
        )
        fullname_entry.insert(0, user_data[2])
        fullname_entry.pack(pady=5, padx=20)
        
        # Выбор роли
        ctk.CTkLabel(dialog, text="РОЛЬ:", font=("Arial", 14, "bold")).pack(pady=(15, 5))
        role_var = tk.StringVar(value="администратор" if "АДМИН" in user_data[3] else "пользователь")
        role_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        role_frame.pack(pady=5)
        
        role_admin = ctk.CTkRadioButton(
            role_frame,
            text="👑 АДМИНИСТРАТОР",
            variable=role_var,
            value="администратор",
            font=("Arial", 13)
        )
        role_admin.pack(side="left", padx=20)
        
        role_user = ctk.CTkRadioButton(
            role_frame,
            text="👤 ПОЛЬЗОВАТЕЛЬ",
            variable=role_var,
            value="пользователь",
            font=("Arial", 13)
        )
        role_user.pack(side="left", padx=20)
        
        # Статус блокировки
        ctk.CTkLabel(dialog, text="СТАТУС:", font=("Arial", 14, "bold")).pack(pady=(15, 5))
        block_var = tk.BooleanVar(value="ЗАБЛОКИРОВАН" in user_data[4])
        block_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        block_frame.pack(pady=5)
        
        block_checkbox = ctk.CTkCheckBox(
            block_frame,
            text="🔒 ЗАБЛОКИРОВАТЬ ПОЛЬЗОВАТЕЛЯ",
            variable=block_var,
            font=("Arial", 13)
        )
        block_checkbox.pack()
        
        def submit_edit():
            username = user_data[1]
            password = password_entry.get().strip()
            fullname = fullname_entry.get().strip()
            role = role_var.get()
            is_blocked = block_var.get()
            
            if not fullname:
                messagebox.showerror("Ошибка", "Поле 'Полное имя' обязательно для заполнения")
                return
            
            try:
                connection = Database.get_connection()
                if connection is None:
                    return
                    
                with connection.cursor() as cursor:
                    if password:
                        # Обновляем с новым паролем
                        cursor.execute("""
                            UPDATE Пользователи 
                            SET полное_имя = %s, роль = %s, заблокирован = %s, 
                                пароль = %s, неудачные_попытки = 0
                            WHERE логин = %s
                        """, (fullname, role, is_blocked, password, username))
                    else:
                        # Обновляем без изменения пароля
                        cursor.execute("""
                            UPDATE Пользователи 
                            SET полное_имя = %s, роль = %s, заблокирован = %s, неудачные_попытки = 0
                            WHERE логин = %s
                        """, (fullname, role, is_blocked, username))
                    
                    connection.commit()
                    messagebox.showinfo("Успех", f"Данные пользователя '{username}' обновлены!")
                    self.load_users()
                    dialog.destroy()
                    
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось обновить данные: {str(e)}")
            finally:
                if connection:
                    connection.close()
        
        # Кнопки
        button_frame = ctk.CTkFrame(dialog)
        button_frame.pack(pady=20)
        
        submit_btn = ctk.CTkButton(
            button_frame,
            text="💾 СОХРАНИТЬ ИЗМЕНЕНИЯ",
            command=submit_edit,
            width=200,
            height=45,
            font=("Arial", 14, "bold"),
            fg_color="#4ECDC4",
            hover_color="#45B7B0"
        )
        submit_btn.pack(side="left", padx=10)
        
        cancel_btn = ctk.CTkButton(
            button_frame,
            text="❌ ОТМЕНА",
            command=dialog.destroy,
            width=150,
            height=45,
            font=("Arial", 14),
            fg_color="#6C757D",
            hover_color="#5A6268"
        )
        cancel_btn.pack(side="left", padx=10)
    
    def toggle_user_block(self):
        selected = self.users_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Пожалуйста, выберите пользователя")
            return
        
        user_data = self.users_tree.item(selected[0])['values']
        
        try:
            connection = Database.get_connection()
            if connection is None:
                return
                
            with connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE Пользователи 
                    SET заблокирован = TRUE, неудачные_попытки = 0
                    WHERE id_пользователя = %s
                """, (user_data[0],))
                
                connection.commit()
                messagebox.showinfo("Успех", f"Пользователь '{user_data[1]}' заблокирован!")
                self.load_users()
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при блокировке: {str(e)}")
        finally:
            if connection:
                connection.close()
    
    def unblock_user(self):
        selected = self.users_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Пожалуйста, выберите пользователя")
            return
        
        user_data = self.users_tree.item(selected[0])['values']
        
        try:
            connection = Database.get_connection()
            if connection is None:
                return
                
            with connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE Пользователи 
                    SET заблокирован = FALSE, неудачные_попытки = 0
                    WHERE id_пользователя = %s
                """, (user_data[0],))
                
                connection.commit()
                messagebox.showinfo("Успех", f"Пользователь '{user_data[1]}' разблокирован!")
                self.load_users()
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при разблокировке: {str(e)}")
        finally:
            if connection:
                connection.close()
    
    def setup_repairs_tab(self):
        tab = self.tabview.tab("🔧 РЕМОНТЫ")
        
        # Создаем скроллируемый фрейм
        scrollable_frame = ScrollableFrame(tab)
        scrollable_frame.pack(fill="both", expand=True)
        
        # Панель управления
        control_frame = ctk.CTkFrame(scrollable_frame, height=80)
        control_frame.pack(fill="x", padx=15, pady=15)
        control_frame.pack_propagate(False)
        
        ctk.CTkLabel(
            control_frame,
            text="🔧 УПРАВЛЕНИЕ РЕМОНТАМИ",
            font=("Arial", 18, "bold")
        ).pack(side="left", padx=20, pady=20)
        
        # Кнопки управления
        buttons_frame = ctk.CTkFrame(control_frame, fg_color="transparent")
        buttons_frame.pack(side="right", padx=20)
        
        buttons = [
            ("📝 РЕДАКТИРОВАТЬ", self.edit_repair, "#4ECDC4"),
            ("🔄 ИЗМЕНИТЬ СТАТУС", self.change_repair_status, "#FFD166"),
            ("❌ ОТМЕНИТЬ", self.cancel_repair, "#FF6B6B"),
            ("💰 УСТАНОВИТЬ ЦЕНУ", self.set_repair_price, "#06D6A0"),
            ("🔄 ОБНОВИТЬ", self.load_repairs_admin, "#118AB2")
        ]
        
        for text, command, color in buttons:
            btn = ctk.CTkButton(
                buttons_frame,
                text=text,
                command=command,
                width=150,
                height=35,
                font=("Arial", 12, "bold"),
                corner_radius=8,
                fg_color=color,
                hover_color=self.adjust_color(color, -20)
            )
            btn.pack(side="left", padx=5)
        
        # Фрейм для таблицы
        table_frame = ctk.CTkFrame(scrollable_frame)
        table_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        
        # Таблица ремонтов
        columns = ("ID", "КЛИЕНТ", "УСТРОЙСТВО", "ТИП", "ПРОБЛЕМА", "ДАТА", "СТАТУС", "ЦЕНА", "СРОЧНОСТЬ")
        self.repairs_tree_admin = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=18
        )
        
        # Настройка столбцов
        column_widths = [80, 150, 180, 100, 250, 120, 120, 100, 100]
        for i, col in enumerate(columns):
            self.repairs_tree_admin.heading(col, text=col, anchor="center")
            self.repairs_tree_admin.column(col, width=column_widths[i], minwidth=80, anchor="center")
        
        # Полоса прокрутки
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.repairs_tree_admin.yview)
        self.repairs_tree_admin.configure(yscrollcommand=scrollbar.set)
        
        # Упаковка
        self.repairs_tree_admin.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Загрузка ремонтов
        self.load_repairs_admin()
    
    def load_repairs_admin(self):
        try:
            connection = Database.get_connection()
            if connection is None:
                return
                
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT р.*, п.логин as логин_клиента, п.полное_имя as имя_клиента
                    FROM Ремонты р
                    JOIN Пользователи п ON р.id_клиента = п.id_пользователя
                    ORDER BY р.дата_приема DESC
                """)
                repairs = cursor.fetchall()
                
                # Очистка таблицы
                for item in self.repairs_tree_admin.get_children():
                    self.repairs_tree_admin.delete(item)
                
                # Добавление данных
                for repair in repairs:
                    status_text = self.get_status_text_admin(repair['статус'])
                    price_text = f"{repair['цена']:,.2f} ₽" if repair['цена'] else "---"
                    urgency_text = self.get_urgency_text(repair['срочность'])
                    
                    self.repairs_tree_admin.insert("", "end", values=(
                        repair['id_ремонта'],
                        f"{repair['логин_клиента']}\n{repair['имя_клиента']}",
                        repair['устройство'],
                        repair['тип_устройства'],
                        repair['описание_проблемы'][:80] + "..." if len(repair['описание_проблемы']) > 80 else repair['описание_проблемы'],
                        repair['дата_приема'].strftime("%d.%m.%Y"),
                        status_text,
                        price_text,
                        urgency_text
                    ))
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить ремонты: {str(e)}")
        finally:
            if connection:
                connection.close()
    
    def get_status_text_admin(self, status):
        """Получение текста статуса с эмодзи для администратора"""
        status_map = {
            'принят': "📥 ПРИНЯТ",
            'в_работе': "🔧 В РАБОТЕ",
            'ожидает_запчасти': "⏳ ОЖИДАЕТ ЗАПЧАСТИ",
            'готов': "✅ ГОТОВ",
            'выдан': "📤 ВЫДАН",
            'отменен': "❌ ОТМЕНЕН"
        }
        return status_map.get(status, status)
    
    def get_urgency_text(self, urgency):
        """Получение текста срочности с эмодзи"""
        urgency_map = {
            'срочный': "⚡ СРОЧНЫЙ",
            'стандартный': "📅 СТАНДАРТНЫЙ",
            'несрочный': "📆 НЕСРОЧНЫЙ"
        }
        return urgency_map.get(urgency, urgency)
    
    def edit_repair(self):
        selected = self.repairs_tree_admin.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Пожалуйста, выберите ремонт для редактирования")
            return
        
        repair_data = self.repairs_tree_admin.item(selected[0])['values']
        
        dialog = ctk.CTkToplevel(self)
        dialog.title("Редактирование ремонта")
        dialog.geometry("600x700")
        dialog.transient(self)
        dialog.grab_set()
        
        # Создаем скроллируемый фрейм для диалога
        scrollable_dialog = ScrollableFrame(dialog)
        scrollable_dialog.pack(fill="both", expand=True)
        
        # Заголовок
        ctk.CTkLabel(
            scrollable_dialog,
            text=f"✏️ РЕДАКТИРОВАНИЕ РЕМОНТА ID: {repair_data[0]}",
            font=("Arial", 20, "bold")
        ).pack(pady=20)
        
        # Получаем полные данные о ремонте
        try:
            connection = Database.get_connection()
            if connection is None:
                return
                
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT р.*, п.логин as логин_клиента, п.полное_имя as имя_клиента
                    FROM Ремонты р
                    JOIN Пользователи п ON р.id_клиента = п.id_пользователя
                    WHERE р.id_ремонта = %s
                """, (repair_data[0],))
                repair = cursor.fetchone()
                
                if not repair:
                    messagebox.showerror("Ошибка", "Ремонт не найден")
                    dialog.destroy()
                    return
        
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка загрузки данных: {str(e)}")
            dialog.destroy()
            return
        
        # Информация о клиенте
        ctk.CTkLabel(
            scrollable_dialog,
            text=f"Клиент: {repair['имя_клиента']} ({repair['логин_клиента']})",
            font=("Arial", 14),
            text_color="#4ECDC4"
        ).pack(pady=10)
        
        # Поля формы
        ctk.CTkLabel(scrollable_dialog, text="УСТРОЙСТВО:", font=("Arial", 14, "bold")).pack(pady=(15, 5))
        device_entry = ctk.CTkEntry(
            scrollable_dialog,
            width=500,
            height=45,
            font=("Arial", 13)
        )
        device_entry.insert(0, repair['устройство'])
        device_entry.pack(pady=5, padx=20)
        
        ctk.CTkLabel(scrollable_dialog, text="ТИП УСТРОЙСТВА:", font=("Arial", 14, "bold")).pack(pady=(15, 5))
        device_type_var = tk.StringVar(value=repair['тип_устройства'])
        device_type_frame = ctk.CTkFrame(scrollable_dialog, fg_color="transparent")
        device_type_frame.pack(pady=5)
        
        device_types = [
            ("💻 НОУТБУК", "ноутбук"),
            ("🖥️ КОМПЬЮТЕР", "компьютер"),
            ("📱 СМАРТФОН", "смартфон"),
            ("⌨️ ПЕРИФЕРИЯ", "периферия"),
            ("🖨️ ОРГТЕХНИКА", "оргтехника"),
            ("🎮 ИГРОВАЯ", "игровая")
        ]
        
        for text, value in device_types:
            btn = ctk.CTkRadioButton(
                device_type_frame,
                text=text,
                variable=device_type_var,
                value=value,
                font=("Arial", 12)
            )
            btn.pack(side="left", padx=5)
        
        ctk.CTkLabel(scrollable_dialog, text="ОПИСАНИЕ ПРОБЛЕМЫ:", font=("Arial", 14, "bold")).pack(pady=(15, 5))
        problem_text = ctk.CTkTextbox(
            scrollable_dialog,
            width=500,
            height=150,
            font=("Arial", 12),
            corner_radius=10
        )
        problem_text.insert("1.0", repair['описание_проблемы'])
        problem_text.pack(pady=5, padx=20)
        
        ctk.CTkLabel(scrollable_dialog, text="КОММЕНТАРИЙ МАСТЕРА:", font=("Arial", 14, "bold")).pack(pady=(15, 5))
        comment_text = ctk.CTkTextbox(
            scrollable_dialog,
            width=500,
            height=100,
            font=("Arial", 12),
            corner_radius=10
        )
        comment_text.insert("1.0", repair['комментарий_мастера'] or "")
        comment_text.pack(pady=5, padx=20)
        
        ctk.CTkLabel(scrollable_dialog, text="ЦЕНА (₽):", font=("Arial", 14, "bold")).pack(pady=(15, 5))
        price_entry = ctk.CTkEntry(
            scrollable_dialog,
            placeholder_text="Введите стоимость ремонта",
            width=500,
            height=45,
            font=("Arial", 13)
        )
        if repair['цена']:
            price_entry.insert(0, str(repair['цена']))
        price_entry.pack(pady=5, padx=20)
        
        def submit_edit():
            try:
                device = device_entry.get().strip()
                device_type = device_type_var.get()
                problem = problem_text.get("1.0", "end-1c").strip()
                comment = comment_text.get("1.0", "end-1c").strip()
                price = price_entry.get().strip()
                
                if not device or not problem:
                    messagebox.showwarning("Ошибка", "Поля 'Устройство' и 'Описание проблемы' обязательны")
                    return
                
                if price:
                    price_value = float(price)
                    if price_value <= 0:
                        messagebox.showerror("Ошибка", "Цена должна быть положительной")
                        return
                else:
                    price_value = None
                
                connection = Database.get_connection()
                if connection is None:
                    return
                    
                with connection.cursor() as cursor:
                    cursor.execute("""
                        UPDATE Ремонты 
                        SET устройство = %s, тип_устройства = %s, 
                            описание_проблемы = %s, комментарий_мастера = %s,
                            цена = %s
                        WHERE id_ремонта = %s
                    """, (device, device_type, problem, comment, price_value, repair['id_ремонта']))
                    
                    connection.commit()
                    messagebox.showinfo("Успех", f"Ремонт ID {repair['id_ремонта']} успешно обновлен!")
                    self.load_repairs_admin()
                    dialog.destroy()
                    
            except ValueError:
                messagebox.showerror("Ошибка", "Некорректное значение цены")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось обновить ремонт: {str(e)}")
            finally:
                if connection:
                    connection.close()
        
        # Кнопки
        button_frame = ctk.CTkFrame(scrollable_dialog)
        button_frame.pack(pady=20)
        
        submit_btn = ctk.CTkButton(
            button_frame,
            text="💾 СОХРАНИТЬ ИЗМЕНЕНИЯ",
            command=submit_edit,
            width=220,
            height=45,
            font=("Arial", 14, "bold"),
            fg_color="#4ECDC4",
            hover_color="#45B7B0"
        )
        submit_btn.pack(side="left", padx=10)
        
        cancel_btn = ctk.CTkButton(
            button_frame,
            text="❌ ОТМЕНА",
            command=dialog.destroy,
            width=150,
            height=45,
            font=("Arial", 14),
            fg_color="#6C757D",
            hover_color="#5A6268"
        )
        cancel_btn.pack(side="left", padx=10)
    
    def change_repair_status(self):
        selected = self.repairs_tree_admin.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Пожалуйста, выберите ремонт")
            return
        
        repair_data = self.repairs_tree_admin.item(selected[0])['values']
        
        dialog = ctk.CTkToplevel(self)
        dialog.title("Изменение статуса ремонта")
        dialog.geometry("300x250")
        dialog.transient(self)
        dialog.grab_set()
        
        # Центрирование диалога
        dialog.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() - dialog.winfo_width()) // 2
        y = self.winfo_y() + (self.winfo_height() - dialog.winfo_height()) // 2
        dialog.geometry(f"+{x}+{y}")
        
        # Заголовок
        ctk.CTkLabel(
            dialog,
            text=f"🔄 ИЗМЕНЕНИЕ СТАТУСА РЕМОНТА",
            font=("Arial", 18, "bold")
        ).pack(pady=20)
        
        ctk.CTkLabel(
            dialog,
            text=f"Ремонт ID: {repair_data[0]}",
            font=("Arial", 14),
            text_color="#4ECDC4"
        ).pack(pady=10)
        
        ctk.CTkLabel(
            dialog,
            text=f"Устройство: {repair_data[2]}",
            font=("Arial", 13)
        ).pack(pady=5)
        
        # Выбор нового статуса
        ctk.CTkLabel(dialog, text="НОВЫЙ СТАТУС:", font=("Arial", 14, "bold")).pack(pady=(20, 10))
        
        status_var = tk.StringVar(value="в_работе")
        status_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        status_frame.pack(pady=10)
        
        status_options = [
            ("📥 ПРИНЯТ", "принят"),
            ("🔧 В РАБОТЕ", "в_работе"),
            ("⏳ ОЖИДАЕТ ЗАПЧАСТИ", "ожидает_запчасти"),
            ("✅ ГОТОВ", "готов"),
            ("📤 ВЫДАН", "выдан")
        ]
        
        for text, value in status_options:
            btn = ctk.CTkRadioButton(
                status_frame,
                text=text,
                variable=status_var,
                value=value,
                font=("Arial", 13)
            )
            btn.pack(pady=5)
        
        def submit_status():
            new_status = status_var.get()
            
            try:
                connection = Database.get_connection()
                if connection is None:
                    return
                    
                with connection.cursor() as cursor:
                    cursor.execute("""
                        UPDATE Ремонты 
                        SET статус = %s
                        WHERE id_ремонта = %s
                    """, (new_status, repair_data[0]))
                    
                    connection.commit()
                    
                    # Если статус "готов" или "выдан", добавляем дату завершения
                    if new_status in ['готов', 'выдан']:
                        cursor.execute("""
                            UPDATE Ремонты 
                            SET дата_завершения = NOW()
                            WHERE id_ремонта = %s
                        """, (repair_data[0],))
                        connection.commit()
                    
                    messagebox.showinfo("Успех", f"Статус ремонта ID {repair_data[0]} изменен на '{new_status}'!")
                    self.load_repairs_admin()
                    dialog.destroy()
                    
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось изменить статус: {str(e)}")
            finally:
                if connection:
                    connection.close()
        
        # Кнопки
        button_frame = ctk.CTkFrame(dialog)
        button_frame.pack(pady=20)
        
        submit_btn = ctk.CTkButton(
            button_frame,
            text="✅ ПОДТВЕРДИТЬ",
            command=submit_status,
            width=180,
            height=45,
            font=("Arial", 14, "bold"),
            fg_color="#4ECDC4",
            hover_color="#45B7B0"
        )
        submit_btn.pack(side="left", padx=10)
        
        cancel_btn = ctk.CTkButton(
            button_frame,
            text="❌ ОТМЕНА",
            command=dialog.destroy,
            width=150,
            height=45,
            font=("Arial", 14),
            fg_color="#6C757D",
            hover_color="#5A6268"
        )
        cancel_btn.pack(side="left", padx=10)
    
    def cancel_repair(self):
        selected = self.repairs_tree_admin.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Пожалуйста, выберите ремонт")
            return
        
        repair_data = self.repairs_tree_admin.item(selected[0])['values']
        
        if messagebox.askyesno("Подтверждение отмены", 
                              f"Вы уверены, что хотите отменить ремонт?\n\n"
                              f"ID: {repair_data[0]}\n"
                              f"Устройство: {repair_data[2]}\n"
                              f"Клиент: {repair_data[1]}"):
            
            try:
                connection = Database.get_connection()
                if connection is None:
                    return
                    
                with connection.cursor() as cursor:
                    cursor.execute("""
                        UPDATE Ремонты 
                        SET статус = 'отменен', дата_завершения = NOW()
                        WHERE id_ремонта = %s
                    """, (repair_data[0],))
                    
                    connection.commit()
                    messagebox.showinfo("Успех", f"Ремонт ID {repair_data[0]} отменен!")
                    self.load_repairs_admin()
                    
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось отменить ремонт: {str(e)}")
            finally:
                if connection:
                    connection.close()
    
    def set_repair_price(self):
        selected = self.repairs_tree_admin.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Пожалуйста, выберите ремонт")
            return
        
        repair_data = self.repairs_tree_admin.item(selected[0])['values']
        
        dialog = ctk.CTkToplevel(self)
        dialog.title("Установка цены ремонта")
        dialog.geometry("400x300")
        dialog.transient(self)
        dialog.grab_set()
        
        # Центрирование диалога
        dialog.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() - dialog.winfo_width()) // 2
        y = self.winfo_y() + (self.winfo_height() - dialog.winfo_height()) // 2
        dialog.geometry(f"+{x}+{y}")
        
        # Заголовок
        ctk.CTkLabel(
            dialog,
            text=f"💰 УСТАНОВКА ЦЕНЫ РЕМОНТА",
            font=("Arial", 18, "bold")
        ).pack(pady=20)
        
        ctk.CTkLabel(
            dialog,
            text=f"Ремонт ID: {repair_data[0]}",
            font=("Arial", 14)
        ).pack(pady=5)
        
        ctk.CTkLabel(
            dialog,
            text=f"Устройство: {repair_data[2]}",
            font=("Arial", 13)
        ).pack(pady=5)
        
        ctk.CTkLabel(dialog, text="СТОИМОСТЬ РЕМОНТА (₽):", font=("Arial", 14, "bold")).pack(pady=(20, 5))
        price_entry = ctk.CTkEntry(
            dialog,
            placeholder_text="Введите стоимость",
            width=300,
            height=45,
            font=("Arial", 13)
        )
        price_entry.pack(pady=5, padx=20)
        
        def submit_price():
            try:
                price = float(price_entry.get().strip())
                
                if price <= 0:
                    messagebox.showerror("Ошибка", "Цена должна быть положительной")
                    return
                
                connection = Database.get_connection()
                if connection is None:
                    return
                    
                with connection.cursor() as cursor:
                    cursor.execute("""
                        UPDATE Ремонты 
                        SET цена = %s
                        WHERE id_ремонта = %s
                    """, (price, repair_data[0]))
                    
                    connection.commit()
                    messagebox.showinfo("Успех", f"Цена ремонта ID {repair_data[0]} установлена: {price:,.2f} ₽!")
                    self.load_repairs_admin()
                    dialog.destroy()
                    
            except ValueError:
                messagebox.showerror("Ошибка", "Пожалуйста, введите корректную цену")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось установить цену: {str(e)}")
            finally:
                if connection:
                    connection.close()
        
        # Кнопки
        button_frame = ctk.CTkFrame(dialog)
        button_frame.pack(pady=20)
        
        submit_btn = ctk.CTkButton(
            button_frame,
            text="💾 СОХРАНИТЬ ЦЕНУ",
            command=submit_price,
            width=180,
            height=45,
            font=("Arial", 14, "bold"),
            fg_color="#4ECDC4",
            hover_color="#45B7B0"
        )
        submit_btn.pack(side="left", padx=10)
        
        cancel_btn = ctk.CTkButton(
            button_frame,
            text="❌ ОТМЕНА",
            command=dialog.destroy,
            width=150,
            height=45,
            font=("Arial", 14),
            fg_color="#6C757D",
            hover_color="#5A6268"
        )
        cancel_btn.pack(side="left", padx=10)
    
    def setup_reports_tab(self):
        tab = self.tabview.tab("📊 ОТЧЕТЫ")
        
        # Создаем скроллируемый фрейм
        scrollable_frame = ScrollableFrame(tab)
        scrollable_frame.pack(fill="both", expand=True)
        
        # Панель кнопок отчетов
        reports_frame = ctk.CTkFrame(scrollable_frame, height=100)
        reports_frame.pack(fill="x", padx=15, pady=15)
        reports_frame.pack_propagate(False)
        
        ctk.CTkLabel(
            reports_frame,
            text="📊 ГЕНЕРАЦИЯ ОТЧЕТОВ",
            font=("Arial", 18, "bold")
        ).pack(side="left", padx=20, pady=30)
        
        # Кнопки отчетов
        buttons_frame = ctk.CTkFrame(reports_frame, fg_color="transparent")
        buttons_frame.pack(side="right", padx=20)
        
        reports = [
            ("🔧 ОТЧЕТ ПО РЕМОНТАМ", self.generate_repairs_report, "#4ECDC4"),
            ("💰 ФИНАНСОВЫЙ ОТЧЕТ", self.generate_financial_report, "#FFD166"),
            ("👥 ОТЧЕТ ПО КЛИЕНТАМ", self.generate_clients_report, "#06D6A0"),
            ("📄 PDF ОТЧЕТ", self.generate_pdf_report, "#6C63FF")
        ]
        
        for text, command, color in reports:
            btn = ctk.CTkButton(
                buttons_frame,
                text=text,
                command=command,
                width=180,
                height=40,
                font=("Arial", 12, "bold"),
                corner_radius=8,
                fg_color=color,
                hover_color=self.adjust_color(color, -20)
            )
            btn.pack(side="left", padx=5)
        
        # Текстовое поле для отчета
        self.report_text = scrolledtext.ScrolledText(
            scrollable_frame, 
            width=130, 
            height=25, 
            font=("Consolas", 11),
            bg="#1E1E1E",
            fg="white",
            insertbackground="white"
        )
        self.report_text.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        
        # Панель управления отчетом
        report_control_frame = ctk.CTkFrame(scrollable_frame, height=60)
        report_control_frame.pack(fill="x", padx=15, pady=(0, 10))
        report_control_frame.pack_propagate(False)
        
        clear_btn = ctk.CTkButton(
            report_control_frame,
            text="🧹 ОЧИСТИТЬ ОТЧЕТ",
            command=lambda: self.report_text.delete("1.0", "end"),
            width=180,
            height=40,
            font=("Arial", 13),
            corner_radius=8,
            fg_color="#6C757D",
            hover_color="#5A6268"
        )
        clear_btn.pack(side="left", padx=10)
        
        copy_btn = ctk.CTkButton(
            report_control_frame,
            text="📋 КОПИРОВАТЬ",
            command=self.copy_report,
            width=150,
            height=40,
            font=("Arial", 13),
            corner_radius=8
        )
        copy_btn.pack(side="left", padx=10)
    
    def generate_repairs_report(self):
        try:
            connection = Database.get_connection()
            if connection is None:
                return
                
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT 
                        DATE(дата_приема) as дата,
                        COUNT(*) as заявок,
                        SUM(CASE WHEN статус = 'готов' THEN 1 ELSE 0 END) as завершено,
                        SUM(CASE WHEN статус = 'в_работе' THEN 1 ELSE 0 END) as в_работе,
                        AVG(цена) as средняя_цена
                    FROM Ремонты
                    WHERE дата_приема >= DATE_SUB(NOW(), INTERVAL 30 DAY)
                    GROUP BY DATE(дата_приема)
                    ORDER BY дата DESC
                """)
                
                daily_stats = cursor.fetchall()
                
                cursor.execute("""
                    SELECT 
                        статус,
                        COUNT(*) as количество,
                        AVG(цена) as средняя_цена,
                        SUM(цена) as общая_стоимость
                    FROM Ремонты
                    WHERE цена IS NOT NULL
                    GROUP BY статус
                """)
                
                status_stats = cursor.fetchall()
                
                report = "═" * 90 + "\n"
                report += " " * 30 + "🔧 ОТЧЕТ ПО РЕМОНТАМ 🔧\n"
                report += "═" * 90 + "\n\n"
                
                report += "📊 СТАТИСТИКА ПО СТАТУСАМ:\n"
                report += "-" * 70 + "\n"
                for stat in status_stats:
                    status_name = self.get_status_text_admin(stat['статус'])
                    report += f"{status_name:<25} | "
                    report += f"Кол-во: {stat['количество']:<5} | "
                    if stat['средняя_цена']:
                        report += f"Сред. цена: {stat['средняя_цена']:>10,.2f} ₽ | "
                        report += f"Общая: {stat['общая_стоимость']:>12,.2f} ₽\n"
                    else:
                        report += "Цена: не указана\n"
                
                report += "\n\n📅 СТАТИСТИКА ПО ДНЯМ (последние 30 дней):\n"
                report += "-" * 90 + "\n"
                report += f"{'ДАТА':<12} {'ЗАЯВОК':<8} {'ЗАВЕРШЕНО':<10} {'В РАБОТЕ':<10} {'СРЕД. ЦЕНА':<15}\n"
                report += "-" * 90 + "\n"
                
                total_requests = 0
                total_completed = 0
                total_in_progress = 0
                
                for day in daily_stats:
                    report += f"{day['дата']:<12} "
                    report += f"{day['заявок']:<8} "
                    report += f"{day['завершено']:<10} "
                    report += f"{day['в_работе']:<10} "
                    avg_price = day['средняя_цена'] or 0
                    report += f"{avg_price:>15,.2f} ₽\n"
                    
                    total_requests += day['заявок']
                    total_completed += day['завершено']
                    total_in_progress += day['в_работе']
                
                report += "═" * 90 + "\n"
                report += " " * 10 + "📈 СВОДНАЯ СТАТИСТИКА 📈\n"
                report += "-" * 90 + "\n"
                report += f"Всего заявок за период: {total_requests}\n"
                report += f"Завершено ремонтов: {total_completed}\n"
                report += f"Ремонтов в работе: {total_in_progress}\n"
                if len(daily_stats) > 0:
                    report += f"Среднее в день:\n"
                    report += f"  • Заявок: {total_requests/len(daily_stats):.1f}\n"
                    report += f"  • Завершено: {total_completed/len(daily_stats):.1f}\n"
                    report += f"  • В работе: {total_in_progress/len(daily_stats):.1f}\n"
                report += "═" * 90 + "\n"
                
                self.report_text.delete("1.0", "end")
                self.report_text.insert("1.0", report)
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сгенерировать отчет: {str(e)}")
        finally:
            if connection:
                connection.close()
    
    def generate_financial_report(self):
        try:
            connection = Database.get_connection()
            if connection is None:
                return
                
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT 
                        MONTH(дата_приема) as месяц,
                        YEAR(дата_приема) as год,
                        COUNT(*) as всего_ремонтов,
                        SUM(CASE WHEN статус IN ('готов', 'выдан') THEN 1 ELSE 0 END) as завершено,
                        SUM(CASE WHEN статус IN ('готов', 'выдан') AND цена IS NOT NULL THEN цена ELSE 0 END) as доход
                    FROM Ремонты
                    GROUP BY YEAR(дата_приема), MONTH(дата_приема)
                    ORDER BY год DESC, месяц DESC
                    LIMIT 12
                """)
                
                monthly_stats = cursor.fetchall()
                
                cursor.execute("""
                    SELECT 
                        SUM(цена) as общий_доход,
                        AVG(цена) as средний_чек,
                        COUNT(*) as всего_ремонтов
                    FROM Ремонты
                    WHERE статус IN ('готов', 'выдан') AND цена IS NOT NULL
                """)
                
                total_stats = cursor.fetchone()
                
                report = "═" * 90 + "\n"
                report += " " * 30 + "💰 ФИНАНСОВЫЙ ОТЧЕТ 💰\n"
                report += "═" * 90 + "\n\n"
                
                report += "📈 МЕСЯЧНАЯ СТАТИСТИКА:\n"
                report += "-" * 90 + "\n"
                report += f"{'МЕСЯЦ':<15} {'ЗАВЕРШЕНО':<12} {'ВСЕГО':<10} {'ДОХОД':<20}\n"
                report += "-" * 90 + "\n"
                
                months = [
                    'Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь',
                    'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь'
                ]
                
                for stat in monthly_stats:
                    month_name = months[stat['месяц'] - 1]
                    report += f"{month_name} {stat['год']:<5} | "
                    report += f"{stat['завершено']:<12} | "
                    report += f"{stat['всего_ремонтов']:<10} | "
                    report += f"{stat['доход'] or 0:>20,.2f} ₽\n"
                
                report += "═" * 90 + "\n"
                report += " " * 10 + "💰 ОБЩАЯ СТАТИСТИКА 💰\n"
                report += "-" * 90 + "\n"
                if total_stats:
                    report += f"Общий доход: {total_stats['общий_доход'] or 0:,.2f} ₽\n"
                    report += f"Средний чек: {total_stats['средний_чек'] or 0:,.2f} ₽\n"
                    report += f"Всего завершённых ремонтов: {total_stats['всего_ремонтов'] or 0}\n"
                else:
                    report += "Нет данных о завершенных ремонтах\n"
                report += "═" * 90 + "\n"
                
                self.report_text.delete("1.0", "end")
                self.report_text.insert("1.0", report)
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сгенерировать отчет: {str(e)}")
        finally:
            if connection:
                connection.close()
    
    def generate_clients_report(self):
        try:
            connection = Database.get_connection()
            if connection is None:
                return
                
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT 
                        п.полное_имя,
                        п.логин,
                        COUNT(р.id_ремонта) as всего_ремонтов,
                        SUM(CASE WHEN р.статус IN ('готов', 'выдан') THEN 1 ELSE 0 END) as завершено,
                        SUM(р.цена) as общая_стоимость,
                        MAX(р.дата_приема) as последний_ремонт
                    FROM Пользователи п
                    LEFT JOIN Ремонты р ON п.id_пользователя = р.id_клиента
                    WHERE п.роль = 'пользователь'
                    GROUP BY п.id_пользователя
                    ORDER BY общая_стоимость DESC
                """)
                
                clients = cursor.fetchall()
                
                report = "═" * 100 + "\n"
                report += " " * 30 + "👥 ОТЧЕТ ПО КЛИЕНТАМ 👥\n"
                report += "═" * 100 + "\n\n"
                
                report += f"{'КЛИЕНТ':<30} {'ЛОГИН':<15} {'РЕМОНТОВ':<10} {'ЗАВЕРШЕНО':<10} {'ОБЩАЯ СТОИМОСТЬ':<20} {'ПОСЛЕДНИЙ РЕМОНТ':<15}\n"
                report += "-" * 100 + "\n"
                
                total_clients = 0
                total_repairs = 0
                total_completed = 0
                total_revenue = 0
                
                for client in clients:
                    if client['всего_ремонтов'] > 0:
                        report += f"{client['полное_имя'][:30]:<30} "
                        report += f"{client['логин'][:15]:<15} "
                        report += f"{client['всего_ремонтов']:<10} "
                        report += f"{client['завершено']:<10} "
                        report += f"{client['общая_стоимость'] or 0:>20,.2f} ₽ "
                        if client['последний_ремонт']:
                            report += f"{client['последний_ремонт'].strftime('%d.%m.%Y'):<15}\n"
                        else:
                            report += f"{'нет':<15}\n"
                        
                        total_clients += 1
                        total_repairs += client['всего_ремонтов']
                        total_completed += client['завершено']
                        total_revenue += (client['общая_стоимость'] or 0)
                
                report += "═" * 100 + "\n"
                report += " " * 10 + "📊 СВОДНАЯ СТАТИСТИКА 📊\n"
                report += "-" * 100 + "\n"
                report += f"Всего активных клиентов: {total_clients}\n"
                report += f"Всего ремонтов: {total_repairs}\n"
                report += f"Завершено ремонтов: {total_completed}\n"
                report += f"Общая выручка: {total_revenue:,.2f} ₽\n"
                if total_clients > 0:
                    report += f"Среднее на клиента:\n"
                    report += f"  • Ремонтов: {total_repairs/total_clients:.1f}\n"
                    report += f"  • Завершено: {total_completed/total_clients:.1f}\n"
                    report += f"  • Выручка: {total_revenue/total_clients:,.2f} ₽\n"
                report += "═" * 100 + "\n"
                
                self.report_text.delete("1.0", "end")
                self.report_text.insert("1.0", report)
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сгенерировать отчет: {str(e)}")
        finally:
            if connection:
                connection.close()
    
    def generate_statistics_report(self):
        try:
            connection = Database.get_connection()
            if connection is None:
                return
                
            with connection.cursor() as cursor:
                # Статистика по типам устройств
                cursor.execute("""
                    SELECT 
                        тип_устройства,
                        COUNT(*) as количество,
                        AVG(цена) как средняя_цена,
                        AVG(DATEDIFF(COALESCE(дата_завершения, NOW()), дата_приема)) как среднее_время
                    FROM Ремонты
                    GROUP BY тип_устройства
                    ORDER BY количество DESC
                """)
                
                device_stats = cursor.fetchall()
                
                # Статистика по срочности
                cursor.execute("""
                    SELECT 
                        срочность,
                        COUNT(*) as количество,
                        AVG(цена) как средняя_цена,
                        AVG(DATEDIFF(COALESCE(дата_завершения, NOW()), дата_приема)) как среднее_время
                    FROM Ремонты
                    GROUP BY срочность
                """)
                
                urgency_stats = cursor.fetchall()
                
                # Общая статистика
                cursor.execute("""
                    SELECT 
                        COUNT(*) как всего_заявок,
                        SUM(CASE WHEN статус IN ('готов', 'выдан') THEN 1 ELSE 0 END) как завершено,
                        SUM(CASE WHEN статус = 'отменен' THEN 1 ELSE 0 END) как отменено,
                        AVG(DATEDIFF(COALESCE(дата_завершения, NOW()), дата_приема)) как среднее_время,
                        AVG(цена) как средняя_цена
                    FROM Ремонты
                """)
                
                overall_stats = cursor.fetchone()
                
                report = "═" * 100 + "\n"
                report += " " * 30 + "📈 СТАТИСТИКА СЕРВИСА 📈\n"
                report += "═" * 100 + "\n\n"
                
                report += "🔧 СТАТИСТИКА ПО ТИПАМ УСТРОЙСТВ:\n"
                report += "-" * 100 + "\n"
                report += f"{'ТИП УСТРОЙСТВА':<20} {'КОЛИЧЕСТВО':<12} {'СРЕД. ЦЕНА':<15} {'СРЕД. ВРЕМЯ (дни)':<20}\n"
                report += "-" * 100 + "\n"
                
                for stat in device_stats:
                    device_type = stat['тип_устройства']
                    avg_price = stat['средняя_цена'] or 0
                    avg_time = stat['среднее_время'] or 0
                    
                    report += f"{device_type:<20} "
                    report += f"{stat['количество']:<12} "
                    report += f"{avg_price:>15,.2f} ₽ "
                    report += f"{avg_time:>20.1f}\n"
                
                report += "\n⚡ СТАТИСТИКА ПО СРОЧНОСТИ:\n"
                report += "-" * 100 + "\n"
                report += f"{'СРОЧНОСТЬ':<20} {'КОЛИЧЕСТВО':<12} {'СРЕД. ЦЕНА':<15} {'СРЕД. ВРЕМЯ (дни)':<20}\n"
                report += "-" * 100 + "\n"
                
                for stat in urgency_stats:
                    urgency = self.get_urgency_text(stat['срочность'])
                    avg_price = stat['средняя_цена'] or 0
                    avg_time = stat['среднее_время'] or 0
                    
                    report += f"{urgency:<20} "
                    report += f"{stat['количество']:<12} "
                    report += f"{avg_price:>15,.2f} ₽ "
                    report += f"{avg_time:>20.1f}\n"
                
                report += "═" * 100 + "\n"
                report += " " * 10 + "📊 ОБЩАЯ СТАТИСТИКА 📊\n"
                report += "-" * 100 + "\n"
                if overall_stats:
                    report += f"Всего заявок: {overall_stats['всего_заявок'] or 0}\n"
                    report += f"Завершено ремонтов: {overall_stats['завершено'] or 0}\n"
                    report += f"Отменено заявок: {overall_stats['отменено'] or 0}\n"
                    report += f"Среднее время ремонта: {overall_stats['среднее_время'] or 0:.1f} дней\n"
                    report += f"Средняя стоимость ремонта: {overall_stats['средняя_цена'] or 0:,.2f} ₽\n"
                    if overall_stats['всего_заявок'] > 0:
                        completion_rate = (overall_stats['завершено'] / overall_stats['всего_заявок']) * 100
                        cancel_rate = (overall_stats['отменено'] / overall_stats['всего_заявок']) * 100
                        report += f"Процент завершения: {completion_rate:.1f}%\n"
                        report += f"Процент отмен: {cancel_rate:.1f}%\n"
                report += "═" * 100 + "\n"
                
                self.report_text.delete("1.0", "end")
                self.report_text.insert("1.0", report)
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сгенерировать отчет: {str(e)}")
        finally:
            if connection:
                connection.close()
    
    def generate_pdf_report(self):
        """Генерация PDF отчета по ремонтам"""
        try:
            connection = Database.get_connection()
            if connection is None:
                return
                
            with connection.cursor() as cursor:
                # Получаем данные для отчета
                cursor.execute("""
                    SELECT р.*, п.логин as логин_клиента, п.полное_имя as имя_клиента
                    FROM Ремонты р
                    JOIN Пользователи п ON р.id_клиента = п.id_пользователя
                    ORDER BY р.дата_приема DESC
                """)
                repairs_data = cursor.fetchall()
                
                # Генерируем PDF отчет
                success = PDFReportGenerator.generate_repairs_report(
                    repairs_data, 
                    f"repairs_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
                )
                
                if success:
                    messagebox.showinfo("Успех", "PDF отчет успешно сгенерирован и открыт!")
                else:
                    messagebox.showerror("Ошибка", "Не удалось сгенерировать PDF отчет")
                    
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сгенерировать отчет: {str(e)}")
        finally:
            if connection:
                connection.close()
    
    def copy_report(self):
        """Копирование отчета в буфер обмена"""
        report = self.report_text.get("1.0", "end-1c")
        if report.strip():
            self.clipboard_clear()
            self.clipboard_append(report)
            messagebox.showinfo("Успех", "Отчет скопирован в буфер обмена")
        else:
            messagebox.showwarning("Внимание", "Сначала сгенерируйте отчет")

def main():
    # Запуск приложения
    app = LoginWindow()
    app.mainloop()

if __name__ == "__main__":
    main()