# Bug-Report Annotation Guidelines

## General rules

Annotators use only information contained in the bug report. They do not use
external documentation, linked source code, project knowledge, or assumptions
about the likely defect. An answer may summarize or paraphrase the report, but
it must preserve the report's stated meaning.

- Use `Not specified in report` when a question is relevant but the report does
  not provide enough information to answer it.
- Use `N/A` only for a dependent explanation that does not apply. In
  particular, Steps-to-Reproduce is `N/A` when Steps-to-Reproduce Availability
  is `No`, and Concurrency Rationale is `N/A` when Is Bug Concurrent is `No`.
- For the four binary fields, record only `Yes` or `No`.

## Question definitions

### 1. Root Cause

**Question:** What is the root cause?

Record the underlying defect mechanism stated in the report. A symptom, error
message, failing output, or affected component is not by itself a root cause.
Do not infer a mechanism from the symptoms. Use `Not specified in report` when
the report describes the failure but does not state its cause.

### 2. Factual Evidence

**Question:** Why? Provide factual evidence from the report.

Record the concrete report content supporting the annotation. Evidence may
include observed behavior, error messages, logs, outputs, stack traces,
commands, test results, code excerpts, or an explicit developer diagnosis.
Do not add evidence that is not present in the report.

### 3. Conceptual Reasoning

**Question:** What is the conceptual reasoning?

Record the report's stated technical explanation connecting the evidence or
defect mechanism to the observed behavior. This field captures the causal or
conceptual link, not another list of observations. Use `Not specified in
report` when the report gives evidence or a cause without explaining the link.

### 4. Source Code Availability

**Question:** Is source code available?

Answer `Yes` when the report itself contains source code, a code fragment, or a
patch excerpt containing code. Answer `No` for filenames, function names,
stack traces, logs, shell commands, configuration values, package versions, or
external links without an included code excerpt.

### 5. Steps-to-Reproduce Availability

**Question:** Are steps to reproduce available?

Answer `Yes` when the report provides an actionable procedure or sequence of
actions that can be followed to reproduce the failure. A compact command
sequence may count as a procedure. Answer `No` when the report provides only a
symptom, environment description, isolated diagnostic output, or incomplete
actions that do not specify how to trigger the problem.

### 6. Steps-to-Reproduce

**Question:** What are the steps of reproduction?

When Steps-to-Reproduce Availability is `Yes`, record the procedure in source
order while preserving commands, settings, inputs, and expected observation
needed to reproduce the problem. Do not add missing steps. Use `N/A` when
Steps-to-Reproduce Availability is `No`.

### 7. Input/Test-case Availability

**Question:** Is an input or test case available?

Answer `Yes` when the report contains a concrete input, test case, command,
script, dataset, configuration, invocation, or example used to trigger or
demonstrate the failure. Answer `No` when it contains only general technical
context, diagnostic information, or an action without a concrete input or test
condition. A command may support both this field and Steps-to-Reproduce when it
serves both roles.

### 8. Is Bug Concurrent

**Question:** Is this bug concurrent?

Answer `Yes` when the report explicitly describes concurrency-related behavior,
including a race condition, deadlock, synchronization or locking failure,
simultaneous execution, thread or process interaction, signal interaction,
shared-state access, or an outcome dependent on execution ordering. Answer
`No` when the report does not establish concurrent interaction. A delay,
timeout, hang, or timing measurement alone does not establish concurrency.

### 9. Concurrency Rationale

**Question:** Why is it concurrent?

When Is Bug Concurrent is `Yes`, record the report's explanation of the
concurrent interaction, such as the actors involved, shared resource, missing
synchronization, or ordering dependence. Use `Not specified in report` if the
report labels the bug as concurrent but does not explain why. Use `N/A` when Is
Bug Concurrent is `No`.

## Field dependencies

| Availability/decision field | Dependent text field |
|---|---|
| Steps-to-Reproduce Availability = `Yes` | Record Steps-to-Reproduce |
| Steps-to-Reproduce Availability = `No` | Steps-to-Reproduce = `N/A` |
| Is Bug Concurrent = `Yes` | Record Concurrency Rationale, or `Not specified in report` |
| Is Bug Concurrent = `No` | Concurrency Rationale = `N/A` |

