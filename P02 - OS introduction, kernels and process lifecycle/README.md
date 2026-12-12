# P02 · OS introduction, kernels and process lifecycle: my work

| File | What it holds |
|---|---|
| P02.md | The practical's page text |
| p02-lab/starter/ | The supplied lab code: parent.py, child.py (EXIT_CODE restored to 7), fork_exec_wait.py |
| p02-lab/Worksheet.md | My completed worksheet: environment, execution path, process observation, lifecycle, Windows/POSIX comparison, changed-code experiment, runtime ADR, exit answer |
| p02-lab/evidence/run1-exit7.txt | Raw log of run 1 (child PID 4744) with the PowerShell inspection |
| p02-lab/evidence/run2-exit0.txt | Raw log of run 2 after EXIT_CODE = 0 (child PID 10292) |
| p02-lab/output/child-result.txt | The synthetic file from the last run (run 2, requested_exit_code=0) |

Run it again: `cd p02-lab` then `python -u starter\parent.py`, and press Enter at the child's prompt.
