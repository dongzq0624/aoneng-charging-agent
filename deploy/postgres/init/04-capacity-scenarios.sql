-- 充电桩容量测算场景参数配置表
CREATE TABLE IF NOT EXISTS capacity_scenario_configs (
    code VARCHAR(50) PRIMARY KEY,
    name VARCHAR(80) NOT NULL,
    description VARCHAR(300) NOT NULL,
    simultaneity_factor DECIMAL(5, 4) NOT NULL CHECK (simultaneity_factor > 0 AND simultaneity_factor <= 1),
    power_factor DECIMAL(5, 4) NOT NULL CHECK (power_factor > 0 AND power_factor <= 1),
    load_rate DECIMAL(5, 4) NOT NULL CHECK (load_rate > 0 AND load_rate <= 1),
    charger_efficiency DECIMAL(5, 4) NOT NULL CHECK (charger_efficiency > 0 AND charger_efficiency <= 1),
    fixed_load_power_factor DECIMAL(5, 4) NOT NULL DEFAULT 0.9 CHECK (fixed_load_power_factor > 0 AND fixed_load_power_factor <= 1),
    default_charger_power_kw DECIMAL(8, 2) NOT NULL CHECK (default_charger_power_kw > 0),
    min_transformer_kva DECIMAL(10, 2) NOT NULL DEFAULT 10 CHECK (min_transformer_kva > 0),
    max_transformer_kva DECIMAL(10, 2) NOT NULL DEFAULT 100000 CHECK (max_transformer_kva >= min_transformer_kva),
    sort_order INTEGER NOT NULL DEFAULT 0,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO capacity_scenario_configs (
    code, name, description, simultaneity_factor, power_factor, load_rate,
    charger_efficiency, fixed_load_power_factor, default_charger_power_kw,
    min_transformer_kva, max_transformer_kva, sort_order, enabled
) VALUES
(
    'residential', '小区', '住宅小区私家车位与地库充电场景，夜间集中充电，同时系数适中。',
    0.60, 0.95, 0.80, 0.95, 0.90, 7, 10, 50000, 1, TRUE
),
(
    'mall', '商场', '商业综合体与商场停车场充电场景，负荷波动较大，单桩以交流或小功率直流为主。',
    0.55, 0.92, 0.80, 0.95, 0.90, 7, 10, 50000, 2, TRUE
),
(
    'public_station', '公共充电站', '城市公共充电站场景，直流快充为主，车辆周转率高。',
    0.70, 0.95, 0.85, 0.96, 0.90, 60, 10, 100000, 3, TRUE
),
(
    'highway', '高速公路', '高速服务区充电场景，节假日集中充电特征明显，同时系数较高。',
    0.80, 0.95, 0.85, 0.96, 0.90, 120, 10, 100000, 4, TRUE
)
ON CONFLICT (code) DO NOTHING;
