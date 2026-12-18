from dataclasses import dataclass
from decimal import Decimal, ROUND_FLOOR, ROUND_HALF_UP, InvalidOperation
from itertools import combinations

from app.core.exceptions import ApplicationError

from .schemas import (
    BaseCapacitySummary,
    CalculationStep,
    CapacityCalculationRequest,
    CapacityCalculationResponse,
    CapacityInputSummary,
    CapacityParameters,
    CapacityScheme,
    ScenarioConfigResponse,
    SchemeTier,
)


class CapacityValidationError(ApplicationError):
    status_code = 422
    code = "CAPACITY_VALIDATION_ERROR"

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


@dataclass
class TierDemand:
    power_kw: Decimal
    unit_capacity_kva: Decimal


@dataclass
class StrategyResult:
    code: str
    name: str
    description: str
    counts: list[int]
    parking_limited: bool = False


RESERVE_RATIO = Decimal("0.80")
EPSILON = Decimal("0.000000001")


def _decimal(value: float | int | str) -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise CapacityValidationError("参数格式不正确，请输入有效数字") from exc


def _round(value: Decimal, places: int = 2) -> float:
    quant = Decimal("1").scaleb(-places)
    return float(value.quantize(quant, rounding=ROUND_HALF_UP))


def _fmt(value: Decimal, places: int = 2) -> str:
    quant = Decimal("1").scaleb(-places)
    return f"{value.quantize(quant, rounding=ROUND_HALF_UP):f}"


def _floor(value: Decimal) -> int:
    return int(value.to_integral_value(rounding=ROUND_FLOOR))


def _fits(demand: Decimal, capacity: Decimal) -> bool:
    return demand <= capacity + EPSILON


