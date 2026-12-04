int factorial(int n);

int main(void) {
    return factorial(5);
}

int factorial(int n) {
    if (n <= 1) {
        return 1;
    }

    return n * factorial(n - 1);
}