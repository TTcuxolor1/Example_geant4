import re
import os
import math
import matplotlib.pyplot as plt
import subprocess

def clean_path(path):
    """
    Убирает кавычки из пути, если они есть
    """
    if path:
        # Убираем начальные и конечные кавычки
        path = path.strip().strip('"').strip("'")
    return path

def create_unique_directory(base_path):
    """
    Создает уникальную папку с автоматическим увеличением номера
    """
    # Очищаем путь от кавычек
    base_path = clean_path(base_path)
    
    # Если базовой директории не существует, создаем ее
    if not os.path.exists(base_path):
        os.makedirs(base_path)
    
    # Пробуем создать папку с номером 1
    counter = 1
    while True:
        folder_name = f"output_{counter}"
        full_path = os.path.join(base_path, folder_name)
        
        if not os.path.exists(full_path):
            os.makedirs(full_path)
            return full_path
        
        counter += 1

def run_geant4_simulation():
    """
    Запускает Geant4 simulation и возвращает путь к созданному файлу
    """
    # Пути к исполняемому файлу и макросу
    exe_path = 'D:/Geant4/geant4-v11.3.2/geant4-v11.3.2-source/examples/extended/medical/dna/dnaphysics/build/Release/dnaphysics.exe'
    mac_path = 'D:/Geant4/geant4-v11.3.2/geant4-v11.3.2-source/examples/extended/medical/dna/dnaphysics/build/Release/run.mac'
    
    # Создаем уникальную папку для результатов simulation
    dirty_dir = 'D:/Geant4/experiments/dirty'
    output_dir = create_unique_directory(dirty_dir)
    
    # Имя выходного файла
    output_file = os.path.join(output_dir, 'simulation_output.log')
    
    print("Запуск Geant4 simulation...")
    
    # Проверяем существование исполняемого файла и макроса
    if not os.path.exists(exe_path):
        print(f"ОШИБКА: Исполняемый файл не найден: {exe_path}")
        return None
    
    if not os.path.exists(mac_path):
        print(f"ОШИБКА: Макрос не найден: {mac_path}")
        return None
    
    try:
        # Запускаем simulation
        with open(output_file, 'w', encoding='utf-8') as log_file:
            process = subprocess.Popen(
                [exe_path, mac_path],
                stdout=log_file,
                stderr=subprocess.PIPE,
                text=True,
                cwd=os.path.dirname(exe_path)
            )
            
            # Ждем завершения процесса
            stdout, stderr = process.communicate()
            
            if process.returncode == 0:
                print(f"Simulation завершена успешно!")
                print(f"Результаты сохранены в: {output_file}")
                return output_file
            else:
                print(f"ОШИБКА: Simulation завершилась с кодом {process.returncode}")
                if stderr:
                    print(f"Сообщение об ошибке: {stderr}")
                return None
                
    except Exception as e:
        print(f"ОШИБКА при запуске simulation: {e}")
        return None