def calculate_capacity(
    request: CapacityCalculationRequest,
    scene: ScenarioConfigResponse,
) -> CapacityCalculationResponse:
    transformer_capacity = _decimal(request.transformer_capacity_kva)
    fixed_load_kw = _decimal(request.fixed_load_kw or 0)
    min_kva = _decimal(scene.min_transformer_kva)
    max_kva = _decimal(scene.max_transformer_kva)

    if transformer_capacity <= 0:
        raise CapacityValidationError("变压器容量必须大于 0 kVA")
    if transformer_capacity < min_kva or transformer_capacity > max_kva:
        raise CapacityValidationError(
            f"{scene.name}场景变压器容量需在 {_fmt(min_kva, 0)} ~ {_fmt(max_kva, 0)} kVA 范围内"
        )
    if fixed_load_kw < 0:
        raise CapacityValidationError("固定负荷不能为负数")
    if request.transformer_type == "dedicated" and fixed_load_kw > 0:
        raise CapacityValidationError("独立变压器场景无需填写固定负荷，请将其设为 0 或切换为非独立变压器")
    if request.transformer_type == "shared" and fixed_load_kw <= 0:
        raise CapacityValidationError("非独立变压器场景必须填写大于 0 的固定负荷")

    parking_spaces = request.parking_space_count
    if parking_spaces is not None:
        if isinstance(parking_spaces, bool) or int(parking_spaces) != parking_spaces:
            raise CapacityValidationError("车位数量必须为整数")
        if parking_spaces <= 0:
            raise CapacityValidationError("车位数量必须大于 0")
        if parking_spaces > 100000:
            raise CapacityValidationError("车位数量不能超过 100000 个")

    powers_value = request.charger_powers_kw or []
    if not powers_value:
        raise CapacityValidationError("至少输入 1 种充电桩功率档位")
    if len(powers_value) > 3:
        raise CapacityValidationError("最多支持 3 种不同功率档位的充电桩")
    powers: list[Decimal] = []
    for item in powers_value:
        power = _decimal(item)
        if power <= 0:
            raise CapacityValidationError("单桩功率必须大于 0 kW")
        if power > 5000:
            raise CapacityValidationError("单桩功率不能超过 5000 kW")
        powers.append(power)
    if len(set(powers)) != len(powers):
        raise CapacityValidationError("功率档位不能重复，请删除重复的功率值")
    powers.sort(reverse=True)

    simultaneity = _override(
        request.simultaneity_factor,
        _decimal(scene.simultaneity_factor),
        "同时系数",
        Decimal("0"),
        Decimal("1"),
        include_lower=False,
    )
    power_factor = _override(
        request.power_factor,
        _decimal(scene.power_factor),
        "功率因数",
        Decimal("0.7"),
        Decimal("1"),
    )
    load_rate = _override(
        request.load_rate,
        _decimal(scene.load_rate),
        "负荷率上限",
        Decimal("0"),
        Decimal("1"),
        include_lower=False,
    )
    efficiency = _override(
        request.charger_efficiency,
        _decimal(scene.charger_efficiency),
        "充电桩效率",
        Decimal("0.7"),
        Decimal("1"),
    )
    fixed_power_factor = _decimal(scene.fixed_load_power_factor)

    usable_capacity = transformer_capacity * load_rate
    if request.transformer_type == "dedicated":
        fixed_capacity = Decimal("0")
    else:
        fixed_capacity = fixed_load_kw / fixed_power_factor
        if fixed_capacity > transformer_capacity:
            raise CapacityValidationError(
                f"固定负荷 {_fmt(fixed_load_kw)} kW 折算容量 {_fmt(fixed_capacity)} kVA "
                f"已超过变压器额定容量 {_fmt(transformer_capacity)} kVA，请检查输入"
            )

    available_capacity = max(usable_capacity - fixed_capacity, Decimal("0"))
    all_tiers = [_build_tier(power, simultaneity, efficiency, power_factor) for power in powers]

    warnings: list[str] = []
    if request.transformer_type == "shared" and fixed_capacity > usable_capacity:
        warnings.append(
            f"固定负荷占用容量 {_fmt(fixed_capacity)} kVA 已超过按负荷率上限折算的可用容量 "
            f"{_fmt(usable_capacity)} kVA，当前无法安装充电桩。"
        )

    selected_tiers = _select_feasible_tiers(
        all_tiers, available_capacity, parking_spaces, warnings
    )
    schemes: list[CapacityScheme] = []
    if selected_tiers:
        strategy_results = _generate_strategies(
            selected_tiers, available_capacity, parking_spaces
        )
        seen: set[tuple[int, ...]] = set()
        unique_results: list[StrategyResult] = []
        for item in strategy_results:
            signature = tuple(item.counts)
            if signature in seen:
                continue
            seen.add(signature)
            unique_results.append(item)

        if unique_results:
            recommended_code = "balanced" if any(
                item.code == "balanced" for item in unique_results
            ) else ("max_count" if any(
                item.code == "max_count" for item in unique_results
            ) else unique_results[0].code)
            for strategy in unique_results:
                schemes.append(
                    _build_scheme(
                        scene=scene,
                        request=request,
                        strategy=strategy,
                        recommended=strategy.code == recommended_code,
                        tiers=selected_tiers,
                        transformer_capacity=transformer_capacity,
                        usable_capacity=usable_capacity,
                        fixed_capacity=fixed_capacity,
                        available_capacity=available_capacity,
                        simultaneity=simultaneity,
                        power_factor=power_factor,
                        load_rate=load_rate,
                        efficiency=efficiency,
                        fixed_power_factor=fixed_power_factor,
                        parking_spaces=parking_spaces,
                    )
                )
        else:
            warnings.append("当前容量条件下未生成可同时配置多种功率档位的方案。")

    if not schemes and not any("不足以" in item for item in warnings):
        if len(all_tiers) >= 2:
            if parking_spaces is not None and parking_spaces < 2:
                warnings.append(
                    f"车位数量 {parking_spaces} 个不足以同时配置至少 2 种功率档位"
                    "（每台充电桩按占用 1 个车位计），无法生成多档位配置方案。"
                )
            else:
                min_multi = min(
                    (all_tiers[i].unit_capacity_kva + all_tiers[j].unit_capacity_kva)
                    for i, j in combinations(range(len(all_tiers)), 2)
                )
                warnings.append(
                    f"可用容量 {_fmt(available_capacity)} kVA 不足以同时安装至少 2 种功率档位"
                    f"（最小组合需 {_fmt(min_multi)} kVA），无法生成多档位配置方案。"
                )
        else:
            need = all_tiers[0].unit_capacity_kva
            warnings.append(
                f"可用容量 {_fmt(available_capacity)} kVA 不足以安装 1 台 "
                f"{_fmt(all_tiers[0].power_kw)} kW 充电桩（单台等效需求 {_fmt(need)} kVA）。"
            )

    assumptions = [
        "多档位方案要求纳入配置的每个功率档位至少安装 1 台，以体现同一场景多种功率档位同时配置。",
        "当可用容量不足以同时容纳全部所选档位时，优先选择可容纳档位数最多的功率组合，并在警告中说明。",
        "按 1 台充电桩占用 1 个车位计；如填写车位数量，则同一方案的充电桩总台数不得超过可用车位数量。",
        "单桩按额定功率运行并计入安装容量，各档位统一按场景同时系数折减。",
        "固定负荷按 kW 输入，并使用配置的固定负荷功率因数折算为视在容量 kVA。",
        "预留扩容方案仅使用 80% 的充电桩可用容量，按均衡方式配置多档位，预留约 20% 扩容裕量。",
        "未计入谐波治理、无功补偿、线路损耗及工程实施余量，落地前需由电气设计复核。",
    ]

    return CapacityCalculationResponse(
        scene=scene,
        inputs=CapacityInputSummary(
            transformer_capacity_kva=_round(transformer_capacity),
            transformer_type=request.transformer_type,
            fixed_load_kw=_round(fixed_load_kw),
            parking_space_count=parking_spaces,
            charger_powers_kw=[_round(power) for power in powers],
        ),
        parameters=CapacityParameters(
            simultaneity_factor=_round(simultaneity, 4),
            power_factor=_round(power_factor, 4),
            load_rate=_round(load_rate, 4),
            charger_efficiency=_round(efficiency, 4),
            fixed_load_power_factor=_round(fixed_power_factor, 4),
        ),
        base_capacity=BaseCapacitySummary(
            transformer_capacity_kva=_round(transformer_capacity),
            usable_capacity_kva=_round(usable_capacity),
            fixed_load_capacity_kva=_round(fixed_capacity),
            available_capacity_kva=_round(available_capacity),
        ),
        schemes=schemes,
        warnings=warnings,
        assumptions=assumptions,
    )


