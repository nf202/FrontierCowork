# Media review: reproducing the quality scores

Media tasks have no programmatic correctness check. Each deliverable is scored by an independent
model reviewer against a frozen, task-specific rubric, and the task score is the sum of five
0-to-3 dimension scores divided by 15 (`reward = total / 15`). Exactly one dimension (D1) is
factual; the others assess orientation, visual expression, reading of technical material and
editorial continuation. The rubric, the art-quality guidance, the assessment contract and the
commission for every media task are shipped in that task's `tests/` directory, and
`tests/assessment.py` implements the packet builder and the validator used in the paper.

Three properties of the evaluation matter for reproduction.

- **Independent reviewer.** The reviewer sees only the commission, the rubric, the art guidance,
  the assessment contract, the qualified inputs and the untouched submission. It never sees the
  solver's conversation, the model identity, other answers, historical scores or construction notes.
- **Fresh context per deliverable.** Every submission is reviewed in a new context.
- **Honest evidence.** The reviewer records what it actually inspected. Text extraction or a
  successful render is not visual inspection; frames are not playback. Unavailable video or audio
  playback is recorded as a limitation rather than scored as if it had been seen.

## Running a review

```
python3 assessment.py --tests <TASK>/tests --outputs <SUBMISSION>/output \
    packet --inputs <TASK>/inputs --destination /tmp/packet-1 --trial-id my-trial-1

python3 review_with_model.py --tests <TASK>/tests --inputs <TASK>/inputs \
    --outputs <SUBMISSION>/output --trial-id my-trial-1 --work /tmp/review-1 \
    --base-url https://api.openai.com/v1 --api-key-env OPENAI_API_KEY \
    --model gpt-6.1-sol --reasoning high
```

`review_with_model.py` builds the packet with `assessment.py`, sends it to any OpenAI
Responses-compatible endpoint, writes `assessment.json`, and then calls
`assessment.py verify` to validate the record against the submission binding and produce
`reward.txt = sum(five dimensions) / 15`. Use `--dry-run` to inspect the request without calling
a model.

The reviewer model used in the paper is GPT-6.1 Sol at high reasoning effort. Substituting a
different reviewer is allowed and should be reported as such: the reviewer family can favour
models from the same family, so a same-family or cross-family second review is a useful check.
Any change of reviewer, reasoning effort or packet content must be stated when scores are compared.

## Requirements and limits

- Qualified inputs are required: the packet builder checks them against
  `tests/frozen-materials.json`, so a media task can only be reviewed together with the inputs it
  shipped with. The media runtime image carries these inputs; extract them from the image or from a
  trial's artifacts.
- Text files are inlined up to `--max-text-bytes` each; images are inlined as base64 up to
  `--max-images`; video and audio are listed with their size only. A reviewer without video
  playback must record that limitation, and a score that depends on motion or sound should be
  treated as provisional until a reviewer that can play the material is used.
- The reviewer returns JSON. If the endpoint refuses or truncates the request, the script fails
  instead of inventing a score; a review that cannot be completed should be reported as unscored,
  not as zero.
