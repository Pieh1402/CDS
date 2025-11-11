"""
Gemini AI service for intelligent forecasting
"""
import google.generativeai as genai
import json
import logging
from typing import Dict, List, Optional
import os
from datetime import datetime

logger = logging.getLogger(__name__)


class GeminiForecaster:
    """Gemini AI-based forecaster for university data"""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize Gemini AI service"""
        self.api_key = api_key or os.getenv('GEMINI_API_KEY')
        
        if not self.api_key:
            raise ValueError("Gemini API key is required. Set GEMINI_API_KEY environment variable or pass api_key parameter.")
        
        # Configure Gemini
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel()
        
        # System prompt for consistent forecasting
        self.system_prompt = """Bạn là chuyên gia dự báo giáo dục đại học với 20 năm kinh nghiệm. 
Nhiệm vụ của bạn là dự báo số sinh viên và nhu cầu phòng học cho trường đại học dựa trên dữ liệu lịch sử.

Hãy phân tích dữ liệu và đưa ra dự báo chính xác, có căn cứ cho 3 năm tới với 3 kịch bản:
- low: Tăng trưởng thấp (0-2% mỗi năm)
- base: Tăng trưởng trung bình (3-5% mỗi năm)  
- high: Tăng trưởng cao (6-8% mỗi năm)

Xem xét các yếu tố:
- Xu hướng giáo dục đại học Việt Nam
- Tác động của công nghệ và chuyển đổi số
- Chính sách tuyển sinh và giáo dục
- Nhu cầu thị trường lao động
- Đặc thù từng ngành học (CNTT, Ngoại ngữ, v.v.)

Trả về kết quả dưới dạng JSON hợp lệ với format chính xác."""

    def forecast_university_data(self, historical_data: List[Dict], 
                                department_info: List[Dict],
                                current_year: str,
                                forecast_years: int = 3) -> Dict:
        """
        Forecast university data using Gemini AI
        
        Args:
            historical_data: List of historical data by department
            department_info: Department information
            current_year: Current academic year
            forecast_years: Number of years to forecast
            
        Returns:
            Dictionary with forecast results
        """
        try:
            # Prepare data for Gemini
            prompt_data = self._prepare_prompt_data(historical_data, department_info, current_year, forecast_years)
            
            # Generate forecast
            response = self._generate_forecast(prompt_data)
            
            # Parse and validate response
            forecast_result = self._parse_forecast_response(response)
            
            return forecast_result
            
        except Exception as e:
            logger.error(f"Error in Gemini forecasting: {str(e)}")
            # Fallback to simple growth calculation
            return self._fallback_forecast(historical_data, current_year, forecast_years)
    
    def _prepare_prompt_data(self, historical_data: List[Dict], 
                           department_info: List[Dict],
                           current_year: str, 
                           forecast_years: int) -> str:
        """Prepare data for Gemini prompt"""
        
        # Extract years for forecasting
        current_year_int = int(current_year.split('-')[0])
        forecast_years_list = [f"{current_year_int + i}-{current_year_int + i + 1}" for i in range(1, forecast_years + 1)]
        
        # Prepare historical data summary
        hist_summary = []
        for data in historical_data:
            hist_summary.append({
                "year": data.get('nam_hoc', ''),
                "department": data.get('khoa', ''),
                "department_name": data.get('ten_khoa', ''),
                "students": data.get('tong_sv', 0),
                "large_classes": data.get('lop_lon', 0),
                "small_classes": data.get('lop_nho', 0),
                "avg_large_class_size": data.get('si_so_tb_to', 0),
                "avg_small_class_size": data.get('si_so_tb_nho', 0),
                "is_language": bool(data.get('is_language', 0)),
                "is_it": bool(data.get('is_cntt', 0))
            })
        
        # Prepare department characteristics
        dept_chars = {}
        for dept in department_info:
            dept_chars[dept.get('khoa', '')] = {
                "name": dept.get('ten_khoa', ''),
                "is_language": bool(dept.get('is_language', 0)),
                "is_it": bool(dept.get('is_cntt', 0))
            }
        
        prompt = f"""
{self.system_prompt}

DỮ LIỆU LỊCH SỬ:
{json.dumps(hist_summary, ensure_ascii=False, indent=2)}

THÔNG TIN CÁC KHOA:
{json.dumps(dept_chars, ensure_ascii=False, indent=2)}

NĂM HIỆN TẠI: {current_year}
CÁC NĂM CẦN DỰ BÁO: {', '.join(forecast_years_list)}

Hãy dự báo số sinh viên và nhu cầu phòng học cho từng khoa trong các năm tới.

