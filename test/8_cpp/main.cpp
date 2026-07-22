#include <iostream>
#include <vector>
#include <numeric>

int main() {
    std::cout << "Привет из C++!" << std::endl;

    std::vector<int> nums = {4, 8, 15, 16, 23, 42};
    int sum = std::accumulate(nums.begin(), nums.end(), 0);

    std::cout << "Сумма: " << sum << std::endl;
    std::cout << "Среднее: " << static_cast<double>(sum) / nums.size() << std::endl;
    return 0;
}
