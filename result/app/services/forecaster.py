"""
Forecasting service using Gemini AI
"""
import logging
import math
from typing import Dict, List, Optional
from datetime import datetime
import numpy as np
import pandas as pd
from .calculator import UniversityCalculator
from .repository import DatabaseRepository
from .gemini_ai import GeminiForecaster

logger = logging.getLogger(__name__)


class Forecaster:
    """AI-powered forecaster for university data"""
    
    def __init__(self, config: Dict, repo: DatabaseRepository, gemini_api_key: Optional[str] = None):
        self.config = config
        self.repo = repo
        self.calculator = UniversityCalculator(repo)
        
        # Initialize Gemini AI forecaster
        try:
            self.gemini_forecaster = GeminiForecaster(api_key=gemini_api_key)
            self.gemini_available = True
            logger.info("Gemini AI forecaster initialized successfully")
        except Exception as e:
            logger.warning(f"Failed to initialize Gemini AI: {str(e)}. Using fallback method.")
            self.gemini_forecaster = None
            self.gemini_available = False
    
    def forecast_3_years(self, current_year: str) -> Dict:
        """
        Forecast university data for 3 years using Gemini AI
        
        Args:
            current_year: Current academic year (e.g., "2024-2025")
        
        Returns:
            Dictionary with forecast results for 3 scenarios
        """
        try:
            # Get historical data as DataFrame
            historical_df = self.repo.get_historical_data()
            
            # Convert DataFrame to list of dicts
            historical_data = historical_df.to_dict('records') if not historical_df.empty else []
            
            if not historical_data:
                logger.warning("No historical data available for forecasting")
                return self._create_empty_forecast(current_year)
            
            # Get department information
            department_info = self._get_department_info()
            
            # Use Gemini AI for forecasting
            if self.gemini_available:
                forecast_result = self.gemini_forecaster.forecast_university_data(
                    historical_data=historical_data,
                    department_info=department_info,
                    current_year=current_year,
                    forecast_years=3
                )
            else:
                # Fallback to simple growth method
                forecast_result = self._fallback_forecast(historical_data, current_year)
            
            # Process forecast results
            processed_forecast = self._process_forecast_results(forecast_result, current_year)
            
            return processed_forecast
            
        except Exception as e:
            logger.error(f"Error in 3-year forecasting: {str(e)}")
            return self._create_error_forecast(current_year, str(e))
    
    def forecast_3_years_by_khoa(self, current_year: str, khoa_list: List[str]) -> Dict:
        """
        Forecast university data for 3 years for specific departments
        
        Args:
            current_year: Current academic year (e.g., "2024-2025")
            khoa_list: List of department codes to forecast
        
        Returns:
            Dictionary with forecast results for 3 scenarios for specified departments
        """
        try:
            # Get historical data as DataFrame
            historical_df = self.repo.get_historical_data()
            
            # Convert DataFrame to list of dicts
            historical_data = historical_df.to_dict('records') if not historical_df.empty else []
            
            if not historical_data:
                logger.warning("No historical data available for forecasting")
                return self._create_empty_forecast(current_year)
            
            # Filter historical data for selected departments
            filtered_data = [d for d in historical_data if d.get('khoa') in khoa_list]
            
            if not filtered_data:
                logger.warning(f"No historical data available for departments: {khoa_list}")
                return self._create_empty_forecast(current_year)
            
            # Get department information for selected departments
            department_info = [d for d in self._get_department_info() if d.get('khoa') in khoa_list]
            
            # Use Gemini AI for forecasting
            if self.gemini_available:
                forecast_result = self.gemini_forecaster.forecast_university_data(
                    historical_data=filtered_data,
                    department_info=department_info,
                    current_year=current_year,
                    forecast_years=3
                )
            else:
                # Fallback to simple growth method
                forecast_result = self._fallback_forecast(filtered_data, current_year)
            
            # Process forecast results and add khoa list info
            processed_forecast = self._process_forecast_results(forecast_result, current_year)
            
            # Add khoa list to each forecast item
            for scenario_data in processed_forecast['scenarios'].values():
                for item in scenario_data:
                    item['khoa_list'] = khoa_list
            
            return processed_forecast
            
        except Exception as e:
            logger.error(f"Error in 3-year forecasting by khoa: {str(e)}")
            return self._create_error_forecast(current_year, str(e))
    
    def _get_department_info(self) -> List[Dict]:
        """Get department information for forecasting context"""
        try:
            # Get historical data as DataFrame
            historical_df = self.repo.get_historical_data()
            
            # Convert DataFrame to list of dicts
            historical_data = historical_df.to_dict('records') if not historical_df.empty else []
            
            # Get unique departments from historical data
            departments = set()
            for data in historical_data:
                departments.add(data.get('khoa', ''))
            
            dept_info = []
            for dept in departments:
                dept_info.append({
                    'khoa': dept,
                    'ten_khoa': dept,  # Will be updated with actual names
                    'is_language': dept.lower() in ['nn', 'ngoai_ngu', 'foreign_language'],
                    'is_cntt': dept.lower() in ['cntt', 'it', 'computer_science']
                })
            
            return dept_info
            
        except Exception as e:
            logger.error(f"Error getting department info: {str(e)}")
            return []
    
    def _process_forecast_results(self, forecast_result: Dict, current_year: str) -> Dict:
        """Process Gemini AI forecast results into standard format"""
        try:
            scenarios = forecast_result.get('scenarios', {})
            reasoning = forecast_result.get('reasoning', 'Dự báo dựa trên dữ liệu lịch sử và xu hướng giáo dục')
            recommendations = forecast_result.get('recommendations', 'Khuyến nghị dựa trên dự báo AI')
            
            # Process each scenario
            processed_scenarios = {}
            for scenario_name, scenario_data in scenarios.items():
                processed_scenarios[scenario_name] = self._process_scenario_data(scenario_data, current_year)
            
            return {
                'scenarios': processed_scenarios,
                'reasoning': reasoning,
                'recommendations': recommendations,
                'forecast_method': 'gemini_ai' if self.gemini_available else 'fallback',
                'generated_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error processing forecast results: {str(e)}")
            return self._create_error_forecast(current_year, str(e))
    
    def _process_scenario_data(self, scenario_data: List[Dict], current_year: str) -> List[Dict]:
        """Process individual scenario data into frontend format"""
        try:
            # Group by year
            yearly_data = {}
            for data in scenario_data:
                year = data.get('nam_hoc', '')
                if year not in yearly_data:
                    yearly_data[year] = []
                yearly_data[year].append(data)
            
            # Convert to frontend format
            result = []
            for year, year_data in yearly_data.items():
                total_students = sum(item.get('tong_sv', 0) for item in year_data)
                total_large_classes = sum(item.get('lop_lon', 0) for item in year_data)
                total_small_classes = sum(item.get('lop_nho', 0) for item in year_data)
                
                # Calculate classroom requirements for this year
                # Convert forecast data to calculator format
                calc_input_data = []
                for item in year_data:
                    calc_input_data.append({
                        'khoa': item.get('khoa', ''),
                        'sv_ra_truong': 0,  # Assume no graduates in forecast
                        'sv_tan_sinh': item.get('tong_sv', 0)
                    })
                
                calc_result = self.calculator.compute_current_year(
                    nam_hoc=year,
                    by_khoa_data=calc_input_data
                )
                
                result.append({
                    'nam_hoc': year,
                    'sv': total_students,
                    'phong_to': calc_result.get('phong_to', 0),
                    'phong_nho': calc_result.get('phong_nho', 0),
                    'phong_may': calc_result.get('phong_may', 0),
                    'tong_phong': calc_result.get('tong_phong', 0),
                    'lop_lon': total_large_classes,
                    'lop_nho': total_small_classes
                })
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing scenario data: {str(e)}")
            return []
    
    def _fallback_forecast(self, historical_data: List[Dict], current_year: str) -> Dict:
        """Fallback forecast using simple growth calculation"""
        logger.info("Using fallback forecasting method")
        
        # Ensure historical_data is a list of dicts
        if not isinstance(historical_data, list):
            historical_data = []
        
        # Group data by department
        dept_data = {}
        for data in historical_data:
            khoa = data.get('khoa', '')
            if khoa not in dept_data:
                dept_data[khoa] = []
            dept_data[khoa].append(data)
        
        # Calculate growth rates for different scenarios
        growth_scenarios = {
            'low': 0.02,    # 2% annual growth
            'base': 0.05,   # 5% annual growth  
            'high': 0.08    # 8% annual growth
        }
        
        scenarios = {}
        current_year_int = int(current_year.split('-')[0])
        
        for scenario_name, growth_rate in growth_scenarios.items():
            scenario_data = []
            
            for year_offset in range(1, 4):  # 3 years
                forecast_year = f"{current_year_int + year_offset}-{current_year_int + year_offset + 1}"
                year_data = []
                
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
                        forecast_lop_lon = max(1, int(forecast_students * lop_lon_ratio / 60))
                        forecast_lop_nho = max(1, int(forecast_students * (1 - lop_lon_ratio) / 35))
                    else:
                        forecast_lop_lon = max(1, forecast_students // 60)
                        forecast_lop_nho = max(1, forecast_students // 35)
                    
                    year_data.append({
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
                
                # Calculate totals for this year
                total_students = sum(item['tong_sv'] for item in year_data)
                total_large_classes = sum(item['lop_lon'] for item in year_data)
                total_small_classes = sum(item['lop_nho'] for item in year_data)
                
                # Calculate classroom requirements for this year
                # Convert forecast data to calculator format
                calc_input_data = []
                for item in year_data:
                    calc_input_data.append({
                        'khoa': item.get('khoa', ''),
                        'sv_ra_truong': 0,  # Assume no graduates in forecast
                        'sv_tan_sinh': item.get('tong_sv', 0)
                    })
                
                calc_result = self.calculator.compute_current_year(
                    nam_hoc=forecast_year,
                    by_khoa_data=calc_input_data
                )
                
                scenario_data.append({
                    'nam_hoc': forecast_year,
                    'sv': total_students,
                    'phong_to': calc_result.get('phong_to', 0),
                    'phong_nho': calc_result.get('phong_nho', 0),
                    'phong_may': calc_result.get('phong_may', 0),
                    'tong_phong': calc_result.get('tong_phong', 0),
                    'lop_lon': total_large_classes,
                    'lop_nho': total_small_classes
                })
            
            scenarios[scenario_name] = scenario_data
        
            return {
            'scenarios': scenarios,
            'reasoning': 'Dự báo dự phòng sử dụng tăng trưởng đơn giản',
            'recommendations': 'Khuyến nghị cập nhật dữ liệu lịch sử để có dự báo chính xác hơn'
        }
    
    def _create_empty_forecast(self, current_year: str) -> Dict:
        """Create empty forecast when no historical data available"""
        return {
            'scenarios': {
                'low': [],
                'base': [],
                'high': []
            },
            'reasoning': 'Không có dữ liệu lịch sử để dự báo',
            'recommendations': 'Vui lòng thêm dữ liệu lịch sử để có dự báo chính xác',
            'forecast_method': 'no_data',
            'generated_at': datetime.now().isoformat()
        }
    
    def _create_error_forecast(self, current_year: str, error_message: str) -> Dict:
        """Create error forecast when forecasting fails"""
        return {
            'scenarios': {
                'low': [],
                'base': [],
                'high': []
            },
            'reasoning': f'Lỗi trong quá trình dự báo: {error_message}',
            'recommendations': 'Vui lòng kiểm tra dữ liệu và thử lại',
            'forecast_method': 'error',
            'generated_at': datetime.now().isoformat()
        }
    
    def test_gemini_connection(self) -> bool:
        """Test Gemini AI connection"""
        if self.gemini_forecaster:
            return self.gemini_forecaster.test_connection()
        return False