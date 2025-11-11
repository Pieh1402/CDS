"""
Flask application for university classroom planning
"""
from flask import Flask, request, jsonify, render_template, send_file
import pandas as pd
import json
import io
import os
from typing import Dict, List, Optional
import logging

# Import our services
from services.repository import DatabaseRepository
from services.calculator import UniversityCalculator
from services.forecaster import Forecaster
from models.schemas import (
    CurrentYearInputTotal, CurrentYearInputByKhoa, ForecastInput,
    CurrentYearResult, ForecastResult, HistoricalDataInput, BulkHistoricalDataInput
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'university-classroom-planning-2025'

# Initialize services
repo = DatabaseRepository()
calculator = UniversityCalculator(repo)

# Initialize forecaster with Gemini API key
gemini_api_key = 'AIzaSyAwm3tKUGisg4AS9inO79Fz0Uaus33CJOg'
forecaster = Forecaster(
    config=repo.get_config(),
    repo=repo,
    gemini_api_key=gemini_api_key
)


@app.route('/')
def index():
    """Main page with input form and results display"""
    try:
        # Get basic statistics
        summary = repo.get_historical_summary()
        khoa_list = repo.get_all_khoa()
        config = repo.get_config()
        
        return render_template('index.html', 
                             summary=summary, 
                             khoa_list=khoa_list,
                             config=config)
    
    except Exception as e:
        logger.error(f"Error loading main page: {str(e)}")
        return render_template('index.html', 
                             summary={}, 
                             khoa_list=[],
                             config={},
                             error=str(e))


@app.route('/test')
def test_page():
    """Test page for debugging"""
    return render_template('test_simple.html')


@app.route('/calc-current', methods=['POST'])
def calc_current():
    """Calculate classroom requirements for current year"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Không có dữ liệu đầu vào'}), 400
        
        # Validate input
        if 'by_khoa' in data:
            # Department-specific input
            try:
                input_data = CurrentYearInputByKhoa(**data)
                result = calculator.compute_current_year(
                    nam_hoc=input_data.nam_hoc,
                    by_khoa_data=[khoa.dict() for khoa in input_data.by_khoa]
                )
            except Exception as e:
                return jsonify({'error': f'Lỗi validation: {str(e)}'}), 400
        else:
            try:
                input_data = CurrentYearInputTotal(**data)
                result = calculator.compute_current_year(
                    nam_hoc=input_data.nam_hoc,
                    sv_ra_truong_total=input_data.sv_ra_truong,
                    sv_tan_sinh_total=input_data.sv_tan_sinh
                )
            except Exception as e:
                return jsonify({'error': f'Lỗi validation: {str(e)}'}), 400
        
        # Save input to database
        if 'by_khoa' in data:
            by_khoa_data = {khoa['khoa']: khoa for khoa in [khoa.dict() for khoa in input_data.by_khoa]}
            repo.save_forecast_input(
                input_data.nam_hoc,
                sum(khoa['sv_ra_truong'] for khoa in by_khoa_data.values()),
                sum(khoa['sv_tan_sinh'] for khoa in by_khoa_data.values()),
                by_khoa_data
            )
        else:
            repo.save_forecast_input(
                input_data.nam_hoc,
                input_data.sv_ra_truong,
                input_data.sv_tan_sinh
            )
        
        # Save result to database
        repo.save_result(
            result['nam_hoc'],
            'current',
            result['sv_tong'],
            result['phong_to'],
            result['phong_nho'],
            result['phong_may'],
            result['tong_phong'],
            result['by_khoa']
        )
        
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"Error in calc_current: {str(e)}")
        return jsonify({'error': f'Lỗi tính toán: {str(e)}'}), 500


@app.route('/forecast-3y', methods=['POST'])
def forecast_3y():
    """Forecast classroom requirements for 3 years"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Không có dữ liệu đầu vào'}), 400
        
        # Validate input
        try:
            input_data = ForecastInput(**data)
        except Exception as e:
            return jsonify({'error': f'Lỗi validation: {str(e)}'}), 400
        
        # Check if forecasting for specific departments
        khoa_list = data.get('khoa_list', None)
        
        # Generate forecast using Gemini AI
        if khoa_list:
            result = forecaster.forecast_3_years_by_khoa(
                input_data.nam_hoc_hien_tai, 
                khoa_list
            )
        else:
            result = forecaster.forecast_3_years(input_data.nam_hoc_hien_tai)
        
        # Save results to database
        for scenario, scenario_data in result['scenarios'].items():
            for forecast_item in scenario_data:
                # Save forecast result
                repo.save_result(
                    forecast_item['nam_hoc'],
                    scenario,
                    forecast_item['sv'],
                    forecast_item['phong_to'],
                    forecast_item['phong_nho'],
                    forecast_item['phong_may'],
                    forecast_item['tong_phong']
                )
        
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"Error in forecast_3y: {str(e)}")
        return jsonify({'error': f'Lỗi dự báo: {str(e)}'}), 500


