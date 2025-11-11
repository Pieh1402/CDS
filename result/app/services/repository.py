"""
Repository layer for database operations
"""
import sqlite3
import pandas as pd
import json
from typing import List, Dict, Optional, Tuple
from contextlib import contextmanager
import os


class DatabaseRepository:
    """Repository for handling database operations"""
    
    def __init__(self, db_path: str = "university.db"):
        self.db_path = db_path
        self.ensure_database_exists()
    
    def ensure_database_exists(self):
        """Create database and initialize schema if not exists"""
        if not os.path.exists(self.db_path):
            self.initialize_database()
    
    def initialize_database(self):
        """Initialize database with schema from migrations/init.sql"""
        try:
            with open('app/migrations/init.sql', 'r', encoding='utf-8') as f:
                schema_sql = f.read()
            
            with sqlite3.connect(self.db_path) as conn:
                conn.executescript(schema_sql)
                conn.commit()
        except FileNotFoundError:
            # Fallback schema creation if init.sql not found
            self._create_fallback_schema()
    
    def _create_fallback_schema(self):
        """Create schema using fallback method"""
        schema_sql = """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS historical (
          id INTEGER PRIMARY KEY,
          nam_hoc TEXT NOT NULL,
          khoa TEXT,
          ten_khoa TEXT,
          tong_sv INTEGER NOT NULL,
          lop_lon INTEGER,
          lop_nho INTEGER,
          si_so_tb_to INTEGER,
          si_so_tb_nho INTEGER,
          sv_tan_sinh INTEGER,
          sv_ra_truong INTEGER,
          is_language INTEGER DEFAULT 0,
          is_cntt INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS config (
          key TEXT PRIMARY KEY,
          value TEXT NOT NULL
        );

        INSERT OR IGNORE INTO config(key, value) VALUES
        ('max_si_so_phong_to', '60'),
        ('max_si_so_phong_nho', '35'),
        ('max_si_so_language', '35'),
        ('p_lop_lon_mac_dinh', '0.6'),
        ('utilization', '0.7'),
        ('pct_thuc_hanh_cntt', '0.5'),
        ('default_dropout_rate', '0.0'),
        ('so_ca_hoc_trong_ngay', '2');

        CREATE TABLE IF NOT EXISTS forecast_inputs (
          id INTEGER PRIMARY KEY,
          nam_hoc TEXT NOT NULL,
          sv_ra_truong_total INTEGER NOT NULL,
          sv_tan_sinh_total INTEGER NOT NULL,
          by_khoa_json TEXT,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS results (
          id INTEGER PRIMARY KEY,
          nam_hoc TEXT NOT NULL,
          scenario TEXT NOT NULL,
          tong_sv INTEGER NOT NULL,
          phong_to INTEGER,
          phong_nho INTEGER,
          phong_may INTEGER,
          tong_phong INTEGER NOT NULL,
          by_khoa_json TEXT,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript(schema_sql)
            conn.commit()
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable dict-like access
        try:
            yield conn
        finally:
            conn.close()
    
    def get_historical_data(self) -> pd.DataFrame:
        """Get all historical data as DataFrame"""
        with self.get_connection() as conn:
            return pd.read_sql_query(
                "SELECT * FROM historical ORDER BY nam_hoc, khoa", 
                conn
            )
    
    def get_historical_by_year(self, nam_hoc: str) -> pd.DataFrame:
        """Get historical data for specific academic year"""
        with self.get_connection() as conn:
            return pd.read_sql_query(
                "SELECT * FROM historical WHERE nam_hoc = ? ORDER BY khoa",
                conn, params=[nam_hoc]
            )
    
    def get_latest_historical_year(self) -> Optional[str]:
        """Get the latest academic year in historical data"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT nam_hoc FROM historical ORDER BY nam_hoc DESC LIMIT 1"
            )
            row = cursor.fetchone()
            return row[0] if row else None
    
    def get_historical_by_khoa(self, khoa: str) -> pd.DataFrame:
        """Get historical data for specific department"""
        with self.get_connection() as conn:
            return pd.read_sql_query(
                "SELECT * FROM historical WHERE khoa = ? ORDER BY nam_hoc",
                conn, params=[khoa]
            )
    
    def get_all_khoa(self) -> List[Dict]:
        """Get all departments with their properties"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT DISTINCT khoa, ten_khoa, is_language, is_cntt 
                FROM historical 
                ORDER BY khoa
            """)
            return [dict(row) for row in cursor.fetchall()]
    
    def get_config(self) -> Dict[str, str]:
        """Get all configuration values"""
        with self.get_connection() as conn:
            cursor = conn.execute("SELECT key, value FROM config")
            return {row[0]: row[1] for row in cursor.fetchall()}
    
    def get_config_value(self, key: str) -> Optional[str]:
        """Get specific configuration value"""
        with self.get_connection() as conn:
            cursor = conn.execute("SELECT value FROM config WHERE key = ?", [key])
            row = cursor.fetchone()
            return row[0] if row else None
    
    def set_config_value(self, key: str, value: str):
        """Set configuration value"""
        with self.get_connection() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)",
                [key, value]
            )
            conn.commit()
    
    def save_forecast_input(self, nam_hoc: str, sv_ra_truong_total: int, 
                          sv_tan_sinh_total: int, by_khoa_data: Optional[Dict] = None) -> int:
        """Save forecast input and return ID"""
        by_khoa_json = json.dumps(by_khoa_data) if by_khoa_data else None
        
        with self.get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO forecast_inputs 
                (nam_hoc, sv_ra_truong_total, sv_tan_sinh_total, by_khoa_json)
                VALUES (?, ?, ?, ?)
            """, [nam_hoc, sv_ra_truong_total, sv_tan_sinh_total, by_khoa_json])
            conn.commit()
            return cursor.lastrowid
    
    def save_result(self, nam_hoc: str, scenario: str, tong_sv: int,
                   phong_to: int, phong_nho: int, phong_may: int, 
                   tong_phong: int, by_khoa_data: Optional[Dict] = None) -> int:
        """Save calculation result and return ID"""
        by_khoa_json = json.dumps(by_khoa_data) if by_khoa_data else None
        
        with self.get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO results 
                (nam_hoc, scenario, tong_sv, phong_to, phong_nho, phong_may, tong_phong, by_khoa_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, [nam_hoc, scenario, tong_sv, phong_to, phong_nho, phong_may, tong_phong, by_khoa_json])
            conn.commit()
            return cursor.lastrowid
    
    def get_results_for_export(self, scenario: str = None) -> pd.DataFrame:
        """Get results for CSV export"""
        query = "SELECT nam_hoc, scenario, tong_sv, phong_to, phong_nho, phong_may, tong_phong FROM results"
        params = []
        
        if scenario:
            query += " WHERE scenario = ?"
            params.append(scenario)
        
        query += " ORDER BY nam_hoc, scenario"
        
        with self.get_connection() as conn:
            return pd.read_sql_query(query, conn, params=params)
    
    def seed_data_from_csv(self, csv_path: str):
        """Load seed data from CSV file"""
        try:
            df = pd.read_csv(csv_path)
            
            with self.get_connection() as conn:
                # Clear existing data
                conn.execute("DELETE FROM historical")
                
                # Insert new data
                df.to_sql('historical', conn, if_exists='append', index=False)
                conn.commit()
                
        except Exception as e:
            raise Exception(f"Error seeding data: {str(e)}")
    
    def get_historical_summary(self) -> Dict:
        """Get summary statistics of historical data"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT 
                    COUNT(DISTINCT nam_hoc) as years_count,
                    COUNT(DISTINCT khoa) as khoa_count,
                    MIN(nam_hoc) as earliest_year,
                    MAX(nam_hoc) as latest_year,
                    SUM(tong_sv) as total_students
                FROM historical
            """)
            row = cursor.fetchone()
            return dict(row) if row else {}
    
    def add_historical_data(self, data: Dict) -> int:
        """Add single historical data record"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO historical (
                    nam_hoc, khoa, ten_khoa, tong_sv, lop_lon, lop_nho,
                    si_so_tb_to, si_so_tb_nho, sv_tan_sinh, sv_ra_truong,
                    is_language, is_cntt
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data['nam_hoc'], data['khoa'], data['ten_khoa'], data['tong_sv'],
                data.get('lop_lon'), data.get('lop_nho'), data.get('si_so_tb_to'),
                data.get('si_so_tb_nho'), data.get('sv_tan_sinh'), data.get('sv_ra_truong'),
                data.get('is_language', 0), data.get('is_cntt', 0)
            ))
            conn.commit()
            return cursor.lastrowid
    
    def add_bulk_historical_data(self, data_list: List[Dict]) -> int:
        """Add multiple historical data records"""
        with self.get_connection() as conn:
            cursor = conn.executemany("""
                INSERT INTO historical (
                    nam_hoc, khoa, ten_khoa, tong_sv, lop_lon, lop_nho,
                    si_so_tb_to, si_so_tb_nho, sv_tan_sinh, sv_ra_truong,
                    is_language, is_cntt
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, [
                (
                    data['nam_hoc'], data['khoa'], data['ten_khoa'], data['tong_sv'],
                    data.get('lop_lon'), data.get('lop_nho'), data.get('si_so_tb_to'),
                    data.get('si_so_tb_nho'), data.get('sv_tan_sinh'), data.get('sv_ra_truong'),
                    data.get('is_language', 0), data.get('is_cntt', 0)
                ) for data in data_list
            ])
            conn.commit()
            return cursor.rowcount
    
    def update_historical_data(self, record_id: int, data: Dict) -> bool:
        """Update existing historical data record"""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                UPDATE historical SET
                    nam_hoc = ?, khoa = ?, ten_khoa = ?, tong_sv = ?,
                    lop_lon = ?, lop_nho = ?, si_so_tb_to = ?, si_so_tb_nho = ?,
                    sv_tan_sinh = ?, sv_ra_truong = ?, is_language = ?, is_cntt = ?
                WHERE id = ?
            """, (
                data['nam_hoc'], data['khoa'], data['ten_khoa'], data['tong_sv'],
                data.get('lop_lon'), data.get('lop_nho'), data.get('si_so_tb_to'),
                data.get('si_so_tb_nho'), data.get('sv_tan_sinh'), data.get('sv_ra_truong'),
                data.get('is_language', 0), data.get('is_cntt', 0), record_id
            ))
            conn.commit()
            return cursor.rowcount > 0
    
    def delete_historical_data(self, record_id: int) -> bool:
        """Delete historical data record"""
        with self.get_connection() as conn:
            cursor = conn.execute("DELETE FROM historical WHERE id = ?", (record_id,))
            conn.commit()
            return cursor.rowcount > 0
    
    def get_historical_data_by_id(self, record_id: int) -> Optional[Dict]:
        """Get single historical data record by ID"""
        with self.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM historical WHERE id = ?", (record_id,))
            row = cursor.fetchone()
            if row:
                columns = [description[0] for description in cursor.description]
                return dict(zip(columns, row))
            return None
    
    def check_duplicate_data(self, nam_hoc: str, khoa: str) -> bool:
        """Check if data for given year and department already exists"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT COUNT(*) FROM historical WHERE nam_hoc = ? AND khoa = ?",
                (nam_hoc, khoa)
            )
            count = cursor.fetchone()[0]
            return count > 0

