import os
import sys
import glob
import struct
from PIL import Image


def load_local_palette():
    """ Загружает оригинальную локальную палитру palette.lmp из папки со скриптом. """
    pal_name = "palette.lmp"
    if not os.path.exists(pal_name):
        print(f"--> ОШИБКА: Файл '{pal_name}' не найден в папке со скриптом!")
        print("--> Пожалуйста, положите 768-байтный palette.lmp рядом с lmp_converter.py.")
        return None

    try:
        with open(pal_name, "rb") as pal_file:
            raw_data = pal_file.read(768)
            if len(raw_data) != 768:
                print(f"--> ОШИБКА: Файл '{pal_name}' поврежден или его размер не равен 768 байт.")
                return None

            # Масштабируем 6-битную палитру VGA до 8-бит
            if max(raw_data) <= 63:
                scaled = bytearray()
                for b in raw_data:
                    scaled.append((b << 2) | (b >> 4))
                print(f"--> Успешно загружена и смасштабирована палитра из {pal_name}")
                return bytes(scaled)

            print(f"--> Успешно загружена 8-битная палитра из {pal_name}")
            return raw_data
    except Exception as e:
        print(f"--> Не удалось прочитать файл палитры: {e}")
        return None


def get_target_directory():
    if len(sys.argv) > 1:
        return os.path.abspath(sys.argv[1])

    print("Укажите путь к папке с файлами текстур:")
    user_path = input("Путь (или Enter для текущей папки): ").strip()
    return os.path.abspath(user_path) if user_path else os.getcwd()


def convert_quake_textures():
    # 1. Загружаем палитру
    active_palette = load_local_palette()
    if not active_palette:
        return

    # 2. Получаем рабочую директорию
    target_dir = get_target_directory()
    if not os.path.exists(target_dir):
        print(f"--> ОШИБКА: Указанная папка не существует: {target_dir}")
        return

    # 3. Ищем .lmp файлы (без учета регистра)
    search_pattern = os.path.join(target_dir, "*.[lL][mM][pP]")
    lmp_files = [f for f in glob.glob(search_pattern) if os.path.basename(f).lower() != "palette.lmp"]

    total_files = len(lmp_files)
    print(f"Найдено файлов для обработки: {total_files}")
    if total_files == 0:
        return

    # 4. Создаем папку для сохранения результатов
    output_dir = os.path.join(target_dir, "output_png")
    os.makedirs(output_dir, exist_ok=True)
    print(f"Результаты сохраняются в: {output_dir}")

    success_count = 0

    # 5. Цикл обработки файлов
    for file_path in lmp_files:
        filename = os.path.basename(file_path)
        try:
            with open(file_path, "rb") as f:
                # Особая обработка для шрифта консоли, у которого нет заголовка размера
                if filename.upper() == "CONCHARS.LMP":
                    width, height = 128, 128
                    pixel_data = f.read(width * height)
                else:
                    # Первые 4 байта — ширина (uint32), следующие 4 байта — высота (uint32)
                    header = f.read(8)
                    if len(header) < 8:
                        continue

                    width, height = struct.unpack("<II", header)
                    expected_pixels = width * height
                    pixel_data = f.read(expected_pixels)

                if len(pixel_data) != width * height or width == 0 or height == 0:
                    continue

                # Создаем индексированное изображение в Pillow (режим 'P')
                img = Image.frombytes("P", (width, height), pixel_data)

                # Применяем загруженную палитру Quake
                img.putpalette(active_palette)

                # Сохраняем в PNG
                output_name = os.path.splitext(filename)[0] + ".png"
                img.save(os.path.join(output_dir, output_name))
                success_count += 1

        except Exception as e:
            print(f"Ошибка при обработке файла {filename}: {e}")

    print(f"\nГотово! Успешно переведено в PNG: {success_count} из {total_files}")


if __name__ == "__main__":
    convert_quake_textures()
