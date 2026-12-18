import unittest

from app.modules.capacity.configs import default_scenarios
from app.modules.capacity.engine import CapacityValidationError, calculate_capacity
from app.modules.capacity.schemas import CapacityCalculationRequest

SCENARIOS = {item.code: item for item in default_scenarios()}


class CapacityEngineTests(unittest.TestCase):

    def calculate(self, **kwargs):
        powers = kwargs.pop("charger_powers_kw", None)
        if powers is None and "charger_power_kw" in kwargs:
            powers = [kwargs.pop("charger_power_kw")]
        request = CapacityCalculationRequest(charger_powers_kw=powers, **kwargs)
        return calculate_capacity(request, SCENARIOS[kwargs["scene_code"]])

    def scheme(self, response, code):
        for item in response.schemes:
            if item.strategy_code == code:
                return item
        self.fail(f"未生成策略方案: {code}")

    def test_residential_dedicated_single_tier(self):
        response = self.calculate(
            scene_code="residential",
            transformer_capacity_kva=630,
            transformer_type="dedicated",
            fixed_load_kw=0,
            charger_powers_kw=[7],
        )
        full = self.scheme(response, "max_count")
        self.assertEqual(full.installable_count, 108)
        self.assertAlmostEqual(full.total_charger_demand_kva, 502.60, places=2)
        self.assertAlmostEqual(full.remaining_capacity_kva, 1.40, places=2)
        self.assertAlmostEqual(full.transformer_load_rate_percent, 79.78, places=2)
        self.assertAlmostEqual(full.capacity_utilization_percent, 99.72, places=2)
        self.assertEqual(len(full.steps), 7)
        self.assertIsNone(response.inputs.parking_space_count)
        self.assertIsNone(full.parking_space_count)
        self.assertIsNone(full.remaining_spaces)
        self.assertEqual(full.occupied_spaces, 108)
        self.assertFalse(full.parking_limited)
        self.assertIn("未限制", full.steps[0].substitution)
        reserve = self.scheme(response, "reserve")
        self.assertEqual(reserve.installable_count, 86)
        self.assertLess(reserve.capacity_utilization_percent, full.capacity_utilization_percent)

    def test_mall_shared_with_fixed_load(self):
        response = self.calculate(
            scene_code="mall",
            transformer_capacity_kva=1000,
            transformer_type="shared",
            fixed_load_kw=300,
            charger_powers_kw=[7],
        )
        self.assertAlmostEqual(response.base_capacity.usable_capacity_kva, 800.0, places=2)
        self.assertAlmostEqual(response.base_capacity.fixed_load_capacity_kva, 333.33, places=2)
        self.assertAlmostEqual(response.base_capacity.available_capacity_kva, 466.67, places=2)
        full = self.scheme(response, "max_count")
        self.assertEqual(full.installable_count, 105)
        self.assertAlmostEqual(full.transformer_load_rate_percent, 79.59, places=2)

    def test_public_station_dedicated(self):
        response = self.calculate(
            scene_code="public_station",
            transformer_capacity_kva=800,
            transformer_type="dedicated",
            fixed_load_kw=0,
            charger_powers_kw=[120],
        )
        full = self.scheme(response, "max_count")
        self.assertEqual(full.installable_count, 7)
        self.assertAlmostEqual(full.remaining_capacity_kva, 35.26, places=2)
        self.assertAlmostEqual(full.transformer_load_rate_percent, 80.59, places=2)

    def test_highway_shared(self):
        response = self.calculate(
            scene_code="highway",
            transformer_capacity_kva=1250,
            transformer_type="shared",
            fixed_load_kw=150,
            charger_powers_kw=[120],
        )
        self.assertAlmostEqual(response.base_capacity.fixed_load_capacity_kva, 166.67, places=2)
        self.assertAlmostEqual(response.base_capacity.available_capacity_kva, 895.83, places=2)
        full = self.scheme(response, "max_count")
        self.assertEqual(full.installable_count, 8)
        self.assertAlmostEqual(full.transformer_load_rate_percent, 80.70, places=2)

    def test_override_parameters(self):
        response = self.calculate(
            scene_code="residential",
            transformer_capacity_kva=630,
            transformer_type="dedicated",
            fixed_load_kw=0,
            charger_powers_kw=[7],
            simultaneity_factor=0.7,
            power_factor=0.95,
            load_rate=0.75,
            charger_efficiency=0.95,
        )
        self.assertEqual(response.parameters.simultaneity_factor, 0.7)
        self.assertEqual(response.parameters.load_rate, 0.75)
        self.assertAlmostEqual(response.base_capacity.usable_capacity_kva, 472.5, places=2)
        self.assertEqual(self.scheme(response, "max_count").installable_count, 87)

    def test_two_power_tiers_generate_multiple_multi_tier_schemes(self):
        response = self.calculate(
            scene_code="residential",
            transformer_capacity_kva=630,
            transformer_type="dedicated",
            fixed_load_kw=0,
            charger_powers_kw=[7, 22],
        )
        self.assertGreaterEqual(len(response.schemes), 3)
        for scheme in response.schemes:
            self.assertEqual(len(scheme.tiers), 2)
            self.assertTrue(all(tier.count >= 1 for tier in scheme.tiers))
            self.assertEqual(sum(tier.count for tier in scheme.tiers), scheme.installable_count)
            self.assertLessEqual(scheme.total_charger_demand_kva, 504.0 + 0.01)
        max_count = self.scheme(response, "max_count")
        counts = {tier.charger_power_kw: tier.count for tier in max_count.tiers}
        self.assertEqual(counts, {7.0: 105, 22.0: 1})
        max_power = self.scheme(response, "max_power")
        counts = {tier.charger_power_kw: tier.count for tier in max_power.tiers}
        self.assertEqual(counts, {7.0: 1, 22.0: 34})
        balanced = self.scheme(response, "balanced")
        self.assertTrue(balanced.recommended)
        self.assertGreater(len(balanced.steps), 6)
        reserve = self.scheme(response, "reserve")
        self.assertLess(reserve.capacity_utilization_percent, 82)

    def test_three_power_tiers_supported(self):
        response = self.calculate(
            scene_code="mall",
            transformer_capacity_kva=1000,
            transformer_type="shared",
            fixed_load_kw=300,
            charger_powers_kw=[7, 22, 60],
        )
        self.assertGreaterEqual(len(response.schemes), 3)
        for scheme in response.schemes:
            self.assertEqual(len(scheme.tiers), 3)
            self.assertTrue(all(tier.count >= 1 for tier in scheme.tiers))
            self.assertLessEqual(scheme.total_charger_demand_kva, 466.67 + 0.01)

    def test_infeasible_tier_falls_back_to_feasible_subset(self):
        response = self.calculate(
            scene_code="residential",
            transformer_capacity_kva=630,
            transformer_type="dedicated",
            fixed_load_kw=0,
            charger_powers_kw=[7, 22, 1000],
        )
        self.assertTrue(any("无法同时容纳全部" in warning for warning in response.warnings))
        for scheme in response.schemes:
            powers = {tier.charger_power_kw for tier in scheme.tiers}
            self.assertEqual(powers, {7.0, 22.0})

    def test_shared_load_exceeds_usable_capacity_returns_no_schemes(self):
        response = self.calculate(
            scene_code="mall",
            transformer_capacity_kva=100,
            transformer_type="shared",
            fixed_load_kw=80,
            charger_powers_kw=[7],
        )
        self.assertEqual(response.schemes, [])
        self.assertTrue(any("固定负荷" in warning for warning in response.warnings))

    def test_insufficient_capacity_for_one_charger(self):
        response = self.calculate(
            scene_code="mall",
            transformer_capacity_kva=80,
            transformer_type="dedicated",
            fixed_load_kw=0,
            charger_powers_kw=[480],
        )
        self.assertEqual(response.schemes, [])
        self.assertTrue(any("不足以安装 1 台" in warning for warning in response.warnings))

    def test_insufficient_capacity_for_multi_tiers(self):
        response = self.calculate(
            scene_code="mall",
            transformer_capacity_kva=20,
            transformer_type="dedicated",
            fixed_load_kw=0,
            charger_powers_kw=[60, 120],
        )
        self.assertEqual(response.schemes, [])
        self.assertTrue(any("至少 2 种功率档位" in warning for warning in response.warnings))

    def test_dedicated_with_fixed_load_rejected(self):
        with self.assertRaisesRegex(CapacityValidationError, "独立变压器场景无需填写固定负荷"):
            self.calculate(
                scene_code="residential",
                transformer_capacity_kva=630,
                transformer_type="dedicated",
                fixed_load_kw=100,
                charger_powers_kw=[7],
            )

    def test_shared_without_fixed_load_rejected(self):
        with self.assertRaisesRegex(CapacityValidationError, "非独立变压器场景必须填写"):
            self.calculate(
                scene_code="mall",
                transformer_capacity_kva=1000,
                transformer_type="shared",
                fixed_load_kw=0,
                charger_powers_kw=[7],
            )

    def test_transformer_capacity_out_of_range(self):
        with self.assertRaisesRegex(CapacityValidationError, "范围内"):
            self.calculate(
                scene_code="residential",
                transformer_capacity_kva=5,
                transformer_type="dedicated",
                fixed_load_kw=0,
                charger_powers_kw=[7],
            )

    def test_fixed_load_exceeds_transformer_rated_capacity(self):
        with self.assertRaisesRegex(CapacityValidationError, "超过变压器额定容量"):
            self.calculate(
                scene_code="mall",
                transformer_capacity_kva=100,
                transformer_type="shared",
                fixed_load_kw=100,
                charger_powers_kw=[7],
            )

    def test_invalid_charger_power(self):
        with self.assertRaisesRegex(CapacityValidationError, "单桩功率"):
            self.calculate(
                scene_code="residential",
                transformer_capacity_kva=630,
                transformer_type="dedicated",
                fixed_load_kw=0,
                charger_powers_kw=[0],
            )

    def test_more_than_three_powers_rejected(self):
        with self.assertRaisesRegex(CapacityValidationError, "最多支持 3 种"):
            self.calculate(
                scene_code="residential",
                transformer_capacity_kva=630,
                transformer_type="dedicated",
                fixed_load_kw=0,
                charger_powers_kw=[7, 11, 22, 60],
            )

    def test_duplicate_powers_rejected(self):
        with self.assertRaisesRegex(CapacityValidationError, "不能重复"):
            self.calculate(
                scene_code="residential",
                transformer_capacity_kva=630,
                transformer_type="dedicated",
                fixed_load_kw=0,
                charger_powers_kw=[7, 7],
            )

    def test_empty_powers_rejected(self):
        with self.assertRaisesRegex(CapacityValidationError, "至少输入 1 种"):
            self.calculate(
                scene_code="residential",
                transformer_capacity_kva=630,
                transformer_type="dedicated",
                fixed_load_kw=0,
                charger_powers_kw=[],
            )

    def test_parking_space_limits_single_tier(self):
        response = self.calculate(
            scene_code="residential",
            transformer_capacity_kva=630,
            transformer_type="dedicated",
            fixed_load_kw=0,
            parking_space_count=50,
            charger_powers_kw=[7],
        )
        self.assertEqual(response.inputs.parking_space_count, 50)
        self.assertEqual([item.strategy_code for item in response.schemes], ["max_count"])
        full = self.scheme(response, "max_count")
        self.assertEqual(full.installable_count, 50)
        self.assertEqual(full.parking_space_count, 50)
        self.assertEqual(full.occupied_spaces, 50)
        self.assertEqual(full.remaining_spaces, 0)
        self.assertTrue(full.parking_limited)
        self.assertIn("车位数量=50", full.steps[0].substitution)
        self.assertIn("占用车位 50/50 个", full.steps[5].result)
        self.assertIn("剩余车位 = 50 − 50 = 0", full.steps[6].substitution)
        self.assertIn("车位数量约束已生效", full.steps[5].description)

    def test_parking_space_limits_multi_tier_schemes(self):
        response = self.calculate(
            scene_code="residential",
            transformer_capacity_kva=630,
            transformer_type="dedicated",
            fixed_load_kw=0,
            parking_space_count=100,
            charger_powers_kw=[22, 7],
        )
        max_count = self.scheme(response, "max_count")
        counts = {tier.charger_power_kw: tier.count for tier in max_count.tiers}
        self.assertEqual(counts, {22.0: 1, 7.0: 99})
        self.assertEqual(max_count.installable_count, 100)
        self.assertEqual(max_count.occupied_spaces, 100)
        self.assertEqual(max_count.remaining_spaces, 0)
        self.assertTrue(max_count.parking_limited)
        max_power = self.scheme(response, "max_power")
        self.assertFalse(max_power.parking_limited)
        self.assertEqual(max_power.remaining_spaces, 100 - max_power.installable_count)
        balanced = self.scheme(response, "balanced")
        self.assertEqual(balanced.installable_count, 71)
        self.assertFalse(balanced.parking_limited)
        self.assertEqual(balanced.remaining_spaces, 29)
        for scheme in response.schemes:
            self.assertLessEqual(scheme.installable_count, 100)
            self.assertEqual(scheme.occupied_spaces, scheme.installable_count)
            self.assertEqual(scheme.remaining_spaces, 100 - scheme.installable_count)
            self.assertEqual(len(scheme.steps), 7)

    def test_tight_parking_spaces_bind_all_multi_tier_strategies(self):
        response = self.calculate(
            scene_code="residential",
            transformer_capacity_kva=630,
            transformer_type="dedicated",
            fixed_load_kw=0,
            parking_space_count=10,
            charger_powers_kw=[22, 7],
        )
        self.assertGreaterEqual(len(response.schemes), 1)
        for scheme in response.schemes:
            self.assertEqual(len(scheme.tiers), 2)
            self.assertTrue(all(tier.count >= 1 for tier in scheme.tiers))
            self.assertEqual(scheme.installable_count, 10)
            self.assertEqual(scheme.occupied_spaces, 10)
            self.assertEqual(scheme.remaining_spaces, 0)
            self.assertTrue(scheme.parking_limited)
            self.assertIn("车位数量约束已生效", scheme.steps[5].description)

    def test_parking_fallback_subset_when_spaces_less_than_tiers(self):
        response = self.calculate(
            scene_code="mall",
            transformer_capacity_kva=1000,
            transformer_type="shared",
            fixed_load_kw=300,
            parking_space_count=2,
            charger_powers_kw=[7, 22, 60],
        )
        self.assertTrue(
            any("车位数量" in warning and "未纳入" in warning for warning in response.warnings)
        )
        self.assertGreaterEqual(len(response.schemes), 1)
        for scheme in response.schemes:
            self.assertEqual(len(scheme.tiers), 2)
            self.assertEqual(scheme.installable_count, 2)
            self.assertEqual(scheme.remaining_spaces, 0)
            self.assertTrue(scheme.parking_limited)

    def test_multi_tier_parking_less_than_two_returns_no_schemes(self):
        response = self.calculate(
            scene_code="residential",
            transformer_capacity_kva=630,
            transformer_type="dedicated",
            fixed_load_kw=0,
            parking_space_count=1,
            charger_powers_kw=[22, 7],
        )
        self.assertEqual(response.schemes, [])
        self.assertTrue(
            any("车位数量 1 个不足以同时配置至少 2 种功率档位" in warning for warning in response.warnings)
        )

    def test_invalid_parking_space_count_rejected(self):
        for bad_value in (0, -5):
            with self.assertRaisesRegex(CapacityValidationError, "车位数量必须大于 0"):
                self.calculate(
                    scene_code="residential",
                    transformer_capacity_kva=630,
                    transformer_type="dedicated",
                    fixed_load_kw=0,
                    parking_space_count=bad_value,
                    charger_powers_kw=[7],
                )
        with self.assertRaisesRegex(CapacityValidationError, "车位数量不能超过"):
            self.calculate(
                scene_code="residential",
                transformer_capacity_kva=630,
                transformer_type="dedicated",
                fixed_load_kw=0,
                parking_space_count=100001,
                charger_powers_kw=[7],
            )

    def test_invalid_override_rejected(self):
        with self.assertRaisesRegex(CapacityValidationError, "同时系数"):
            self.calculate(
                scene_code="residential",
                transformer_capacity_kva=630,
                transformer_type="dedicated",
                fixed_load_kw=0,
                charger_powers_kw=[7],
                simultaneity_factor=1.2,
            )


if __name__ == "__main__":
    unittest.main()
