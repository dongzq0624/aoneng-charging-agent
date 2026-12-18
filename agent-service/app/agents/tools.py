import json
from uuid import uuid4

from fastapi.encoders import jsonable_encoder
from langchain.tools import tool

from app.infra.database import AsyncSessionFactory
from app.modules.charger_model.schemas import ChargerModelResponse
from app.modules.charger_model.service import ChargerModelService
from app.modules.fault_ticket.schemas import FaultCodeResponse, FaultTicketResponse
from app.modules.fault_ticket.service import FaultTicketService
from app.modules.station.service import StationService


def _encode(data) -> str:
    return json.dumps(jsonable_encoder(data), ensure_ascii=False)


@tool
async def query_charger_models(
    category: str | None = None,
    connector_type: str | None = None,
    power_min: float | None = None,
    power_max: float | None = None,
    scenario: str | None = None,
    keyword: str | None = None,
    limit: int = 6,
) -> str:
    """
    根据分类、接口、功率、使用场景和关键词查询充电桩型号，用于产品选型和推荐。

    Args:
        category: 型号分类，可选值：交流桩、直流桩、大功率柔性群充、智慧储充系统。
        connector_type: 接口类型关键词，例如 GB/T、Type 2、ChaoJi、直流、交流。
        power_min: 最小额定功率（kW）。
        power_max: 最大额定功率（kW）。
        scenario: 使用场景关键词，例如 家用、商场、高速、园区。
        keyword: 型号名称或编码关键词。
        limit: 最多返回数量，默认 6。
    """
    async with AsyncSessionFactory() as session:
        service = ChargerModelService(session)
        models = await service.list_models(
            category=category,
            connector_type=connector_type,
            power_min=power_min,
            power_max=power_max,
            scenario=scenario,
            keyword=keyword,
        )
        items = [
            model.model_dump()
            if isinstance(model, ChargerModelResponse)
            else ChargerModelResponse.model_validate(model).model_dump()
            for model in models[: max(1, min(limit, 10))]
        ]
        return _encode(items)


@tool
async def get_charger_model_detail(model_id: int) -> str:
    """
    查询指定充电桩型号的完整参数信息。

    Args:
        model_id: 充电桩型号ID。
    """
    async with AsyncSessionFactory() as session:
        service = ChargerModelService(session)
        model = await service.get_model(model_id)
        if model is None:
            return _encode({"found": False, "message": "未找到指定充电桩型号"})
        model_data = (
            model.model_dump()
            if isinstance(model, ChargerModelResponse)
            else ChargerModelResponse.model_validate(model).model_dump()
        )
        return _encode(model_data)


@tool
async def retrieve_charger_docs(
    query: str,
    k: int = 4,
    charger_model_id: int | None = None,
) -> str:
    """
    检索充电桩产品手册、安装规范、安全规范、运维与故障处理手册等知识文档。

    Args:
        query: 需要查询的问题或关键词。
        k: 返回的知识片断数量，默认 4。
        charger_model_id: 可选，限定充电桩型号ID；不传则在全部文档中检索。
    """
    from app.rag import retriever

    chunks = await retriever.retrieve(
        query,
        max(1, min(k, 8)),
        charger_model_id=charger_model_id,
    )
    sources = []
    for chunk in chunks:
        sources.append(
            {
                "source_id": f"S{uuid4().hex[:6]}",
                "document_name": chunk.document_name,
                "section_path": chunk.section_path,
                "content": chunk.content,
            }
        )
    return _encode({"sources": sources})


@tool
async def search_stations(
    city: str | None = None,
    keyword: str | None = None,
    connector_type: str | None = None,
    available_only: bool = False,
) -> str:
    """
    查询充电站列表，可按城市、站点关键词、接口类型和是否有空闲桩筛选。

    Args:
        city: 城市名称，例如 杭州。
        keyword: 站点名称或地址关键词。
        connector_type: 接口关键词，例如 GB/T 直流、交流、ChaoJi。
        available_only: 是否只返回存在空闲充电桩的站点。
    """
    async with AsyncSessionFactory() as session:
        service = StationService(session)
        stations = await service.list_stations(
            city=city,
            keyword=keyword,
            connector_type=connector_type,
            available_only=available_only,
        )
        return _encode(stations)


@tool
async def get_station_detail(
    station_id: int | None = None,
    station_name: str | None = None,
) -> str:
    """
    查询指定充电站的详细信息，包括站点下充电桩状态和分时电价。

    Args:
        station_id: 充电站ID。
        station_name: 充电站名称或名称关键词。
    """
    async with AsyncSessionFactory() as session:
        service = StationService(session)
        resolved_id = station_id
        if resolved_id is None and station_name:
            station = await service.find_station_by_name(station_name)
            if station is not None:
                resolved_id = station.id
        if resolved_id is None:
            return _encode({"found": False, "message": "未找到指定充电站"})
        detail = await service.get_station_detail(resolved_id)
        if detail is None:
            return _encode({"found": False, "message": "未找到指定充电站"})
        return _encode(detail)


@tool
async def get_tariff(
    station_id: int | None = None,
    station_name: str | None = None,
) -> str:
    """
    查询指定充电站的峰平谷分时电价与服务费。

    Args:
        station_id: 充电站ID。
        station_name: 充电站名称或名称关键词。
    """
    async with AsyncSessionFactory() as session:
        service = StationService(session)
        resolved_id = station_id
        if resolved_id is None and station_name:
            station = await service.find_station_by_name(station_name)
            if station is not None:
                resolved_id = station.id
        if resolved_id is None:
            return _encode({"found": False, "message": "未找到指定充电站"})
        detail = await service.get_station_detail(resolved_id)
        if detail is None:
            return _encode({"found": False, "message": "未找到指定充电站"})
        return _encode(
            {
                "found": True,
                "station_id": detail.id,
                "station_name": detail.name,
                "tariffs": [item.model_dump() for item in detail.tariffs],
            }
        )


