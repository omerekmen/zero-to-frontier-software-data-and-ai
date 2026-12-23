//! Prints one line and ends, without any library. Only two requests to the kernel are left.
//! For Linux on x86-64; calls.sh builds it.
#![no_std]
#![no_main]

use core::arch::asm;

#[unsafe(no_mangle)]
extern "C" fn _start() -> ! {
    let text = "610 cents\n";
    unsafe {
        // Request number 1 is "write": to file 1, the screen, from this address, so many bytes.
        asm!("syscall", inlateout("rax") 1_usize => _, in("rdi") 1, in("rsi") text.as_ptr(),
            in("rdx") text.len(), out("rcx") _, out("r11") _);
        // Request number 60 is "exit", with the status 0. The kernel never comes back from it.
        asm!("syscall", in("rax") 60, in("rdi") 0, options(noreturn));
    }
}

#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    loop {}
}
