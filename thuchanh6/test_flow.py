from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
import requests
from run import start, stop


def check():
    base = "http://127.0.0.1:5004"
    client = requests.Session()

    def page(path, data=None):
        r = client.request("GET" if data is None else "POST", base + path,
                           data=data, timeout=45)
        r.raise_for_status()
        return r.text

    assert "Đăng nhập" in page("/")
    assert "Sổ tay" in page("/login", dict(username="admin", password="123456"))
    buyer = dict(name="An", email="an@example.com")
    assert "không hợp lệ" in page("/checkout", dict(buyer, qty_1=21))
    assert "ít nhất" in page("/checkout", buyer)
    html = page("/checkout", dict(buyer, qty_1=2, qty_2=3))
    assert "Đã tạo đơn #1" in html and "126.000 ₫" in html
    assert "Còn 18" in html and "Còn 47" in html
    assert "Chưa có dữ liệu" in page("/reports")
    for _ in range(2):
        html = page("/complete/1", {})
        assert "Chi tiết đơn #1" in html and "45.000 ₫" in html
    assert "Đã tạo đơn #2" in page("/checkout", dict(buyer, qty_1=1))
    assert "171.000 ₫" in page("/complete/2", {})
    assert "135.000 ₫" in page("/reports?product=1")
    assert "Đăng nhập" in page("/logout", {})
    print("PASS")


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        services = start(Path(folder))
        try:
            for _ in range(100):
                if not all(p.is_alive() for p in services):
                    raise RuntimeError("Service startup failed")
                try:
                    for port in range(5000, 5005):
                        requests.get(f"http://127.0.0.1:{port}/", timeout=1)
                    break
                except requests.RequestException:
                    sleep(.15)
            check()
        finally:
            stop(services)
