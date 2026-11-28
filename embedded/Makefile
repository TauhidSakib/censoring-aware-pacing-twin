CC = arm-none-eabi-gcc
CFLAGS = -mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard -O2 -ffunction-sections -fdata-sections
all: bench.elf deploy.o
bench.elf: bench.c micro_mpc.c startup.c vectors.h link.ld
	$(CC) $(CFLAGS) -T link.ld --specs=rdimon.specs -Wl,--gc-sections -o $@ startup.c bench.c micro_mpc.c -lm
deploy.o: micro_mpc.c
	$(CC) $(CFLAGS) -c -o $@ micro_mpc.c
run: bench.elf
	qemu-system-arm -M mps2-an386 -cpu cortex-m4 -nographic -monitor none -serial none \
	  -semihosting-config enable=on,target=native -icount shift=0 -kernel bench.elf
