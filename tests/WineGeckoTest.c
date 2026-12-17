// Exercise Wine's embedded HTML engine without contacting a web server.
#define COBJMACROS
#include <windows.h>
#include <initguid.h>
#include <mshtml.h>
#include <stdio.h>

#define CHECK(expr) do { HRESULT hr = (expr); if (FAILED(hr)) { \
    fprintf(stderr, "%s failed (%08lx)\n", #expr, (unsigned long)hr); return 1; \
} } while (0)

int main(void)
{
    IHTMLDocument2 *doc = NULL;
    IPersistStreamInit *init = NULL;
    IHTMLElement *body = NULL;
    BSTR text = NULL;
    CHECK(OleInitialize(NULL));
    CHECK(CoCreateInstance(&CLSID_HTMLDocument, NULL, CLSCTX_INPROC_SERVER,
                           &IID_IHTMLDocument2, (void **)&doc));
    CHECK(IHTMLDocument2_QueryInterface(doc, &IID_IPersistStreamInit, (void **)&init));
    CHECK(IPersistStreamInit_InitNew(init));
    SAFEARRAY *array = SafeArrayCreateVector(VT_VARIANT, 0, 1);
    VARIANT value;
    VariantInit(&value);
    V_VT(&value) = VT_BSTR;
    V_BSTR(&value) = SysAllocString(L"<html><body><b>sysVoid</b> &amp; Gecko</body></html>");
    LONG index = 0;
    CHECK(SafeArrayPutElement(array, &index, &value));
    CHECK(IHTMLDocument2_write(doc, array));
    CHECK(IHTMLDocument2_close(doc));
    SafeArrayDestroy(array);
    VariantClear(&value);
    for (int i = 0; i < 500 && !body; ++i) {
        MSG msg;
        while (PeekMessageW(&msg, NULL, 0, 0, PM_REMOVE)) {
            TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
        CHECK(IHTMLDocument2_get_body(doc, &body));
        if (!body) Sleep(10);
    }
    if (!body) { fprintf(stderr, "Missing HTML body\n"); return 1; }
    if (!GetModuleHandleW(L"xul.dll")) { fprintf(stderr, "Missing xul.dll\n"); return 1; }
    CHECK(IHTMLElement_get_innerText(body, &text));
    if (!text || wcscmp(text, L"sysVoid & Gecko")) {
        fprintf(stderr, "Unexpected HTML text\n");
        return 1;
    }
    printf("Wine Gecko OK (%u-bit)\n", (unsigned)(sizeof(void *) * 8));
    SysFreeString(text);
    IHTMLElement_Release(body);
    IPersistStreamInit_Release(init);
    IHTMLDocument2_Release(doc);
    OleUninitialize();
    return 0;
}
