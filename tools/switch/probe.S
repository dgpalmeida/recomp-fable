// Homebrew entry ABI and MOD0 layout: switchbrew/libnx nx/source/runtime/switch_crt0.s
.section .entry,"ax"
.global _start
_start:
    b boot
    .word module - _start
    .ascii "HOMEBREW"
    .org 0x80
boot:
    stp x29,x30,[sp,#-16]!
    mov x29,sp
    // A loader may already own the heap. Only test a fresh direct process.
    cmp x0,#0
    cset w0,eq
    cmn x1,#1
    csel w0,wzr,w0,eq
    bl diagnose
    ldp x29,x30,[sp],#16
    cbz x30,exit_process
    ret
exit_process:
    svc #7
    b exit_process

.global nx_log
nx_log:
    svc #0x27
    ret
.global nx_info
nx_info:
    mov w1,w0
    mov w2,#0x8001
    movk w2,#0xffff,lsl #16
    mov x3,#0
    svc #0x29
    cmp w0,#0
    csel x0,x1,xzr,eq
    ret
.global nx_wait
nx_wait:
    svc #0xb
    ret

.global nx_heap
nx_heap:
    str x0,[sp,#-16]!
    svc #1
    ldr x2,[sp],#16
    str x1,[x2]
    ret

.section .rodata.module,"a"
module:
    .ascii "MOD0"
    .word dt_null - module
    .word bss_begin - module
    .word bss_end - module
    .word dt_null - module
    .word dt_null - module
    .word 0
.balign 8
dt_null:
    .quad 0,0
.section .data,"aw"
    .quad 0
