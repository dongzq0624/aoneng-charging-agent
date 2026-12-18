-- 充电桩智能服务 Agent 一期业务表结构与演示种子数据

CREATE TABLE IF NOT EXISTS app_metadata (
    key VARCHAR(100) PRIMARY KEY,
    value TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO app_metadata(key, value)
VALUES ('schema', 'charging-agent-phase1')
ON CONFLICT (key) DO NOTHING;

CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    username VARCHAR(80) NOT NULL UNIQUE,
    email VARCHAR(160) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    display_name VARCHAR(100),
    status VARCHAR(30) NOT NULL DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS charger_models (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    model_code VARCHAR(80) NOT NULL UNIQUE,
    category VARCHAR(30) NOT NULL,
    rated_power_kw DECIMAL(8, 2) NOT NULL,
    connector_types TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    input_voltage VARCHAR(120) NOT NULL,
    phases VARCHAR(50) NOT NULL,
    ip_rating VARCHAR(30),
    dimensions VARCHAR(120),
    weight_kg DECIMAL(8, 2),
    features TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    scenarios VARCHAR(300),
    reference_price DECIMAL(14, 2),
    description TEXT,
    datasheet_name VARCHAR(300),
    image_url TEXT,
    status VARCHAR(30) NOT NULL DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
);

CREATE TABLE IF NOT EXISTS stations (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    city VARCHAR(80) NOT NULL,
    address VARCHAR(300) NOT NULL,
    longitude DECIMAL(10, 6),
    latitude DECIMAL(10, 6),
    operator VARCHAR(120),
    open_hours VARCHAR(120) NOT NULL DEFAULT '00:00-24:00',
    status VARCHAR(30) NOT NULL DEFAULT 'open',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS chargers (
    id BIGSERIAL PRIMARY KEY,
    station_id BIGINT NOT NULL REFERENCES stations(id),
    charger_code VARCHAR(80) NOT NULL UNIQUE,
    model_id BIGINT REFERENCES charger_models(id),
    connector_type VARCHAR(50) NOT NULL,
    max_power_kw DECIMAL(8, 2) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'idle',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_chargers_status
        CHECK (status IN ('idle', 'charging', 'fault', 'offline'))
);

CREATE TABLE IF NOT EXISTS tariffs (
    id BIGSERIAL PRIMARY KEY,
    station_id BIGINT NOT NULL REFERENCES stations(id),
    period VARCHAR(30) NOT NULL,
    time_range VARCHAR(120) NOT NULL,
    electricity_fee DECIMAL(10, 4) NOT NULL,
    service_fee DECIMAL(10, 4) NOT NULL,
    effective_from DATE NOT NULL DEFAULT CURRENT_DATE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_tariffs_period
        CHECK (period IN ('peak', 'flat', 'valley'))
);

CREATE TABLE IF NOT EXISTS fault_codes (
    id BIGSERIAL PRIMARY KEY,
    code VARCHAR(40) NOT NULL,
    model_id BIGINT REFERENCES charger_models(id),
    title VARCHAR(200) NOT NULL,
    cause TEXT NOT NULL,
    suggestion TEXT NOT NULL,
    severity VARCHAR(30) NOT NULL DEFAULT 'medium',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (code, model_id)
);

CREATE TABLE IF NOT EXISTS fault_tickets (
    id BIGSERIAL PRIMARY KEY,
    ticket_no VARCHAR(60) NOT NULL UNIQUE,
    user_id BIGINT NOT NULL,
    station_id BIGINT REFERENCES stations(id),
    charger_id BIGINT REFERENCES chargers(id),
    model_id BIGINT REFERENCES charger_models(id),
    station_name VARCHAR(200),
    charger_code VARCHAR(80),
    fault_code VARCHAR(40),
    symptom TEXT NOT NULL,
    contact_phone VARCHAR(40),
    status VARCHAR(30) NOT NULL DEFAULT 'submitted',
    priority VARCHAR(20) NOT NULL DEFAULT 'medium',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_fault_tickets_status
        CHECK (status IN ('submitted', 'processing', 'resolved', 'closed'))
);

CREATE INDEX IF NOT EXISTS idx_chargers_station ON chargers(station_id);
CREATE INDEX IF NOT EXISTS idx_tariffs_station ON tariffs(station_id);
CREATE INDEX IF NOT EXISTS idx_fault_tickets_user ON fault_tickets(user_id, created_at DESC);

-- ===== 演示用户 =====
INSERT INTO users (id, username, email, password_hash, display_name)
VALUES (1, 'aoneng', 'aoneng@example.com', 'demo-password-hash', '昂能车主')
ON CONFLICT (id) DO NOTHING;

-- ===== 充电站种子数据 =====
INSERT INTO stations (
    id, name, city, address, longitude, latitude, operator, open_hours, status
) VALUES
(1, '奥能电源·滨江科技园站', '杭州', '杭州市滨江区科技大道 88 号地下停车场 B1', 120.212400, 30.208500, '奥能电源', '00:00-24:00', 'open'),
(2, '奥能电源·万象城公共站', '杭州', '杭州市上城区富春路 701 号万象城停车场 P2', 120.201300, 30.251800, '奥能电源', '07:00-23:00', 'open'),
(3, '奥能电源·高铁东站快充站', '杭州', '杭州市上城区东宁路 1 号东广场公交停车场', 120.241800, 30.291400, '奥能电源', '00:00-24:00', 'open')
ON CONFLICT (id) DO NOTHING;

-- ===== 充电桩设备种子数据 =====
INSERT INTO chargers (
    id, station_id, charger_code, model_id, connector_type, max_power_kw, status
) VALUES
(1, 1, 'AN-BJ-01', NULL, 'GB/T 交流', 22.00, 'idle'),
(2, 1, 'AN-BJ-02', NULL, 'GB/T 交流', 22.00, 'charging'),
(3, 1, 'AN-BJ-03', NULL, 'GB/T 直流', 60.00, 'idle'),
(4, 1, 'AN-BJ-04', NULL, 'GB/T 直流', 120.00, 'idle'),
(5, 2, 'AN-WXC-01', NULL, 'GB/T 直流', 60.00, 'idle'),
(6, 2, 'AN-WXC-02', NULL, 'GB/T 直流', 120.00, 'charging'),
(7, 2, 'AN-WXC-03', NULL, 'GB/T 直流', 120.00, 'fault'),
(8, 2, 'AN-WXC-04', NULL, 'GB/T 交流', 22.00, 'offline'),
(9, 3, 'AN-HZD-01', NULL, 'GB/T 直流', 120.00, 'idle'),
(10, 3, 'AN-HZD-02', NULL, 'GB/T 直流', 120.00, 'charging'),
(11, 3, 'AN-HZD-03', NULL, 'GB/T 直流', 480.00, 'idle'),
(12, 3, 'AN-HZD-04', NULL, 'ChaoJi', 480.00, 'fault')
ON CONFLICT (id) DO NOTHING;

-- ===== 分时电价种子数据（元/度） =====
INSERT INTO tariffs (id, station_id, period, time_range, electricity_fee, service_fee) VALUES
(1, 1, 'peak', '08:00-11:00, 18:00-23:00', 0.9600, 0.4000),
(2, 1, 'flat', '07:00-08:00, 11:00-18:00, 23:00-24:00', 0.6800, 0.4000),
(3, 1, 'valley', '00:00-07:00', 0.3200, 0.3000),
(4, 2, 'peak', '10:00-12:00, 18:00-22:00', 1.0200, 0.3500),
(5, 2, 'flat', '07:00-10:00, 12:00-18:00, 22:00-23:00', 0.7200, 0.3500),
(6, 2, 'valley', '23:00-07:00', 0.3600, 0.3000),
(7, 3, 'peak', '09:00-12:00, 17:00-21:00', 0.9800, 0.4500),
(8, 3, 'flat', '07:00-09:00, 12:00-17:00, 21:00-23:00', 0.7000, 0.4500),
(9, 3, 'valley', '23:00-07:00', 0.3400, 0.3500)
ON CONFLICT (id) DO NOTHING;

-- ===== 故障码种子数据 =====
INSERT INTO fault_codes (id, code, model_id, title, cause, suggestion, severity) VALUES
(1, 'E01', NULL, '急停按钮被按下', '充电桩急停按钮处于触发状态，或急停回路断开。', '确认现场安全后，顺时针旋转复位急停按钮，再重新插枪启动；若反复触发请联系运维。', 'high'),
(2, 'E02', NULL, '漏电保护动作', '进线漏电、枪线破损或内部绝缘异常触发漏电保护。', '请勿继续充电，保持安全距离并联系站点运维人员检查；切勿自行拆机。', 'high'),
(3, 'E03', NULL, '绝缘检测失败', '车辆侧或充电枪口存在绝缘异常、枪口进水或异物。', '拔出充电枪并检查枪口是否干燥无异物，等待 2 分钟后重试；仍失败请报修。', 'high'),
(4, 'E04', NULL, '通信超时', '充电桩与车辆 BMS 或后台平台通信中断。', '重新插拔充电枪后重试，检查网络信号；多次失败请提交报修工单。', 'medium'),
(5, 'E05', NULL, '读卡器故障', '刷卡模块连接异常或卡片无法识别。', '改用扫码启动充电；如扫码也无法启动请联系现场运维。', 'medium'),
(6, 'E06', NULL, '枪线过温', '枪线温度超过安全阈值，可能由大电流长时间充电或散热不良引起。', '停止充电并等待枪线自然降温，检查枪头是否发烫；禁止用湿布降温或强行使用。', 'high'),
(7, 'E07', NULL, '充电模块故障', '60kW 直流桩充电模块异常或保护动作。', '系统会自动降功率或停机，请更换相邻可用桩，并提交报修工单。', 'medium'),
(8, 'E08', NULL, '计费单元异常', '电表通信失败或计费模块数据异常。', '暂停充电并联系客服核实订单费用，设备需运维现场检查。', 'medium'),
(9, 'E09', NULL, '液冷循环异常', '液冷超充桩冷却液流量或压力异常。', '立即停止使用，远离设备并联系站点运维，禁止自行处理。', 'high'),
(10, 'E10', NULL, '枪锁未到位', '充电枪未完全插入车辆充电口，电子锁未锁止。', '拔出充电枪，清理枪口后重新插紧，听到锁止声后再启动。', 'low')
ON CONFLICT (id) DO NOTHING;

COMMENT ON TABLE charger_models IS '充电桩型号与产品资料';
COMMENT ON TABLE stations IS '充电站站点信息（一期为演示种子数据）';
COMMENT ON TABLE chargers IS '站点下充电桩设备（一期为演示种子数据）';
COMMENT ON TABLE tariffs IS '站点的分时电价与服务费';
COMMENT ON TABLE fault_codes IS '常见故障码、原因与处理建议';
COMMENT ON TABLE fault_tickets IS '车主提交的故障报修工单';