@tool
async def estimate_charging_cost(
    station_id: int,
    kwh: float,
) -> str:
    """
    根据充电电量和充电站分时电价估算充电费用，返回峰平谷各时段明细。

    Args:
        station_id: 充电站ID。
        kwh: 预计充电电量（度）。
    """
    if kwh <= 0:
        return _encode({"error": "充电电量必须大于 0"})
    async with AsyncSessionFactory() as session:
        service = StationService(session)
        result = await service.estimate_cost(station_id, kwh)
        if result is None:
            return _encode({"found": False, "message": "未找到指定充电站"})
        return _encode(result)


@tool
async def lookup_fault_code(
    code: str | None = None,
    keyword: str | None = None,
    model_id: int | None = None,
) -> str:
    """
    查询充电桩故障码的含义、可能原因和处理建议。可同时按故障码和故障描述关键词查询。

    Args:
        code: 故障码，例如 E01。
        keyword: 故障描述关键词，例如 漏电、枪线过温。
        model_id: 可选，充电桩型号ID。
    """
    async with AsyncSessionFactory() as session:
        service = FaultTicketService(session)
        codes = await service.lookup_fault_codes(
            code=code,
            keyword=keyword,
            model_id=model_id,
        )
        return _encode(
            [FaultCodeResponse.model_validate(item).model_dump() for item in codes]
        )


@tool
async def prepare_fault_ticket(
    symptom: str,
    station_name: str | None = None,
    charger_code: str | None = None,
    fault_code: str | None = None,
    contact_phone: str | None = None,
    priority: str | None = None,
) -> str:
    """
    生成故障报修工单草稿（不会写入数据库），用于向用户确认报修信息。信息不完整时返回缺失项。

    Args:
        symptom: 故障现象描述，必填，至少 2 个字。
        station_name: 充电站名称。
        charger_code: 充电桩编号，例如 AN-BJ-03。
        fault_code: 故障码，例如 E02。
        contact_phone: 用户联系电话。
        priority: 优先级，可选 low/medium/high。
    """
    missing = []
    if not symptom or len(symptom.strip()) < 2:
        missing.append("故障现象")
    if not station_name and not charger_code:
        missing.append("站点名称或充电桩编号")
    if missing:
        return _encode({"ready": False, "missing": missing})
    draft = {
        "station_name": station_name.strip() if station_name else None,
        "charger_code": charger_code.strip().upper() if charger_code else None,
        "fault_code": fault_code.strip().upper() if fault_code else None,
        "symptom": symptom.strip(),
        "contact_phone": contact_phone.strip() if contact_phone else None,
        "priority": priority if priority in {"low", "medium", "high"} else "medium",
    }
    return _encode({"ready": True, "ticket": draft})


@tool
async def get_ticket_status(ticket_no: str) -> str:
    """
    根据报修工单号查询工单状态和进度。

    Args:
        ticket_no: 报修工单号，例如 FT202601011200001234。
    """
    async with AsyncSessionFactory() as session:
        service = FaultTicketService(session)
        ticket = await service.get_ticket(ticket_no)
        if ticket is None:
            return _encode({"found": False, "message": "未找到该工单，请核对工单号"})
        ticket_data = FaultTicketResponse.model_validate(ticket).model_dump(mode="json")
        return _encode({"found": True, "ticket": ticket_data})


TOOL_REGISTRY = {
    "query_charger_models": query_charger_models,
    "get_charger_model_detail": get_charger_model_detail,
    "retrieve_charger_docs": retrieve_charger_docs,
    "search_stations": search_stations,
    "get_station_detail": get_station_detail,
    "get_tariff": get_tariff,
    "estimate_charging_cost": estimate_charging_cost,
    "lookup_fault_code": lookup_fault_code,
    "prepare_fault_ticket": prepare_fault_ticket,
    "get_ticket_status": get_ticket_status,
}


def extract_cards(tool_name: str, raw: str) -> list[dict]:
    """将工具返回结果中需要展示的数据转换为前端卡片"""
    try:
        data = json.loads(raw)
    except Exception:
        return []

    if tool_name in {"query_charger_models", "get_charger_model_detail"}:
        models = data if isinstance(data, list) else []
        if tool_name == "get_charger_model_detail" and isinstance(data, dict) and "id" in data:
            models = [data]
        if not models:
            return []
        return [{"type": "charger_models", "title": "推荐型号", "models": models}]

    if tool_name == "retrieve_charger_docs":
        sources = data.get("sources") if isinstance(data, dict) else None
        if not sources:
            return []
        return [{"type": "doc_sources", "title": "手册来源", "sources": sources}]

    if tool_name == "search_stations":
        stations = data if isinstance(data, list) else []
        if not stations:
            return []
        return [{"type": "stations", "title": "附近充电站", "stations": stations}]

    if tool_name == "get_station_detail":
        if isinstance(data, dict) and "id" in data:
            return [{"type": "stations", "title": "充电站详情", "stations": [data]}]
        return []

    if tool_name == "get_ticket_status":
        ticket = data.get("ticket") if isinstance(data, dict) else None
        if ticket:
            return [{"type": "tickets", "title": "报修工单", "tickets": [ticket]}]
        return []

    return []
