# Bug Report Annotation Dataset and Reproduction Scripts

This package contains the final 274-report dataset, primary LLM annotations,
run-defining configuration, annotation guidelines, and scripts for reproducing
the metric and explainability calculations.

## Reproduction Details

- `REPRODUCIBILITY.md`: exact LLM tags, manifest IDs, quantization, context
  windows, report inputs, CodeBERT hyperparameters, and token-removal rules.
- `data/experiment_configuration.json`: machine-readable experiment settings.
- `data/annotation_guidelines.md`: definitions and decision rules for all nine
  annotation questions.
- `data/annotation_prompt.md`: prompt used for primary LLM annotation.

## Data

- `data/human_annotations.csv` and `data/human_annotations.json`: final human annotations for 274 unique bug reports.
- `data/primary_llm_annotations.csv` and `data/primary_llm_annotations.json`: primary GPT-OSS and Nemotron annotations for the same reports.
- `data/study_dataset.csv` and `data/study_dataset.json`: sanitized combined dataset with bug-report text, human annotations, and primary LLM annotations.
- `data/rq3_alignment_instances.csv`: binary LLM-human alignment instances used for CodeBERT training.
- `data/rq3_config.json` and `data/rq3_label_summary.csv`: RQ3 instance and label counts.
- `data/codebert_model_metrics.json`: held-out results and grouped split summary for the final CodeBERT run.
- `data/important_words_lime_by_question.csv` and `data/important_words_shap_by_question.csv`: question-level explanation word rankings.
- `data/phase2_ablation_results_detailed.csv`: 17,536 detailed, source-model-matched perturbation outcomes.
- `data/phase2_ablation_summary.csv`: perturbation summary by method, removal level, model, and original alignment.
- `data/annotation_prompt.md`: annotation prompt used for primary LLM annotation.

## Scripts

- `scripts/compute_f1_bleu_bertscore.py`: computes binary precision/recall/F1, BLEU-1 through BLEU-4, and optional BERTScore precision/recall/F1.
- `scripts/train_codebert_train_test.py`: trains and tests CodeBERT on the RQ3 alignment instances.
- `scripts/run_lime_shap_explanations.py`: runs LIME and SHAP explanations for the trained model.
- `scripts/run_perturbation_ablation.py`: builds explanation-guided perturbations and runs the LLM ablation pipeline.
- `scripts/build_public_dataset.py`: recreates the three sanitized public dataset views from a final canonical table.

## Reproduction Commands

Install dependencies:

```bash
pip install -r requirements.txt
```

Compute F1 and BLEU:

```bash
python scripts/compute_f1_bleu_bertscore.py \
  --dataset data/study_dataset.csv \
  --out-dir outputs/metrics
```

Compute F1, BLEU, and BERTScore:

```bash
python scripts/compute_f1_bleu_bertscore.py \
  --dataset data/study_dataset.csv \
  --out-dir outputs/metrics \
  --run-bertscore \
  --bert-model roberta-large
```

Train/test CodeBERT:

```bash
python scripts/train_codebert_train_test.py \
  --data data/rq3_alignment_instances.csv \
  --out outputs/codebert_model \
  --results outputs/codebert_results \
  --model-name mrm8488/codebert-base-finetuned-detect-insecure-code \
  --model-revision 78b753c76bd0334482d9db595af64421c20da6df \
  --test-size 0.25 \
  --validation-size 0 \
  --epochs 3 \
  --batch-size 4 \
  --max-length 256 \
  --learning-rate 2e-5 \
  --weight-decay 0.01 \
  --fixed-threshold 0.5 \
  --seed 42
```

Run LIME and SHAP:

```bash
python scripts/run_lime_shap_explanations.py \
  --predictions outputs/codebert_results/model_predictions.csv \
  --model-dir outputs/codebert_model \
  --out outputs/explanations \
  --methods LIME,SHAP \
  --lime-samples 1000 \
  --lime-features 0 \
  --shap-max-evals 120 \
  --split all
```

Run perturbation/ablation:

```bash
python scripts/run_perturbation_ablation.py \
  --rq3-dir . \
  --results-dir outputs/explanations \
  --tables-dir outputs/ablation_tables \
  --figures-dir outputs/ablation_figures \
  --methods LIME,SHAP \
  --top-pcts 1,5,10,20 \
  --primary-pct 5 \
  --endpoint http://localhost:11434 \
  --resume
```

Before LLM reproduction, make the exact cloud tags available through Ollama:

```bash
ollama pull gpt-oss:120b-cloud
ollama pull nemotron-3-super:cloud
ollama show gpt-oss:120b-cloud
ollama show nemotron-3-super:cloud
```
