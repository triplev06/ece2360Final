#include "fpga_backend.h"

uint8_t EdgeFpga::crc8(const uint8_t* data, size_t n) {
    uint8_t c = 0;
    while (n--) {
        c ^= *data++;
        for (int k=0; k<8; ++k)
            c = uint8_t((c << 1) ^ ((c & 0x80) ? 0x07 : 0));
    }
    return c;
}

bool EdgeFpga::infer(const uint8_t features[128], int32_t logits[8]) {
    uint8_t request[20] = {0xA5, 0x5A, seq_++};
    for (int i=0; i<128; ++i)
        if (features[i]) request[3+i/8] |= uint8_t(1u << (i%8));
    request[19] = crc8(request+2, 17);
    // Allow a previous response or incomplete request to expire after a failure.
    if (error_ != nullptr) delay(25);
    while (port_.available()) port_.read();
    if (port_.write(request, sizeof(request)) != sizeof(request)) {
        error_ = "UART write failed"; return false;
    }
    port_.flush();
    uint8_t response[36];
    size_t n=0;
    const uint32_t start=millis();
    while (n<sizeof(response) && uint32_t(millis()-start)<100) {
        int b=port_.read();
        if (b<0) { delay(1); continue; }
        response[n++]=uint8_t(b);
    }
    if (n!=sizeof(response)) { error_="UART timeout"; return false; }
    if (response[0]!=0x5A || response[1]!=0xA5 || response[2]!=request[2]) {
        error_="header/sequence mismatch"; return false;
    }
    if (crc8(response+2,33)!=response[35]) { error_="CRC mismatch"; return false; }
    for (int j=0;j<8;++j) {
        const uint8_t* p=response+3+4*j;
        uint32_t u=uint32_t(p[0]) | (uint32_t(p[1])<<8) |
                   (uint32_t(p[2])<<16) | (uint32_t(p[3])<<24);
        logits[j]=int32_t(int64_t(u) - ((u & 0x80000000u) ? 0x100000000LL : 0LL));
    }
    error_=nullptr;
    return true;
}
