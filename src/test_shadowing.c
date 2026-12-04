int main(void) {
    int x = 10;

    {
        int x = 20;
        x = x + 5;
    }

    return x;
}