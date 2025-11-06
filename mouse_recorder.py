import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import time
import threading
import os
import sys

try:
    from pynput import mouse, keyboard
    from pynput.mouse import Button
    from pynput.keyboard import Key, KeyCode
    PYNPUT_AVAILABLE = True
except ImportError:
    PYNPUT_AVAILABLE = False

class Recorder:
    def __init__(self):
        self.recorded_events = []
        self.recording = False
        self.start_time = None
        self.listener_mouse = None
        self.listener_keyboard = None
        
    def start_recording(self):
        if not PYNPUT_AVAILABLE:
            messagebox.showerror("Ошибка", "pynput не установлен. Установите: pip install pynput")
            return False
            
        self.recorded_events = []
        self.recording = True
        self.start_time = time.time()
        
        try:
            self.listener_mouse = mouse.Listener(on_move=self.on_move, on_click=self.on_click)
            self.listener_keyboard = keyboard.Listener(on_press=self.on_press, on_release=self.on_release)
            self.listener_mouse.start()
            self.listener_keyboard.start()
            return True
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось начать запись: {e}")
            return False
        
    def stop_recording(self):
        self.recording = False
        if self.listener_mouse:
            self.listener_mouse.stop()
        if self.listener_keyboard:
            self.listener_keyboard.stop()
            
    def on_move(self, x, y):
        if self.recording:
            self.recorded_events.append({
                'type': 'move',
                'x': x,
                'y': y,
                'time': time.time() - self.start_time
            })
            
    def on_click(self, x, y, button, pressed):
        if self.recording:
            self.recorded_events.append({
                'type': 'click',
                'x': x,
                'y': y,
                'button': str(button),
                'pressed': pressed,
                'time': time.time() - self.start_time
            })
            
    def on_press(self, key):
        if self.recording:
            # Игнорируем горячие клавиши записи
            if key in [Key.f1, Key.f2]:
                return
            self.recorded_events.append({
                'type': 'key_press',
                'key': str(key),
                'time': time.time() - self.start_time
            })
            
    def on_release(self, key):
        if self.recording:
            # Игнорируем горячие клавиши записи
            if key in [Key.f1, Key.f2]:
                return
            self.recorded_events.append({
                'type': 'key_release',
                'key': str(key),
                'time': time.time() - self.start_time
            })

class Player:
    def __init__(self):
        self.playing = False
        self.playback_speed = 1.0
        self.max_actions = None
        self.repeat_count = 1
        self.current_repeat = 0
        
    def load_events(self, events):
        self.events = events
        
    def start_playing(self):
        if not PYNPUT_AVAILABLE:
            messagebox.showerror("Ошибка", "pynput не установлен. Установите: pip install pynput")
            return False
            
        self.playing = True
        self.current_repeat = 0
        try:
            self.mouse_controller = mouse.Controller()
            self.keyboard_controller = keyboard.Controller()
            threading.Thread(target=self._play_events, daemon=True).start()
            return True
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось начать воспроизведение: {e}")
            return False
        
    def stop_playing(self):
        self.playing = False
        
    def _play_events(self):
        if not self.events:
            return
            
        # Воспроизводим указанное количество раз
        for repeat in range(self.repeat_count):
            if not self.playing:
                break
                
            self.current_repeat = repeat + 1
            prev_time = 0
            action_count = 0
            
            for event in self.events:
                if not self.playing:
                    break
                    
                if self.max_actions and action_count >= self.max_actions:
                    break
                    
                # Ожидание перед выполнением события
                delay = (event['time'] - prev_time) / self.playback_speed
                if delay > 0:
                    time.sleep(delay)
                prev_time = event['time']
                
                # Выполнение действия
                try:
                    if event['type'] == 'move':
                        self.mouse_controller.position = (event['x'], event['y'])
                    elif event['type'] == 'click':
                        self.mouse_controller.position = (event['x'], event['y'])
                        button = Button.left if event['button'] == 'Button.left' else Button.right
                        if event['pressed']:
                            self.mouse_controller.press(button)
                        else:
                            self.mouse_controller.release(button)
                    elif event['type'] == 'key_press':
                        key = self._parse_key(event['key'])
                        self.keyboard_controller.press(key)
                    elif event['type'] == 'key_release':
                        key = self._parse_key(event['key'])
                        self.keyboard_controller.release(key)
                except Exception as e:
                    print(f"Ошибка воспроизведения: {e}")
                    
                action_count += 1
            
            # Пауза между повторениями (кроме последнего)
            if repeat < self.repeat_count - 1 and self.playing:
                time.sleep(0.5)  # Пауза 0.5 секунды между циклами
            
    def _parse_key(self, key_str):
        try:
            if key_str.startswith('Key.'):
                return getattr(Key, key_str.split('.')[1])
            elif len(key_str) == 3 and key_str.startswith("'") and key_str.endswith("'"):
                return KeyCode.from_char(key_str[1])
            else:
                return KeyCode.from_char(key_str.replace("'", ""))
        except:
            return KeyCode.from_char('a')

