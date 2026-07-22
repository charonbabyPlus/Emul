print("Это попадёт в stdout.")

data = {"a": 1, "b": 2}
print("Пробуем прочитать несуществующий ключ...")
print(data["missing"])  # KeyError -> ненулевой exit code, traceback в stderr
