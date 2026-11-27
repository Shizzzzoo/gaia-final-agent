# Course result verification

## Recorded submission

The [submission receipt](submission-receipt.json) contains the scoring response that the owner pasted into the original project session on November 26, 2026. It has been preserved as JSON, without adding scores, answer content, or credentials.

| Receipt field | Value |
| --- | --- |
| `username` | `shizzzzoo` |
| `score` | `40.0` |
| `correct_count` | `8` |
| `total_attempted` | `13` |
| Full course question count, stated by the API message | `20` |
| `timestamp` | `2026-11-26T16:46:28.003223+00:00` |

The message reports successful calculation and a leaderboard high-score update. The official course assignment describes a 20-question selection from GAIA Level 1 validation and a 30% target. Eight correct answers out of twenty is 40%, ten percentage points above that target.

Sources: [official assignment](https://huggingface.co/learn/agents-course/en/unit4/hands-on), [student leaderboard](https://huggingface.co/spaces/agents-course/Students_leaderboard), and the saved receipt above.

## Public code reference

- Space: <https://huggingface.co/spaces/shizzzzoo/gaia-final-agent>
- Source: <https://huggingface.co/spaces/shizzzzoo/gaia-final-agent/tree/main>
- Observed Space revision on November 27, 2026: `55ebc68eb6605b0ea5ee7fdc5f962b60de5b74f9`.
- [Immutable source reference](https://huggingface.co/spaces/shizzzzoo/gaia-final-agent/tree/55ebc68eb6605b0ea5ee7fdc5f962b60de5b74f9).
- The Hugging Face API reported `private: false`, `visibility: public`, and `sdk: gradio`.
- Runtime stage was `PAUSED`; the API reported `Quota exceeded for flavor cpu-basic (requested=1): current=0, limit=0`.

This GitHub package was assembled from the local project source and tests. Its application files were not independently compared byte-for-byte with the observed hosted revision. The Space revision was observed after the recorded submission; it is not asserted to be the exact revision used for scoring.

## What this verifies

The saved course API response supports a **40% historical course result** for `shizzzzoo`, with a successful high-score update. The public Space supplies an inspectable code reference as requested by the course.

This is not an independent rerun, a cryptographically signed receipt, or an independently verified current leaderboard rank. The course evaluation is a selected subset rather than the full GAIA benchmark. No certificate has been independently inspected. Unit tests verify local behavior and do not establish a benchmark score.

For future runs, preserve the original scoring response with the model configuration, source revision, and a timestamp. Keep private task attachments and credentials out of public evidence files.
