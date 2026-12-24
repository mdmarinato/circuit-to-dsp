// Preflight the legacy DPF state of the two headless factory profiles.
// Included inside the pinned CLAP stateLoad member; the SDK parser and
// notifications still run, but only with one complete verified state block.
#if DISTRHO_PLUGIN_WANT_STATE || DISTRHO_PLUGIN_WANT_PROGRAMS || DISTRHO_PLUGIN_HAS_UI
# error This state grammar applies only to the audited headless profiles.
#endif
    struct CompleteState {
        char bytes[256]{};
        size_t size = 0;
    } complete;
    for (;;) {
        char chunk[32];
        const int64_t got = stream->read(stream, chunk, sizeof(chunk));
        if (got < 0 || got > static_cast<int64_t>(sizeof(chunk))
                    || static_cast<size_t>(got) > sizeof(complete.bytes) - complete.size)
            return false;
        if (got == 0)
            break;
        std::memcpy(complete.bytes + complete.size, chunk, static_cast<size_t>(got));
        complete.size += static_cast<size_t>(got);
    }

    const uint32_t count = fPlugin.getParameterCount();
    if (count == 0)
        return complete.size == 1 && complete.bytes[0] == '\0';
    if (count != 3)
        return false;

    size_t offset = 0;
    const auto next = [&]() -> const char* {
        const char* const value = complete.bytes + offset;
        while (offset < complete.size && complete.bytes[offset] != '\0')
            ++offset;
        if (offset == complete.size)
            return nullptr;
        ++offset;
        return value;
    };
    const auto matches = [](const char* actual, const char* expected) {
        return actual != nullptr && std::strcmp(actual, expected) == 0;
    };
    if (!matches(next(), "__dpf_parameters_begin__"))
        return false;
    {
        const ScopedSafeLocale locale;
        for (uint32_t i = 0; i < count; ++i) {
            const char* const key = next();
            if (key == nullptr || fPlugin.getParameterSymbol(i) != key
                               || fPlugin.isParameterOutputOrTrigger(i))
                return false;
            const char* const value = next();
            if (value == nullptr || *value == '\0'
                || std::strspn(value, "0123456789eE.+-") != std::strlen(value))
                return false;
            char* end = nullptr;
            const double parsed = std::strtod(value, &end);
            if (end == value || *end != '\0' || !(parsed >= 0.0 && parsed <= (i == 0 ? 1.0 : 2.0)))
                return false;
        }
    }
    if (!matches(next(), "__dpf_parameters_end__") || complete.size - offset != 2
        || static_cast<unsigned char>(complete.bytes[offset]) != 0xfe
        || complete.bytes[offset + 1] != '\0')
        return false;

    const clap_istream_t checked = {
        &complete,
        [](const clap_istream_t* input, void* output, uint64_t size) -> int64_t {
            auto& state = *static_cast<CompleteState*>(input->ctx);
            if (size < state.size)
                return -1;
            const size_t bytes = state.size;
            std::memcpy(output, state.bytes, bytes);
            state.size = 0;
            return static_cast<int64_t>(bytes);
        }
    };
    stream = &checked;
