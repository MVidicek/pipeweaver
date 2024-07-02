"""Tests for data transforms."""

import pytest

from app.transforms.aggregate import AggregateTransform
from app.transforms.custom_python import CustomPythonTransform
from app.transforms.filter import FilterTransform
from app.transforms.join import JoinTransform
from app.transforms.map_transform import MapTransform


# --- FilterTransform ---


class TestFilterTransform:
    def setup_method(self):
        self.transform = FilterTransform()
        self.data = [
            {"name": "Alice", "age": 30, "city": "NYC"},
            {"name": "Bob", "age": 25, "city": "LA"},
            {"name": "Charlie", "age": 35, "city": "NYC"},
            {"name": "Diana", "age": None, "city": "Chicago"},
        ]

    def test_eq_filter(self):
        config = {"conditions": [{"field": "city", "operator": "eq", "value": "NYC"}]}
        result = self.transform.execute(self.data, config)
        assert len(result) == 2
        assert all(r["city"] == "NYC" for r in result)

    def test_gt_filter(self):
        config = {"conditions": [{"field": "age", "operator": "gt", "value": 28}]}
        result = self.transform.execute(self.data, config)
        assert len(result) == 2
        assert {r["name"] for r in result} == {"Alice", "Charlie"}

    def test_contains_filter(self):
        config = {"conditions": [{"field": "name", "operator": "contains", "value": "li"}]}
        result = self.transform.execute(self.data, config)
        assert len(result) == 2
        assert {r["name"] for r in result} == {"Alice", "Charlie"}

    def test_is_null_filter(self):
        config = {"conditions": [{"field": "age", "operator": "is_null"}]}
        result = self.transform.execute(self.data, config)
        assert len(result) == 1
        assert result[0]["name"] == "Diana"

    def test_is_not_null_filter(self):
        config = {"conditions": [{"field": "age", "operator": "is_not_null"}]}
        result = self.transform.execute(self.data, config)
        assert len(result) == 3

    def test_and_logic(self):
        config = {
            "conditions": [
                {"field": "city", "operator": "eq", "value": "NYC"},
                {"field": "age", "operator": "gt", "value": 30},
            ],
            "logic": "and",
        }
        result = self.transform.execute(self.data, config)
        assert len(result) == 1
        assert result[0]["name"] == "Charlie"

    def test_or_logic(self):
        config = {
            "conditions": [
                {"field": "city", "operator": "eq", "value": "LA"},
                {"field": "age", "operator": "gte", "value": 35},
            ],
            "logic": "or",
        }
        result = self.transform.execute(self.data, config)
        assert len(result) == 2

    def test_no_conditions_returns_all(self):
        result = self.transform.execute(self.data, {"conditions": []})
        assert len(result) == 4

    def test_neq_filter(self):
        config = {"conditions": [{"field": "city", "operator": "neq", "value": "NYC"}]}
        result = self.transform.execute(self.data, config)
        assert len(result) == 2


# --- MapTransform ---


class TestMapTransform:
    def setup_method(self):
        self.transform = MapTransform()
        self.data = [
            {"first_name": "Alice", "age": 30, "salary": 50000},
            {"first_name": "Bob", "age": 25, "salary": 60000},
        ]

    def test_rename_columns(self):
        config = {"rename": {"first_name": "name"}}
        result = self.transform.execute(self.data, config)
        assert all("name" in r for r in result)
        assert all("first_name" not in r for r in result)

    def test_computed_column(self):
        config = {
            "computed": [{"name": "monthly_salary", "expression": "salary / 12"}]
        }
        result = self.transform.execute(self.data, config)
        assert result[0]["monthly_salary"] == pytest.approx(50000 / 12)

    def test_drop_columns(self):
        config = {"drop": ["salary"]}
        result = self.transform.execute(self.data, config)
        assert all("salary" not in r for r in result)
        assert all("first_name" in r for r in result)

    def test_combined_operations(self):
        config = {
            "rename": {"first_name": "name"},
            "computed": [{"name": "senior", "expression": "age > 28"}],
            "drop": ["salary"],
        }
        result = self.transform.execute(self.data, config)
        assert result[0]["name"] == "Alice"
        assert result[0]["senior"] is True
        assert result[1]["senior"] is False
        assert "salary" not in result[0]


# --- AggregateTransform ---