def _build_tier(
    power: Decimal,
    simultaneity: Decimal,
    efficiency: Decimal,
    power_factor: Decimal,
) -> TierDemand:
    unit_capacity = power * simultaneity / (efficiency * power_factor)
    return TierDemand(power_kw=power, unit_capacity_kva=unit_capacity)


def _select_feasible_tiers(
    all_tiers: list[TierDemand],
    available_capacity: Decimal,
    parking_spaces: int | None,
    warnings: list[str],
) -> list[TierDemand]:
    if not all_tiers:
        return []
    if len(all_tiers) == 1:
        return all_tiers if _fits(all_tiers[0].unit_capacity_kva, available_capacity) else []

    all_demand = sum(tier.unit_capacity_kva for tier in all_tiers)
    space_allows_all = parking_spaces is None or parking_spaces >= len(all_tiers)
    if _fits(all_demand, available_capacity) and space_allows_all:
        return all_tiers

    candidates: list[list[TierDemand]] = []
    for size in range(len(all_tiers), 1, -1):
        for subset in combinations(all_tiers, size):
            if parking_spaces is not None and size > parking_spaces:
                continue
            demand = sum(tier.unit_capacity_kva for tier in subset)
            if _fits(demand, available_capacity):
                candidates.append(list(subset))
    if not candidates:
        return []
    candidates.sort(
        key=lambda subset: (
            len(subset),
            sum(tier.power_kw for tier in subset),
        ),
        reverse=True,
    )
    selected = candidates[0]
    selected_powers = "、".join(f"{_fmt(tier.power_kw)} kW" for tier in selected)
    excluded_powers = "、".join(
        f"{_fmt(tier.power_kw)} kW"
        for tier in all_tiers
        if tier not in selected
    )
    warnings.append(
        f"可用容量或车位数量无法同时容纳全部所选功率档位，已优先按可容纳的最多档位组合"
        f"（{selected_powers}）生成方案，未纳入：{excluded_powers}。"
    )
    return selected


