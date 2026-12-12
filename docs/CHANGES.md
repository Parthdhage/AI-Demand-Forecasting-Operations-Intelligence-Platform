# Changes and explanation

The placeholder print statement is now a runnable CSV-to-forecast command. It reads and validates daily observations, uses the last N days' average, exports the next dates and quantities, and reports MAE against a last-value baseline. The dependency dump was removed because this implementation only uses the standard library.

Explain the baseline with a short example: if the last three quantities are 10, 20 and 30, their mean is 20, so the flat forecast is 20 per day. In a backtest, predicting today's quantity may use yesterday and older data but cannot include today. A regression test with a sudden jump catches that leakage mistake.

The sample data is synthetic. Do not call this a deployed AI platform or claim sales improvements. To demonstrate, run the command, open forecast.csv and evaluation.json, then provide a CSV with a missing day and show its validation error. This small implementation was built with coding-assistant help; understand the mean, split and MAE before explaining it.
