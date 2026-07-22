import time

print("Начинаю долгую работу...", flush=True)
for i in range(60):
    print(f"шаг {i}", flush=True)
    time.sleep(1)
print("До этой строки дело не дойдёт — контейнер убьют по таймауту.")
