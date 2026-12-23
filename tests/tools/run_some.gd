extends "res://tests/run_tests.gd"
## Developer tool: run only the tests named in the TESTS environment variable (comma-separated).
func _initialize() -> void:
	t = load("res://data/tuning.tres")
	_load_profiles()
	for name in OS.get_environment("TESTS").split(","):
		var before := failed
		await call(name)      # a test may wait for frames (real key presses need the tree running)
		print(("PASS  " if failed == before else "FAIL  ") + name)
	for l in report: print(l)
	print("%d checks passed, %d failed" % [passed, failed])
	quit()
