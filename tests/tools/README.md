# Developer probes

Not part of the test suite. Run one with `godot --headless --path . --script res://tests/tools/<name>.gd`.

- `run_some.gd`: run only the tests named in the TESTS environment variable, e.g. `TESTS=test_block,test_dive`.
- `probe_teo.gd`, `probe_teo2.gd`, `probe_teo3.gd`: Roc as a human who stands still or only plays balls in his reach;
  count and trace balls that drop beside Teo (the 22 Dec "Teo stands still under the ball" bug).
- `probe_faults.gd`: contact sequences behind double and four-touch faults in AI matches.
- `probe_levels.gd`: AI levels against each other (sides swapped), with how each point ended. `N=12` for more matches.
- `probe_net.gd`: the steps before a player runs into the net.
- `probe_outs.gd`: points that end out straight after a set.
- `probe_roster.gd`: AI-vs-AI matches with the real characters (Roc and Teo against each stage pair). `LEVEL=dificil` for Difícil opponents (default Normal).
