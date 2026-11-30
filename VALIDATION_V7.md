# Current verification boundary

{
  "status": "PASS",
  "new_planning_contracts": 120,
  "comparison_rows": 10920,
  "raw_observations": 26607800,
  "physical_endpoints": 84,
  "physical_acquisition_rounds": 64800,
  "physical_learning_rounds": 4320,
  "scope": "Independent raw count, confidence, stopping, selector, cost, receipt and saved-model checks. Not independent full retraining or proof of physical reliability."
}

The check reconstructs frozen selector choices, raw failures, confidence allocations, costs, batching, first-passing behavior, receipt accounting and all saved physical predictions. The first-passing replay is dependent on the original allocation traces. The original acquisition and supporting learning checks remain in results/acquisition/verification.json and results/revision/verification.json.

Fresh-directory analysis reproduction, LaTeX compilation, document rendering and archive integrity are summarized in FINAL_COMPLETION.json once completed. These checks establish computational and reporting consistency, not physical independence, production transfer or independent full retraining.
