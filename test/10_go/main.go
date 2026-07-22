package main

import "fmt"

func isPrime(n int) bool {
	if n < 2 {
		return false
	}
	for i := 2; i*i <= n; i++ {
		if n%i == 0 {
			return false
		}
	}
	return true
}

func main() {
	fmt.Println("Привет из Go!")
	var primes []int
	for n := 2; n < 30; n++ {
		if isPrime(n) {
			primes = append(primes, n)
		}
	}
	fmt.Println("Простые числа до 30:", primes)
}
