/* The only included C source is emitted by the strict Schmitt recognizer. */
#include "schmitt-generated.c"
#include <stdlib.h>

typedef struct {
    SchmittNote notes[49];
    SchmittKeys keys;
    int owner_channel, owner_note, pending_channel, pending_note;
} SchmittMidi;

SchmittMidi *schmitt_midi_create(void) { return calloc(1, sizeof(SchmittMidi)); }
void schmitt_midi_destroy(SchmittMidi *s) { free(s); }

static void clear(SchmittMidi *s) {
    s->owner_channel = s->owner_note = s->pending_channel = s->pending_note = -1;
}

int schmitt_midi_activate(SchmittMidi *s, double rate) {
    if (!s || !schmitt_keys_init(&s->keys, rate)) return 0;
    clear(s);
    if (s->notes[0].rate != rate)
        for (int i = 0; i < 49; ++i) schmitt_keys_prepare(&s->notes[i], i + 48, rate);
    return 1;
}

static int take_note(SchmittMidi *s, int channel, int note) {
    if (!schmitt_keys_on(&s->keys, &s->notes[note - 48])) return 0;
    s->owner_channel = channel;
    s->owner_note = note;
    s->pending_note = s->pending_channel = -1;
    return 1;
}

void schmitt_midi_event(SchmittMidi *s, unsigned status, unsigned key, unsigned value) {
    const int channel = status & 15, kind = status & 240, note = (int)key;
    if (kind == 0xB0 && (key == 120 || key == 123)) {
        if (channel == s->pending_channel) s->pending_note = s->pending_channel = -1;
        if (channel == s->owner_channel) {
            if (key == 120) {
                schmitt_keys_reset(&s->keys);
                s->owner_channel = s->owner_note = -1;
            } else schmitt_keys_off(&s->keys);
        }
        return;
    }
    if (note < 48 || note > 96 || value > 127) return;
    if (kind == 0x90 && value) {
        if (!take_note(s, channel, note)) {
            s->pending_channel = channel;
            s->pending_note = note;
        }
    } else if (kind == 0x80 || kind == 0x90) {
        if (s->pending_channel == channel && s->pending_note == note)
            s->pending_note = s->pending_channel = -1;
        if (s->owner_channel == channel && s->owner_note == note)
            schmitt_keys_off(&s->keys);
    }
}

float schmitt_midi_next(SchmittMidi *s) {
    if (s->pending_note >= 0 && !s->keys.previous)
        take_note(s, s->pending_channel, s->pending_note);
    const float out = (float)schmitt_keys_next(&s->keys);
    if (!s->keys.note) s->owner_note = s->owner_channel = -1;
    return out;
}