class TestAggregateTransform:
    def setup_method(self):
        self.transform = AggregateTransform()
        self.data = [
            {"dept": "Engineering", "name": "Alice", "salary": 90000},
            {"dept": "Engineering", "name": "Bob", "salary": 85000},
            {"dept": "Sales", "name": "Charlie", "salary": 70000},
            {"dept": "Sales", "name": "Diana", "salary": 75000},
            {"dept": "Sales", "name": "Eve", "salary": 65000},
        ]

    def test_count_by_group(self):
        config = {
            "group_by": ["dept"],
            "aggregations": [{"field": "name", "function": "count", "alias": "headcount"}],
        }
        result = self.transform.execute(self.data, config)
        by_dept = {r["dept"]: r for r in result}
        assert by_dept["Engineering"]["headcount"] == 2
        assert by_dept["Sales"]["headcount"] == 3

    def test_sum_and_avg(self):
        config = {
            "group_by": ["dept"],
            "aggregations": [
                {"field": "salary", "function": "sum", "alias": "total_salary"},
                {"field": "salary", "function": "avg", "alias": "avg_salary"},
            ],
        }
        result = self.transform.execute(self.data, config)
        by_dept = {r["dept"]: r for r in result}
        assert by_dept["Engineering"]["total_salary"] == 175000
        assert by_dept["Engineering"]["avg_salary"] == 87500
        assert by_dept["Sales"]["total_salary"] == 210000
        assert by_dept["Sales"]["avg_salary"] == 70000

    def test_min_max(self):
        config = {
            "group_by": ["dept"],
            "aggregations": [
                {"field": "salary", "function": "min", "alias": "min_sal"},
                {"field": "salary", "function": "max", "alias": "max_sal"},
            ],
        }
        result = self.transform.execute(self.data, config)
        by_dept = {r["dept"]: r for r in result}
        assert by_dept["Engineering"]["min_sal"] == 85000
        assert by_dept["Engineering"]["max_sal"] == 90000

    def test_no_aggregations_returns_data(self):
        result = self.transform.execute(self.data, {"aggregations": []})
        assert len(result) == 5


# --- JoinTransform ---


class TestJoinTransform:
    def setup_method(self):
        self.transform = JoinTransform()
        self.left = [
            {"id": 1, "name": "Alice"},
            {"id": 2, "name": "Bob"},
            {"id": 3, "name": "Charlie"},
        ]
        self.right = [
            {"id": 1, "dept": "Engineering"},
            {"id": 2, "dept": "Sales"},
            {"id": 4, "dept": "Marketing"},
        ]

    def test_inner_join(self):
        config = {"left_key": "id", "right_key": "id", "join_type": "inner"}
        result = self.transform.execute([self.left, self.right], config)
        assert len(result) == 2
        names = {r["name"] for r in result}
        assert names == {"Alice", "Bob"}

    def test_left_join(self):
        config = {"left_key": "id", "right_key": "id", "join_type": "left"}
        result = self.transform.execute([self.left, self.right], config)
        assert len(result) == 3
        charlie = [r for r in result if r["name"] == "Charlie"][0]
        assert "dept" not in charlie

    def test_right_join(self):
        config = {"left_key": "id", "right_key": "id", "join_type": "right"}
        result = self.transform.execute([self.left, self.right], config)
        assert len(result) == 3
        marketing = [r for r in result if r.get("dept") == "Marketing"][0]
        assert "name" not in marketing

    def test_outer_join(self):
        config = {"left_key": "id", "right_key": "id", "join_type": "outer"}
        result = self.transform.execute([self.left, self.right], config)
        assert len(result) == 4


# --- CustomPythonTransform ---


class TestCustomPythonTransform:
    def setup_method(self):
        self.transform = CustomPythonTransform()
        self.data = [
            {"name": "Alice", "amount": 150},
            {"name": "Bob", "amount": 50},
            {"name": "Charlie", "amount": 200},
        ]

    def test_filter_code(self):
        config = {"code": "result = [r for r in data if r['amount'] > 100]"}
        result = self.transform.execute(self.data, config)
        assert len(result) == 2

    def test_transform_code(self):
        config = {
            "code": "result = [{**r, 'amount_usd': r['amount'] * 1.1} for r in data]"
        }
        result = self.transform.execute(self.data, config)
        assert result[0]["amount_usd"] == pytest.approx(165.0)

    def test_empty_code_returns_data(self):
        result = self.transform.execute(self.data, {"code": ""})
        assert len(result) == 3

    def test_import_blocked(self):
        from app.core.sandbox import SandboxError
        config = {"code": "import os\nresult = data"}
        with pytest.raises(SandboxError, match="[Ii]mport"):
            self.transform.execute(self.data, config)

    def test_no_result_variable_raises(self):
        from app.core.sandbox import SandboxError
        config = {"code": "x = [r for r in data]"}
        with pytest.raises(SandboxError, match="result"):
            self.transform.execute(self.data, config)

    def test_dunder_access_blocked(self):
        from app.core.sandbox import SandboxError
        config = {"code": "result = data.__class__.__bases__"}
        with pytest.raises(SandboxError, match="dunder"):
            self.transform.execute(self.data, config)
