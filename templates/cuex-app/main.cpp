// Minimal freestanding CuEx userland program for CooperOS 1.1.0.
//
// Build from this directory with build.cmd, or with:
//   toolchain/cc.sh main.cpp -c -o build/main.o
//   toolchain/cu-link.sh build/main.o -o build/main.cuex \
//       --entry _start --image-base 0x10000000000
//
// The kernel enters at _start in ring 3.  int 0x80 with CU_SYS_WRITE (1)
// writes to fd 1; CU_SYS_EXIT (0) ends the process.  The numbers and the
// four-register calling convention come from CuKernel's
// sdk/include/cu/syscall.h.

#include <cu/syscall.h>

namespace {

constexpr char kMessage[] = "hello from a CuEx application\n";

long syscall3(long number, long first, long second, long third)
{
    long result;
    __asm__ __volatile__("int $0x80"
                         : "=a"(result)
                         : "a"(number), "D"(first), "S"(second), "d"(third)
                         : "memory", "cc");
    return result;
}

[[noreturn]] void exit_process(int status)
{
    (void)syscall3(static_cast<long>(CU_SYS_EXIT), status, 0, 0);
    for (;;) {
        __asm__ __volatile__("pause");
    }
}

} // namespace

extern "C" [[noreturn]] void _start()
{
    const long written = syscall3(
        static_cast<long>(CU_SYS_WRITE),
        1,
        reinterpret_cast<long>(kMessage),
        static_cast<long>(sizeof(kMessage) - 1));
    exit_process(written < 0 ? 1 : 0);
}
