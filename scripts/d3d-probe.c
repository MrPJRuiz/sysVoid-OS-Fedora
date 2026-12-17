// Try real device creation before enabling the native DLLs for a Wine prefix.
#define COBJMACROS
#include <windows.h>
#include <d3d11.h>
#include <d3d12.h>
#include <stdio.h>

int main(int argc, char **argv)
{
    HMODULE dll;
    HRESULT hr;
    if (argc != 2) return 2;
    if (!strcmp(argv[1], "11")) {
        ID3D11Device *device = NULL;
        D3D_FEATURE_LEVEL level = 0;
        dll = LoadLibraryW(L"d3d11.dll");
        if (!dll) return 3;
        __typeof__(&D3D11CreateDevice) create =
            (__typeof__(&D3D11CreateDevice))GetProcAddress(dll, "D3D11CreateDevice");
        if (!create) return 4;
        hr = create(NULL, D3D_DRIVER_TYPE_HARDWARE, NULL, 0, NULL, 0,
                    D3D11_SDK_VERSION, &device, &level, NULL);
        if (device) ID3D11Device_Release(device);
    } else if (!strcmp(argv[1], "12")) {
        ID3D12Device *device = NULL;
        static const GUID iid = {0x189819f1,0x1db6,0x4b57,{0xbe,0x54,0x18,0x21,0x33,0x9b,0x85,0xf7}};
        dll = LoadLibraryW(L"d3d12.dll");
        if (!dll) return 3;
        __typeof__(&D3D12CreateDevice) create =
            (__typeof__(&D3D12CreateDevice))GetProcAddress(dll, "D3D12CreateDevice");
        if (!create) return 4;
        hr = create(NULL, D3D_FEATURE_LEVEL_11_0, &iid, (void **)&device);
        if (device) ID3D12Device_Release(device);
    } else return 2;
    printf("D3D%s device (%u-bit) HRESULT %#lx\n", argv[1], (unsigned)sizeof(void*)*8, (unsigned long)hr);
    return FAILED(hr);
}
