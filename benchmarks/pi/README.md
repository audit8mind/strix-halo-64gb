# Pi coding task

The agent fixes two display bugs in [InferDeck 0.6.0](https://github.com/audit8mind/inferdeck/tree/0b42289ba9dcd217b7d3b7f6c095c9d37a5af2b2).
An unavailable rate should render as unknown. A model switch must be visible without
changing the height of the recent requests table. The [German task](task.txt) includes
the original hint. Keep the [grader](bench_grader.py) outside the working tree until the run ends.

## Repeating a run

Start [Nano](../../profiles/nano.md) with `nano128`. Use Pi 1.10.0 on the client.
The original client ran on Windows. For a remote server forward local port 18196
to its loopback port 18196. The configuration uses the OpenAI-compatible endpoint
and a dummy key. Use a disposable checkout with no credentials. Pi can execute shell commands.

Run from the root of this repository in Bash. Choose a new directory for each trial.

```sh
set -eu
RUN="$LAB/pi-low"
mkdir "$RUN" && mkdir "$RUN/agent"
cp benchmarks/pi/{models,settings}.json "$RUN/agent/"
git clone https://github.com/audit8mind/inferdeck.git "$RUN/work"
git -C "$RUN/work" checkout --detach 0b42289ba9dcd217b7d3b7f6c095c9d37a5af2b2
task=$(cat benchmarks/pi/task.txt)
(
  cd "$RUN/work" || exit 1
  timeout 3600 pi --offline --agent-dir "$RUN/agent" --session-dir "$RUN/sessions" \
    --model halo/nemochonk-nano-128k:low -p "$task" > "$RUN/answer.txt"
)
git -C "$RUN/work" diff > "$RUN/changes.patch"
cp benchmarks/pi/bench_grader.py "$RUN/work/"
(cd "$RUN/work" && python3 -X utf8 -m unittest -v bench_grader)
```

Repeat with `:high`. For the baseline start `nano128off` with the earlier build.
The four tests starting with `test_11` or `test_12` determine the score.
`test_obs` is informational. Also run the project's own suite. Record changes to the
tool list, surrounding instructions and client OS. The historical tool set included
PowerShell. A different client installation may expose fewer tools.

## 18 December 2026

One attempt per setting. Wall time includes tools and compaction. All three runs used
131,072 context tokens and a 16,384-token output cap per request.

| Drafts | Effort | Wall | Requests | Output tokens | Full prefix¹ | Tests |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 0 | high | 33:52 | 54 | 55,922 | 49/53 | 4/4 |
| 2 | high | 34:21 | 74 | 72,778 | 69/73 | 3/4 |
| 2 | low | 17:47 | 25 | 37,411 | 22/24 | 4/4 |

¹ For each adjacent pair, compare the next request's cached token count with the previous
request's total token count. They were equal in 140 of 150 pairs. This measures live
continuations, including changes of history during the task.

With MTP, high missed the separator before the model switch. Low finished in fewer
requests and passed all four checks. One pair cannot establish that low is generally better.
The separate 192K review used only read, grep, find and ls. Later client limits on lines,
tool output and repeated reads were absent from these task runs.
