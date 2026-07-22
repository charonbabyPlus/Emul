from greeter import greet
from mathtools import fib

print(greet("мир"))

print("Первые 10 чисел Фибоначчи:")
print([fib(n) for n in range(10)])
