.PHONY: check selfcheck selftest compile

check: selfcheck selftest compile

selfcheck:
	python3 scripts/selfcheck.py

selftest:
	python3 scripts/selftest_templates.py

compile:
	python3 -m py_compile scripts/selfcheck.py scripts/preflight.py scripts/verify_output.py scripts/validate_layout.py scripts/selftest_templates.py
