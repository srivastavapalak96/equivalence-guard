# Benchmark results

Cases: **6**  
True positives: **4**  
True negatives: **2**  
False positives: **0**  
False negatives: **0**  
Accuracy: **100%**

| Case | Expected | Observed | Classification |
|------|----------|----------|----------------|
| `01-trivial-rename` | behaviour-preserving / equivalent | exit=0; equivalent=10 | **true_negative** |
| `02-off-by-one` | behaviour-divergent / divergent_return | exit=2; divergent_return=5 | **true_positive** |
| `03-silent-log-drop` | behaviour-divergent / divergent_side_effect | exit=2; divergent_side_effect=5 | **true_positive** |
| `04-exception-swap` | behaviour-divergent / divergent_exception | exit=2; divergent_exception=3, equivalent=2 | **true_positive** |
| `05-noop-cleanup` | behaviour-preserving / equivalent | exit=0; equivalent=5 | **true_negative** |
| `06-state-mutation-bug` | behaviour-divergent / divergent_return | exit=2; divergent_return=5 | **true_positive** |
