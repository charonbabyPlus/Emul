fn fib(n: u32) -> u64 {
    let (mut a, mut b) = (0u64, 1u64);
    for _ in 0..n {
        let next = a + b;
        a = b;
        b = next;
    }
    a
}

fn main() {
    println!("Привет из Rust!");
    let seq: Vec<u64> = (0..10).map(fib).collect();
    println!("Числа Фибоначчи: {:?}", seq);
}
