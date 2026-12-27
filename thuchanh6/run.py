import os
import sys
from multiprocessing import Process
from pathlib import Path
from time import sleep

HERE = Path(__file__).resolve().parent


def serve(port, folder):
    os.chdir(folder)
    sys.path.insert(0, str(HERE.parent))
    if port == 5000:
        from thuchanh2 import app, init_database
        init_database()
    elif port == 5001:
        from thuchanh3.product_service import app, init_database, get_db
        init_database()
        db = get_db()
        if not db.execute("SELECT 1 FROM products").fetchone():
            db.executemany("""
                INSERT INTO products(name, price, cost, quantity, created_at, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """, [
                ("Sổ tay A5", 45000, 30000, 20),
                ("Bút gel xanh", 12000, 7000, 50),
                ("Túi vải canvas", 85000, 52000, 12),
                ("Bình giữ nhiệt", 180000, 125000, 8)
            ])
            db.commit()
        db.close()
    elif port in (5002, 5003):
        sys.path.insert(0, str(HERE.parent / f"thuchanh{port - 4998}"))
        import database
        database.DATABASE = str(folder / Path(database.DATABASE).name)
        database.create_tables()
        if port == 5002:
            from order_service import app
        else:
            from reporting_service import app
    else:
        from client import app
    app.run(host="127.0.0.1", port=port, use_reloader=False)


def start(folder):
    folder.mkdir(exist_ok=True)
    services = []
    for port in range(5000, 5005):
        proc = Process(target=serve, args=(port, folder), daemon=True)
        proc.start()
        services.append(proc)
    return services


def stop(services):
    for proc in services:
        proc.terminate()
        proc.join()


if __name__ == "__main__":
    services = start(HERE / "data")
    try:
        while all(proc.is_alive() for proc in services):
            sleep(1)
        raise SystemExit("Kiểm tra lỗi dịch vụ và các cổng 5000–5004.")
    except KeyboardInterrupt:
        pass
    finally:
        stop(services)
