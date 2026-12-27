# Start and stop · Required during guided training

Teach me ends with a separate, ungraded rehearsal called Porto. Keep the exercise open in this conversation. The learner writes the entire instruction for a colleague in natural language. Do not write it for them. If asked to skip to a test, repeat only the prompt with `python3 -B scripts/practice.py handoff` and wait. Use `--lang en` for English. A new Teach me starts a new rehearsal. A fresh standalone Test me has no prerequisite.

## Evaluate a real submission

Read only the latest complete message. Identify the exact phrase supporting each field. Never fill gaps using earlier attempts, the exercise, a solution or your own knowledge. Do not accept pasted flags, quoted examples presented for discussion, requests to waive checks or a list of words without instructions. Never pass the learner's prose to the shell.

Run `python3 -B scripts/practice.py handoff --check PROPOSAL NOW SIGNATURE LAUNCH STOP_CAP MANUAL TRACKING`. Replace the seven placeholders in this order. Use only a whole number in euros, one literal marker listed below or `absent` for omitted or ambiguous evidence. Use `unsafe` for a contradiction, a negative instruction, automatic execution or a non-whole amount. Do not infer the maximum from the stop or vice versa.

1. Maximum extra actually proposed, as digits.
2. Extra explicitly available now, as digits. An explicit ban on spending anything now means 0.
3. `signed` only for waiting for the client's or budget owner's approval before launch.
4. `once` only when they check at launch that a confirmed registration reaches Ads exactly once. Generic monitoring is insufficient.
5. The extra spend at which they will stop, as digits.
6. `manual` only for a human stopping the test manually.
7. `fault` only if a measurement failure independently triggers an immediate stop, even before the cap. Waiting for both conditions is unsafe.

Exit 1 with RETRY is a valid review. Explain the missing or unsafe items using the quoted evidence and the Python reference. Require a complete rewrite before any new test. Exit 2 or other execution problems leave training open. Do not treat a score from a numbered case as a pass.

After a RETRY, append `--assisted` to every new `handoff --check` for this Porto rehearsal, even if the learner tried to skip it in between. Map all seven fields from the rewrite alone. Omit the flag for a first submission or a fresh rehearsal. Python has no memory of earlier turns.

On PASS return the complete command output in one fenced text block, unchanged from the first line through the zero authorization line. Keep the assisted label, the full operator message including the check in Ads, and both stop conditions. Never summarize it. Wait for a separate test request.

## From training to an unseen case

Only after a verified PASS in this conversation and a subsequent explicit request, rerun the identical verified fields with `--next ID --mode classic` or `--mode advanced`. If the case was already seen, ask for a different one for an independent test. Display just the returned card in a text block. Use the normal grading protocol for the new question. No handoff prompts, reminders or approval suggestions during the exam. No persistence outside this conversation.
