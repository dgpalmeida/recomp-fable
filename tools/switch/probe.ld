ENTRY(_start)
PHDRS {
    rx PT_LOAD FLAGS(5);
    ro PT_LOAD FLAGS(4);
    rw PT_LOAD FLAGS(6);
}
SECTIONS {
    . = 0;
    .text : { KEEP(*(.entry)) *(.text*) . = ALIGN(4096); } :rx
    .rodata : { *(.rodata.module) *(.rodata*) . = ALIGN(4096); } :ro
    .data : { *(.data*) . = ALIGN(4096); } :rw
    .bss (NOLOAD) : { bss_begin = .; *(.bss*) . += 16; . = ALIGN(4096); bss_end = .; } :rw
    /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
}
