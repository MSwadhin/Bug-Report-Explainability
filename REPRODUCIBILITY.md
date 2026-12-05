# Reproduction Protocol

This document records the run-defining settings used for the study. The same
values are available in machine-readable form in
`data/experiment_configuration.json`.

## LLM inference

| Study model | Exact Ollama tag | Ollama manifest ID | Parameters | Context window | Quantization | Temperature |
|---|---|---:|---:|---:|---|---:|
| GPT-OSS | `gpt-oss:120b-cloud` | `569662207105` | 116,829,156,672 | 131,072 tokens | MXFP4 | 0.1 |
| Nemotron-3-Super | `nemotron-3-super:cloud` | `be3943c5a818` | 120,000,000,000 | 262,144 tokens | NVFP4 | 0.1 |

The manifest values can be checked with:

```bash
ollama show gpt-oss:120b-cloud
ollama show nemotron-3-super:cloud
```

Both annotation stages used Ollama's `/api/generate` endpoint with
`stream=false`. The request set `temperature=0.1` and did not override
`num_ctx`; therefore, each cloud tag used the context window in its Ollama
manifest. The study did not use a locally requantized variant. The official
tag pages are:

- <https://ollama.com/library/gpt-oss:120b-cloud>
- <https://ollama.com/library/nemotron-3-super:cloud>

### Primary annotation input

The primary annotation prompt received these Bugzilla fields, in this order:

1. `summary`, prefixed by `Summary:`;
2. `description`, prefixed by `Description:`; and
3. all available `comments`, in source order, prefixed by `Comments:`.

The fields were separated by two newline characters. The resulting report text
was truncated to the first 8,000 characters before insertion into
`data/annotation_prompt.md`. Status, resolution, severity, priority, component,
human annotations, and the other LLM's output were not included in the prompt.

### Perturbation annotation input

Each perturbation request contained the locally modified report text and one of
the four binary questions: `Source Code Availability`,
`Steps-to-Reproduce Availability`, `Input/Test-case Availability`, or
`Is Bug Concurrent`. The prompt required exactly `Yes` or `No`. The same
temperature and model tags were used as in primary annotation.

## CodeBERT divergence model

The final run initialized the classifier from the Hugging Face checkpoint
`mrm8488/codebert-base-finetuned-detect-insecure-code`, revision
`78b753c76bd0334482d9db595af64421c20da6df`. The input for each instance was:

```text
Annotation field: {field_label}. Research question: {rq}. Bug report: {report_text}
```

`report_text` used the same `summary`, `description`, and ordered `comments`
fields described above, truncated to 10,000 characters. The classifier input
did not contain the LLM answer, human answer, or LLM identity. The target was
binary LLM-human alignment: `0` for agreement and `1` for disagreement.

### Training settings

| Setting | Value |
|---|---|
| Instances | 2,192 (274 reports x 4 questions x 2 LLMs) |
| Split | 75% train / 25% test; no validation split |
| Grouping | Disjoint by `bug_id` |
| Stratification | Annotation question x alignment class |
| Train/test size | 1,640 / 552 instances |
| Train/test reports | 205 / 69 unique reports |
| Maximum sequence length | 256 CodeBERT subword tokens |
| Epochs | 3 |
| Batch size | 4 |
| Optimizer | AdamW |
| Learning rate | `2e-5` |
| Weight decay | `0.01` |
| Loss | Class-weighted cross-entropy |
| Scheduler | Linear decay with 10% warmup |
| Gradient clipping | Maximum norm `1.0` |
| Decision threshold | `0.5` |
| Random seed | `42` |
| Encoder | Fine-tuned; not frozen |
| Numeric precision | Float32 |

The class weight for class `c` was computed from the training split as
`N / (2 * N_c)`. The split code checks that no `bug_id` occurs in both train
and test sets.

## LIME and SHAP

Both methods explained all 2,192 report-question-LLM instances. LIME used a
bag-of-words representation, seed 42, and 1,000 perturbed samples per instance.
It requested all locally available features. SHAP used a transformer text
masker with `PartitionExplainer` and at most 120 evaluations per instance.

After attribution, a token was lowercased and stripped of non-alphanumeric
characters at its boundaries, except underscores. The pipeline removed
single-character tokens, numeric-only tokens, configured stopwords, annotation
scaffolding terms, and attributed tokens that did not occur in the original
bug report. LIME and SHAP rankings remained separate.

## Token-removal procedure

Token removal was local to a source-LLM/report/question instance and an
explanation method. No global word list was applied to every report.

1. Extract unique report tokens with `[A-Za-z0-9_]+`, lowercase them, and retain
   tokens longer than one character that are not numeric-only.
2. Rank the retained attribution records by absolute attribution value in
   descending order, separately for LIME and SHAP.
3. For removal percentage `p` in `{1, 5, 10, 20}`, calculate
   `k = max(1, round(N * p / 100))`, where `N` is the number of eligible unique
   report tokens.
4. Select the first `k` available words from the local ranking. If fewer than
   `k` ranked words remain after filtering, use all available words and mark the
   case as capped.
5. Remove every whole-word occurrence of each selected word from that report,
   case-insensitively. Process longer words first, replace matches with a space,
   collapse repeated horizontal whitespace, and reduce three or more newlines
   to two.
6. Submit the modified report with the corresponding binary question to the
   target LLM.

The output records preserve the selected words, their local ranks and scores,
the requested and realized `k`, the original and perturbed report text, and the
original and perturbed answers.

## Annotation protocol

The complete human annotation rules and field definitions are in
`data/annotation_guidelines.md`. The LLM prompt is in
`data/annotation_prompt.md`.

