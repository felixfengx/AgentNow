from datetime import date

from app.services.region_codes import resolve_region_code
from app.services.waybill import contains_waybill_keyword
from app.services.waybill_query import WaybillQueryParams, parse_waybill_query


def test_resolve_region_code_from_city_name() -> None:
    assert resolve_region_code("郑州") == "410100"
    assert resolve_region_code("邯郸市") == "130400"
    assert resolve_region_code("410100") == "410100"
    assert resolve_region_code("磁县") == "130427"


def test_contains_waybill_keyword_matches_similar_sentences() -> None:
    assert contains_waybill_keyword("查询运单")
    assert contains_waybill_keyword("查询已签收运单")
    assert contains_waybill_keyword("查询待提货的运单")
    assert contains_waybill_keyword("帮我查看一下运单")
    assert contains_waybill_keyword("运单查询")
    assert contains_waybill_keyword("查询 已签收 运单")
    assert not contains_waybill_keyword("今天天气怎么样")
    assert not contains_waybill_keyword("帮我起草一封工作邮件")


def test_parse_plain_keyword_keeps_defaults() -> None:
    params = parse_waybill_query("请帮我查询运单")
    assert params.transport_status == 1
    assert params.page_index == 1
    assert params.select_code == ""
    assert params.send_address == ""


def test_parse_signed_waybill_sentence() -> None:
    params = parse_waybill_query("查询已签收运单")
    assert params.transport_status == 4


def test_parse_maps_status_code_and_route() -> None:
    params = parse_waybill_query("查询运单 从郑州到邯郸的已签收运单 Z2026122900004")
    assert params.transport_status == 4
    assert params.send_address == "410100"
    assert params.receive_address == "130400"
    assert params.select_code == "Z2026122900004"


def test_parse_maps_pay_audit_person_and_page() -> None:
    params = parse_waybill_query("查询运单 未结款 审核通过 联系人张三 第2页")
    assert params.pay_status == 1
    assert params.busi_audit_status == 1
    assert params.relation_person == "张三"
    assert params.page_index == 2


def test_parse_maps_load_date_and_all_status() -> None:
    params = parse_waybill_query("查询全部运单 装货时间 2026-12-29")
    assert params.transport_status is None
    assert params.load_time == "2026-12-29"


def test_parse_today_load_time() -> None:
    params = parse_waybill_query("查询运单 今天装货")
    assert params.load_time == date.today().isoformat()


def test_gateway_body_uses_document_fields() -> None:
    body = WaybillQueryParams(
        transport_status=None,
        select_code="S2026122900004-01",
        send_address="410100",
        receive_address="130400",
        page_index=1,
        page_size=20,
    ).to_gateway_body()
    assert body["transportStatus"] is None
    assert body["selectCode"] == "S2026122900004-01"
    assert body["sendAddress"] == "410100"
    assert body["receiveAddress"] == "130400"
    assert body["pageIndex"] == 1
    assert body["pageSize"] == 20
    assert "busiAuditStatus" in body
    assert "vehicleId" in body
