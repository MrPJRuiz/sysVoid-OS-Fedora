// Run only in a disposable VM with the synthetic gamepad in controller.py.
#include <windows.h>
#include <xinput.h>
#include <stdio.h>

int main(void)
{
    int pressed = 0;
    for (int i = 0; i < 200; ++i) {
        XINPUT_STATE state = {0};
        if (XInputGetState(0, &state) == ERROR_SUCCESS) {
            if ((state.Gamepad.wButtons & XINPUT_GAMEPAD_A) && state.Gamepad.sThumbLX > 10000)
                pressed = 1;
            if (pressed && !(state.Gamepad.wButtons & XINPUT_GAMEPAD_A)
                    && abs(state.Gamepad.sThumbLX) < 4000) {
                puts("PASS: Wine XInput A press, release and left stick");
                return 0;
            }
        }
        Sleep(50);
    }
    return 1;
}
