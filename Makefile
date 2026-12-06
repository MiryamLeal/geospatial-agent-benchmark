PY ?= python3

.PHONY: data test verify sensitivity report baseline audit audit-strict clean all
all: data test verify

data:        ## regenerate the reference truth and check the committed fixtures byte-for-byte
	$(PY) benchmark/generate_dataset.py --check

test:        ## unit tests of the reference, scorer, harness, sensitivity analysis and privacy scan
	$(PY) -m unittest discover -s tests

verify:      ## re-run archived solutions A-G and compare with the published results
	$(PY) tools/verify_published_results.py

sensitivity: ## complementary L1-alt evaluation (does not change official scores)
	$(PY) benchmark/sensitivity.py --write results/sensitivity

report:      ## rebuild tables and figures from the published results
	$(PY) tools/build_report.py

baseline:    ## time the naive baseline on this machine (needed before `evaluate`)
	$(PY) benchmark/harness.py baseline

audit:       ## privacy / secret scan of the whole tree (run `make clean` first for --strict)
	$(PY) tools/audit_repo.py

audit-strict: clean ## audit incl. bytecode caches and OS junk; run before publishing
	$(PY) tools/audit_repo.py --strict

clean:       ## remove regenerable artefacts and bytecode
	find . -name __pycache__ -prune -exec rm -rf {} +
	find . -name .DS_Store -delete
	rm -rf build results/local workspace