Trả về JSON với format:
{{
  "scenarios": {{
    "low": [
      {{
        "nam_hoc": "2025-2026",
        "khoa": "CNTT", 
        "ten_khoa": "Công nghệ Thông tin",
        "tong_sv": 1200,
        "lop_lon": 15,
        "lop_nho": 8,
        "si_so_tb_to": 60,
        "si_so_tb_nho": 35,
        "is_language": 0,
        "is_cntt": 1
      }}
    ],
    "base": [...],
    "high": [...]
  }},
  "reasoning": "Giải thích lý do dự báo dựa trên xu hướng giáo dục và đặc thù từng ngành",
  "recommendations": "Khuyến nghị cho trường về quy hoạch phòng học và tuyển sinh"
}}

Lưu ý:
- Đảm bảo JSON hợp lệ
- Số liệu phải thực tế và có căn cứ
- Xem xét đặc thù từng ngành (CNTT cần phòng máy, Ngoại ngữ cần lớp nhỏ)
- Dự báo phải phù hợp với xu hướng giáo dục Việt Nam
"""
        return prompt
    
    def _generate_forecast(self, prompt: str) -> str:
        """Generate forecast using Gemini AI"""
        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            logger.error(f"Error calling Gemini API: {str(e)}")
            raise
    
    def _parse_forecast_response(self, response: str) -> Dict:
        """Parse and validate Gemini response"""
        try:
            # Extract JSON from response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start == -1 or json_end == 0:
                raise ValueError("No JSON found in response")
            
            json_str = response[json_start:json_end]
            result = json.loads(json_str)
            
            # Validate structure
            if 'scenarios' not in result:
                raise ValueError("Missing scenarios in response")
            
            required_scenarios = ['low', 'base', 'high']
            for scenario in required_scenarios:
                if scenario not in result['scenarios']:
                    raise ValueError(f"Missing {scenario} scenario")
            
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON parsing error: {str(e)}")
            raise ValueError("Invalid JSON response from Gemini")
        except Exception as e:
            logger.error(f"Error parsing forecast response: {str(e)}")
            raise
    
    def _fallback_forecast(self, historical_data: List[Dict], 
                          current_year: str, 
                          forecast_years: int) -> Dict:
        """Fallback forecast using simple growth calculation"""
        logger.warning("Using fallback forecast due to Gemini API error")
        
        # Group data by department
        dept_data = {}
        for data in historical_data:
            khoa = data.get('khoa', '')
            if khoa not in dept_data:
                dept_data[khoa] = []
            dept_data[khoa].append(data)
        
        # Calculate growth rates
        scenarios = {'low': [], 'base': [], 'high': []}
        growth_rates = {'low': 0.01, 'base': 0.04, 'high': 0.07}  # 1%, 4%, 7%
        
        current_year_int = int(current_year.split('-')[0])
        
        for scenario_name, growth_rate in growth_rates.items():
            for year_offset in range(1, forecast_years + 1):
                forecast_year = f"{current_year_int + year_offset}-{current_year_int + year_offset + 1}"
                
                for khoa, data_list in dept_data.items():
                    # Get latest data for this department
                    latest_data = max(data_list, key=lambda x: x.get('nam_hoc', ''))
                    
                    # Calculate forecast
                    current_students = latest_data.get('tong_sv', 0)
                    forecast_students = int(current_students * (1 + growth_rate) ** year_offset)
                    
                    # Estimate class distribution
                    lop_lon = latest_data.get('lop_lon', 0)
                    lop_nho = latest_data.get('lop_nho', 0)
                    total_classes = lop_lon + lop_nho
                    
                    if total_classes > 0:
                        lop_lon_ratio = lop_lon / total_classes
                        forecast_lop_lon = int(forecast_students * lop_lon_ratio / 60)  # Assuming 60 students per large class
                        forecast_lop_nho = int(forecast_students * (1 - lop_lon_ratio) / 35)  # Assuming 35 students per small class
                    else:
                        forecast_lop_lon = max(1, forecast_students // 60)
                        forecast_lop_nho = max(1, forecast_students // 35)
                    
                    scenarios[scenario_name].append({
                        'nam_hoc': forecast_year,
                        'khoa': khoa,
                        'ten_khoa': latest_data.get('ten_khoa', khoa),
                        'tong_sv': forecast_students,
                        'lop_lon': forecast_lop_lon,
                        'lop_nho': forecast_lop_nho,
                        'si_so_tb_to': latest_data.get('si_so_tb_to', 60),
                        'si_so_tb_nho': latest_data.get('si_so_tb_nho', 35),
                        'is_language': latest_data.get('is_language', 0),
                        'is_cntt': latest_data.get('is_cntt', 0)
                    })
        
        return {
            'scenarios': scenarios,
            'reasoning': 'Dự báo dự phòng sử dụng tăng trưởng đơn giản do lỗi API',
            'recommendations': 'Vui lòng kiểm tra kết nối API và thử lại'
        }
    
    def test_connection(self) -> bool:
        """Test Gemini API connection"""
        try:
            test_prompt = "Trả về JSON: {\"status\": \"ok\"}"
            response = self.model.generate_content(test_prompt)
            result = json.loads(response.text)
            return result.get('status') == 'ok'
        except Exception as e:
            logger.error(f"Gemini API connection test failed: {str(e)}")
            return False
