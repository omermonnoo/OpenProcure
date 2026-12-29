# Contributing to OpenProcure

Thanks for helping improve an accessible manufacturing planning tool.

1. Open an issue describing the problem and a reproducible example. Use fictional or anonymized data; never upload real supplier contracts, pricing, customer names or factory records.
2. Fork the project and create a focused branch.
3. Run the tests with `python -m unittest discover -s tests -v`.
4. Add tests for new calculations or bug fixes; explain assumptions, units and edge cases.
5. Open a pull request explaining the change and the test results.

Keep the core calculations independent from the dashboard. Prefer transparent forecasting methods and document their limitations. Contributions are accepted under the MIT license.