def extract_and_clean_data(text):
    """
    Извлекает строки для четырех процессов и оставляет только координаты x, y, z
    """
    # Определяем паттерны для каждого процесса
    patterns = {
        'electron_solvation': r'.*e-_G4DNAElectronSolvation.*',
        'electron_vib_excitation': r'.*e-_G4DNAVibExcitation.*', 
        'proton_excitation': r'.*proton_G4DNAExcitation.*',
        'proton_ionisation': r'.*proton_G4DNAIonisation.*'
    }
    
    results = {
        'electron_solvation': [],
        'electron_vib_excitation': [],
        'proton_excitation': [],
        'proton_ionisation': []
    }
    
    lines = text.split('\n')
    
    for line in lines:
        # Проверяем каждый паттерн
        for process, pattern in patterns.items():
            if re.match(pattern, line):
                # Пропускаем строки с SubType (начальные строки)
                if 'SubType=' in line and 'BuildTable=' in line:
                    continue
                
                # Ищем все числа в строке
                numbers = re.findall(r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?', line)
                
                # Нужно найти три числа подряд, где третье - это x координата
                # Ищем паттерн: число число x_coord y_coord z_coord ...
                # Где x_coord, y_coord, z_coord - это координаты
                if len(numbers) >= 5:  # Нужно минимум 5 чисел: два первых ненужных + x, y, z
                    # Пробуем разные комбинации, начиная с разных позиций
                    for i in range(len(numbers) - 4):
                        x = numbers[i+2]
                        y = numbers[i+3] 
                        z = numbers[i+4]
                        
                        # Проверяем, что это действительно координаты (числа в научной нотации)
                        if ('e' in x or 'E' in x) and ('e' in y or 'E' in y) and ('e' in z or 'E' in z):
                            # Формируем очищенную строку с координатами
                            cleaned_line = f"{x} {y} {z}"
                            results[process].append(cleaned_line)
                            break  # Нашли координаты, переходим к следующей строке
    
    return results

def calculate_radius(z, y):
    """
    Вычисляет радиус r = sqrt(x^2 + y^2)
    """
    return math.sqrt(float(y)**2 + float(z)**2)

def create_plots(process_data, output_dir):
    """
    Создает графики для каждого процесса: z vs r
    """
    for process, data in process_data.items():
        if not data:
            continue
            
        # Извлекаем координаты и вычисляем радиус
        z_coords = []
        radii = []
        
        for line in data:
            try:
                x, y, z = line.split()
                r = calculate_radius(y, z)
                z_coords.append(float(x))
                radii.append(r)
            except (ValueError, IndexError) as e:
                continue
        
        if not z_coords:
            continue
        
        # Создаем график
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Точечный график
        ax.scatter(z_coords, radii, alpha=0.6, s=20, label='Точки данных')
        
        # Настройки графика
        ax.set_xlabel('z', fontsize=12)
        ax.set_ylabel('r', fontsize=12)
        
        # Название процесса для заголовка
        process_names = {
            'electron_solvation': 'e⁻ Solvation',
            'electron_vib_excitation': 'e⁻ Vib Excitation',
            'proton_excitation': 'Proton Excitation',
            'proton_ionisation': 'Proton Ionisation'
        }
        
        title = process_names.get(process, process)
        ax.set_title(f'Зависимость r(z)\n{title}', fontsize=14)
        
        ax.grid(True, alpha=0.3)
        ax.legend()
        
        # Сохраняем график
        plot_filename = f"{process}_plot.png"
        plot_path = os.path.join(output_dir, plot_filename)
        plt.savefig(plot_path, dpi=300, bbox_inches='tight')
        plt.close()

def clean_geant4_output(input_file):
    # Очищаем путь от кавычек
    input_file = clean_path(input_file)
    
    # Проверяем существование файла
    if not os.path.exists(input_file):
        print(f"ОШИБКА: Файл '{input_file}' не найден!")
        return None
    
    try:
        # Базовая директория для результатов (по умолчанию)
        base_output_dir = 'D:/Geant4/experiments/clean'
        
        # Создаем уникальную папку для результатов
        output_dir = create_unique_directory(base_output_dir)
        
        # Пробуем разные кодировки
        encodings_to_try = ['utf-8', 'cp1251', 'windows-1251', 'iso-8859-1', 'latin1', 'cp866', 'koi8-r']
        
        content = None
        used_encoding = None
        
        for enc in encodings_to_try:
            try:
                with open(input_file, 'r', encoding=enc) as f:
                    content = f.read()
                used_encoding = enc
                break
            except UnicodeDecodeError:
                continue
        
        if content is None:
            # Пробуем бинарное чтение как последний вариант с заменой ошибок
            try:
                with open(input_file, 'rb') as f:
                    binary_content = f.read()
                # Пробуем декодировать с заменой ошибок
                content = binary_content.decode('utf-8', errors='replace')
                used_encoding = 'utf-8 with error replacement'
            except Exception as e:
                print(f"Не удалось прочитать файл ни с одной из кодировок: {e}")
                return None
        
        # Извлекаем и очищаем данные по процессам
        process_data = extract_and_clean_data(content)
        
        # Имена файлов для каждого процесса
        output_files = {
            'electron_solvation': 'electron_solvation.txt',
            'electron_vib_excitation': 'electron_vib_excitation.txt',
            'proton_excitation': 'proton_excitation.txt', 
            'proton_ionisation': 'proton_ionisation.txt'
        }
        
        # Сохраняем данные в файлы
        for process, data in process_data.items():
            output_file = os.path.join(output_dir, output_files[process])
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write('\n'.join(data))
        
        # Создаем графики
        create_plots(process_data, output_dir)
        
        return process_data
    
    except Exception as e:
        print(f"Ошибка при обработке файла: {e}")
        return None

def get_user_input():
    """
    Функция для получения входных данных от пользователя
    """
    print("=== Обработчик данных Geant4 ===")
    print("Выберите действие:")
    print("1 - Запустить новую simulation и обработать результаты")
    print("2 - Обработать существующий файл")
    print()
    
    choice = input("Ваш выбор (1/2): ").strip()
    
    if choice == '1':
        # Запускаем simulation
        input_file = run_geant4_simulation()
        if not input_file:
            return None
    elif choice == '2':
        # Используем существующий файл
        default_input = 'D:/Geant4/geant4-v11.3.2/geant4-v11.3.2-source/examples/extended/medical/dna/dnaphysics/build/Release/output3.log'
        print(f"Введите путь к входному файлу (по умолчанию: {default_input}):")
        input_file = input().strip()
        if not input_file:
            input_file = default_input
        else:
            input_file = clean_path(input_file)
        
        if not os.path.exists(input_file):
            print(f"ОШИБКА: Файл '{input_file}' не найден!")
            return None
    else:
        print("Неверный выбор")
        return None
    
    return input_file

# Запуск обработки
if __name__ == "__main__":
    input_file = get_user_input()
    
    if input_file:
        print()
        print(f"Обрабатываем файл: {input_file}")
        print("Результаты будут сохранены в автоматически созданную папку")
        print()
        result = clean_geant4_output(input_file)
        if result:
            print("Обработка завершена успешно!")
        else:
            print("Обработка завершена с ошибками.")
    else:
        print("Не удалось определить файл для обработки.")