# Bug Report Annotation Prompt

You are annotating a bug report. **Answer ONLY based on the bug report content provided. Do NOT use any external knowledge, source code lookups, or assumptions.**

## Bug Report
{bug_report_content}

## Questions to Answer

1. **What is the root cause?**
   - Answer ONLY if explicitly stated in the report. Otherwise, respond "Not specified in report."

2. **Why (factual evidence)?**
   - Provide only the evidence mentioned in the bug report.

3. **Conceptual reasoning?**
   - Explain only the conceptual aspect if described in the report.

4. **Source code available?**
   - Answer with Yes/No based on whether source code or code snippets are present in the report.

5. **Steps to reproduce available?**
   - Answer with Yes/No.

6. **What are the steps of reproduction?**
   - List ONLY the steps provided in the report. If not available, state "Not provided in report."

7. **Input/test case?**
   - List ONLY if provided in the report. Otherwise, state "Not provided in report."

8. **Is this bug concurrent?**
   - Answer Yes/No ONLY if explicitly stated. Otherwise, state "Not specified."

9. **Why is it concurrent?**
   - Provide explanation ONLY if stated in the report.

**IMPORTANT: Do not infer, assume, or use external knowledge. Only use information explicitly present in the bug report.**