def _generate_strategies(
    tiers: list[TierDemand],
    available_capacity: Decimal,
    parking_spaces: int | None,
) -> list[StrategyResult]:
    results: list[StrategyResult] = []
    if len(tiers) == 1:
        unit = tiers[0].unit_capacity_kva
        capacity_count = _floor(available_capacity / unit)
        full_count = min(capacity_count, parking_spaces) if parking_spaces is not None else capacity_count
        if full_count >= 1:
            results.append(
                StrategyResult(
                    code="max_count",
                    name="满容量方案",
                    description="在容量与车位允许范围内按 100% 充电桩可用容量配置单档位充电桩，获得最大安装台数。",
                    counts=[full_count],
                    parking_limited=parking_spaces is not None and capacity_count > parking_spaces,
                )
            )
        reserve_target = available_capacity * RESERVE_RATIO
        capacity_reserve_count = _floor(reserve_target / unit)
        reserve_count = (
            min(capacity_reserve_count, parking_spaces)
            if parking_spaces is not None
            else capacity_reserve_count
        )
        if 1 <= reserve_count < full_count:
            results.append(
                StrategyResult(
                    code="reserve",
                    name="预留扩容方案",
                    description="按约 80% 可用容量配置单档位充电桩，预留约 20% 扩容裕量。",
                    counts=[reserve_count],
                    parking_limited=(
                        parking_spaces is not None
                        and capacity_reserve_count > parking_spaces
                    ),
                )
            )
        return results

    base_counts = [1] * len(tiers)
    base_demand = sum(tier.unit_capacity_kva for tier in tiers)
    if not _fits(base_demand, available_capacity):
        return results
    if parking_spaces is not None and parking_spaces < len(tiers):
        return results

    smallest_index = len(tiers) - 1
    largest_index = 0
    tier_count = len(tiers)

    max_count_counts = list(base_counts)
    reserved_others = sum(
        tiers[index].unit_capacity_kva
        for index in range(tier_count)
        if index != smallest_index
    )
    remaining = available_capacity - reserved_others
    capacity_smallest = _floor(remaining / tiers[smallest_index].unit_capacity_kva)
    if parking_spaces is not None:
        allowed_smallest = parking_spaces - (tier_count - 1)
        smallest_count = min(capacity_smallest, allowed_smallest)
    else:
        smallest_count = capacity_smallest
    if smallest_count >= 1:
        max_count_counts[smallest_index] = smallest_count
        results.append(
            StrategyResult(
                code="max_count",
                name="台数优先方案",
                description="各功率档位至少 1 台，优先用最小功率档位填满可用容量与可用车位，获得最多充电桩台数。",
                counts=max_count_counts,
                parking_limited=(
                    parking_spaces is not None
                    and capacity_smallest + tier_count - 1 > parking_spaces
                ),
            )
        )

    max_power_counts = list(base_counts)
    reserved_others = sum(
        tiers[index].unit_capacity_kva
        for index in range(tier_count)
        if index != largest_index
    )
    remaining = available_capacity - reserved_others
    capacity_largest = _floor(remaining / tiers[largest_index].unit_capacity_kva)
    if parking_spaces is not None:
        allowed_largest = parking_spaces - (tier_count - 1)
        largest_count = min(capacity_largest, allowed_largest)
    else:
        largest_count = capacity_largest
    if largest_count >= 1:
        max_power_counts[largest_index] = largest_count
        results.append(
            StrategyResult(
                code="max_power",
                name="功率优先方案",
                description="各功率档位至少 1 台，优先配置大功率档位，在容量与车位约束内获得最高装机功率与快充能力。",
                counts=max_power_counts,
                parking_limited=(
                    parking_spaces is not None
                    and capacity_largest + tier_count - 1 > parking_spaces
                ),
            )
        )

    balanced_counts = _allocate_balanced(tiers, available_capacity)
    if balanced_counts is not None:
        parking_limited = False
        if parking_spaces is not None and sum(balanced_counts) > parking_spaces:
            balanced_counts = _reduce_to_total(tiers, balanced_counts, parking_spaces)
            parking_limited = True
        if balanced_counts is not None:
            results.append(
                StrategyResult(
                    code="balanced",
                    name="均衡配置方案",
                    description="各功率档位均至少 1 台，先满足基础配置，再按等容量份额分配剩余容量，兼顾快充能力与安装台数。",
                    counts=balanced_counts,
                    parking_limited=parking_limited,
                )
            )

    reserve_target = available_capacity * RESERVE_RATIO
    if _fits(base_demand, reserve_target):
        reserve_counts = _allocate_balanced(tiers, reserve_target)
        if reserve_counts is not None:
            parking_limited = False
            if parking_spaces is not None and sum(reserve_counts) > parking_spaces:
                reserve_counts = _reduce_to_total(tiers, reserve_counts, parking_spaces)
                parking_limited = True
            if reserve_counts is not None:
                results.append(
                    StrategyResult(
                        code="reserve",
                        name="预留扩容方案",
                        description="仅使用约 80% 的充电桩可用容量按均衡方式配置多档位，预留约 20% 扩容裕量，适合分期建设。",
                        counts=reserve_counts,
                        parking_limited=parking_limited,
                    )
                )

    return results


