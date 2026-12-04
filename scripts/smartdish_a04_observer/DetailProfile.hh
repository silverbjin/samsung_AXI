#pragma once

#include <array>
#include <chrono>
#include <cstdint>
#include <ctime>
#include <fstream>
#include <optional>
#include <string>

namespace smartdish {
// Diagnostic sampling only. Timers are inclusive when stages are nested.
class DetailProfile {
public:
  enum class Stage {
    Detail, ModelTraversal, WorldPose, ContactTraversal, PairAdd,
    PairFinish, IdentityStream, TickStream, Flush, ClockOverhead, Count
  };

private:
  struct Counter {
    uint64_t calls = 0, samples = 0, wallNs = 0, cpuNs = 0, cpuErrors = 0;
  };
  struct Stamp {
    std::chrono::steady_clock::time_point wall;
    timespec cpu{};
    bool cpuValid;
    Stamp() : wall(std::chrono::steady_clock::now()),
      cpuValid(clock_gettime(CLOCK_THREAD_CPUTIME_ID, &cpu) == 0) {}
    int64_t CpuNs() const { return int64_t{cpu.tv_sec} * 1000000000 + cpu.tv_nsec; }
  };

public:
  class Interval {
  public:
    Interval(Counter *counter, bool sample) : counter(counter) {
      if (!counter) return;
      ++counter->calls;
      if (sample) start.emplace();
    }
    Interval(const Interval &) = delete;
    Interval &operator=(const Interval &) = delete;
    ~Interval() {
      if (!start) return;
      const Stamp end;
      ++counter->samples;
      counter->wallNs += std::chrono::duration_cast<std::chrono::nanoseconds>(
          end.wall - start->wall).count();
      if (end.cpuValid && start->cpuValid && end.CpuNs() >= start->CpuNs())
        counter->cpuNs += end.CpuNs() - start->CpuNs();
      else
        ++counter->cpuErrors;
    }
  private:
    Counter *counter;
    std::optional<Stamp> start;
  };

  void Open(const std::string &path) {
    out.open(path);
    if (!out) return;
    out << "iteration\tactive_steps\tstage\tcalls\tsamples\twall_ns\tthread_cpu_ns\tcpu_errors\n";
    for (unsigned i = 0; i < 256; ++i) {
      const Interval overhead(&counts[Index(Stage::ClockOverhead)], true);
    }
  }
  void Step(uint64_t iteration) {
    if (!out.is_open()) return;
    if (steps && steps % 4096 == 0) Write();
    ++steps;
    lastIteration = iteration;
  }
  [[nodiscard]] Interval Measure(Stage stage, bool sparse = true) {
    return Interval(out.is_open() ? &counts[Index(stage)] : nullptr,
                    !sparse || steps % 127 == 1);
  }
  ~DetailProfile() {
    if (out.is_open() && steps) Write();
  }

private:
  static constexpr size_t Index(Stage stage) { return static_cast<size_t>(stage); }
  void Write() {
    static constexpr const char *names[] = {
      "post_update_detail", "model_traversal", "world_pose", "contact_traversal",
      "pair_add", "pair_finish", "identity_tsv_stream", "tick_tsv_stream", "flush",
      "timer_overhead"
    };
    static_assert(sizeof(names) / sizeof(*names) == static_cast<size_t>(Stage::Count));
    for (size_t i = 0; i < counts.size(); ++i) {
      const auto &c = counts[i];
      out << lastIteration << '\t' << steps << '\t' << names[i] << '\t' << c.calls
          << '\t' << c.samples << '\t' << c.wallNs << '\t' << c.cpuNs << '\t' << c.cpuErrors << '\n';
    }
    out.flush();
  }

  std::ofstream out;
  std::array<Counter, static_cast<size_t>(Stage::Count)> counts{};
  uint64_t steps = 0, lastIteration = 0;
};
}
