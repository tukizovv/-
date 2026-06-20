# database.py
import sqlite3
from datetime import datetime
import os

class Database:
    def __init__(self):
        # Создаем папку для базы данных
        os.makedirs("data", exist_ok=True)
        self.db_path = "data/carsharing.db"
        self.init_database()
    
    def get_connection(self):
        """Получение соединения с БД"""
        return sqlite3.connect(self.db_path)
    
    def init_database(self):
        """Инициализация базы данных"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Таблица пользователей
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                full_name TEXT NOT NULL,
                phone TEXT,
                driver_license TEXT,
                balance REAL DEFAULT 1000.0
            )
        ''')
        
        # Таблица автомобилей
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS cars (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                brand TEXT NOT NULL,
                model TEXT NOT NULL,
                year INTEGER,
                license_plate TEXT UNIQUE NOT NULL,
                color TEXT,
                price_per_hour REAL NOT NULL,
                is_available INTEGER DEFAULT 1,
                description TEXT
            )
        ''')
        
        # Таблица аренд
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS rentals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                car_id INTEGER NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT,
                total_cost REAL,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (car_id) REFERENCES cars(id)
            )
        ''')
        
        # Добавляем тестовые данные
        self.add_test_data(cursor)
        
        conn.commit()
        conn.close()
    
    def add_test_data(self, cursor):
        """Добавление тестовых данных"""
        # Пользователи
        cursor.execute('SELECT COUNT(*) FROM users')
        if cursor.fetchone()[0] == 0:
            users = [
                ('ivan', '123', 'Иван Петров', '+7-999-123-45-67', '1234 567890', 1500),
                ('maria', '123', 'Мария Сидорова', '+7-999-987-65-43', '9876 543210', 2000),
                ('alex', '123', 'Алексей Смирнов', '+7-999-111-22-33', '1111 222333', 1000),
            ]
            cursor.executemany('INSERT INTO users (username, password, full_name, phone, driver_license, balance) VALUES (?,?,?,?,?,?)', users)
        
        # Автомобили
        cursor.execute('SELECT COUNT(*) FROM cars')
        if cursor.fetchone()[0] == 0:
            cars = [
                ('Toyota', 'Camry', 2020, 'A123BC', 'Черный', 500, 1, 'Комфортный седан, автомат, кондиционер'),
                ('Hyundai', 'Solaris', 2022, 'B456DE', 'Белый', 350, 1, 'Экономичный автомобиль для города'),
                ('Kia', 'Rio', 2021, 'C789FG', 'Серый', 400, 1, 'Надежный хэтчбек'),
                ('BMW', 'X5', 2023, 'D012HI', 'Синий', 1200, 1, 'Премиум внедорожник, полный привод'),
                ('Skoda', 'Octavia', 2022, 'E345JK', 'Зеленый', 450, 1, 'Просторный лифтбек'),
                ('Renault', 'Logan', 2021, 'F678LM', 'Серебро', 300, 1, 'Бюджетный вариант'),
                ('Ford', 'Focus', 2020, 'G901NO', 'Красный', 380, 1, 'Спортивный хэтчбек'),
                ('Nissan', 'Qashqai', 2022, 'H234PQ', 'Оранжевый', 550, 1, 'Компактный кроссовер'),
            ]
            cursor.executemany('INSERT INTO cars (brand, model, year, license_plate, color, price_per_hour, is_available, description) VALUES (?,?,?,?,?,?,?,?)', cars)
    
    def get_user(self, username, password):
        """Получение пользователя"""
        conn = self.get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password))
        user = cursor.fetchone()
        conn.close()
        return dict(user) if user else None
    
    def get_user_by_id(self, user_id):
        """Получение пользователя по ID"""
        conn = self.get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        user = cursor.fetchone()
        conn.close()
        return dict(user) if user else None
    
    def get_available_cars(self):
        """Получение доступных автомобилей"""
        conn = self.get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM cars WHERE is_available = 1')
        cars = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return cars
    
    def get_car_by_id(self, car_id):
        """Получение автомобиля по ID"""
        conn = self.get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM cars WHERE id = ?', (car_id,))
        car = cursor.fetchone()
        conn.close()
        return dict(car) if car else None
    
    def rent_car(self, user_id, car_id):
        """Аренда автомобиля"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Проверяем доступность
        cursor.execute('SELECT is_available FROM cars WHERE id = ?', (car_id,))
        if not cursor.fetchone()[0]:
            conn.close()
            raise Exception("Автомобиль недоступен")
        
        # Создаем аренду
        start_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute('INSERT INTO rentals (user_id, car_id, start_time) VALUES (?, ?, ?)',
                      (user_id, car_id, start_time))
        
        # Обновляем статус
        cursor.execute('UPDATE cars SET is_available = 0 WHERE id = ?', (car_id,))
        
        conn.commit()
        rental_id = cursor.lastrowid
        conn.close()
        return rental_id
    
    def return_car(self, rental_id):
        """Возврат автомобиля"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        end_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Получаем информацию об аренде
        cursor.execute('''
            SELECT r.user_id, r.car_id, r.start_time, c.price_per_hour
            FROM rentals r
            JOIN cars c ON r.car_id = c.id
            WHERE r.id = ? AND r.end_time IS NULL
        ''', (rental_id,))
        
        rental = cursor.fetchone()
        if not rental:
            conn.close()
            raise Exception("Аренда не найдена")
        
        user_id, car_id, start_time_str, price_per_hour = rental
        
        # Рассчитываем стоимость
        start_time = datetime.strptime(start_time_str, "%Y-%m-%d %H:%M:%S")
        end_dt = datetime.strptime(end_time, "%Y-%m-%d %H:%M:%S")
        hours = (end_dt - start_time).total_seconds() / 3600
        total_cost = round(hours * price_per_hour, 2)
        
        # Обновляем аренду
        cursor.execute('UPDATE rentals SET end_time = ?, total_cost = ? WHERE id = ?',
                      (end_time, total_cost, rental_id))
        
        # Освобождаем автомобиль
        cursor.execute('UPDATE cars SET is_available = 1 WHERE id = ?', (car_id,))
        
        # Списываем средства
        cursor.execute('UPDATE users SET balance = balance - ? WHERE id = ? AND balance >= ?',
                      (total_cost, user_id, total_cost))
        
        conn.commit()
        conn.close()
        return total_cost
    
    def get_user_rentals(self, user_id, active_only=False):
        """Получение аренд пользователя"""
        conn = self.get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        query = '''
            SELECT r.*, c.brand, c.model, c.license_plate, c.price_per_hour
            FROM rentals r
            JOIN cars c ON r.car_id = c.id
            WHERE r.user_id = ?
        '''
        
        if active_only:
            query += " AND r.end_time IS NULL"
        
        query += " ORDER BY r.start_time DESC"
        
        cursor.execute(query, (user_id,))
        rentals = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rentals