@app.route('/download.csv')
def download_csv():
    """Download results as CSV file"""
    try:
        scenario = request.args.get('scenario', 'base')
        
        # Get results from database
        df = repo.get_results_for_export(scenario if scenario != 'all' else None)
        
        if df.empty:
            return jsonify({'error': 'Không có dữ liệu để xuất'}), 404
        
        # Create CSV file in memory
        output = io.StringIO()
        df.to_csv(output, index=False, encoding='utf-8')
        output.seek(0)
        
        # Create BytesIO for file response
        mem = io.BytesIO()
        mem.write(output.getvalue().encode('utf-8'))
        mem.seek(0)
        
        filename = f'classroom_forecast_{scenario}.csv'
        
        return send_file(
            mem,
            mimetype='text/csv',
            as_attachment=True,
            download_name=filename
        )
    
    except Exception as e:
        logger.error(f"Error in download_csv: {str(e)}")
        return jsonify({'error': f'Lỗi xuất file: {str(e)}'}), 500


@app.route('/admin/config')
def admin_config():
    """Admin page for configuration management"""
    try:
        config = repo.get_config()
        summary = repo.get_historical_summary()
        return render_template('admin_config.html', config=config, summary=summary)
    
    except Exception as e:
        logger.error(f"Error loading admin config: {str(e)}")
        return render_template('admin_config.html', 
                             config={}, 
                             summary={},
                             error=str(e))


@app.route('/historical-data')
def historical_data():
    """Historical data management page"""
    try:
        return render_template('historical_data.html')
    except Exception as e:
        logger.error(f"Error loading historical data page: {str(e)}")
        return jsonify({'error': f'Lỗi tải trang dữ liệu lịch sử: {str(e)}'}), 500

@app.route('/api/test-gemini')
def test_gemini():
    """Test Gemini AI connection"""
    try:
        if forecaster.test_gemini_connection():
            return jsonify({
                'success': True,
                'message': 'Kết nối Gemini AI thành công',
                'method': 'gemini_ai'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Không thể kết nối Gemini AI',
                'method': 'fallback'
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Lỗi test Gemini AI: {str(e)}',
            'method': 'error'
        }), 500


