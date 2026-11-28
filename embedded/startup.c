#include <stdint.h>
extern void _start(void);
extern uint32_t __stack;
void SysTick_Handler(void);
void Default_Handler(void) { while (1) {} }
void Reset_Handler(void) {
    (*(volatile uint32_t *)0xE000ED88) |= (0xFu << 20);       /* enable FPU (CP10, CP11) */
    __asm volatile("dsb\n isb");
    _start();
}
__attribute__((section(".isr_vector"), used)) void (*const vectors[16])(void) = {
    (void (*)(void))(&__stack), Reset_Handler, Default_Handler, Default_Handler, Default_Handler, Default_Handler,
    Default_Handler, 0, 0, 0, 0, Default_Handler, Default_Handler, 0, Default_Handler, SysTick_Handler};
