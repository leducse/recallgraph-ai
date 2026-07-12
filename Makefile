.PHONY: agent-graph-smoke api-contract-smoke api-smoke audit-smoke backfill-smoke ci-config-smoke demo eval eval-report-smoke faithfulness-smoke fetch-plan-smoke fixture-smoke migration-live migration-static perf-smoke pgvector-parity portfolio-bundle-smoke readiness-smoke recovery-smoke retrieval-smoke security-smoke source-health-smoke storage-smoke test sources trace-smoke validate workbench-runtime-smoke workbench-smoke

PYTHON ?= python3
PYTHONPATH := src

demo:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai demo

eval:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai eval

eval-report-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai eval-report

faithfulness-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai faithfulness-report
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/validate_faithfulness_report.py

retrieval-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai retrieval-report
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/validate_retrieval_report.py

trace-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai trace-demo --format jsonl

portfolio-bundle-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai portfolio-bundle --output-dir outputs/portfolio_review

ci-config-smoke:
	$(PYTHON) scripts/validate_ci_workflow.py

test:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m unittest discover -s tests

sources:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai sources

source-health-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai source-health

agent-graph-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai agent-graph

api-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m unittest tests.test_api_service

api-contract-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m unittest tests.test_fastapi_app

workbench-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m unittest tests.test_workbench

workbench-runtime-smoke:
	$(PYTHON) scripts/validate_workbench_runtime.py

security-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai security-report --scan-root .
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/validate_security_posture.py

perf-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai perf-report --iterations 5
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/validate_performance_budget.py

readiness-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai readiness-report --project-root .
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/validate_readiness_report.py

recovery-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai recovery-drill --project-root . --report-path outputs/recovery_report.json
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/validate_recovery_drill.py

audit-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai audit-drill --project-root . --report-path outputs/audit_report.json
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/validate_audit_drill.py

backfill-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai backfill-drill --report-path outputs/backfill_report.json
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/validate_backfill_drill.py

storage-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai store-demo --db-path data/local/recallgraph.sqlite

fixture-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai fixture-demo --db-path data/local/fixtures.sqlite

fetch-plan-smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m recallgraph_ai fetch-fixture --source openfda_food --search 'recalling_firm:"North Valley Foods"' --limit 1 --output-name north-valley-foods

migration-static:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/validate_migration.py

migration-live:
	bash scripts/validate_live_migration.sh

pgvector-parity:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/validate_pgvector_parity.py --output-path outputs/pgvector_parity_report.json

validate: test demo eval eval-report-smoke faithfulness-smoke retrieval-smoke trace-smoke portfolio-bundle-smoke api-smoke api-contract-smoke workbench-smoke agent-graph-smoke source-health-smoke security-smoke perf-smoke readiness-smoke recovery-smoke audit-smoke backfill-smoke storage-smoke fixture-smoke fetch-plan-smoke migration-static ci-config-smoke