def _reduce_to_total(
    tiers: list[TierDemand],
    counts: list[int],
    target_total: int,
) -> list[int] | None:
    if target_total < len(tiers):
        return None
    reduced = list(counts)
    while sum(reduced) > target_total:
        candidate_indexes = [
            index for index in range(len(reduced)) if reduced[index] > 1
        ]
        if not candidate_indexes:
            return None
        reduce_index = max(
            candidate_indexes,
            key=lambda index: (reduced[index], tiers[index].unit_capacity_kva),
        )
        reduced[reduce_index] -= 1
    return reduced


def _allocate_balanced(
    tiers: list[TierDemand],
    capacity_budget: Decimal,
) -> list[int] | None:
    base_counts = [1] * len(tiers)
    base_demand = sum(tier.unit_capacity_kva for tier in tiers)
    if not _fits(base_demand, capacity_budget):
        return None
    remaining = capacity_budget - base_demand
    share = remaining / Decimal(len(tiers))
    counts = list(base_counts)
    for index, tier in enumerate(tiers):
        extra = _floor(share / tier.unit_capacity_kva)
        counts[index] += max(extra, 0)
    used = sum(
        Decimal(counts[index]) * tiers[index].unit_capacity_kva
        for index in range(len(tiers))
    )
    leftover = capacity_budget - used
    smallest_index = len(tiers) - 1
    if leftover > 0:
        extra_smallest = _floor(leftover / tiers[smallest_index].unit_capacity_kva)
        counts[smallest_index] += max(extra_smallest, 0)
    return counts


def _build_scheme(
    *,
    scene: ScenarioConfigResponse,
    request: CapacityCalculationRequest,
    strategy: StrategyResult,
    recommended: bool,
    tiers: list[TierDemand],
    transformer_capacity: Decimal,
    usable_capacity: Decimal,
    fixed_capacity: Decimal,
    available_capacity: Decimal,
    simultaneity: Decimal,
    power_factor: Decimal,
    load_rate: Decimal,
    efficiency: Decimal,
    fixed_power_factor: Decimal,
    parking_spaces: int | None,
) -> CapacityScheme:
    scheme_tiers: list[SchemeTier] = []
    total_demand = Decimal("0")
    installed_power = Decimal("0")
    total_count = 0
    for tier, count in zip(tiers, strategy.counts):
        demand = tier.unit_capacity_kva * count
        total_demand += demand
        installed_power += tier.power_kw * count
        total_count += count
        scheme_tiers.append(
            SchemeTier(
                charger_power_kw=_round(tier.power_kw),
                unit_required_capacity_kva=_round(tier.unit_capacity_kva, 4),
                count=count,
                demand_capacity_kva=_round(demand),
            )
        )
    remaining_capacity = max(available_capacity - total_demand, Decimal("0"))
    capacity_utilization = (
        total_demand / available_capacity * Decimal("100")
        if available_capacity > 0
        else Decimal("0")
    )
    transformer_load_rate = (
        (fixed_capacity + total_demand) / transformer_capacity * Decimal("100")
    )

    steps = _build_steps(
        scene=scene,
        request=request,
        strategy=strategy,
        scheme_tiers=scheme_tiers,
        tiers=tiers,
        total_count=total_count,
        total_demand=total_demand,
        installed_power=installed_power,
        remaining_capacity=remaining_capacity,
        capacity_utilization=capacity_utilization,
        transformer_load_rate=transformer_load_rate,
        transformer_capacity=transformer_capacity,
        usable_capacity=usable_capacity,
        fixed_capacity=fixed_capacity,
        available_capacity=available_capacity,
        simultaneity=simultaneity,
        power_factor=power_factor,
        load_rate=load_rate,
        efficiency=efficiency,
        fixed_power_factor=fixed_power_factor,
        parking_spaces=parking_spaces,
        parking_limited=strategy.parking_limited,
    )

    remaining_spaces = parking_spaces - total_count if parking_spaces is not None else None

    return CapacityScheme(
        strategy_code=strategy.code,
        strategy_name=strategy.name,
        description=strategy.description,
        recommended=recommended,
        tiers=scheme_tiers,
        installable_count=total_count,
        installed_power_kw=_round(installed_power),
        total_charger_demand_kva=_round(total_demand),
        remaining_capacity_kva=_round(remaining_capacity),
        capacity_utilization_percent=_round(capacity_utilization),
        transformer_load_rate_percent=_round(transformer_load_rate),
        parking_space_count=parking_spaces,
        occupied_spaces=total_count,
        remaining_spaces=remaining_spaces,
        parking_limited=strategy.parking_limited,
        steps=steps,
    )


