"""
Tests for reports API endpoints (/api/reports/quarterly and /api/reports/monthly-trends).
"""
import pytest


class TestQuarterlyReportEndpoints:
    """Test suite for the quarterly performance report."""

    def test_get_quarterly_report(self, client):
        """Test getting the quarterly report without filters."""
        response = client.get("/api/reports/quarterly")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        first = data[0]
        for field in ["quarter", "total_orders", "total_revenue",
                      "delivered_orders", "avg_order_value", "fulfillment_rate"]:
            assert field in first

    def test_quarterly_report_types_and_ranges(self, client):
        """Test numeric fields have correct types and valid ranges."""
        data = client.get("/api/reports/quarterly").json()

        for q in data:
            assert isinstance(q["total_orders"], int)
            assert isinstance(q["total_revenue"], (int, float))
            assert q["total_orders"] > 0
            assert 0 <= q["fulfillment_rate"] <= 100
            assert q["delivered_orders"] <= q["total_orders"]

    def test_quarterly_report_sorted(self, client):
        """Test quarters are returned in chronological order."""
        quarters = [q["quarter"] for q in client.get("/api/reports/quarterly").json()]
        assert quarters == sorted(quarters)

    def test_quarterly_totals_match_orders(self, client):
        """Test unfiltered quarterly totals match the raw orders."""
        orders = client.get("/api/orders").json()
        data = client.get("/api/reports/quarterly").json()

        assert sum(q["total_orders"] for q in data) == len(orders)
        assert abs(sum(q["total_revenue"] for q in data)
                   - sum(o["total_value"] for o in orders)) < 0.01

    def test_quarterly_report_by_warehouse(self, client):
        """Test filtering by warehouse matches the filtered orders."""
        orders = client.get("/api/orders?warehouse=Tokyo").json()
        data = client.get("/api/reports/quarterly?warehouse=Tokyo").json()

        assert len(orders) > 0
        assert sum(q["total_orders"] for q in data) == len(orders)
        assert abs(sum(q["total_revenue"] for q in data)
                   - sum(o["total_value"] for o in orders)) < 0.01

    def test_quarterly_report_by_category(self, client):
        """Test filtering by category matches the filtered orders."""
        orders = client.get("/api/orders?category=sensors").json()
        data = client.get("/api/reports/quarterly?category=sensors").json()

        assert sum(q["total_orders"] for q in data) == len(orders)

    def test_quarterly_report_by_status_delivered(self, client):
        """Test that only delivered orders yield a 100% fulfillment rate."""
        data = client.get("/api/reports/quarterly?status=Delivered").json()

        assert len(data) > 0
        for q in data:
            assert q["fulfillment_rate"] == 100
            assert q["delivered_orders"] == q["total_orders"]

    def test_quarterly_report_by_month(self, client):
        """Test a single-month filter only returns that month's quarter."""
        orders = client.get("/api/orders?month=2025-01").json()
        data = client.get("/api/reports/quarterly?month=2025-01").json()

        assert len(orders) > 0
        assert [q["quarter"] for q in data] == ["Q1-2025"]
        assert data[0]["total_orders"] == len(orders)

    def test_quarterly_report_by_quarter(self, client):
        """Test a quarter filter only returns that quarter."""
        data = client.get("/api/reports/quarterly?month=Q2-2025").json()

        assert [q["quarter"] for q in data] == ["Q2-2025"]

    def test_quarterly_report_multiple_filters(self, client):
        """Test combining filters matches the combined filtered orders."""
        query = "warehouse=San Francisco&status=Delivered&month=Q1-2025"
        orders = client.get(f"/api/orders?{query}").json()
        data = client.get(f"/api/reports/quarterly?{query}").json()

        assert sum(q["total_orders"] for q in data) == len(orders)

    def test_quarterly_report_all_means_no_filter(self, client):
        """Test that 'all' behaves like no filter."""
        unfiltered = client.get("/api/reports/quarterly").json()
        with_all = client.get(
            "/api/reports/quarterly?warehouse=all&category=all&status=all&month=all"
        ).json()

        assert with_all == unfiltered

    def test_quarterly_report_no_matches_returns_empty_list(self, client):
        """Test a filter that matches nothing returns an empty list, not an error."""
        response = client.get("/api/reports/quarterly?warehouse=Nowhere")
        assert response.status_code == 200
        assert response.json() == []


class TestMonthlyTrendsEndpoints:
    """Test suite for the monthly trends report."""

    def test_get_monthly_trends(self, client):
        """Test getting monthly trends without filters."""
        response = client.get("/api/reports/monthly-trends")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        first = data[0]
        for field in ["month", "order_count", "revenue", "delivered_count"]:
            assert field in first

    def test_monthly_trends_format_and_order(self, client):
        """Test months are YYYY-MM strings in chronological order."""
        months = [m["month"] for m in client.get("/api/reports/monthly-trends").json()]

        for month in months:
            assert len(month) == 7 and month[4] == "-"
        assert months == sorted(months)

    def test_monthly_trends_totals_match_orders(self, client):
        """Test unfiltered monthly totals match the raw orders."""
        orders = client.get("/api/orders").json()
        data = client.get("/api/reports/monthly-trends").json()

        assert sum(m["order_count"] for m in data) == len(orders)
        assert abs(sum(m["revenue"] for m in data)
                   - sum(o["total_value"] for o in orders)) < 0.01

    def test_monthly_trends_by_warehouse(self, client):
        """Test filtering by warehouse matches the filtered orders."""
        orders = client.get("/api/orders?warehouse=London").json()
        data = client.get("/api/reports/monthly-trends?warehouse=London").json()

        assert len(orders) > 0
        assert sum(m["order_count"] for m in data) == len(orders)

    def test_monthly_trends_by_status(self, client):
        """Test that a status filter makes every counted order delivered."""
        data = client.get("/api/reports/monthly-trends?status=Delivered").json()

        assert len(data) > 0
        for m in data:
            assert m["delivered_count"] == m["order_count"]

    def test_monthly_trends_by_month(self, client):
        """Test a single-month filter returns only that month."""
        data = client.get("/api/reports/monthly-trends?month=2025-02").json()

        assert [m["month"] for m in data] == ["2025-02"]

    def test_monthly_trends_by_quarter(self, client):
        """Test a quarter filter returns only months inside that quarter."""
        data = client.get("/api/reports/monthly-trends?month=Q1-2025").json()

        assert len(data) > 0
        for m in data:
            assert m["month"] in ["2025-01", "2025-02", "2025-03"]

    def test_monthly_trends_all_means_no_filter(self, client):
        """Test that 'all' behaves like no filter."""
        unfiltered = client.get("/api/reports/monthly-trends").json()
        with_all = client.get(
            "/api/reports/monthly-trends?warehouse=all&category=all&status=all&month=all"
        ).json()

        assert with_all == unfiltered

    def test_monthly_trends_no_matches_returns_empty_list(self, client):
        """Test a filter that matches nothing returns an empty list, not an error."""
        response = client.get("/api/reports/monthly-trends?category=nonexistent")
        assert response.status_code == 200
        assert response.json() == []
