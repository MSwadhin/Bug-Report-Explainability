# Reports — Bug Report Explainability Evaluation

This folder contains evaluation reports and result tables for the LLM-vs-Human annotation study.

## Files

| File | Description |
|------|-------------|
| `evaluation_report_scores_only.md` | Full evaluation report v3.2 — methodology, per-field results, interpretation, conclusions, and academic references |
| `all_tables.txt` | All evaluation tables in plain text (copyable) — BLEU, Semantic Similarity, BERTScore, combined, correlations |
| `evaluation_report.md` | Earlier version of the evaluation report |
| `evaluation_report.txt` | Plain-text version of the evaluation report |

---

## Academic References

Papers cited in the evaluation methodology and analysis.

### Core Evaluation Metrics

[1] Papineni, K., Roukos, S., Ward, T., & Zhu, W-J. (2002).
**BLEU: A method for automatic evaluation of machine translation.**
*Proceedings of ACL 2002*, pp. 311–318.

[2] Chen, B., & Cherry, C. (2014).
**A systematic comparison of smoothing techniques for sentence-level BLEU.**
*Proceedings of WMT 2014*, pp. 362–367.

[3] Reimers, N., & Gurevych, I. (2019).
**Sentence-BERT: Sentence embeddings using siamese BERT-networks.**
*Proceedings of EMNLP-IJCNLP 2019*, pp. 3982–3992.

[13] Zhang, T., Kishore, V., Wu, F., Weinberger, K. Q., & Artzi, Y. (2020).
**BERTScore: Evaluating text generation with BERT.**
*International Conference on Learning Representations (ICLR 2020).*

---

### BLEU in Software Engineering

[8] Iyer, S., Konstas, I., Cheung, A., & Zettlemoyer, L. (2016).
**Summarizing source code using a neural attention model.**
*Proceedings of ACL 2016*, pp. 2073–2083.

[9] Ahmad, W.U.Z., Chakraborty, S., Ray, B., & Chang, K.-W. (2020).
**A transformer-based approach for source code summarization.**
*Findings of ACL 2020*, pp. 4998–5007.

[10] Wang, Y., Wang, W., Joty, S., & Hoi, S.C.H. (2021).
**CodeT5: Identifier-aware unified pre-trained encoder-decoder models for code understanding and generation.**
*Proceedings of EMNLP 2021*, pp. 8696–8708.

---

### Semantic Similarity in Software Engineering

[4] Siddiq, M.L., & Santos, J.C.S. (2022).
**SecurityEval dataset: Mining vulnerability examples to evaluate machine learning-based code generation techniques.**
*Proceedings of MSR 2022*, pp. 29–33.

[5] Feng, Z., Guo, D., Tang, D., Duan, N., Feng, X., Gong, M., Shou, L., Qin, B., Liu, T., Jiang, D., & Zhou, M. (2020).
**CodeBERT: A pre-trained model for programming and natural languages.**
*Findings of EMNLP 2020*, pp. 1536–1547.

---

### Bug Report and SE Explainability

[6] Chaparro, O., Lu, J., Zampetti, F., Moreno, L., Di Penta, M., Marcus, A., Bavota, G., & Ng, V. (2017).
**Detecting missing information in bug descriptions.**
*Proceedings of ESEC/FSE 2017*, pp. 396–407.

[7] Kochhar, P.S., Tian, Y., Nagappan, N., & Lo, D. (2014).
**Automatic bug triage using text mining: An industrial case study.**
*Proceedings of ESEM 2014.*

---

### BLEU Limitations

[11] Haiduc, S., Aponte, J., Moreno, L., & Marcus, A. (2010).
**On the use of automated text summarization techniques for summarizing source code.**
*Proceedings of WCRE 2010*, pp. 35–44.

[12] Callison-Burch, C., Osborne, M., & Koehn, P. (2006).
**Re-evaluating the role of BLEU in machine translation research.**
*Proceedings of EACL 2006*, pp. 249–256.
