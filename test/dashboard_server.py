#!/usr/bin/env python3
import sqlite3
import json
import os
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse
from datetime import date

DB_PATH = os.path.join(os.path.dirname(__file__), "rabbitry_test.db")
FARM_ID = "b0000000-0000-0000-0000-000000000001"
PUBLIC_DIR = os.path.join(os.path.dirname(__file__), "public")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

class DashboardHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=PUBLIC_DIR, **kwargs)

    def do_GET(self):
        parsed_path = urlparse(self.path)
        
        if parsed_path.path.startswith("/api/"):
            self.handle_api(parsed_path.path)
            return
            
        # Serve static files from public dir
        super().do_GET()

    def handle_api(self, path):
        try:
            conn = get_db()
            cur = conn.cursor()
            data = {}

            if path == "/api/stats":
                # Overview stats
                cur.execute("SELECT COUNT(*) FROM rabbit WHERE r_f_id = ?", (FARM_ID,))
                data["total_rabbits"] = cur.fetchone()[0]
                
                cur.execute("SELECT COUNT(*) FROM breeding_session WHERE bs_f_id = ? AND status IN ('mated','pregnant')", (FARM_ID,))
                data["pregnancies"] = cur.fetchone()[0]
                
                cur.execute("SELECT COUNT(*) FROM litter WHERE l_f_id = ? AND status = 'nursing'", (FARM_ID,))
                data["nursing_litters"] = cur.fetchone()[0]
                
                cur.execute("SELECT SUM(fl_total_price) FROM farm_ledger WHERE fl_f_id = ? AND type = 'income'", (FARM_ID,))
                income = cur.fetchone()[0] or 0
                
                cur.execute("SELECT SUM(fl_total_price) FROM farm_ledger WHERE fl_f_id = ? AND type = 'expense'", (FARM_ID,))
                expense = cur.fetchone()[0] or 0
                
                data["finances"] = {"income": income, "expense": expense, "net": income - expense}

            elif path == "/api/maternity":
                # Pregnancies
                cur.execute("""
                    SELECT r.tag_id, c.label as cage, bs.expected_delivery,
                           julianday(bs.expected_delivery) - julianday('now') as days_left
                    FROM breeding_session bs
                    JOIN rabbit r ON r.r_id = bs.bs_mother_r_id
                    LEFT JOIN cage c ON c.c_id = r.r_c_id
                    WHERE bs.status IN ('mated','pregnant') AND bs.bs_f_id = ?
                    ORDER BY days_left ASC
                """, (FARM_ID,))
                data["pregnancies"] = [dict(row) for row in cur.fetchall()]
                
                # Nursing
                cur.execute("""
                    SELECT r.tag_id, c.label as cage, l.born_alive, l.expected_weaning,
                           julianday(l.expected_weaning) - julianday('now') as days_left
                    FROM litter l
                    JOIN breeding_session bs ON bs.bs_id = l.l_bs_id
                    JOIN rabbit r ON r.r_id = bs.bs_mother_r_id
                    LEFT JOIN cage c ON c.c_id = r.r_c_id
                    WHERE l.status = 'nursing' AND l.l_f_id = ?
                    ORDER BY days_left ASC
                """, (FARM_ID,))
                data["nursing"] = [dict(row) for row in cur.fetchall()]

            elif path == "/api/ledger":
                cur.execute("""
                    SELECT type, category, fl_total_price, description, created_at
                    FROM farm_ledger
                    WHERE fl_f_id = ?
                    ORDER BY created_at DESC LIMIT 50
                """, (FARM_ID,))
                data["transactions"] = [dict(row) for row in cur.fetchall()]

            elif path == "/api/notifications":
                cur.execute("""
                    SELECT type, message, scheduled_at, is_sent
                    FROM notification
                    WHERE n_f_id = ? AND is_sent = 0
                    ORDER BY scheduled_at DESC LIMIT 20
                """, (FARM_ID,))
                data["notifications"] = [dict(row) for row in cur.fetchall()]

            else:
                self.send_error(404, "API endpoint not found")
                return

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps(data).encode("utf-8"))

        except Exception as e:
            self.send_error(500, str(e))
        finally:
            if 'conn' in locals():
                conn.close()

if __name__ == "__main__":
    if not os.path.exists(PUBLIC_DIR):
        os.makedirs(PUBLIC_DIR)
        
    port = 8000
    server_address = ('', port)
    httpd = HTTPServer(server_address, DashboardHandler)
    print(f"🚀 Dashboard running at http://localhost:{port}")
    print("   Press Ctrl+C to stop")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    httpd.server_close()
