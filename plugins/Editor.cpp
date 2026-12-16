#include "DistrhoUI.hpp"
#include <algorithm>
#include <cstdio>

START_NAMESPACE_DISTRHO

class CircuitEditor final : public UI {
    float value[3] = {1.f, 1.f, 1.f};
    int active = -1;

    void parameterChanged(uint32_t i, float v) override {
        if (i < 3) { value[i] = v; repaint(); }
    }
    void label(float x, float y, const char* s, float size) {
        fillColor(219, 235, 244);
        fontSize(size);
        textAlign(ALIGN_LEFT | ALIGN_TOP);
        textBox(x, y, 408, s);
    }
    void onNanoDisplay() override {
        beginPath(); rect(0, 0, 440, 256); fillColor(12, 23, 33); fill();
        label(20, 14, "Circuit2DSP", 24);
        label(312, 22, getSampleRate() == 48000 ? "48 kHz" : "BYPASS", 15);
        label(20, 48, DISTRHO_PLUGIN_NAME, 13);
        const char* names[] = {"Wet", "Input gain", "Output gain"};
        for (int i = 0; i < 3; ++i) {
            float y = 80 + i * 57;
            char number[24];
            std::snprintf(number, sizeof(number), "%.0f%%", 100 * value[i]);
            label(20, y, names[i], 16);
            label(366, y, number, 16);
            const float x = 24 + value[i] * (i == 0 ? 392 : 196);
            beginPath(); roundedRect(24, y+26, 392, 6, 3); fillColor(50, 73, 91); fill();
            beginPath(); roundedRect(24, y+26, x-24, 6, 3); fillColor(77, 224, 195); fill();
            beginPath(); circle(x, y+29, 8); fillColor(230, 248, 248); fill();
        }
    }
    bool drag(double x) {
        if (active < 0) return false;
        value[active] = float(std::min(1., std::max(0., (x-24)/392)) * (active == 0 ? 1 : 2));
        setParameterValue(active, value[active]);
        repaint();
        return true;
    }
    bool onMouse(const MouseEvent& ev) override {
        if (ev.button != 1) return false;
        if (!ev.press && active >= 0) {
            editParameter(active, false);
            active = -1;
            return true;
        }
        if (!ev.press || ev.pos.getY() < 80 || ev.pos.getY() >= 251) return false;
        active = int(ev.pos.getY()-80) / 57;
        editParameter(active, true);
        return drag(ev.pos.getX());
    }
    bool onMotion(const MotionEvent& ev) override { return drag(ev.pos.getX()); }
public:
    CircuitEditor() : UI(440, 256) { loadSharedResources(); }
};
UI* createUI() { return new CircuitEditor(); }
END_NAMESPACE_DISTRHO
