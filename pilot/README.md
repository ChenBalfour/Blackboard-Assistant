# Blackboard pilot

A group member contributed the original **blackboard-study** prototype in `A9-pilot.zip`. This directory preserves the two original skill folders. Please keep them stable so we can reproduce the pilot after editing the working skill.

| Input | What it supplies |
| --- | --- |
| `v1/blackboard-study` | Original instructions and a helper that checks downloads and avoids overwriting files |
| `v2/blackboard-study` | The first skill plus revised instructions and local attachment history |
| `fixture/last-week` | Previous instructor copy and its history record |
| `fixture/teacher-current` | Instructor revision changing the denominator from 5 to 4 |
| `fixture/course` | Student copy with an added note |

The bare, V1 and V2 folders shared identical example inputs. We store one set, outside the skill folders. The original SQLite files are omitted. The offline tests reconstruct history in temporary directories and verify the stored SHA-256. This keeps machine state out of Git.

These are development fixtures. The pilot does not include held-out prompts or evidence of agent performance. For a future comparison, isolate each run and expose only the chosen skill and the same input files. Keep answer keys, the other conditions, and the design documents outside the agent workspace.
