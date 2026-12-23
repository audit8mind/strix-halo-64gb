// Synthetic regression check for gecko.cpp 31036da. See README.md.
#include "gecko/generation.hpp"
#include "gecko/tokenizer.hpp"

#include <algorithm>
#include <iostream>
#include <stdexcept>
#include <string>

static void check(bool ok, const char* message) {
    if (!ok) throw std::runtime_error(message);
}

int main(int argc, char** argv) try {
    check(argc == 2, "Usage: replay MODEL.gguf");
    gecko::GenerationEngine engine;
    gecko::LoadOptions options;
    options.device = "cpu";
    options.threads = 8;
    options.context_length = 4096;
    auto loaded = engine.load_model(argv[1], options);
    check(loaded.ok(), "Could not load model");

    std::string a, b;
    for (int i = 0; i < 497; ++i) a += " a";
    for (int i = 0; i < 418; ++i) b += (i < 318 ? " a" : " b");
    const auto* tokenizer = engine.tokenizer();
    check(tokenizer != nullptr, "No tokenizer");
    const auto x = tokenizer->encode(a, tokenizer->add_bos_default(), true);
    const auto y = tokenizer->encode(b, tokenizer->add_bos_default(), true);
    check(x.size() == 497 && y.size() == 418 &&
          std::mismatch(x.begin(), x.end(), y.begin(), y.end()).first - x.begin() == 318,
          "Unexpected fixture tokenization, check the GGUF and tokenizer revision");

    auto open_session = [&]() -> std::string {
        auto session = engine.create_session();
        check(session.ok(), "Could not create session");
        return session.value();
    };
    auto run = [&](const std::string& id, const std::string& prompt,
                   const char* label, unsigned fresh) -> std::string {
        gecko::SamplingParams params;
        params.temperature = 0;
        params.seed = 1234;
        params.max_tokens = 64;
        auto result = engine.generate(id, prompt, params, nullptr);
        check(result.ok(), "Generation failed");
        const auto& output = result.value();
        const auto& stats = output.stats;
        std::cout << label << " fresh=" << stats.prompt_tokens
                  << " generated=" << stats.generated_tokens
                  << " ttft_ms=" << stats.ttft_ms
                  << " kv_bytes=" << engine.metrics().kv_cache_bytes << '\n';
        check(stats.prompt_tokens == fresh, "Unexpected fresh token count");
        check(!output.text.empty(), "Empty output, cannot compare text");
        return output.text;
    };

    const auto first = open_session();
    const auto original = run(first, a, "A", 497);
    check(run(first, a, "A replay", 1) == original, "Replay output differs");
    const auto changed = run(first, b, "B after A", 100);
    const auto second = open_session();
    check(run(second, b, "B isolated", 418) == changed, "Suffix output differs");
    check(engine.destroy_session(first).ok(), "Could not release first session");
    check(engine.destroy_session(second).ok(), "Could not release second session");
    std::cout << "After release kv_bytes=" << engine.metrics().kv_cache_bytes << '\n';
    return 0;
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
