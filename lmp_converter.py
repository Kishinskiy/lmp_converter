import os
import sys
import glob
import struct
from PIL import Image


def load_local_palette():
    """
    Загружает оригинальную локальную палитру palette.lmp из папки со скриптом.
    """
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

            # Если палитра из игры 6-битная (VGA стандарт, макс значения <= 63),
            # масштабируем её до современных 8-бит (0-255)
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
        # sys.argv[1] — это гарантированная строка с путем, переданная из терминала
        return os.path.abspath(sys.argv[1])

    print("Укажите путь к папке с файлами текстур:")
    user_path = input("Путь (или Enter для текущей папки): ").strip()
    return os.path.abspath(user_path) if user_path else os.getcwd()


def convert_quake_textures():
    # Загружаем палитру в первую очередь
    active_palette = load_local_palette()
    if not active_palette:
        return

    target_dir = get_target_directory()
    if not os.path.exists(target_dir):
        print(f"Ошибка: Путь не существует: {target_dir}")
        return

    search_path = os.path.join(target_dir, "*.lmp")
    files = glob.glob(search_path)

    if not files:
        print(f"Файлы .lmp не найдены в директории: {target_dir}")
        return

    output_dir = os.path.join(target_dir, "output_png")
    os.makedirs(output_dir, exist_ok=True)

    print(f"Найдено файлов для обработки: {len(files)}")
    print(f"Результаты сохраняются в: {output_dir}\n")
    success_count = 0

    for lmp_path in files:
        filename = os.path.basename(lmp_path).lower()

        # Пропускаем сам файл палитры, если он лежит в исходниках
        if filename in ["palette.lmp", "colormap.lmp"]:
            continue

        try:
            with open(lmp_path, "rb") as f:
                file_data = f.read()

            if len(file_data) < 40:
                continue

            # Чтение 40-байтного заголовка Miptex
            width, height = struct.unpack("<II", file_data[16:24])
            mip_offsets = struct.unpack("<IIII", file_data[24:40])

            if width == 0 or height == 0 or width > 2048 or height > 2048:
                continue

            mip0_size = width * height
            first_mip_offset = mip_offsets[0]  # Берем строго первый индекс смещения текстуры

            # Извлекаем пиксели
            pixel_data = file_data[first_mip_offset:first_mip_offset + mip0_size]
            if len(pixel_data) < mip0_size:
                continue

            # Собираем изображение и накладываем вашу палитру
            img = Image.frombytes("P", (width, height), pixel_data)
            img.putpalette(active_palette)

            # Конвертируем в RGB, фиксируя оригинальные цвета
            rgb_img = img.convert("RGB")

            base_name = os.path.splitext(filename)[0]
            png_path = os.path.join(output_dir, f"{base_name}.png")
            rgb_img.save(png_path, "PNG")

            print(f"Сконвертировано: {filename} -> {width}x{height}")
            success_count += 1

        except Exception as e:
            print(f"Ошибка при обработке {filename}: {e}")

    print(f"\nГотово! Успешно переведено в PNG: {success_count} из {len(files)}")


if __name__ == "__main__":
    convert_quake_textures()