def _build_steps(
    *,
    scene: ScenarioConfigResponse,
    request: CapacityCalculationRequest,
    strategy: StrategyResult,
    scheme_tiers: list[SchemeTier],
    tiers: list[TierDemand],
    total_count: int,
    total_demand: Decimal,
    installed_power: Decimal,
    remaining_capacity: Decimal,
    capacity_utilization: Decimal,
    transformer_load_rate: Decimal,
    transformer_capacity: Decimal,
    usable_capacity: Decimal,
    fixed_capacity: Decimal,
    available_capacity: Decimal,
    simultaneity: Decimal,
    power_factor: Decimal,
    load_rate: Decimal,
    efficiency: Decimal,
    fixed_power_factor: Decimal,
    parking_spaces: int | None,
    parking_limited: bool,
) -> list[CalculationStep]:
    fixed_formula = (
        "S_fixed = 0（独立变压器无固定负荷）"
        if request.transformer_type == "dedicated"
        else "S_fixed = P_fixed ÷ cosφ_fixed"
    )
    fixed_substitution = (
        "固定负荷 P_fixed = 0 kW"
        if request.transformer_type == "dedicated"
        else f"= {_fmt(_decimal(request.fixed_load_kw))} kW ÷ {_fmt(fixed_power_factor)}"
    )
    fixed_description = (
        "独立变压器为充电桩专用，不扣减其他固定负荷。"
        if request.transformer_type == "dedicated"
        else "非独立变压器需先扣除现有固定负荷占用的视在容量，再测算充电桩可用容量。"
    )

    unit_formula_parts = [
        f"{_fmt(tier.power_kw)} kW 档位 = {_fmt(tier.power_kw)} × {_fmt(simultaneity)} "
        f"÷ ({_fmt(efficiency)} × {_fmt(power_factor)}) = {_fmt(tier.unit_capacity_kva, 4)} kVA/台"
        for tier in tiers
    ]
    allocation_substitution = "；".join(
        f"{_fmt(_decimal(item.charger_power_kw))} kW × {item.count} 台" for item in scheme_tiers
    )
    demand_sum_substitution = " + ".join(
        f"{_fmt(_decimal(item.charger_power_kw))} × {item.count} × "
        f"{_fmt(_decimal(item.unit_required_capacity_kva), 4)}"
        for item in scheme_tiers
    )

    return [
        CalculationStep(
            order=1,
            title="读取场景计算参数",
            formula="Kx = 同时系数，cosφ = 功率因数，β = 负荷率上限，η = 充电桩效率",
            substitution=(
                f"场景：{scene.name}；Kx={_fmt(simultaneity)}，cosφ={_fmt(power_factor)}，"
                f"β={_fmt(load_rate)}，η={_fmt(efficiency)}，cosφ_fixed={_fmt(fixed_power_factor)}，"
                f"车位数量={parking_spaces if parking_spaces is not None else '未限制'}"
            ),
            result=f"{scene.name}场景参数已加载",
            description="参数来自场景配置表，可使用本次高级参数覆盖，也可通过配置接口持久化调整。",
        ),
        CalculationStep(
            order=2,
            title="计算变压器可用容量",
            formula="S_usable = S_T × β",
            substitution=f"= {_fmt(transformer_capacity)} kVA × {_fmt(load_rate)}",
            result=_fmt(usable_capacity),
            unit="kVA",
            description="按负荷率上限预留安全裕量，避免变压器长期满载或过载运行。",
        ),
        CalculationStep(
            order=3,
            title="计算固定负荷占用容量",
            formula=fixed_formula,
            substitution=fixed_substitution,
            result=_fmt(fixed_capacity),
            unit="kVA",
            description=fixed_description,
        ),
        CalculationStep(
            order=4,
            title="计算可用于充电桩的容量",
            formula="S_available = max(S_usable − S_fixed, 0)",
            substitution=f"= max({_fmt(usable_capacity)} − {_fmt(fixed_capacity)}, 0)",
            result=_fmt(available_capacity),
            unit="kVA",
            description="扣除固定负荷后，可作为充电桩安装的剩余可用视在容量。",
        ),
        CalculationStep(
            order=5,
            title="计算各功率档位单台等效需求容量",
            formula="S_unit,i = P_i × Kx ÷ (η × cosφ)",
            substitution="；".join(unit_formula_parts),
            result=f"共 {len(tiers)} 个功率档位",
            unit=None,
            description="将每个档位的单桩额定功率按充电效率与功率因数折算为视在功率，并乘以同时系数得到等效需求容量。",
        ),
        CalculationStep(
            order=6,
            title=f"{strategy.name}：确定各档位安装台数",
            formula=(
                "n_i ≥ 1（每个档位至少 1 台），Σ n_i × S_unit,i ≤ S_available"
                + (f"，Σ n_i ≤ {parking_spaces}（车位数量）" if parking_spaces is not None else "")
            ),
            substitution=allocation_substitution,
            result=(
                f"共 {total_count} 台"
                + (f"，占用车位 {total_count}/{parking_spaces} 个" if parking_spaces is not None else "")
            ),
            unit=None,
            description=strategy.description
            + (" 车位数量约束已生效，台数已按车位上限缩减。" if parking_limited else ""),
        ),
        CalculationStep(
            order=7,
            title="投运后容量与车位校核",
            formula=(
                "S_charger = Σ n_i × S_unit,i；U = (S_fixed + S_charger) ÷ S_T × 100%；"
                "剩余车位 = 车位数量 − 总台数"
            ),
            substitution=(
                f"S_charger = {demand_sum_substitution} = {_fmt(total_demand)} kVA；"
                f"U = ({_fmt(fixed_capacity)} + {_fmt(total_demand)}) ÷ "
                f"{_fmt(transformer_capacity)} × 100%"
                + (
                    f"；剩余车位 = {parking_spaces} − {total_count} = {parking_spaces - total_count}"
                    if parking_spaces is not None
                    else "；未设置车位数量限制"
                )
            ),
            result=(
                f"{total_count} 台，变压器负载率 {_fmt(transformer_load_rate)}%"
                + (
                    f"，占用车位 {total_count}/{parking_spaces} 个"
                    if parking_spaces is not None
                    else ""
                )
            ),
            unit=None,
            description=(
                f"装机功率 {_fmt(installed_power)} kW，投运后充电负荷 {_fmt(total_demand)} kVA，"
                f"剩余容量 {_fmt(remaining_capacity)} kVA，可用容量利用率 {_fmt(capacity_utilization)}%。"
                + (
                    f"已占用车位 {total_count} 个，剩余车位 {parking_spaces - total_count} 个。"
                    if parking_spaces is not None
                    else ""
                )
                + (" 车位数量约束生效。" if parking_limited else "")
            ),
        ),
    ]


def _override(
    value: float | None,
    default: Decimal,
    label: str,
    minimum: Decimal,
    maximum: Decimal,
    include_lower: bool = True,
) -> Decimal:
    if value is None:
        return default
    decimal_value = _decimal(value)
    lower_ok = decimal_value >= minimum if include_lower else decimal_value > minimum
    if not lower_ok or decimal_value > maximum:
        if include_lower:
            raise CapacityValidationError(
                f"{label}需在 {_fmt(minimum)} ~ {_fmt(maximum)} 之间"
            )
        raise CapacityValidationError(f"{label}需大于 {_fmt(minimum)} 且不超过 {_fmt(maximum)}")
    return decimal_value
