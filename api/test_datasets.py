import asyncio
from io import BytesIO

import httpx
import pytest
from openpyxl import Workbook

from api import datasets, ingest
from api.main import app

PATH = "/api/datasets"


@pytest.fixture(autouse=True)
def clean_store():
    datasets._store.clear()
    yield
    datasets._store.clear()


def request(method="GET", path=PATH, user="a", **kwargs):
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="http://test") as client:
            headers = {"Authorization": "Bearer " + user * 32} if user else {}
            return await client.request(method, path, headers=headers, **kwargs)
    return asyncio.run(run())


def upload(data, name="test.csv"):
    return request("POST", files={"file": (name, data)})


def workbook(headers=("id", "city")):
    book = Workbook()
    book.active.append(headers)
    book.active.append([1, "Pune"])
    book.active.append([2])
    book.create_sheet().append(["excluded"])
    buf = BytesIO()
    book.save(buf)
    return buf.getvalue()


def test_csv_lifecycle_and_isolation():
    assert request(user=None).status_code == 401
    response = upload(b'\xef\xbb\xbfid,city\n001,"Pune, India"')
    assert response.status_code == 201
    item = response.json()
    assert item["preview"] == [["001", "Pune, India"]]
    assert request().json() == [item]
    assert request().headers["cache-control"] == "no-store"
    assert request(user="b").json() == []
    path = PATH + "/" + item["id"]
    assert request("DELETE", path, user="b").status_code == 404
    assert request().json() == [item]
    assert request("DELETE", path).status_code == 204
    assert request().json() == []
    assert request("DELETE", path).status_code == 404


def test_xlsx_first_sheet_and_duplicate_headers():
    item = upload(workbook(), "book.xlsx").json()
    assert item["headers"] == ["id", "city"]
    assert item["preview"] == [["1", "Pune"], ["2", None]]
    assert upload(workbook(("ID", "id")), "book.xlsx").status_code == 422


@pytest.mark.parametrize("data", [
    b"", b"title\n", b"a, A \n1,2", b"a,\n1,2", b"a,b\n1", b'a\n"open',
    b"a\n\x00", b"a\n\xff", b"a\n1,2", workbook(),
])
def test_invalid_csv(data):
    assert upload(data).status_code == 422
    assert not request().json()


def test_file_types_and_sizes(monkeypatch):
    assert upload(b"a\n1", "bad.xls").status_code == 415
    assert upload(b"a\n1", "bad.xlsx").status_code == 422
    assert upload(b"a" * (ingest.MAX_BYTES + 1)).status_code == 413
    assert upload(b"a" * (ingest.MAX_BYTES + 70000)).status_code == 413
    monkeypatch.setattr(ingest, "MAX_EXPANDED", 1024)
    assert upload(workbook(), "large.xlsx").status_code == 413


def test_row_and_column_caps(monkeypatch):
    monkeypatch.setattr(ingest, "MAX_ROWS", 1)
    assert upload(b"a\n1").status_code == 201
    assert upload(b"a\n1\n2").status_code == 413
    assert upload(workbook(), "large.xlsx").status_code == 413
    assert upload(b"x," * 200 + b"y\n1").status_code == 413


def test_expiry_quota_and_preview(monkeypatch):
    item = upload(b"a\n" + b"1\n" * 6).json()
    assert item["rows"] == 6 and len(item["preview"]) == 5
    monkeypatch.setattr(datasets, "CAPACITY", 1)
    assert upload(b"a\n2").status_code == 429
    monkeypatch.setattr(datasets, "monotonic", lambda: float("inf"))
    assert request().json() == []


def test_sparse_workbook_row_limit():
    book = Workbook()
    book.active.append(["city"])
    book.active["A50002"] = "Pune"
    buf = BytesIO()
    book.save(buf)
    assert upload(buf.getvalue(), "sparse.xlsx").status_code == 413


def test_full_profile_and_session_boundary():
    data = (b"id,cost,city,available,date,blank\n"
            b"001,1,Pune,True,2024-02-29,\n"
            b"002,2,Pune,false,2024-03-01, \n"
            b"003,3,Delhi,true,2024-04-01,\n"
            b"004,4,Delhi,false,2024-05-01,\n"
            b"005,5,Pune,TRUE,2024-06-01,\n"
            b"006,6, ,false,2024-07-01,\n")
    item = upload(data).json()
    path = PATH + "/" + item["id"]
    url = path + "/profile"
    assert request(path=url, user=None).status_code == 401
    assert request(path=url, user="b").status_code == 404
    response = request(path=url)
    assert response.headers["cache-control"] == "no-store"
    profile = response.json()
    assert profile["missing"] == 7 and profile["duplicate_rows"] == 0
    assert profile["rows"] == 6
    code, cost, city, flag, date, empty = profile["columns"]
    assert code["kind"] == "text" and code["distribution"][0]["label"] == "001"
    assert cost["kind"] == "number" and cost["distinct"] == 6
    assert [b["count"] for b in cost["distribution"]] == [1, 1, 1, 1, 2]
    assert cost["summary"] == {"Minimum": "1", "Maximum": "6", "Median": "3.5",
                               "Mean": "3.5", "Sample SD": "1.87082869339"}
    assert city["missing"] == 1 and city["distinct"] == 2
    assert city["distribution"] == [{"label": "Pune", "count": 3},
                                     {"label": "Delhi", "count": 2}]
    assert flag["kind"] == "boolean" and flag["distinct"] == 2
    assert date["summary"] == {"Earliest": "2024-02-29", "Latest": "2024-07-01"}
    assert empty["kind"] == "empty" and empty["missing"] == 6
    assert empty["distinct"] == 0 and empty["distribution"] == [] and empty["summary"] == {}
    assert request().json() == [item]
    assert request("DELETE", path).status_code == 204
    assert request(path=url).status_code == 404


def test_duplicates_invalid_dates_and_constants():
    item = upload(b"codeword,when,total,mixed\n001,2025-02-29,-3.5,NA\n"
                  b"001,2025-02-29,-3.5,NA\n002,2025-01-01,,2\n").json()
    profile = request(path=f"{PATH}/{item['id']}/profile").json()
    assert profile["duplicate_rows"] == 1
    code, date, total, mixed = profile["columns"]
    assert code["kind"] == date["kind"] == mixed["kind"] == "text"
    assert mixed["missing"] == 0
    assert total["missing"] == 1 and total["distinct"] == 1
    assert total["summary"]["Sample SD"] == "0"
    assert total["summary"]["Mean"] == "-3.5"


def test_excel_profile_and_expiry(monkeypatch):
    item = upload(workbook(("qty", "city")), "report.xlsx").json()
    url = f"{PATH}/{item['id']}/profile"
    qty, city = request(path=url).json()["columns"]
    assert qty["summary"]["Median"] == "1.5"
    assert city["missing"] == 1
    monkeypatch.setattr(datasets, "monotonic", lambda: float("inf"))
    assert request(path=url).status_code == 404
