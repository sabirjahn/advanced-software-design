# P02 individual worksheet: process evidence and runtime ADR

**Name:** Sobirjon **Date:** 2026-12-12 **Operating system:** Windows

**Pair partner:** Partner (fill in) **First role:** Operator **Role swap completed:** no (run alone on this laptop)

Evidence label for this sheet: **observed** on my own laptop, unless a line says **supplied** (from the lab's Captured-output.md) or **inferred** (reasoning from the code). Enter at the child's prompt was delivered through the parent's standard input by a small driver script, not typed by hand; the raw logs are in evidence/run1-exit7.txt and evidence/run2-exit0.txt.

## 1. Before running

1. The kernel is responsible for creating the child process, giving it CPU time and private memory, blocking it while it waits for input, performing the file write, and reporting its exit code to the parent.
2. parent.py is the parent: it starts child.py with `subprocess.Popen`, waits for it and reports its exit code. child.py is the child: it computes for 0.75 s, waits for Enter, writes output/child-result.txt and exits with code 7.
3. Prediction: `wait()` makes the parent stop (blocked) until the child ends; then the parent prints the child's exit code, 7.

### My execution-boundary diagram

```text
USER MODE                                              | KERNEL MODE
child.py (Python code)                                  |
  -> CPython runtime + io library (open/write)          |
  -> OS interface: WriteFile system call  ==============>  kernel: file system (NTFS) -> disk cache / SSD
  <- return: bytes written  <============================  result
bounded_cpu_work() loop: stays in user mode (only CPU + working RAM, no system call)
```

- CPU: runs the loop and the Python code. Working RAM: `iterations`, the strings, the Python objects; they are released when the process ends. Stored file: output/child-result.txt, which survives the process exit.

## 2. Evidence while the child waited for input

| Field | Observation (run 1) |
| --- | --- |
| OS and Python versions, observation time | Windows 11 Home 10.0.26300, Python 3.13.3, 2026-12-12T11:09:37 |
| Observed / supplied / simulated | Observed |
| Command/tool used | `python -u starter\parent.py`; PowerShell `Get-Process -Id 4744` and `Get-CimInstance Win32_Process` |
| Child PID | 4744 |
| Parent PID or PPID | 17256 (the child printed PPID=17256; Win32_Process ParentProcessId=17256) |
| Process name | python |
| CPU value shown (with unit if shown) | CPU 1.08 s (accumulated processor seconds, Get-Process .CPU) |
| Virtual memory value, if your tool exposes it | VirtualMemorySize64 4,426,940,416 bytes (address-space reservation, not RAM in use) |
| Working set/RSS (resident memory), if exposed | WorkingSet64 21,704,704 bytes; PrivateMemorySize64 9,936,896 bytes |
| Thread count, if exposed | 7 |
| Handles/open resources, if exposed | HandleCount 154 |
| State/snapshot label, if exposed | No ready/blocked column on Windows; every thread showed ThreadState Wait (wait reasons Executive, EventPairLow, UserRequest) |
| Why the child could not continue | It was at `input()` and no line had arrived on its standard input |

Observed vs inferred: I observed the PID, PPID, memory figures and that all 7 threads were in Wait; that the main thread was blocked **because input was missing** is my inference from the code and the prompt, not something the tool labelled.

## 3. Lifecycle for this run

```text
new → running (CPU loop) → blocked (input() with no line) → ready (Enter arrived) → running (writes file) → terminated (exit 7) → parent's wait() returns
```

- Creation evidence (`Popen`): "PARENT: child PID is 4744; waiting for it to exit." (observed)
- Event that made the child wait: `input()` asked for a line that was not there yet (observed prompt; blocked state inferred).
- Event that let the child continue: Enter (a newline) arrived on its standard input; blocked → ready, then the scheduler dispatched it: ready → running (inferred, too short to sample).
- Exit result reported by parent: "PARENT: wait() returned; child exit code was 7." (observed)
- What "reaped by parent" means here: the parent's wait collected the child's exit code; on POSIX this removes the zombie's exit record, on Windows the parent reads the exit code through its process handle and closes it.

The parent's own story: running → blocked in `wait()` (child completion missing) → ready when the child terminated → running, prints the exit code.

### Windows and POSIX comparison

- fork (POSIX) creates a new child process, a copy of the caller (copy-on-write memory); the parent gets the child's PID, the child gets 0.
- exec replaces the program inside the same process: the PID stays the same, the old code is gone.
- wait observes the child's termination and its exit status (and reaps it).
- Windows CreateProcess does not copy the caller: it creates a new process and its initial thread directly from the program named, and returns handles and IDs. Python's `subprocess.Popen` uses CreateProcess on Windows; `os.fork` does not exist there (fork_exec_wait.py prints "use parent.py on Windows").
- POSIX evidence is **supplied** (Captured-output.md): parent 42188 forked 42190, the child exec'd child.py and kept PID 42190, `waitpid` reported exit code 7. I did not run Linux.

## 4. Saved synthetic output

- Path you viewed: p02-lab/output/child-result.txt
- Two labels/values from run 1: `child_pid=4744`, `requested_exit_code=7` (also `parent_pid=17256`, `cpu_iterations=3582851`).
- Why it is safe for the classroom lab: it writes only invented lab values into the lab's own output folder; it reads no student data and needs no administrator rights.

## 5. Controlled change

- I changed: `EXIT_CODE`
- New value: 0 (then restored to 7)
- My prediction: the parent reports 0 and does not print the "non-zero is intentional" line; the file is written again with the new run's PID and `requested_exit_code=0`; it does not disappear.
- Visible result (run 2, 11:09:49): child PID 10292, "CHILD: exiting with code 0.", "PARENT: wait() returned; child exit code was 0." The parent's own exit status was 0 in both runs.
- Did the output file agree with the result? Yes: `child_pid=10292`, `parent_pid=7256`, `requested_exit_code=0`. The exit code and the saved file are separate outputs; changing the exit code did not undo the write.
- Limitation: one run on one Windows laptop; Enter came through a pipe from a driver script, not a keyboard.

## 6. Runtime ADR: provisional project runtime

**Title:** Runtime choice for the future lab-seat enrollment project

- **Decision.** Provisional choice: C#/.NET, consistent with the course's current planning.
- **Context and evidence.** The team must run and inspect a backend on mixed laptops (Windows, Linux, macOS). .NET SDK runs on all three; Java would too. This lab shows process creation and OS inspection only; it does not benchmark either runtime.
- **Unknowns to check before committing:** the target deployment environment, whether every team member's laptop can install the toolchain, the libraries needed (database driver, web framework), operational needs, and behaviour under a realistic load.
- **Consequence and trade-off:** one toolchain for everyone and the course's examples apply directly; the cost is installing and learning .NET, and a switch later would mean rewriting. Reconsider if the team or the required environment cannot support .NET, or the lecturer agrees Java instead. (Our hotel project later used Python, which the course allows as one of its languages.)
- **Supporting mini decision:** the parent waits for its child before reporting because the result (exit code and saved file) only exists after the child has finished; without `wait()` it could report before the child ended and leave an unreaped child.

## 7. Exit check

- [x] I identified a PID and the parent/child relationship (4744 / 17256).
- [x] I explained why `input()` causes the child to wait.
- [x] I used an observation or honestly marked a tool unavailable.
- [x] I identified the intentional exit code (7) and the synthetic output file.
- [x] I completed the boundary diagram, lifecycle, Windows/POSIX comparison and ADR.
- [x] I explained ready versus blocked and why saved output survives exit.
- [x] I saved this worksheet in the lab folder.

## My individual exit answer

- Ready versus blocked: a **blocked** process is missing an event (here, the input line), so it cannot run even if a CPU is free; a **ready** process has everything it needs and only waits for the scheduler to give it a CPU.
- One kernel job: the kernel creates processes and switches the CPU between them (context switch), so many programs share the computer safely; user code cannot touch the hardware directly, it asks the kernel with a system call.
- Why a process ending does not erase a saved file: ending a process releases its private working memory, but the file was written through the kernel's file system to storage, which belongs to no process; it is still there after exit (the second run even read back a new version of it).