@app.route('/admin/config', methods=['POST'])
def update_config():
    """Update configuration values"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Không có dữ liệu cấu hình'}), 400
        
        # Update each configuration value
        for key, value in data.items():
            repo.set_config_value(key, str(value))
        
        # Reload calculator config
        calculator._load_config()
        
        return jsonify({'success': True, 'message': 'Cập nhật cấu hình thành công'})
    
    except Exception as e:
        logger.error(f"Error updating config: {str(e)}")
        return jsonify({'error': f'Lỗi cập nhật cấu hình: {str(e)}'}), 500


@app.route('/api/departments')
def api_departments():
    """Get list of all departments"""
    try:
        departments = calculator.get_department_info()
        return jsonify(departments)
    
    except Exception as e:
        logger.error(f"Error getting departments: {str(e)}")
        return jsonify({'error': f'Lỗi lấy danh sách khoa: {str(e)}'}), 500


@app.route('/api/historical-summary')
def api_historical_summary():
    """Get summary of historical data"""
    try:
        summary = repo.get_historical_summary()
        return jsonify(summary)
    
    except Exception as e:
        logger.error(f"Error getting historical summary: {str(e)}")
        return jsonify({'error': f'Lỗi lấy thống kê: {str(e)}'}), 500


@app.route('/api/seed-data', methods=['POST'])
def seed_data():
    """Load seed data from CSV file"""
    try:
        csv_path = 'app/data/seed.csv'
        
        if not os.path.exists(csv_path):
            return jsonify({'error': 'File dữ liệu mẫu không tồn tại'}), 404
        
        repo.seed_data_from_csv(csv_path)
        
        return jsonify({'success': True, 'message': 'Đã tải dữ liệu mẫu thành công'})
    
    except Exception as e:
        logger.error(f"Error seeding data: {str(e)}")
        return jsonify({'error': f'Lỗi tải dữ liệu mẫu: {str(e)}'}), 500


@app.route('/api/historical-data', methods=['POST'])
def add_historical_data():
    """Add single historical data record"""
    try:
        data = request.get_json()
        
        # Validate input
        historical_input = HistoricalDataInput(**data)
        
        # Check for duplicates
        if repo.check_duplicate_data(historical_input.nam_hoc, historical_input.khoa):
            return jsonify({
                'error': f'Dữ liệu cho năm học {historical_input.nam_hoc} và khoa {historical_input.khoa} đã tồn tại'
            }), 400
        
        # Add to database
        record_id = repo.add_historical_data(historical_input.dict())
        
        return jsonify({
            'message': 'Thêm dữ liệu lịch sử thành công',
            'record_id': record_id
        }), 201
        
    except Exception as e:
        logger.error(f"Error adding historical data: {str(e)}")
        return jsonify({'error': f'Lỗi thêm dữ liệu: {str(e)}'}), 500


@app.route('/api/historical-data/bulk', methods=['POST'])
def add_bulk_historical_data():
    """Add multiple historical data records"""
    try:
        data = request.get_json()
        
        # Validate input
        bulk_input = BulkHistoricalDataInput(**data)
        
        # Check for duplicates
        duplicates = []
        for item in bulk_input.data:
            if repo.check_duplicate_data(item.nam_hoc, item.khoa):
                duplicates.append(f"{item.nam_hoc} - {item.khoa}")
        
        if duplicates:
            return jsonify({
                'error': 'Một số dữ liệu đã tồn tại',
                'duplicates': duplicates
            }), 400
        
        # Add to database
        added_count = repo.add_bulk_historical_data([item.dict() for item in bulk_input.data])
        
        return jsonify({
            'message': f'Thêm thành công {added_count} bản ghi dữ liệu lịch sử'
        }), 201
        
    except Exception as e:
        logger.error(f"Error adding bulk historical data: {str(e)}")
        return jsonify({'error': f'Lỗi thêm dữ liệu: {str(e)}'}), 500


@app.route('/api/historical-data/<int:record_id>', methods=['PUT'])
def update_historical_data(record_id):
    """Update historical data record"""
    try:
        data = request.get_json()
        
        # Validate input
        historical_input = HistoricalDataInput(**data)
        
        # Check if record exists
        existing_record = repo.get_historical_data_by_id(record_id)
        if not existing_record:
            return jsonify({'error': 'Không tìm thấy bản ghi'}), 404
        
        # Check for duplicates (excluding current record)
        if (historical_input.nam_hoc != existing_record['nam_hoc'] or 
            historical_input.khoa != existing_record['khoa']):
            if repo.check_duplicate_data(historical_input.nam_hoc, historical_input.khoa):
                return jsonify({
                    'error': f'Dữ liệu cho năm học {historical_input.nam_hoc} và khoa {historical_input.khoa} đã tồn tại'
                }), 400
        
        # Update record
        success = repo.update_historical_data(record_id, historical_input.dict())
        
        if success:
            return jsonify({'message': 'Cập nhật dữ liệu lịch sử thành công'})
        else:
            return jsonify({'error': 'Không thể cập nhật dữ liệu'}), 500
        
    except Exception as e:
        logger.error(f"Error updating historical data: {str(e)}")
        return jsonify({'error': f'Lỗi cập nhật dữ liệu: {str(e)}'}), 500


@app.route('/api/historical-data/<int:record_id>', methods=['DELETE'])
def delete_historical_data(record_id):
    """Delete historical data record"""
    try:
        # Check if record exists
        existing_record = repo.get_historical_data_by_id(record_id)
        if not existing_record:
            return jsonify({'error': 'Không tìm thấy bản ghi'}), 404
        
        # Delete record
        success = repo.delete_historical_data(record_id)
        
        if success:
            return jsonify({'message': 'Xóa dữ liệu lịch sử thành công'})
        else:
            return jsonify({'error': 'Không thể xóa dữ liệu'}), 500
        
    except Exception as e:
        logger.error(f"Error deleting historical data: {str(e)}")
        return jsonify({'error': f'Lỗi xóa dữ liệu: {str(e)}'}), 500


@app.route('/api/historical-data', methods=['GET'])
def get_historical_data():
    """Get all historical data with pagination"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        search = request.args.get('search', '')
        
        # Get data with pagination
        offset = (page - 1) * per_page
        
        with repo.get_connection() as conn:
            # Build query with search
            where_clause = ""
            params = []
            
            if search:
                where_clause = "WHERE nam_hoc LIKE ? OR khoa LIKE ? OR ten_khoa LIKE ?"
                search_term = f"%{search}%"
                params = [search_term, search_term, search_term]
            
            # Get total count
            count_query = f"SELECT COUNT(*) FROM historical {where_clause}"
            total_count = conn.execute(count_query, params).fetchone()[0]
            
            # Get data
            data_query = f"""
                SELECT * FROM historical 
                {where_clause}
                ORDER BY nam_hoc DESC, khoa
                LIMIT ? OFFSET ?
            """
            params.extend([per_page, offset])
            
            cursor = conn.execute(data_query, params)
            columns = [description[0] for description in cursor.description]
            data = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        return jsonify({
            'data': data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total_count,
                'pages': (total_count + per_page - 1) // per_page
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting historical data: {str(e)}")
        return jsonify({'error': f'Lỗi lấy dữ liệu: {str(e)}'}), 500


@app.route('/api/import-excel', methods=['POST'])
def import_excel_data():
    """Import historical data from Excel file"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'Không có file được tải lên'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'Không có file được chọn'}), 400
        
        # Read Excel file
        if file.filename.endswith('.xlsx'):
            df = pd.read_excel(file)
        elif file.filename.endswith('.csv'):
            df = pd.read_csv(file)
        else:
            return jsonify({'error': 'Chỉ hỗ trợ file Excel (.xlsx) và CSV (.csv)'}), 400
        
        # Validate required columns
        required_columns = ['nam_hoc', 'khoa', 'ten_khoa', 'tong_sv']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            return jsonify({
                'error': f'Thiếu các cột bắt buộc: {", ".join(missing_columns)}'
            }), 400
        
        # Convert to list of dictionaries
        data_list = df.to_dict('records')
        
        # Check for duplicates
        duplicates = []
        for item in data_list:
            if repo.check_duplicate_data(item['nam_hoc'], item['khoa']):
                duplicates.append(f"{item['nam_hoc']} - {item['khoa']}")
        
        if duplicates:
            return jsonify({
                'error': 'Một số dữ liệu đã tồn tại',
                'duplicates': duplicates
            }), 400
        
        # Add to database
        added_count = repo.add_bulk_historical_data(data_list)
        
        return jsonify({
            'message': f'Import thành công {added_count} bản ghi từ file {file.filename}'
        }), 201
        
    except Exception as e:
        logger.error(f"Error importing Excel data: {str(e)}")
        return jsonify({'error': f'Lỗi import file: {str(e)}'}), 500


@app.route('/api/classroom-shift-summary')
def get_classroom_shift_summary():
    """Get classroom summary by shift for current year calculation"""
    try:
        # Get the latest calculation result
        with repo.get_connection() as conn:
            cursor = conn.execute("""
                SELECT by_khoa_json FROM results 
                ORDER BY created_at DESC 
                LIMIT 1
            """)
            result = cursor.fetchone()
            
            if not result:
                return jsonify({'error': 'Chưa có dữ liệu tính toán'}), 404
            
            by_khoa_data = json.loads(result[0])
            
            # Calculate shift summary
            shift_summary = {
                'ca1': {
                    'phong_may': 0,
                    'phong_to': 0,
                    'phong_nho': 0,
                    'tong_phong': 0,
                    'so_lop': 0,
                    'so_sv': 0
                },
                'ca2': {
                    'phong_may': 0,
                    'phong_to': 0,
                    'phong_nho': 0,
                    'tong_phong': 0,
                    'so_lop': 0,
                    'so_sv': 0
                },
                'total': {
                    'phong_may': 0,
                    'phong_to': 0,
                    'phong_nho': 0,
                    'tong_phong': 0,
                    'so_lop': 0,
                    'so_sv': 0
                }
            }
            
            for khoa in by_khoa_data:
                # Add to totals
                shift_summary['total']['phong_may'] += khoa.get('phong_may', 0)
                shift_summary['total']['phong_to'] += khoa.get('phong_to', 0)
                shift_summary['total']['phong_nho'] += khoa.get('phong_nho', 0)
                shift_summary['total']['tong_phong'] += khoa.get('tong_phong', 0)
                shift_summary['total']['so_lop'] += khoa.get('so_lop', 0)
                shift_summary['total']['so_sv'] += khoa.get('sv', 0)
                
                # Add to shift breakdown
                if 'ca_hoc' in khoa:
                    ca1 = khoa['ca_hoc'].get('ca1', {})
                    ca2 = khoa['ca_hoc'].get('ca2', {})
                    
                    shift_summary['ca1']['phong_may'] += ca1.get('phong_may', 0)
                    shift_summary['ca1']['phong_to'] += ca1.get('phong_to', 0)
                    shift_summary['ca1']['phong_nho'] += ca1.get('phong_nho', 0)
                    shift_summary['ca1']['tong_phong'] += ca1.get('tong_phong', 0)
                    
                    shift_summary['ca2']['phong_may'] += ca2.get('phong_may', 0)
                    shift_summary['ca2']['phong_to'] += ca2.get('phong_to', 0)
                    shift_summary['ca2']['phong_nho'] += ca2.get('phong_nho', 0)
                    shift_summary['ca2']['tong_phong'] += ca2.get('tong_phong', 0)
                    
                    # Estimate students per shift (roughly half)
                    shift_summary['ca1']['so_sv'] += khoa.get('sv', 0) // 2
                    shift_summary['ca2']['so_sv'] += khoa.get('sv', 0) - (khoa.get('sv', 0) // 2)
            
            # Calculate estimated classes per shift
            shift_summary['ca1']['so_lop'] = shift_summary['ca1']['tong_phong']
            shift_summary['ca2']['so_lop'] = shift_summary['ca2']['tong_phong']
            
            return jsonify(shift_summary)
            
    except Exception as e:
        logger.error(f"Error getting shift summary: {str(e)}")
        return jsonify({'error': f'Lỗi lấy dữ liệu ca học: {str(e)}'}), 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({'error': 'Không tìm thấy trang'}), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    logger.error(f"Internal server error: {str(error)}")
    return jsonify({'error': 'Lỗi máy chủ nội bộ'}), 500


def initialize_app():
    """Initialize the application with database and sample data"""
    try:
        # Ensure database exists
        repo.ensure_database_exists()
        
        # Check if we have sample data
        summary = repo.get_historical_summary()
        
        if summary.get('years_count', 0) == 0:
            # Load sample data if database is empty
            csv_path = 'app/data/seed.csv'
            if os.path.exists(csv_path):
                repo.seed_data_from_csv(csv_path)
                logger.info("Loaded sample data from seed.csv")
        
    except Exception as e:
        logger.error(f"Error initializing app: {str(e)}")


if __name__ == '__main__':
    initialize_app()
    app.run(debug=True, host='0.0.0.0', port=5000)

