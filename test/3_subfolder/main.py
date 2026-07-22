from utils.calc import factorial, is_prime

print("Факториалы:")
for n in range(1, 8):
    print(f"  {n}! = {factorial(n)}")

print("\nПростые числа до 30:")
print([n for n in range(2, 30) if is_prime(n)])