class GlobalHotkeys:
    def __init__(self, app):
        self.app = app
        self.listener = None
        self.pressed_keys = set()
        
    def start(self):
        if PYNPUT_AVAILABLE:
            self.listener = keyboard.Listener(on_press=self.on_press, on_release=self.on_release)
            self.listener.start()
        
    def on_press(self, key):
        self.pressed_keys.add(key)
        
        # Alt+F1 - начать запись
        if key == Key.f1 and (Key.alt_l in self.pressed_keys or Key.alt_r in self.pressed_keys):
            self.app.start_recording()
        # Alt+F2 - остановить запись
        elif key == Key.f2 and (Key.alt_l in self.pressed_keys or Key.alt_r in self.pressed_keys):
            self.app.stop_recording()
        # Ctrl+F1 - начать воспроизведение
        elif key == Key.f1 and (Key.ctrl_l in self.pressed_keys or Key.ctrl_r in self.pressed_keys):
            self.app.start_playing()
        # Ctrl+F2 - остановить воспроизведение
        elif key == Key.f2 and (Key.ctrl_l in self.pressed_keys or Key.ctrl_r in self.pressed_keys):
            self.app.stop_playing()
        
    def on_release(self, key):
        if key in self.pressed_keys:
            self.pressed_keys.remove(key)

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Mouse and Keyboard Recorder")
        self.root.geometry("650x400")
        self.root.resizable(True, True)
        
        # Центрируем окно
        self.center_window()
        
        self.recorder = Recorder()
        self.player = Player()
        self.hotkeys = GlobalHotkeys(self)
        
        self.setup_ui()
        self.hotkeys.start()
        
    def center_window(self):
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry('{}x{}+{}+{}'.format(width, height, x, y))
        
    def setup_ui(self):
        # Основные кнопки управления
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.X)
        
        self.record_btn = ttk.Button(main_frame, text="Начать запись (Alt+F1)", command=self.start_recording)
        self.record_btn.grid(row=0, column=0, padx=5, pady=5)
        
        self.stop_btn = ttk.Button(main_frame, text="Остановить запись (Alt+F2)", command=self.stop_recording)
        self.stop_btn.grid(row=0, column=1, padx=5, pady=5)
        self.stop_btn.state(['disabled'])
        
        self.play_btn = ttk.Button(main_frame, text="Воспроизвести (Ctrl+F1)", command=self.start_playing)
        self.play_btn.grid(row=0, column=2, padx=5, pady=5)
        
        self.stop_play_btn = ttk.Button(main_frame, text="Остановить воспр. (Ctrl+F2)", command=self.stop_playing)
        self.stop_play_btn.grid(row=0, column=3, padx=5, pady=5)
        self.stop_play_btn.state(['disabled'])
        
        # Информация о записи
        info_frame = ttk.Frame(self.root, padding=10)
        info_frame.pack(fill=tk.X)
        
        self.info_label = ttk.Label(info_frame, text="Записанных событий: 0")
        self.info_label.pack(anchor=tk.W)
        
        # Настройки воспроизведения
        settings_frame = ttk.LabelFrame(self.root, text="Настройки воспроизведения", padding=10)
        settings_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # Скорость воспроизведения
        ttk.Label(settings_frame, text="Скорость:").grid(row=0, column=0, sticky=tk.W)
        self.speed_var = tk.DoubleVar(value=1.0)
        speed_scale = ttk.Scale(settings_frame, from_=0.1, to=3.0, variable=self.speed_var, 
                               orient=tk.HORIZONTAL, length=200)
        speed_scale.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5)
        self.speed_label = ttk.Label(settings_frame, text="1.0x")
        self.speed_label.grid(row=0, column=2, padx=5)
        
        # Количество повторений
        ttk.Label(settings_frame, text="Количество повторений:").grid(row=1, column=0, sticky=tk.W)
        self.repeat_var = tk.StringVar(value="1")
        repeat_entry = ttk.Entry(settings_frame, textvariable=self.repeat_var, width=10)
        repeat_entry.grid(row=1, column=1, sticky=tk.W, padx=5)
        ttk.Label(settings_frame, text="(1 = без повторений)").grid(row=1, column=2, sticky=tk.W)
        
        # Максимальное количество действий
        ttk.Label(settings_frame, text="Макс. действий за цикл:").grid(row=2, column=0, sticky=tk.W)
        self.max_actions_var = tk.StringVar()
        max_actions_entry = ttk.Entry(settings_frame, textvariable=self.max_actions_var, width=10)
        max_actions_entry.grid(row=2, column=1, sticky=tk.W, padx=5)
        ttk.Label(settings_frame, text="(оставьте пустым для всех)").grid(row=2, column=2, sticky=tk.W)
        
        # Управление записями
        storage_frame = ttk.LabelFrame(self.root, text="Сохранение записей", padding=10)
        storage_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(storage_frame, text="Сохранить запись", command=self.save_recording).grid(row=0, column=0, padx=5)
        ttk.Button(storage_frame, text="Загрузить запись", command=self.load_recording).grid(row=0, column=1, padx=5)
        ttk.Button(storage_frame, text="Очистить запись", command=self.clear_recording).grid(row=0, column=2, padx=5)
        
        # Статус
        self.status_var = tk.StringVar(value="Готов")
        status_label = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, padding=5)
        status_label.pack(fill=tk.X, padx=10, pady=5)
        
        # Обновляем метку скорости
        speed_scale.configure(command=self.update_speed_label)
        
    def update_speed_label(self, value):
        self.speed_label.config(text=f"{float(value):.1f}x")
        
    def start_recording(self):
        if self.recorder.start_recording():
            self.status_var.set("Запись...")
            self.record_btn.state(['disabled'])
            self.stop_btn.state(['!disabled'])
            self.update_recording_info()
        
    def stop_recording(self):
        self.recorder.stop_recording()
        self.status_var.set(f"Запись остановлена. Событий: {len(self.recorder.recorded_events)}")
        self.record_btn.state(['!disabled'])
        self.stop_btn.state(['disabled'])
        self.info_label.config(text=f"Записанных событий: {len(self.recorder.recorded_events)}")
        
    def start_playing(self):
        if not self.recorder.recorded_events:
            messagebox.showwarning("Предупреждение", "Нет записанных событий для воспроизведения")
            return
            
        # Устанавливаем настройки воспроизведения
        self.player.playback_speed = self.speed_var.get()
        
        try:
            self.player.repeat_count = int(self.repeat_var.get())
            if self.player.repeat_count < 1:
                self.player.repeat_count = 1
        except ValueError:
            self.player.repeat_count = 1
            
        try:
            self.player.max_actions = int(self.max_actions_var.get()) if self.max_actions_var.get() else None
        except ValueError:
            self.player.max_actions = None
            
        self.player.load_events(self.recorder.recorded_events)
        if self.player.start_playing():
            self.status_var.set(f"Воспроизведение... (Повторение: 1/{self.player.repeat_count})")
            self.play_btn.state(['disabled'])
            self.stop_play_btn.state(['!disabled'])
            # Запускаем отслеживание статуса воспроизведения
            self.root.after(100, self.check_playback_status)
        
    def stop_playing(self):
        self.player.stop_playing()
        self.status_var.set("Воспроизведение остановлено")
        self.play_btn.state(['!disabled'])
        self.stop_play_btn.state(['disabled'])
        
    def check_playback_status(self):
        if hasattr(self.player, 'playing') and self.player.playing:
            # Обновляем статус с информацией о текущем повторении
            self.status_var.set(f"Воспроизведение... (Повторение: {self.player.current_repeat}/{self.player.repeat_count})")
            self.root.after(100, self.check_playback_status)
        else:
            self.stop_playing()
        
    def save_recording(self):
        if not self.recorder.recorded_events:
            messagebox.showwarning("Предупреждение", "Нет данных для сохранения")
            return
            
        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Сохранить запись"
        )
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(self.recorder.recorded_events, f, indent=2)
                messagebox.showinfo("Сохранение", f"Запись сохранена в {filename}")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось сохранить файл: {e}")
        
    def load_recording(self):
        filename = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Загрузить запись"
        )
        if filename:
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    self.recorder.recorded_events = json.load(f)
                self.info_label.config(text=f"Записанных событий: {len(self.recorder.recorded_events)}")
                messagebox.showinfo("Загрузка", f"Загружено {len(self.recorder.recorded_events)} событий")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось загрузить файл: {e}")
                
    def clear_recording(self):
        self.recorder.recorded_events = []
        self.info_label.config(text="Записанных событий: 0")
        self.status_var.set("Запись очищена")
        
    def update_recording_info(self):
        if self.recorder.recording:
            self.info_label.config(text=f"Записанных событий: {len(self.recorder.recorded_events)} (запись...)")
            self.root.after(100, self.update_recording_info)

def main():
    root = tk.Tk()
    app = App(root)
    
    if not PYNPUT_AVAILABLE:
        messagebox.showwarning(
            "Предупреждение", 
            "Библиотека pynput не установлена.\n\n"
            "Установите её для полной функциональности:\n"
            "pip install pynput\n\n"
            "Сейчас доступны только базовые функции интерфейса."
        )
    
    root.mainloop()

if __name__ == "__main__":
    main()
