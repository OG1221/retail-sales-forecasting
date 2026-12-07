import unittest

import numpy as np

from forecast import backtest, demo_series


class BacktestTests(unittest.TestCase):
    def test_future_revenue_does_not_change_forecast_at_origin(self):
        sales = demo_series()
        original = backtest(sales, weeks=3)
        first_origin = original["origin"].iloc[0]
        changed_sales = sales.copy()
        changed_sales.loc[changed_sales.index > first_origin] += 10_000
        changed = backtest(changed_sales, weeks=3)

        columns = ["seasonal_naive", "ridge"]
        np.testing.assert_allclose(
            original.loc[original["origin"] == first_origin, columns],
            changed.loc[changed["origin"] == first_origin, columns],
        )

    def test_windows_cover_each_test_date_once(self):
        sales = demo_series()
        result = backtest(sales, weeks=8)
        self.assertEqual(len(result), 56)
        self.assertEqual(result["date"].tolist(), list(sales.index[-56:]))
        self.assertEqual(result["horizon"].tolist(), list(range(1, 8)) * 8)


if __name__ == "__main__":
    unittest.main()
