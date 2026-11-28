FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends gcc-arm-none-eabi libnewlib-arm-none-eabi \
    qemu-system-arm make python3 && rm -rf /var/lib/apt/lists/*
WORKDIR /work
