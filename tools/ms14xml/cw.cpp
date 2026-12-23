// cw.cpp - compress / uncompress Multisim .ms14 (MSMCompressedElectronicsWorkbenchXML)
// uses CCompressUtil exported by Database.dll
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <new>

class CCompressUtil {
public:
    CCompressUtil();
    virtual ~CCompressUtil();
    bool compress(const char* in, unsigned long inLen, char** out, unsigned long* outLen);
    bool uncompress(const char* in, unsigned long inLen, char** out, unsigned long* outLen);
};

static unsigned char* readfile(const char* fn, unsigned long* len) {
    FILE* f = fopen(fn, "rb");
    if (!f) { printf("cannot open %s\n", fn); return NULL; }
    fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
    unsigned char* b = (unsigned char*)malloc(n ? n : 1);
    fread(b, 1, n, f); fclose(f); *len = (unsigned long)n; return b;
}

static int writefile(const char* fn, const void* b, unsigned long n) {
    FILE* f = fopen(fn, "wb");
    if (!f) { printf("cannot write %s\n", fn); return 0; }
    fwrite(b, 1, n, f); fclose(f); return 1;
}

static const char MAGIC[] = "MSMCompressedElectronicsWorkbenchXML";
#define BLOCKMAX 900000

int main(int argc, char** argv) {
    SetDllDirectoryA("C:\\Program Files (x86)\\National Instruments\\Circuit Design Suite 14.3");
    if (argc < 4) { printf("usage: cw d <in.ms14> <out.xml> | cw c <in.xml> <out.ms14>\n"); return 2; }
    void* mem = VirtualAlloc(NULL, 8192, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    CCompressUtil* cu = new (mem) CCompressUtil();

    if (argv[1][0] == 'd') {
        unsigned long flen = 0; unsigned char* fb = readfile(argv[2], &flen);
        if (!fb) return 1;
        if (flen < 44 || memcmp(fb, MAGIC, 36) != 0) { printf("bad magic\n"); return 1; }
        unsigned long total = *(unsigned long*)(fb + 36);
        unsigned long pos = 44;
        unsigned long outlen = 0; unsigned char* outbuf = NULL;
        while (pos + 8 <= flen) {
            unsigned long usz = *(unsigned long*)(fb + pos);
            unsigned long csz = *(unsigned long*)(fb + pos + 4);
            pos += 8;
            if (pos + csz > flen) break;
            // build AA-headed input
            unsigned long inlen = 5 + csz;
            char* inb = (char*)malloc(inlen);
            inb[0] = (char)0xAA;
            *(unsigned long*)(inb + 1) = usz;
            memcpy(inb + 5, fb + pos, csz);
            char* ob = NULL; unsigned long olen = 0;
            bool ok = cu->uncompress(inb, inlen, &ob, &olen);
            printf("block usz=%lu csz=%lu -> ok=%d olen=%lu\n", usz, csz, ok ? 1 : 0, olen);
            if (ob && olen) printf("   head: %.60s\n", ob);
            free(inb);
            if (!ob || olen == 0) return 1;
            outbuf = (unsigned char*)realloc(outbuf, outlen + olen);
            memcpy(outbuf + outlen, ob, olen);
            outlen += olen;
            pos += csz;
            if (outlen >= total) break;
        }
        printf("total=%lu outlen=%lu\n", total, outlen);
        writefile(argv[3], outbuf, outlen);
    } else if (argv[1][0] == 'c') {
        unsigned long xlen = 0; unsigned char* x = readfile(argv[2], &xlen);
        if (!x) return 1;
        unsigned long total = xlen;
        unsigned long pos = 0;
        unsigned char* outbuf = NULL; unsigned long outlen = 0;
        while (pos < xlen) {
            unsigned long n = xlen - pos; if (n > BLOCKMAX) n = BLOCKMAX;
            char* ob = NULL; unsigned long olen = 0;
            bool ok = cu->compress((const char*)x + pos, n, &ob, &olen);
            printf("block %lu -> ok=%d olen=%lu\n", n, ok ? 1 : 0, olen);
            if (!ok) return 1;
            // strip AA + size if present
            unsigned long skip = 0;
            if (olen > 5 && (unsigned char)ob[0] == 0xAA) skip = 5;
            unsigned long csz = olen - skip;
            outbuf = (unsigned char*)realloc(outbuf, outlen + 8 + csz);
            *(unsigned long*)(outbuf + outlen) = n;
            *(unsigned long*)(outbuf + outlen + 4) = csz;
            memcpy(outbuf + outlen + 8, ob + skip, csz);
            outlen += 8 + csz;
            pos += n;
        }
        unsigned char* filebuf = (unsigned char*)malloc(44 + outlen);
        memcpy(filebuf, MAGIC, 36);
        *(unsigned long*)(filebuf + 36) = total;
        *(unsigned long*)(filebuf + 40) = 0;
        memcpy(filebuf + 44, outbuf, outlen);
        writefile(argv[3], filebuf, 44 + outlen);
        printf("wrote %s total=%lu\n", argv[3], total);
    }
    return 0;
}
