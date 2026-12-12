// CuCm command payload template for CooperOS 1.1.0.
//
// A CuCm is an MXA container with x86_64/<name>.bin and aarch64/<name>.bin.
// This source is the AMD64 CuEx payload; compile it with toolchain/cc and
// link it with toolchain/cu-link, then place the resulting CuEx under
// prog/ or x86_64/ as required by the package format.
//
// The native syscall ABI is deliberately small: CU_SYS_EXIT is 0 and
// CU_SYS_WRITE is 1.  Arguments are passed in rdi/rsi/rdx and the result is
// returned in rax, as documented in sdk/include/cu/syscall.h.

#include <cu/syscall.h>

namespace {

constexpr char kCommandName[] = "command";
constexpr char kMessage[] = "CuCm command: entry point reached\n";

long syscall3(long number, long first, long second, long third)
{
    long result;
    __asm__ __volatile__("int $0x80"
                         : "=a"(result)
                         : "a"(number), "D"(first), "S"(second), "d"(third)
                         : "memory", "cc");
    return result;
}

[[noreturn]] void exit_command(int status)
{
    (void)syscall3(static_cast<long>(CU_SYS_EXIT), status, 0, 0);
    for (;;) {
        __asm__ __volatile__("pause");
    }
}

} // namespace

extern "C" [[noreturn]] void _start()
{
    (void)kCommandName;
    const long written = syscall3(
        static_cast<long>(CU_SYS_WRITE),
        1,
        reinterpret_cast<long>(kMessage),
        static_cast<long>(sizeof(kMessage) - 1));
    exit_command(written < 0 ? 1 : 0);
}
